#!/usr/bin/env bash
# -----------------------------------------------------------------------------
# The ONLY path by which an algorithm reaches the hidden data.  Deliberately dumb:
#   1. apply the fixed promotion rules (screen -> full -> sealed)
#   2. turn every ticket in state/eval_queue/ into one SLURM job
# Run it by hand, from bin/watch_evals.sh or from cron, on a node that has `sbatch`.
#   bin/submit_eval.sh            submit with sbatch
#   bin/submit_eval.sh --local    run the jobs right here, one after another (testing)
# -----------------------------------------------------------------------------
set -u
source "$(dirname "$0")/_common.sh"
MODE="${1:-slurm}"

if [ -z "${RVSWARM_SANDBOX_CMD}" ] && [ "${RVSWARM_ALLOW_UNSANDBOXED}" != "1" ]; then
  if [ -n "${RVSWARM_SANDBOX_IMAGE}" ]; then
    echo "Refusing to submit: the container image $RVSWARM_SANDBOX_IMAGE or the command apptainer is" >&2
    echo "missing (bin/pull_sandbox_image.sh; RUNBOOK section 10.3)." >&2
  else
    echo "Refusing to submit: no container for algorithm code. Pull its image with bin/pull_sandbox_image.sh" >&2
    echo "(RUNBOOK section 10.3), or set RVSWARM_ALLOW_UNSANDBOXED=1 to knowingly run algorithm code un-contained." >&2
  fi
  exit 1
fi
# Nothing goes out until bin/check_cluster.sh has passed with this container, data set and store,
# nor while a spectrum of the store is missing (a scratch purge).
"$PY" -m harness.cluster_check --before-submit || exit 1

"$PY" -m harness.promote advance

shopt -s nullglob
failed=0
for T in state/eval_queue/*.json; do
  read -r ALG STAGE CPUS MEM GPUS MINUTES < <("$PY" -m harness.promote fields "$T")
  NAME="$(basename "$T")"
  mv "$T" "state/eval_submitted/$NAME"
  if [ "$MODE" = "--local" ]; then
    echo "running locally: $ALG / $STAGE"
    bash bin/eval_job.sbatch "$ALG" "$STAGE" "state/eval_submitted/$NAME"
    continue
  fi
  ARGS=(--job-name="rv${RVSWARM_NAME:+_$RVSWARM_NAME}_${STAGE}_${ALG}" --cpus-per-task="$CPUS" --mem="${MEM}G"
        --time="$MINUTES" --nodes=1 --ntasks=1
        --output="state/slurm_logs/${ALG}__${STAGE}_%j.log")
  [ -n "${RVSWARM_SBATCH_ACCOUNT}" ] && ARGS+=(--account="${RVSWARM_SBATCH_ACCOUNT}")
  if [ "$GPUS" -gt 0 ]; then
    [ -n "${RVSWARM_SBATCH_GPU_PARTITION}" ] && ARGS+=(--partition="${RVSWARM_SBATCH_GPU_PARTITION}")
    ARGS+=(${RVSWARM_SBATCH_GPU_FLAG})
  else
    [ -n "${RVSWARM_SBATCH_PARTITION}" ] && ARGS+=(--partition="${RVSWARM_SBATCH_PARTITION}")
  fi
  if sbatch "${ARGS[@]}" ${RVSWARM_SBATCH_EXTRA} bin/eval_job.sbatch "$ALG" "$STAGE" "state/eval_submitted/$NAME"; then
    echo "submitted: $ALG / $STAGE"
  else
    echo "sbatch failed for $ALG / $STAGE; ticket returned to the queue" >&2
    mv "state/eval_submitted/$NAME" "$T"
    failed=1
  fi
done
# a failed sbatch shows in the exit status, so that bin/watch_evals.sh stops instead of retrying for ever
exit $failed
