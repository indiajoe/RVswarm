#!/usr/bin/env bash
# Keep evaluations moving through the stages without cron (RUNBOOK section 6.3): runs
# bin/submit_eval.sh (promote finished results, submit what is queued) every MINUTES minutes until
# nothing is queued or running, then prints the leaderboard. Run it on a login node, in tmux or
# screen. It stops when bin/submit_eval.sh refuses or an sbatch fails: fix that and start it
# again. Ctrl-C stops the watching only; submitted jobs keep running.
#   bin/watch_evals.sh [MINUTES]            default 5
# A round costs a few CPU-seconds on the login node and never polls SLURM (RUNBOOK section 6.3).
set -u
source "$(dirname "$0")/_common.sh"
MIN="${1:-5}"
# a whole number of minutes: 0 would start rounds back to back, and 2.5 would stop after one
case "$MIN" in *[!0-9]*|0*) echo "usage: bin/watch_evals.sh [MINUTES], a whole number from 1 (default 5)" >&2; exit 2 ;; esac
shopt -s nullglob
while true; do
  bin/submit_eval.sh || exit 1
  q=(state/eval_queue/*.json)
  s=(state/eval_submitted/*.json)
  if [ ${#q[@]} -eq 0 ] && [ ${#s[@]} -eq 0 ]; then
    echo "$(date '+%F %T') nothing queued or running"
    break
  fi
  echo "$(date '+%F %T') queued ${#q[@]}, submitted and not yet finished ${#s[@]}; next round in $MIN min"
  sleep $((MIN * 60))
done
"$PY" -m harness.promote leaderboard
