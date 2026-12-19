#!/usr/bin/env bash
# Keep evaluations moving through the stages without cron (RUNBOOK section 6.3): runs
# bin/submit_eval.sh (promote finished results, submit what is queued) every MINUTES minutes until
# nothing is queued or running, then prints the leaderboard. Run it on a login node, in tmux or
# screen. It stops when bin/submit_eval.sh refuses or an sbatch fails: fix that and start it
# again. Ctrl-C stops the watching only; submitted jobs keep running.
#   bin/watch_evals.sh [MINUTES]            default 15
set -u
source "$(dirname "$0")/_common.sh"
MIN="${1:-15}"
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
