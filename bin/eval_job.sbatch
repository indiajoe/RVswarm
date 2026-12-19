#!/usr/bin/env bash
# One evaluation: algorithm $1 at stage $2 (ticket $3).  Submitted by bin/submit_eval.sh.
# The job fails (and SLURM sends its mail, if asked to) only when the harness itself fails; an
# algorithm that fails its evaluation is a result like any other.
set -u
ROOT="${RVSWARM_ROOT:-${SLURM_SUBMIT_DIR:-$(cd "$(dirname "$0")/.." && pwd)}}"
source "$ROOT/bin/_common.sh"
# this job's own working directory; the harness makes a private sub-directory for every run in it
export RVSWARM_WORKDIR="${RVSWARM_SCRATCH:-$ROOT/state/scratch}/job_${SLURM_JOB_ID:-$$}"
mkdir -p "$RVSWARM_WORKDIR" && chmod 700 "$RVSWARM_WORKDIR"
if [ -n "${RVSWARM_SANDBOX_CMD}" ]; then box="container ${RVSWARM_SANDBOX_IMAGE:-(own command)}"; else box="NO container"; fi
echo "host=$(hostname) alg=$1 stage=$2 start=$(date) $box"
"$PY" -m harness.evaluate --alg "$1" --stage "$2" --ticket "$3"
rc=$?
rmdir "$RVSWARM_WORKDIR" 2>/dev/null
echo "exit=$rc end=$(date)"
exit $rc
