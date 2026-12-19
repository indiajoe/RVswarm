#!/usr/bin/env bash
# Build the compact store from this swarm's curated NEID L2 files (run once; re-runnable: days
# already in the store are skipped).
#   bin/submit_ingest.sh [N_CHUNKS]     N array tasks, then a "finalize" job (default 20; for about
#                                       500 files 10 are plenty: a few minutes in all)
#   bin/submit_ingest.sh --local        do everything in this shell (small data sets)
set -eu
source "$(dirname "$0")/_common.sh"
if [ "${1:-}" = "--local" ]; then
  "$PY" -m harness.ingest plan --n-chunks 1
  "$PY" -m harness.ingest shard --chunk 0
  "$PY" -m harness.ingest finalize
  exit 0
fi
N="${1:-20}"
"$PY" -m harness.ingest plan --n-chunks "$N"
STORE="$("$PY" -c 'from harness import config; print(config.load()["data"]["store_dir"])')"
N="$(cat "$STORE/plan/n_chunks")"
# A task reads the headers, CCFs and activity tables of its files (not the spectra): one core and
# 4 GB, the memory that comes with one core on Roar's nodes.
COMMON=(--nodes=1 --ntasks=1 --cpus-per-task=1 --output="state/slurm_logs/ingest_%A_%a.log")
[ -n "${RVSWARM_SBATCH_ACCOUNT}" ] && COMMON+=(--account="${RVSWARM_SBATCH_ACCOUNT}")
[ -n "${RVSWARM_SBATCH_PARTITION}" ] && COMMON+=(--partition="${RVSWARM_SBATCH_PARTITION}")
JID=$(sbatch --parsable "${COMMON[@]}" ${RVSWARM_SBATCH_EXTRA} --job-name=rv_ingest --mem=4G --time=02:00:00 \
      --array="0-$((N-1))%64" --export=ALL,RVSWARM_ROOT="$ROOT" --wrap \
      "source '$ROOT/bin/_common.sh' && \"\$PY\" -m harness.ingest shard --chunk \$SLURM_ARRAY_TASK_ID")
echo "ingest array job $JID ($N tasks)"
sbatch "${COMMON[@]}" ${RVSWARM_SBATCH_EXTRA} --job-name=rv_ingest_fin --mem=8G --time=01:00:00 \
      --dependency="afterok:${JID%%;*}" --export=ALL,RVSWARM_ROOT="$ROOT" --wrap \
      "source '$ROOT/bin/_common.sh' && \"\$PY\" -m harness.ingest finalize"
echo "When both jobs have finished, $STORE/manifest.json lists what the store holds; then bin/check_cluster.sh."
