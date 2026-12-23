#!/usr/bin/env bash
# Keep evaluations moving through the stages without cron (RUNBOOK section 6.3): runs
# bin/submit_eval.sh (promote finished results, submit what is queued) every MINUTES minutes until
# nothing is queued or running, then prints the leaderboard. Run it on a login node, in tmux or
# screen. It stops when bin/submit_eval.sh refuses or an sbatch fails: fix that and start it
# again. Ctrl-C stops the watching only; submitted jobs keep running.
#   bin/watch_evals.sh [--forever] [MINUTES]       default 5
# --forever is for a swarm that runs without a break (RUNBOOK section 6.5). The watcher then never stops
# by itself: when nothing is queued or running it prints the leaderboard and waits for the next cycle's
# tickets, and when a round fails it says so and tries again the next round. It prints a line only
# when something has changed, and every round when a round fails.
# Each round writes state/watcher_heartbeat (time, host, exit status, tickets, interval), which
# `bin/swarm.sh status` shows and the orchestrator's log uses to warn when the watcher has stopped.
# A round costs a few CPU-seconds on the login node and never polls SLURM (RUNBOOK section 6.3).
set -u
source "$(dirname "$0")/_common.sh"
FOREVER=0
if [ "${1:-}" = "--forever" ]; then FOREVER=1; shift; fi
MIN="${1:-5}"
# a whole number of minutes: 0 would start rounds back to back, and 2.5 would stop after one
case "$MIN" in *[!0-9]*|0*) echo "usage: bin/watch_evals.sh [--forever] [MINUTES], a whole number from 1 (default 5)" >&2; exit 2 ;; esac
shopt -s nullglob
last=""
while true; do
  bin/submit_eval.sh; rc=$?
  q=(state/eval_queue/*.json)
  s=(state/eval_submitted/*.json)
  printf 'time=%s epoch=%s host=%s rc=%s queued=%s submitted=%s every=%s\n' "$(date '+%FT%T')" "$(date +%s)" \
    "${HOSTNAME%%.*}" "$rc" "${#q[@]}" "${#s[@]}" "$MIN" > state/.watcher_heartbeat.part \
    && mv -f state/.watcher_heartbeat.part state/watcher_heartbeat
  now="$rc ${#q[@]} ${#s[@]}"
  if [ "$rc" -ne 0 ]; then
    [ $FOREVER -eq 1 ] || exit 1
    echo "$(date '+%F %T') bin/submit_eval.sh failed (exit $rc); trying again in $MIN min"
  elif [ ${#q[@]} -eq 0 ] && [ ${#s[@]} -eq 0 ]; then
    if [ $FOREVER -eq 0 ]; then
      echo "$(date '+%F %T') nothing queued or running"
      break
    fi
    if [ "$now" != "$last" ]; then
      echo "$(date '+%F %T') nothing queued or running; looking for new tickets every $MIN min"
      "$PY" -m harness.promote leaderboard
    fi
  elif [ $FOREVER -eq 0 ] || [ "$now" != "$last" ]; then
    echo "$(date '+%F %T') queued ${#q[@]}, submitted and not yet finished ${#s[@]}; next round in $MIN min"
  fi
  last="$now"
  sleep $((MIN * 60))
done
"$PY" -m harness.promote leaderboard
