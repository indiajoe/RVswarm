#!/usr/bin/env bash
# Every offline check of this repository, one after another. Nothing is billed (no API key is used)
# and the real swarm's state/ and workspace/ are not touched: each test works in its own scratch
# directory under $TMPDIR, deleted when it passes and kept (and named) when it fails.
#
#   tests/run_all.sh            everything, about 20 minutes
#   tests/run_all.sh --quick    without the two mock cycles, about 7 minutes
#
# Run it before and after every change to the code. tests/README.md says what each test covers.
set -u
quick=0
[ "${1:-}" = "--quick" ] && quick=1
unset ANTHROPIC_API_KEY
if [ -z "${TMPDIR:-}" ]; then           # /tmp is very small on some hosts
  if [ -d /dev/shm ] && [ -w /dev/shm ]; then export TMPDIR=/dev/shm; else export TMPDIR=/tmp; fi
fi
source "$(dirname "$0")/../bin/_common.sh"          # cd to the repository; $PY is this swarm's Python
LOGS="$(mktemp -d "$TMPDIR/rvswarm_tests_XXXXXX")"
failed=()

run() {  # NAME COMMAND...: one PASS / FAIL line with the time taken; the log is kept on failure
  local name=$1 t0=$SECONDS
  shift
  if "$@" > "$LOGS/$name.log" 2>&1; then
    printf "PASS  %-18s %5ds\n" "$name" $((SECONDS - t0))
  else
    printf "FAIL  %-18s %5ds   log: %s\n" "$name" $((SECONDS - t0)) "$LOGS/$name.log"
    grep -E "^FAIL|Error|Traceback" "$LOGS/$name.log" | head -8 | sed 's/^/        /'
    failed+=("$name")
  fi
}

echo "scratch files under $TMPDIR"
run config        "$PY" tests/swarm/test_config.py
run codelib       "$PY" tests/swarm/test_codelib.py
run budget_stop   "$PY" tests/swarm/test_budget_stop.py
run implement     "$PY" tests/swarm/test_implement.py
run phases        "$PY" tests/swarm/test_phases.py
run reports       "$PY" tests/swarm/test_reports.py
run loop          "$PY" tests/swarm/test_loop.py
run harness       tests/selftest.sh
run cluster       tests/cluster_check.sh
run toy           tests/toy_check.sh
if [ $quick = 0 ]; then
  run mock_cycles tests/swarm/mock_cycles.sh
  run mock_resume tests/swarm/mock_resume.sh
fi
if [ ${#failed[@]} = 0 ]; then
  rm -rf "$LOGS"
  echo "ALL PASSED"
  exit 0
fi
echo "${#failed[@]} FAILED: ${failed[*]} (logs in $LOGS)"
exit 1
