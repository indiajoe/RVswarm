"""Offline checks of what the swarm reports to its operators (fake model; nothing is billed):
  * `costs` counts one library run as one unit of the toolsmith and one of its reviewers, whatever its
    rounds, and tells apart two runs in one cycle (one of them continuing a set-aside version);
  * the digest's facts count the evaluation tickets of the hand-written baselines and canaries apart
    from those of the swarm's own algorithms (trial 2's digest saw 12 tickets for 5 algorithms).
The swarm is a scratch copy: RVSWARM_ROOT points at it before anything from swarm/ is imported, so
every path the swarm computes lies inside it."""
from _common import REPO, SMALL_SWARM, check, finish, setup

tmp = setup("reports")

import contextlib                     # noqa: E402
import io                             # noqa: E402
import json                           # noqa: E402
import os                             # noqa: E402
import shutil                         # noqa: E402

(tmp / "config").mkdir()
for f in (REPO / "config").glob("*.yaml"):
    if f.name != "local_swarm.yaml":                  # a developer's own overrides stay out
        shutil.copy(f, tmp / "config" / f.name)
shutil.copytree(REPO / "workspace" / "docs", tmp / "workspace" / "docs")
os.environ["RVSWARM_ROOT"] = str(tmp)
os.environ["RVSWARM_STATE_DIR"] = str(tmp / "state")
os.environ["RVSWARM_SWARM_OVERLAY"] = str(REPO / SMALL_SWARM)
os.environ["RVSWARM_MOCK_LLM"] = "1"

from swarm import cycle as C          # noqa: E402
from swarm import registry as R       # noqa: E402
from swarm import tools as T          # noqa: E402

paths = (T.ROOT, C.WORKSPACE, C.STATE, R.REG_FILE)
inside = paths == (tmp, tmp / "workspace", tmp / "state", tmp / "workspace" / "registry" / "registry.json")
check("the swarm's paths all lie in the scratch copy", inside, paths)
if not inside:                        # nothing below may run against the repository's own swarm
    finish(tmp)
C.log = lambda *a: None

print("--- costs: a library run is one unit")
rows = []


def row(cycle, role, tag, usd, model="claude-opus-5-5"):
    rows.append({"t": f"2026-12-0{cycle}T10:{len(rows):02d}:00", "cycle": cycle, "role": role, "tag": tag,
                 "model": model, "in": 1000, "out": 2000, "cache_read": 0, "cache_write": 0, "cache_write_1h": 0,
                 "web_searches": 0, "usd": usd, "batch": role == "codelib_review"})


# cycle 1, as in trial 2: a first version, two repair rounds, three reviews (one reply redone live)
for t in range(3):
    row(1, "toolsmith", f"c001_toolsmith:library#t{t}", 1.0)
for rnd in (0, 1):
    for t in range(2):
        row(1, "toolsmith", f"c001_toolsmith_fix:library#{rnd}#t{t}", 0.5)
for rnd in (0, 1, 2):
    row(1, "codelib_review", f"c001_codelib_review:library#{rnd}", 0.25, "claude-fable-5-2")
    row(1, "codelib_review", f"c001_codelib_numerics:library#{rnd}", 0.25, "claude-fable-5-2")
row(1, "codelib_review", "c001_codelib_numerics:library#2#live", 0.1, "claude-fable-5-2")
# cycle 2: a run that continues the version set aside as c001, then a run of the cycle's own
row(2, "toolsmith", "c002_toolsmith_fix:library_c001#0#t0", 2.0)
row(2, "codelib_review", "c002_codelib_review:library_c001#1", 0.5, "claude-fable-5-2")
row(2, "codelib_review", "c002_codelib_numerics:library_c001#1", 0.5, "claude-fable-5-2")
row(2, "toolsmith", "c002_toolsmith:library#t0", 3.0)
row(2, "codelib_review", "c002_codelib_review:library#0", 0.5, "claude-fable-5-2")
row(2, "codelib_review", "c002_codelib_numerics:library#0", 0.5, "claude-fable-5-2")
ledger = tmp / "ledger.jsonl"
ledger.write_text("".join(json.dumps(r) + "\n" for r in rows))
out = io.StringIO()
with contextlib.redirect_stdout(out):
    C.costs(ledger)
text = out.getvalue()
units = {(int(w[0]), w[1]): int(w[4]) for w in (line.split() for line in text.splitlines())
         if len(w) > 5 and w[0] in ("1", "2")}
check("costs: one library run, with its repair rounds and reviews, is one unit of each role",
      units.get((1, "toolsmith")) == 1 and units.get((1, "codelib_review")) == 1, (units, text))
check("costs: two library runs in one cycle are two units",
      units.get((2, "toolsmith")) == 2 and units.get((2, "codelib_review")) == 2, units)
check("costs: the code-library line gives each run",
      "code library: 13.60 USD in 3 run(s)" in text and "cycle 1 6.60; cycle 2, continuing c001 3.00; cycle 2 4.00" in text,
      [line for line in text.splitlines() if "code library" in line])

print("--- the digest: tickets of the baselines and canaries counted apart")
for d, ids in (("eval_queue", ("c001_P01", "c001_P02", "baseline_pipeline", "canary_constant", "canary_crossrun")),
               ("eval_submitted", ("c001_P03",))):
    (C.STATE / d).mkdir(parents=True, exist_ok=True)
    for a in ids:
        (C.STATE / d / f"{a}__screen.json").write_text(json.dumps({"alg_id": a, "stage": "screen"}))
cyc = C.Cycle()
prompts_seen = {}


def fake_call(role, system, user, schema=None, tag="", max_tokens=None):
    prompts_seen[role] = user
    return "digest text"


cyc.llm.call = fake_call
cyc.digest()
facts = prompts_seen.get("digest", "")
check("digest: queued tickets split into the swarm's algorithms and the baselines and canaries",
      "pending evaluation tickets: 5 queued (2 for the swarm's algorithms, 3 for the hand-written baselines and "
      "canaries), 1 running" in facts, [line for line in facts.splitlines() if "tickets" in line])
check("digest: written from the model's text", (C.WORKSPACE / "digests" / "c001_DIGEST.md").read_text()
      == "# Digest, cycle 1\n\ndigest text\n")

finish(tmp)
