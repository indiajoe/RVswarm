"""Offline checks of what the swarm reports to its operators (fake model; nothing is billed):
  * `costs` counts one library run as one unit of the toolsmith and one of its reviewers, whatever its
    rounds, and tells apart two runs in one cycle (one of them continuing a set-aside version);
  * the digest's facts count the evaluation tickets of the hand-written baselines and canaries apart
    from those of the swarm's own algorithms (trial 2's digest saw 12 tickets for 5 algorithms).
  * swarm/progress.py exports the five tables of the humans' progress page: each algorithm's outcome
    against the promotion thresholds, API costs, period bands, steered slots and facts, as plain JSON,
    without reading secrets/ or state/truth/, and never into workspace/.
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
cyc.reg["proposals"]["c001_P77"] = {"cycle": 1, "kind": "idea", "slot": "P01", "family": "F01", "title": "t",
                                    "status": "queued:screen"}
d = C.WORKSPACE / "results" / "c001_P77" / "screen_01"       # an evaluation that finished during the cycle
d.mkdir(parents=True)
(d / "metrics.json").write_text(json.dumps({"stage": "screen", "status": "ok", "run_dir": "screen_01", "rms_raw_daily": 2.0,
                                            "rms_null_daily": 1.234, "min_transfer": 1.0, "effective_rms": 1.234, "gate_pass": True}))
(d / "DONE").write_text("ok")
cyc.digest()
facts = prompts_seen.get("digest", "")
check("digest: a result that came in during the cycle is in it", "1.234" in facts and "status evaluated:screen" in facts,
      [line for line in facts.splitlines() if "c001_P77" in line])
check("digest: queued tickets split into the swarm's algorithms and the baselines and canaries",
      "pending evaluation tickets: 5 queued (2 for the swarm's algorithms, 3 for the hand-written baselines and "
      "canaries), 1 running" in facts, [line for line in facts.splitlines() if "tickets" in line])
check("digest: written from the model's text", (C.WORKSPACE / "digests" / "c001_DIGEST.md").read_text()
      == "# Digest, cycle 1\n\ndigest text\n")

print("--- the header of a proposal")
fm, body = C.front_matter('---\ntitle: Panel model of the RVs: blind regime breaks, and more\nuses: [ccf, time]\n'
                          'resources: {cpus: 2, mem_gb: 8}\npredicted:\n  confidence: 0.4\n---\n# Text\n')
check("a colon in the title does not cost the header", fm.get("title") == "Panel model of the RVs: blind regime breaks, and more"
      and fm.get("resources") == {"cpus": 2, "mem_gb": 8} and fm.get("predicted") == {"confidence": 0.4} and body == "# Text\n", fm)
check("a header without one is read as before", C.front_matter('---\ntitle: "A: b"\nparents: []\n---\nx')[0]
      == {"title": "A: b", "parents": []})

print("--- the progress tables for the humans' dashboard (swarm/progress.py)")
from swarm import progress as P       # noqa: E402


def res(raw, eff, transfer=1.0, gate=True, run=None, reasons=()):
    r = {"status": "ok", "rms_raw_daily": raw, "rms_null_daily": eff * min(1.0, transfer), "min_transfer": transfer,
         "effective_rms": eff, "gate_pass": gate, "gate_reasons": list(reasons)}
    if run:
        r["run_dir"] = run
    return r


def idea(cycle, family, status, **stages):
    return {"kind": "idea", "cycle": cycle, "family": family, "slot": "P00", "selected": status != "not_selected",
            "status": status, "title": "an idea", "results": stages}


reg = {"families": {"F01": {"name": "one", "description": "d1", "origin": "seed"},
                    "F02": {"name": "two", "description": "d2", "origin": "seed"}},
       "redirects": {"P09": {"family": "F02", "from_family": "F01", "cycle": 3}},
       "proposals": {
           "baseline_pipeline": {"kind": "reference", "cycle": 0, "selected": True, "status": "evaluated:full",
                                 "title": "pipeline", "results": {"screen": res(2.0, 2.0, run="screen_01"),
                                                                  "full": res(2.0, 2.0, run="full_01")}},
           "canary_constant": {"kind": "reference", "cycle": 0, "selected": True, "status": "evaluated:screen",
                               "title": "canary", "results": {"screen": res(2.0, float("inf"), 0.0, gate=False)}},
           "c001_P01": idea(1, "F01", "not_selected"),
           "c001_P02": idea(1, "F01", "evaluated:screen", screen=res(2.0, 1.2, 0.6, gate=False,
                                                                     reasons=["planet amplitude transfer outside"])),
           "c001_P03": idea(1, "F02", "evaluated:screen", screen=res(2.0, 1.95, gate=False,
                                                                     reasons=["pre-check: corrected scatter is 0.975"])),
           "c001_P04": idea(1, "F02", "evaluated:screen", screen=res(2.0, 1.92)),             # 0.96: stops
           "c001_P09": idea(1, "F02", "queued:full", screen=res(2.0, 1.9)),                   # 0.95: promoted
           "c001_P05": idea(1, "F02", "evaluated:full", screen=res(2.0, 1.4), full=res(2.0, 1.4, 0.9, run="full_01")),
           "c001_P06": idea(1, "F01", "evaluated:full", screen=res(2.0, 1.1), full=res(2.0, 1.1)),   # 0.55
           "c001_P07": idea(1, "F01", "evaluated:sealed", screen=res(2.0, 1.0), full=res(2.0, 1.0),
                            sealed=res(2.5, 1.2)),
           "c002_P01": idea(2, "F01", "queued:screen"),
           "c002_P02": idea(2, "F02", "implementation_failed"),
           "c002_P03": idea(2, "F02", "specified"),
           "c002_P04": idea(2, "F01", "queued:screen"),        # finished since the last sync_results
           "c002_P05": idea(2, "F01", "queued:screen")}}       # its run has no DONE yet
(C.WORKSPACE / "registry").mkdir(parents=True, exist_ok=True)
(C.WORKSPACE / "registry" / "registry.json").write_text(json.dumps(reg))     # Infinity, as the registry writes it
for alg, run, m in (("baseline_pipeline", "full_01", {"n_obs": 40, "n_days": 30}),
                    ("c001_P05", "full_01", {"bands": {"0": {"band_days": [2, 6], "transfer": [0.95, 1.1],
                                                             "quadrature": [0.01, -0.02]},
                                                       "1": {"band_days": [6, 15], "transfer": [0.7, 0.9],
                                                             "quadrature": [0.0, 0.0]}}})):
    (C.WORKSPACE / "results" / alg / run).mkdir(parents=True, exist_ok=True)
    (C.WORKSPACE / "results" / alg / run / "metrics.json").write_text(json.dumps(m))
# screen runs that finished after the cycle copied results into the registry (sync_results), as
# harness/evaluate.py leaves them: metrics.json, then DONE; c002_P05's has no DONE yet
for alg in ("c002_P04", "c002_P05"):
    m = dict(res(2.0, 1.8, run="screen_01"), stage="screen",                 # 0.90: promoted
             bands={"0": {"band_days": [2, 6], "transfer": [0.98], "quadrature": [0.01]}})
    (C.WORKSPACE / "results" / alg / "screen_01").mkdir(parents=True, exist_ok=True)
    (C.WORKSPACE / "results" / alg / "screen_01" / "metrics.json").write_text(json.dumps(m))
(C.WORKSPACE / "results" / "c002_P04" / "screen_01" / "DONE").write_text("")
prog = [(1, "propose", "c001_propose:c001_P05", 1.0), (1, "critique", "c001_critique_r1:c001_P05@skeptic_phy", 0.5),
        (1, "implement", "c001_fix:c001_P05#0#t3", 2.0), (1, "review", "c001_review:c001_P05#0", 0.25),
        (2, "postmortem", "c002_postmortem:c001_P05__full", 0.3), (2, "digest", "c002_digest", 0.01)]
(C.STATE / "ledger.jsonl").write_text("".join(json.dumps({"t": f"2026-12-0{c}T10:00:00", "cycle": c, "role": r, "tag": t,
                                                         "usd": u}) + "\n" for c, r, t, u in prog))
(C.STATE / "swarm_state.json").write_text(json.dumps({"cycle": 3, "done": ["sync_results"], "last_finished": 1.8e9}))
for d in (tmp / "secrets", C.STATE / "truth"):        # never read: unreadable for this run
    d.mkdir(parents=True, exist_ok=True)
    (d / "x.json").write_text("{}")
    d.chmod(0)
try:
    counts = P.write(tmp / "progress")
    error = None
except Exception as e:                                # noqa: BLE001
    counts, error = {}, e
finally:
    for d in (tmp / "secrets", C.STATE / "truth"):
        d.chmod(0o755)
check("progress: exports with secrets/ and state/truth/ unreadable", error is None and counts.get("algorithms") == 15,
      (error, counts))


def strict(text):
    return json.loads(text, parse_constant=lambda c: (_ for _ in ()).throw(ValueError(f"{c} is not JSON")))


tables = {}
for name in ("algorithms", "bands", "families", "spend", "facts"):
    try:
        tables[name] = strict((tmp / "progress" / f"{name}.json").read_text())
    except (OSError, ValueError) as e:
        tables[name] = {"rows": [], "meta": [], "error": str(e)}
check("progress: five tables of plain JSON (no NaN or Infinity), each with rows and the exporter's code",
      all(t.get("rows") and any(m.get("type") == "code" and "def build" in m.get("value", "") for m in t.get("meta", []))
          for t in tables.values()), {n: t.get("error") for n, t in tables.items()})
alg = {r["id"]: r for r in tables["algorithms"]["rows"]}
expected = {"baseline_pipeline": "Reference, gate passed at full", "canary_constant": "Canary caught",
            "c001_P01": "Not selected", "c001_P02": "Failed planet gate at screen",
            "c001_P03": "Stopped at screen (pre-check)", "c001_P04": "Stopped at screen", "c001_P09": "Promoted to full",
            "c001_P05": "Stopped at full", "c001_P06": "Promoted to sealed", "c001_P07": "Passed sealed",
            "c002_P01": "Waiting for screen evaluation", "c002_P02": "Implementation failed",
            "c002_P03": "Being implemented", "c002_P04": "Promoted to full", "c002_P05": "Waiting for screen evaluation"}
got = {k: v["outcome"] for k, v in alg.items()}
check("progress: each outcome follows the furthest stage, its gate and the promotion thresholds (<= 0.95, <= 0.60)",
      got == expected, {k: (got.get(k), v) for k, v in expected.items() if got.get(k) != v})
check("progress: a withdrawn algorithm is named as such", P.outcome("idea", {"status": "withdrawn: a trend in time"}, {}, {})
      == ("Withdrawn (breaks a rule)", "failed"))
p5 = alg.get("c001_P05", {})
check("progress: a stage's figures, the furthest development stage and an infinite effective RMS as null",
      p5.get("dev_stage") == "full" and abs((p5.get("dev_ratio") or 0) - 0.7) < 1e-9 and p5.get("full_transfer") == 0.9
      and alg.get("canary_constant", {}).get("screen_eff", 0) is None and alg.get("c001_P07", {}).get("sealed_gate") == "pass",
      {k: p5.get(k) for k in ("dev_stage", "dev_ratio", "full_transfer")})
check("progress: API cost per proposal (debate, skeptics included) and per implementation; a post-mortem is neither",
      p5.get("idea_usd") == 1.5 and p5.get("build_usd") == 2.25 and alg.get("c001_P01", {}).get("idea_usd") is None,
      {k: p5.get(k) for k in ("idea_usd", "build_usd")})
spend = {(r["cycle"], r["work"]): r["usd"] for r in tables["spend"]["rows"]}
check("progress: spending per cycle and kind of work",
      spend == {(1, "Debate"): 1.5, (1, "Implementation"): 2.25, (2, "Learning"): 0.3, (2, "Other"): 0.01}, spend)
bands = {(r["id"], r["band"]): (r["transfer_worst"], r["within_gate"]) for r in tables["bands"]["rows"]}
check("progress: per band the transfer furthest from 1, and whether the band passes the gate",
      bands == {("c001_P05", "2–6 d"): (1.1, True), ("c001_P05", "6–15 d"): (0.7, False),
                ("c002_P04", "2–6 d"): (0.98, True)}, bands)
p4 = alg.get("c002_P04", {})
check("progress: a run finished since the registry last took results in is shown once its DONE is written; "
      "the registry file is left as it was",
      p4.get("outcome") == "Promoted to full" and p4.get("status") == "evaluated:screen"
      and p4.get("screen_eff") == 1.8 and abs((p4.get("dev_ratio") or 0) - 0.9) < 1e-9
      and alg.get("c002_P05", {}).get("outcome") == "Waiting for screen evaluation"
      and (C.WORKSPACE / "registry" / "registry.json").read_text() == json.dumps(reg),
      ({k: p4.get(k) for k in ("outcome", "status", "screen_eff", "dev_ratio")},
       alg.get("c002_P05", {}).get("outcome")))
fam = {r["family"]: (r["steered_slots"], r["steered_cycle"]) for r in tables["families"]["rows"]}
check("progress: the slots steered into a family for the next cycle",
      fam == {"F01": ("", None), "F02": ("P09 (from F01)", 3)}, fam)
facts = {r["name"]: r["value"] for r in tables["facts"]["rows"]}
want = {"dev_pipeline_rms": 2.0, "dev_obs": 40, "dev_days": 30, "cycle": 3, "cycle_phases_done": 1,
        "evaluations_queued": 5, "evaluations_running": 1, "api_usd_total": 4.06, "screen_to_full_max_ratio": 0.95}
check("progress: the facts: data size, swarm state, ticket counts, spending and thresholds",
      all(facts.get(k) == v for k, v in want.items()), {k: facts.get(k) for k in want})
try:
    P.write(C.WORKSPACE / "progress")
    refused = False
except SystemExit:
    refused = True
check("progress: refuses to write into workspace/ (sealed results are for the humans only)",
      refused and not (C.WORKSPACE / "progress").exists())

# the copy `loop` keeps in state/progress/: written only when the tables changed, each file swapped in
# whole, EXPORTED (the time of the export) last
exp = tmp / "state" / "progress"
first = P.write(exp, only_if_changed=True)
texts = {f.name: f.read_text() for f in exp.glob("*.json")}
stamp = (exp / "EXPORTED").read_text() if (exp / "EXPORTED").exists() else ""
mtime = (exp / "EXPORTED").stat().st_mtime_ns if stamp else 0
again = P.write(exp, only_if_changed=True)
check("progress for loop: the first export writes the five tables and EXPORTED; with nothing changed the next "
      "writes nothing",
      first is not None and again is None and len(texts) == 5 and stamp.strip().endswith("Z")
      and {f.name: f.read_text() for f in exp.glob("*.json")} == texts
      and (exp / "EXPORTED").stat().st_mtime_ns == mtime and not list(exp.glob(".*")),
      (first, again, sorted(texts), stamp, sorted(p.name for p in exp.iterdir())))
(C.WORKSPACE / "results" / "c002_P05" / "screen_01" / "DONE").write_text("")     # its evaluation finishes
third = P.write(exp, only_if_changed=True)
p5 = next((r for r in json.loads((exp / "algorithms.json").read_text())["rows"] if r["id"] == "c002_P05"), {})
check("progress for loop: a finished evaluation changes the tables, so they are written again, with EXPORTED",
      third is not None and p5.get("outcome") == "Promoted to full"
      and (exp / "EXPORTED").stat().st_mtime_ns != mtime, (third, p5.get("outcome")))

finish(tmp)
