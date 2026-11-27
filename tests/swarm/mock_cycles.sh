#!/usr/bin/env bash
# Two full cycles with canned model replies (RVSWARM_MOCK_LLM=1: no API key, nothing billed) in a
# scratch clone of this repository, with the small test swarm (small_swarm.yaml). Every phase runs,
# with real code audits and self-tests on the synthetic Sun. Cycle 1 ends with the toolsmith's first
# code-library release; cycle 2's implementations import from it. About 7 minutes.
set -u
source "$(dirname "$0")/_scratch_clone.sh"
scratch_clone mock_cycles || { echo "FAIL  could not make the scratch clone"; exit 1; }

bin/swarm.sh init > init.log 2>&1; check "bin/swarm.sh init" $?
for n in 1 2; do
  bin/swarm.sh run > run$n.log 2>&1; check "cycle $n runs to the end" $?
  ! grep -q Traceback run$n.log; check "cycle $n: no traceback in its log" $?
done
grep -q "toolsmith: released v001" run1.log; check "cycle 1 ends with the code library's first release, v001" $?
bin/swarm.sh codelib --check v001 > codelib_check.log 2>&1; check "release v001 passes its checks and tests again" $?

bin/py.sh - > pinned.log 2>&1 <<'PY'
import hashlib, json, sys
from pathlib import Path
reg = json.load(open("workspace/registry/registry.json"))
rel = Path("workspace/codelib/releases/v001")
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
users = 0
for k, p in sorted(reg["proposals"].items()):
    d = Path("workspace/algorithms") / k
    libs = sorted(d.glob("lib_*.py")) if k.startswith("c002_") and d.is_dir() else []
    if not libs:
        continue
    users += 1
    same = all(sha(f) == sha(rel / f.name) for f in libs)
    print(k, p.get("status"), p.get("library"), [f.name for f in libs], "identical" if same else "DIFFERENT")
    if not (same and p.get("library") == "v001" and p.get("status") == "queued:screen"):
        sys.exit(1)
sys.exit(0 if users else 1)        # with the canned replies, three of the five import the library
PY
check "cycle 2: implementations that import the library carry byte-identical copies of release v001 and passed review" $?
[ -s workspace/digests/c002_DIGEST.md ]; check "cycle 2 writes its digest" $?
[ -z "$(ls state/implementation_progress 2>/dev/null)" ] && [ ! -e state/codelib_progress.json ] && [ ! -e workspace/codelib/dev ]
check "nothing left half-done (implementation progress, library work in progress)" $?
finish
