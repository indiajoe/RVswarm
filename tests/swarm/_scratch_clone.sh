# Sourced by the mock-cycle scripts (not run on its own).
#
# scratch_clone NAME: clone this repository into a new directory under $TMPDIR and cd into it, so that
# a whole swarm can run there with canned model replies. The clone gets the working tree's changes,
# including new files in the code directories that git does not track yet; it does not get state/,
# workspace contents that git does not track, or config/local*.* (git ignores them), so the real
# swarm is never read or touched. Sets SRC (this repository) and T (the clone).
scratch_clone() {
  SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
  T="$(mktemp -d "${TMPDIR:-/tmp}/rvswarm_test_$1_XXXXXX")" || return 1
  git clone -q "$SRC" "$T" || return 1
  (
    cd "$SRC" || exit 1
    { git diff --name-only -z --diff-filter=d HEAD
      git ls-files --others --exclude-standard -z -- swarm harness bin baselines tests config workspace/docs
    } | xargs -0 -r cp --parents -t "$T"
    git diff --name-only -z --diff-filter=D HEAD | (cd "$T" && xargs -0 -r rm -f)
  ) || return 1
  [ -e "$SRC/.venv" ] && ln -s "$SRC/.venv" "$T/.venv"
  unset ANTHROPIC_API_KEY
  # the clone is the root of everything run in it, also of what the caller exported (tests/run_all.sh
  # exports the real repository's RVSWARM_ROOT); nothing is written to the real swarm's directories
  unset RVSWARM_STATE_DIR RVSWARM_REDUCTION_CACHE RVSWARM_SCRATCH
  export RVSWARM_ROOT="$T"
  # self-tests in the clone use the synthetic Sun: run_all.sh loads the real swarm's config/local.env,
  # and the test spectra it may name (RVSWARM_TOY_DATA_DIR) have no store in the clone
  export RVSWARM_TOY=synth
  export RVSWARM_MOCK_LLM=1 RVSWARM_SWARM_OVERLAY=tests/swarm/small_swarm.yaml
  cd "$T" || return 1
}

# check NAME STATUS: one ok / FAIL line; remembers a failure in $fail.
fail=0
check() {
  if [ "$2" = 0 ]; then echo "ok    $1"; else echo "FAIL  $1"; fail=1; fi
}

# finish: summary line and exit status; the clone is deleted if everything passed, kept otherwise.
finish() {
  if [ "$fail" = 0 ]; then cd / && rm -rf "$T"; echo "ALL PASSED"; exit 0; fi
  echo "SOME CHECKS FAILED (scratch clone kept in $T)"; exit 1
}
