#!/usr/bin/env bash
# One full cycle with canned model replies (RVSWARM_MOCK_LLM=1: no API key, nothing billed) in a
# scratch clone of this repository, killed with kill -9 while the implementations run, then run again:
# the cycle must continue where it stopped, implement every selected idea once, and leave nothing
# half-done. About 4 minutes.
set -u
source "$(dirname "$0")/_scratch_clone.sh"
scratch_clone mock_resume || { echo "FAIL  could not make the scratch clone"; exit 1; }

bin/swarm.sh init > init.log 2>&1; check "bin/swarm.sh init" $?
# first run: killed once one implementation has finished and the next has saved progress
bin/swarm.sh run > run1.log 2>&1 &
pid=$!
for i in $(seq 1 600); do
  sleep 1
  saved=$(ls state/implementation_progress 2>/dev/null | grep -c json)
  queued=$(grep -c "queued:screen" workspace/registry/registry.json 2>/dev/null)
  [ "${queued:-0}" -ge 9 ] && [ "$saved" -ge 1 ] && break      # 8 baselines and canaries + 1 implementation
done
kill -9 $pid 2>/dev/null; wait $pid 2>/dev/null
progress=$(ls state/implementation_progress 2>/dev/null | tr '\n' ' ')
echo "      killed after ${i}s; progress files: ${progress:-none}"
[ -n "$progress" ]; check "the kill came while an implementation was in progress (otherwise resuming is not tested)" $?

bin/swarm.sh run > run2.log 2>&1; check "the second run finishes the cycle" $?
! grep -q Traceback run2.log; check "no traceback in the second run's log" $?
grep -q "continuing from saved progress" run2.log; check "the interrupted implementation continues from its saved progress" $?
bin/py.sh - > statuses.log 2>&1 <<'PY'
import json, sys
reg = json.load(open("workspace/registry/registry.json"))
chosen = {k: p.get("status") for k, p in reg["proposals"].items()
          if k.startswith("c001_") and p.get("status") != "not_selected"}
print(chosen)
sys.exit(0 if len(chosen) == 5 and set(chosen.values()) == {"queued:screen"} else 1)
PY
check "all five selected ideas are implemented and queued for the cluster" $?
[ -z "$(ls state/implementation_progress 2>/dev/null)" ] && [ -z "$(ls state/pre_optimisation 2>/dev/null)" ]
check "no progress files or optimisation backups left" $?
finish
