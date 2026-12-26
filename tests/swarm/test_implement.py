"""Offline checks of the implementation phase and the toolsmith phase with a fake model (nothing is
billed): resuming after a stop at any step, the optimisation threshold and the resource request, reviews
as one batch, pinning an implementation to a code-library release and copying what it imports, and the
toolsmith's release, repair, rejection and resume paths. Everything is written to a scratch directory;
the real workspace and state are not touched."""
from _common import SMALL_SWARM, check, finish, setup

tmp = setup("implement")

import json                           # noqa: E402
import os                             # noqa: E402
import shutil                         # noqa: E402
import types                          # noqa: E402
from pathlib import Path              # noqa: E402

import yaml                           # noqa: E402

os.environ["RVSWARM_STATE_DIR"] = str(tmp / "harness_state")
os.environ["RVSWARM_SWARM_OVERLAY"] = SMALL_SWARM
os.environ["RVSWARM_MOCK_LLM"] = "1"

from swarm import codelib as CL       # noqa: E402
from swarm import cycle as C          # noqa: E402
from swarm import llm as L            # noqa: E402
from swarm import prompts             # noqa: E402
from swarm import tools as T          # noqa: E402

WS = tmp / "workspace"
C.STATE, C.WORKSPACE, T.WORKSPACE = tmp / "state", WS, WS
CL.CODELIB = WS / "codelib"
CL.RELEASES, CL.DEV, CL.ATTEMPTS = CL.CODELIB / "releases", CL.CODELIB / "dev", CL.CODELIB / "attempts"
(WS / "algorithms").mkdir(parents=True)
logged, enqueued, toy_runs = [], [], []
C.log = lambda *a: logged.append(" ".join(map(str, a)))
C.promote = types.SimpleNamespace(enqueue=lambda pid, stage: enqueued.append((pid, stage)))
C.spec_text = lambda pid, reg: f"specification of {pid}\n"
C.toy_fingerprint = lambda alg_dir: [1.0, 2.0, 3.0]


def fake_run_toy(alg_dir):
    toy_runs.append(alg_dir.name)
    return f"toy report for {alg_dir.name}", True


C.run_toy = fake_run_toy
T.run_toy = fake_run_toy


class Stop(L.BudgetExceeded):
    pass


LIB_A = '''"""Robust statistics."""
import numpy as np

from lib_b import centre


def spread(x, scale=1.4826):
    """Median absolute deviation of x times `scale` (float64)."""
    x = centre(np.asarray(x, dtype=np.float64))
    return scale * np.nanmedian(np.abs(x))
'''
LIB_B = '''"""Centring."""
import numpy as np


def centre(x):
    """x minus its median, ignoring NaN."""
    return x - np.nanmedian(x)
'''
TEST_A = "import numpy as np\nfrom lib_a import spread\n\n\ndef test_spread():\n    assert abs(spread(np.array([1.0, 2.0, 3.0])) - 1.4826) < 1e-12\n"
TEST_B = "import numpy as np\nfrom lib_b import centre\n\n\ndef test_centre():\n    assert np.allclose(centre(np.array([1.0, 2.0, 3.0])), [-1, 0, 1])\n"


TOOL_N = [0]


def lib_x(k, bad=False):
    doc = "" if bad else f'    """Twice x (module {k})."""\n'
    return f'"""Module {k} of the fake toolsmith."""\n\n\ndef twice_{k}(x):\n{doc}    return 2 * x\n'


def test_x(k):
    return f"from lib_x{k} import twice_{k}\n\n\ndef test_twice():\n    assert twice_{k}(2) == 4\n"


class FakeLLM:
    """Records every call; `stop_in` (an agent tag) raises after the agent has written something,
    `stop_at` (a single-call tag) raises instead of replying; each stop fires once."""

    def __init__(self, review=None, perf="ok", est=0.2, stop_in=None, stop_at=None, lib_review=None, tool="good"):
        self.calls, self.batches, self.refused = [], [], []
        self.review, self.perf, self.est, self.stop_in, self.stop_at = review or {}, perf, est, stop_in, stop_at
        self.lib_review, self.tool = lib_review or {}, tool

    def agent(self, role, system, user, toolset, max_turns, tag="", server_tools=None):
        kind = tag.split(":")[0].split("_", 1)[1]
        self.calls.append((kind, tag, user))
        if role == "toolsmith":
            self._toolsmith(kind, toolset)
        else:
            a = toolset.alg_dir
            if kind == "implement":
                code = "def run(ctx):\n    pass\n"
                if "codelib/CATALOG.md" in user:
                    code = "from lib_a import spread\n\n\ndef run(ctx):\n    return spread([1.0])\n"
                    self.refused.append(toolset.execute("write_file", {"path": f"algorithms/{a.name}/lib_a.py",
                                                                       "content": "x = 1\n"}))
                (a / "algorithm.py").write_text(code)
                (a / "IMPLEMENTATION_NOTES.md").write_text("notes\n")
                if "codelib/CATALOG.md" in user:
                    self.test_report = toolset.execute("run_tests", {})[0]
            else:
                with open(a / "algorithm.py", "a") as fh:
                    fh.write(f"# {kind} ({tag})\n")
        if tag == self.stop_in:
            self.stop_in = None
            raise Stop("usd_per_cycle reached: spent $180.33 of $180")
        return "done"

    def _toolsmith(self, kind, ts):
        w = lambda path, s: ts.execute("write_file", {"path": f"codelib/dev/{path}", "content": s})
        if kind == "toolsmith":
            if self.tool == "nothing":
                return
            TOOL_N[0] += 1
            self.k = TOOL_N[0]
            for rel, text in (("lib_a.py", LIB_A), ("lib_b.py", LIB_B), ("tests/test_lib_a.py", TEST_A),
                              ("tests/test_lib_b.py", TEST_B), (f"tests/test_lib_x{self.k}.py", test_x(self.k))):
                w(rel, text)
            w(f"lib_x{self.k}.py", lib_x(self.k, bad=self.tool == "bad"))
            ts.execute("append_file", {"path": "codelib/dev/CHANGES.md", "content": f"- lib_x{self.k}\n"})
            self.toolsmith_refused = ts.execute("write_file", {"path": "algorithms/c001_A1/x.py", "content": "x"})
        else:                                     # a repair round
            w(f"lib_x{self.k}.py", lib_x(self.k))
            ts.execute("append_file", {"path": "codelib/dev/CHANGES.md", "content": "- repaired\n"})

    def call_set(self, reqs, batch_tag, batch=True):
        self.batches.append((batch_tag, batch, list(reqs)))
        if self.stop_at in [r["tag"] for r in reqs.values()]:
            self.stop_at = None
            raise Stop("usd_per_cycle reached: spent $180.33 of $180")
        return {k: self.call(r["role"], r["system"], r["user"], r.get("schema"), r["tag"]) for k, r in reqs.items()}

    def call(self, role, system, user, schema=None, tag="", max_tokens=None):
        self.calls.append((role, tag, user))
        if role == "review":
            v = self.review.get(tag, "pass")
            return {"verdict": v, "fidelity_issues": [] if v == "pass" else ["step 3 differs from the spec"],
                    "correctness_issues": [], "integrity_issues": [], "summary": f"review {tag}: {v}"}
        if role == "numerics":
            return {"verdict": "pass", "numerical_issues": [], "summary": f"numerics {tag}"}
        if role == "performance":
            return {"verdict": self.perf, "changes": ["vectorise the loop"] if self.perf == "optimise" else [],
                    "recommended_resources": {"cpus": 1, "mem_gb": 4, "hours": 1, "parallel_runs": False},
                    "estimated_core_hours_screen": self.est, "summary": "performance advice"}
        if role == "codelib_review":
            v = self.lib_review.get(tag, "pass")
            return {"verdict": v, "issues": [] if v == "pass" else [f"issue from {tag}"], "summary": f"{tag}: {v}"}
        raise AssertionError(role)


def make_cycle(llm, pid=None, lib=False, reg=None, n=1, cont=1):
    cyc = C.Cycle.__new__(C.Cycle)
    cyc.n, cyc._system, cyc.llm = n, "system", llm
    cyc.reg = reg or {"proposals": {pid: {"parents": [], "status": "selected", "selected": True, "title": "t",
                                          "family": "F03"}}}
    cyc.cfg = {"api": {"batch_reviews": True, "use_batches": True},
               "codelib": {"enabled": lib, "min_new_algorithms": 2, "max_algorithms": 16, "max_turns": 60,
                           "fix_rounds": 2, "continue_attempts": cont, "test_timeout_s": 60}}
    cyc.c = {"implement_fix_rounds": 4, "implement_max_turns": 70, "numerics_review": True,
             "performance_review": True, "optimise_min_core_hours": 4}
    cyc.save = lambda: None
    cyc.reduction_of = lambda pid: ("none", None)
    return cyc


def short(calls):
    """('review', 'c001_review:X#0', prompt) -> 'review#0'; review/numerics of one round are sorted."""
    out = []
    for kind, tag, _ in calls:
        rnd = tag.split("#")[1] if "#" in tag else ""
        out.append(kind + (f"#{rnd}" if rnd else ""))
    i = 0
    while i < len(out) - 1:
        if {out[i].split("#")[0], out[i + 1].split("#")[0]} == {"review", "numerics"}:
            out[i:i + 2] = sorted(out[i:i + 2], key=lambda s: s.startswith("numerics"))
            i += 2
        else:
            i += 1
    return out


def scenario(name, pid, llm, expect1, expect2, extra=None, lib=False):
    progress = C.STATE / "implementation_progress" / f"{pid}.json"
    try:
        make_cycle(llm, pid, lib)._implement_one(pid)
        stopped = False
    except Stop:
        stopped = True
    run1 = short(llm.calls)
    saved = json.loads(progress.read_text()) if progress.exists() else None
    llm.calls.clear()
    status = make_cycle(llm, pid, lib)._implement_one(pid)       # the re-run after credit is added
    run2_raw = list(llm.calls)
    run2 = short(run2_raw)
    good = (stopped and run1 == expect1 and run2 == expect2 and status == "queued:screen"
            and not progress.exists() and (pid, "screen") in enqueued
            and not (C.STATE / "pre_optimisation" / pid).exists())
    check(f"{name}: run 1 {run1}, after resuming {run2}", good,
          f"stopped={stopped} run1={run1} (want {expect1}) run2={run2} (want {expect2}) status={status} "
          f"progress left={progress.exists()} saved stage={saved and saved['stage']}")
    if extra:
        extra(run2_raw, saved)


print("--- implementation: resuming after a stop (as before, with the threshold of 4 core-hours)")
scenario("stop at the performance consult", "c001_T1", FakeLLM(stop_at="c001_performance:c001_T1"),
         ["implement", "review#0", "numerics#0"], ["performance"],
         lambda r2, s: check("  saved stage was 'reviewed' and passing", s["stage"] == "reviewed" and s["passed"]))


def after_opt(r2, s):
    code = (WS / "algorithms" / "c001_T2" / "algorithm.py").read_text()
    check("  half-done optimisation dropped, pass redone once", code.count("# optimise") == 1, code)
    rev1 = next(u for k, t, u in r2 if k == "review")
    check("  re-review still gets the before/after harness check", "HARNESS CHECK after the performance" in rev1)
    check("  saved stage was 'optimising'", s["stage"] == "optimising" and s["before"] == [1.0, 2.0, 3.0])


scenario("stop inside the optimisation pass", "c001_T2",
         FakeLLM(perf="optimise", est=6.0, stop_in="c001_optimise:c001_T2"),
         ["implement", "review#0", "numerics#0", "performance", "optimise"],
         ["optimise", "review#1", "numerics#1"], after_opt)


def after_fix(r2, s):
    fix = next(u for k, t, u in r2 if k == "fix")
    check("  repair redone with the saved review and the 'may already be in the files' note",
          "step 3 differs from the spec" in fix and "may already be in the files" in fix)


scenario("stop inside a repair round", "c001_T3",
         FakeLLM(review={"c001_review:c001_T3#0": "fix"}, stop_in="c001_fix:c001_T3#0"),
         ["implement", "review#0", "numerics#0", "fix#0"],
         ["fix#0", "review#1", "numerics#1", "performance"], after_fix)


def after_first(r2, s):
    imp = next(u for k, t, u in r2 if k == "implement")
    check("  implementer told to continue from the files already written", "stopped before it finished" in imp)
    check("  nothing saved before the first version was complete", s is None)


scenario("stop inside the first version", "c001_T4", FakeLLM(stop_in="c001_implement:c001_T4"),
         ["implement"], ["implement", "review#0", "numerics#0", "performance"], after_first)
scenario("stop during the first review", "c001_T5", FakeLLM(stop_at="c001_numerics:c001_T5#0"),
         ["implement"], ["review#0", "numerics#0", "performance"],
         lambda r2, s: check("  saved stage was 'written'", s["stage"] == "written"))


def after_rereview(r2, s):
    rev1 = next(u for k, t, u in r2 if k == "review")
    check("  harness check still made after resuming", "HARNESS CHECK after the performance" in rev1)


scenario("stop during the re-review after optimisation", "c001_T6",
         FakeLLM(perf="optimise", est=6.0, stop_at="c001_review:c001_T6#1"),
         ["implement", "review#0", "numerics#0", "performance", "optimise"],
         ["review#1", "numerics#1"], after_rereview)

llm = FakeLLM(stop_at="c001_performance:c001_T7")
try:
    make_cycle(llm, "c001_T7")._implement_one("c001_T7")
except Stop:
    pass
with open(WS / "algorithms" / "c001_T7" / "algorithm.py", "a") as fh:
    fh.write("# edited by hand\n")
llm.calls.clear()
make_cycle(llm, "c001_T7")._implement_one("c001_T7")
check("code changed after a passing review is reviewed again",
      short(llm.calls) == ["review#0", "numerics#0", "performance"], short(llm.calls))

llm = FakeLLM(perf="optimise", est=6.0)
st = make_cycle(llm, "c001_T8")._implement_one("c001_T8")
check("uninterrupted run above the threshold: as before",
      short(llm.calls) == ["implement", "review#0", "numerics#0", "performance", "optimise", "review#1", "numerics#1"]
      and st == "queued:screen" and not (C.STATE / "implementation_progress" / "c001_T8.json").exists(),
      short(llm.calls))
check("reviews go out as one batch per round, the consult as its own",
      [b[0] for b in llm.batches] == ["c001_reviews:c001_T8#0", "c001_performance:c001_T8", "c001_reviews:c001_T8#1"]
      and all(b[1] for b in llm.batches) and llm.batches[0][2] == ["review", "numerics"], llm.batches)
opt_prompt = next(u for k, t, u in llm.calls if k == "optimise")
check("optimisation pass is told the resource request was already set", "already set the resource request" in opt_prompt)

print("--- an API outage stops the work instead of recording it as failed")


class Outage(FakeLLM):
    """A FakeLLM whose API stops answering once: the first agent call whose tag starts with `outage_in`
    raises ApiUnavailable (no answer through all its retries) after the agent has written something."""

    def __init__(self, outage_in, **kw):
        super().__init__(**kw)
        self.outage_in = outage_in

    def agent(self, role, system, user, toolset, max_turns, tag="", server_tools=None):
        out = super().agent(role, system, user, toolset, max_turns, tag, server_tools)
        if self.outage_in and tag.startswith(self.outage_in):
            self.outage_in = None
            raise L.ApiUnavailable(f"request {tag}#t5 failed after repeated retries")
        return out


llm = Outage("c001_fix:c001_U1", review={"c001_review:c001_U1#0": "fix"})
try:
    status = make_cycle(llm, "c001_U1")._implement_one("c001_U1")
except L.ApiUnavailable:
    status = "stopped"
check("an API outage during a repair stops the cycle; the algorithm is not rejected", status == "stopped",
      (status, logged[-2:]))
llm.calls.clear()
status = make_cycle(llm, "c001_U1")._implement_one("c001_U1")
check("  once the API answers again the repair resumes and the algorithm is queued for screening",
      status == "queued:screen" and short(llm.calls) == ["fix#0", "review#1", "numerics#1", "performance"],
      (status, short(llm.calls)))

print("--- the optimisation threshold and the resource request")
for est, want_pass in ((0.5, False), (3.99, False), (4.0, True), (None, False)):
    pid = f"c001_E{str(est).replace('.', '')}"
    llm = FakeLLM(perf="optimise", est=est)
    st = make_cycle(llm, pid)._implement_one(pid)
    did = "optimise" in short(llm.calls)
    rv = (WS / "algorithms" / pid / "REVIEW.md").read_text()
    man = yaml.safe_load((WS / "algorithms" / pid / "algorithm.yaml").read_text())
    check(f"estimate {est} core-hours: optimisation pass {'run' if want_pass else 'not run'}; resources applied; queued",
          did == want_pass and st == "queued:screen"
          and man["resources"] == {"cpus": 1, "mem_gb": 4, "hours": 1.0, "parallel_runs": False}
          and ("The optimisation pass was not run" in rv) == (not want_pass)
          and "set to the engineer's recommendation" in rv, (short(llm.calls), man, rv[-500:]))
llm = FakeLLM(perf="ok")
cyc = make_cycle(llm, "c001_R1")
cyc.cfg["api"]["batch_reviews"] = False
cyc._implement_one("c001_R1")
check("batch_reviews: false sends the reviews live", llm.batches and not any(b[1] for b in llm.batches), llm.batches)
alg = WS / "algorithms" / "c001_R1"
(alg / "algorithm.yaml").write_text("name: x\nresources: {cpus: 64, mem_gb: 1, hours: 50, gpus: 0}\n")
got = C.Cycle._apply_resources(alg, {"cpus": 64, "mem_gb": 1.5, "hours": 50, "parallel_runs": True})
man = yaml.safe_load((alg / "algorithm.yaml").read_text())
caps = C.hconfig.load()["resources"]
check("recommended resources are clipped to the harness caps",
      man["resources"] == {"cpus": int(caps["max_cpus"]), "mem_gb": 4, "hours": float(caps["max_hours"]["screen"]),
                           "gpus": 0, "parallel_runs": True}, (got, man))
check("nonsense recommendations are ignored", C.Cycle._apply_resources(alg, {"cpus": "many"}) == ""
      and C.Cycle._apply_resources(alg, None) == "")

print("--- pinning an implementation to a library release")
CL.prepare_dev(None)
for rel, s in (("lib_a.py", LIB_A), ("lib_b.py", LIB_B), ("tests/test_lib_a.py", TEST_A), ("tests/test_lib_b.py", TEST_B)):
    (CL.DEV / rel).write_text(s)
assert CL.release(1, None, "# review\n", []) == "v001"
shutil.rmtree(CL.DEV)
llm = FakeLLM(stop_at="c001_performance:c001_L1")
try:
    make_cycle(llm, "c001_L1", lib=True)._implement_one("c001_L1")
except Stop:
    pass
alg = WS / "algorithms" / "c001_L1"
saved = json.loads((C.STATE / "implementation_progress" / "c001_L1.json").read_text())
imp = next(u for k, t, u in llm.calls if k == "implement")
rev = next(u for k, t, u in llm.calls if k == "review")
num = next(u for k, t, u in llm.calls if k == "numerics")
check("implementer is told about release v001 and may read it", "release `v001`" in imp and "codelib/CATALOG.md" in imp)
check("implementer cannot write lib_*.py", llm.refused and llm.refused[0][1] and "reserved" in llm.refused[0][0], llm.refused)
check("its run_tests copies the imported module and what it imports, and says so",
      "Code library release v001: copied lib_a.py, lib_b.py" in llm.test_report, llm.test_report[:300])
check("progress records the pinned release", saved["library"] == "v001")
check("library modules in the algorithm are byte-identical to the release",
      (alg / "lib_a.py").read_bytes() == (CL.RELEASES / "v001" / "lib_a.py").read_bytes()
      and (alg / "lib_b.py").read_bytes() == (CL.RELEASES / "v001" / "lib_b.py").read_bytes())
check("reviewers get the library interface, not its code, and the note",
      all("lib_*.py: code library, release v001" in u and "`spread(x, scale=1.4826)`" in u
          and "np.nanmedian(np.abs(x))" not in u and "were reviewed and tested when the library was released" in u
          for u in (rev, num)))
# a new release appears before the implementation is resumed: it stays on v001
CL.prepare_dev("v001")
(CL.DEV / "lib_b.py").write_text(LIB_B.replace("ignoring NaN.", "ignoring NaN (v002)."))
assert CL.release(2, "v001", "# review\n", []) == "v002"
shutil.rmtree(CL.DEV)
llm.calls.clear()
st = make_cycle(llm, "c001_L1", lib=True)
st_status = st._implement_one("c001_L1")
man = yaml.safe_load((alg / "algorithm.yaml").read_text())
check("resumed after a newer release: still v001, queued, recorded in the registry and algorithm.yaml",
      st_status == "queued:screen" and "(v002)" not in (alg / "lib_b.py").read_text()
      and st.reg["proposals"]["c001_L1"]["library"] == "v001"
      and st.reg["proposals"]["c001_L1"]["library_modules"] == ["lib_a", "lib_b"]
      and man["library"] == "code library release v001", (st.reg["proposals"]["c001_L1"], man))
llm = FakeLLM()
make_cycle(llm, "c001_L2", lib=True)._implement_one("c001_L2")
check("a new implementation is pinned to the latest release",
      "release `v002`" in next(u for k, t, u in llm.calls if k == "implement")
      and "(v002)" in (WS / "algorithms" / "c001_L2" / "lib_b.py").read_text())
llm = FakeLLM()
make_cycle(llm, "c001_L3", lib=False)._implement_one("c001_L3")
check("library switched off: no mention, nothing copied",
      "codelib" not in next(u for k, t, u in llm.calls if k == "implement")
      and not list((WS / "algorithms" / "c001_L3").glob("lib_*.py")))

print("--- the toolsmith phase")


def lib_reg(ids, status="queued:screen"):
    reg = {"proposals": {i: {"status": status, "cycle": 1, "title": f"title {i}"} for i in ids}}
    reg["proposals"]["baseline_pipeline"] = {"status": "queued:screen", "cycle": 0}
    for i in ids:
        d = WS / "algorithms" / i
        d.mkdir(parents=True, exist_ok=True)
        (d / "algorithm.py").write_text("def run(ctx):\n    '''Entry point.'''\n    pass\n\n\ndef geom(t):\n    return t\n")
    return reg


def run_toolsmith(llm, reg, stop_ok=False, **kw):
    cyc = make_cycle(llm, lib=True, reg=reg, **kw)
    logged.clear()
    try:
        cyc.toolsmith()
    except Stop:
        if not stop_ok:
            raise
        return cyc, "stopped"
    return cyc, logged[-1] if logged else ""


shutil.rmtree(CL.RELEASES)
reg = lib_reg(["c001_A1"])
cyc, msg = run_toolsmith(FakeLLM(), reg)
check("one new implementation: the toolsmith waits for two", "waits for 2" in msg and not CL.releases(), msg)
reg = lib_reg(["c001_A1", "c001_A2"])
reg["proposals"]["c001_A3"] = {"status": "implementation_failed", "cycle": 1}
reg["proposals"]["c001_A4"] = {"status": "failed:screen", "cycle": 1}
llm = FakeLLM()
cyc, msg = run_toolsmith(llm, reg)
first = llm.calls[0][2] if llm.calls else ""
check("two new implementations: released v001", msg == "toolsmith: released v001: lib_a, lib_b, lib_x1" and CL.latest() == "v001", msg)
check("toolsmith sees the passed implementations only, with an inventory of their functions",
      "`c001_A1`: title c001_A1" in first and "line 6: `geom(t)`" in first and "c001_A3" not in first
      and "c001_A4" not in first and "baseline" not in first, first[:1500])
check("toolsmith cannot write outside codelib/dev", llm.toolsmith_refused[1] and "outside" in llm.toolsmith_refused[0])
check("library reviews: code reviewer and numerical analyst in one batch",
      [b[0] for b in llm.batches] == ["c001_codelib_reviews:library#0"] and llm.batches[0][2] == ["review", "numerics"])
check("release bookkeeping: considered, releases, log; working copy removed; catalog written",
      cyc.reg["codelib"]["considered"] == ["c001_A1", "c001_A2"] and cyc.reg["codelib"]["releases"][0]["version"] == "v001"
      and not CL.DEV.exists() and "Latest release: **v001**" in (CL.CODELIB / "CATALOG.md").read_text()
      and not (C.STATE / "codelib_progress.json").exists() and "Verdict: **pass**" in (CL.RELEASES / "v001" / "REVIEW.md").read_text())
cyc2, msg = run_toolsmith(FakeLLM(), cyc.reg)
check("nothing new since the release: no work", "0 new implementation(s)" in msg, msg)

# repair round after a review asking for changes, then a release
reg = lib_reg(["c002_B1", "c002_B2"])
llm = FakeLLM(lib_review={"c001_codelib_review:library#0": "fix"})
cyc, msg = run_toolsmith(llm, reg)
fix = [u for k, t, u in llm.calls if k == "toolsmith_fix"]
check("review asks for changes: one repair round, then released v002 on top of v001",
      msg.startswith("toolsmith: released v002") and len(fix) == 1 and "issue from c001_codelib_review:library#0" in fix[0]
      and CL.manifest("v002")["base"] == "v001", (msg, short(llm.calls)))

# the review keeps failing: the attempt is kept aside, nothing released, nothing marked as considered
reg = lib_reg(["c002_C1", "c002_C2"])
llm = FakeLLM(lib_review={f"c001_codelib_numerics:library#{r}": "fix" for r in range(3)})
cyc, msg = run_toolsmith(llm, reg)
check("review fails three times (two repair rounds): no release, attempt kept",
      "no release: the changes did not pass review (fix, round 3)" in msg and CL.latest() == "v002"
      and (CL.ATTEMPTS / "c001" / "REVIEW.md").exists() and not CL.DEV.exists()
      and "c002_C1" not in cyc.reg["codelib"]["considered"]
      and len([k for k, t, u in llm.calls if k == "toolsmith_fix"]) == 2, (msg, short(llm.calls)))

# the checks fail: straight back to the toolsmith without a review
reg = lib_reg(["c002_D1", "c002_D2"])
llm = FakeLLM(tool="bad")
cyc, msg = run_toolsmith(llm, reg)
kinds = short(llm.calls)
check("failing checks go back to the toolsmith without a review, then the repaired code is reviewed",
      kinds == ["toolsmith", "toolsmith_fix#0", "codelib_review#1", "codelib_review#1"]
      and [t for k, t, u in llm.calls][2:] == ["c001_codelib_review:library#1", "c001_codelib_numerics:library#1"]
      and "`twice_" in next(u for k, t, u in llm.calls if k == "toolsmith_fix")
      and "has no docstring" in next(u for k, t, u in llm.calls if k == "toolsmith_fix")
      and msg.startswith("toolsmith: released v003"), (kinds, msg))

# nothing worth adding
reg = lib_reg(["c002_E1", "c002_E2"])
cyc, msg = run_toolsmith(FakeLLM(tool="nothing"), reg)
check("nothing new written: no release, the implementations count as considered",
      "nothing worth adding" in msg and CL.latest() == "v003" and "c002_E1" in cyc.reg["codelib"]["considered"], msg)

# stopped during the review, and inside the toolsmith's own session
reg = lib_reg(["c002_F1", "c002_F2"])
llm = FakeLLM(stop_at="c001_codelib_numerics:library#0")
cyc, msg = run_toolsmith(llm, reg, stop_ok=True)
saved = json.loads((C.STATE / "codelib_progress.json").read_text())
llm.calls.clear()
cyc, msg = run_toolsmith(llm, cyc.reg)
check("stopped at the library review: resumes with the review only, then releases",
      msg.startswith("toolsmith: released v004") and saved["stage"] == "written"
      and [t for k, t, u in llm.calls] == ["c001_codelib_review:library#0", "c001_codelib_numerics:library#0"],
      (msg, short(llm.calls)))
reg = lib_reg(["c002_G1", "c002_G2"])
llm = FakeLLM(stop_in="c001_toolsmith:library")
cyc, msg = run_toolsmith(llm, reg, stop_ok=True)
llm.calls.clear()
cyc, msg = run_toolsmith(llm, cyc.reg)
again = next(u for k, t, u in llm.calls if k == "toolsmith")
check("stopped inside the toolsmith's session: redone and told its files are there",
      "stopped before it finished" in again and msg.startswith("toolsmith: released v005"), (msg, short(llm.calls)))

# stopped right after the release was written, before the progress file said so
reg = lib_reg(["c002_H1", "c002_H2"])
real_release = CL.release


def release_then_stop(*a, **k):
    real_release(*a, **k)
    CL.release = real_release
    raise Stop("killed right after writing the release")


CL.release = release_then_stop
llm = FakeLLM()
cyc, msg = run_toolsmith(llm, reg, stop_ok=True)
n_before = len(CL.releases())
llm.calls.clear()
cyc, msg = run_toolsmith(llm, cyc.reg)
check("stopped just after writing a release: no second release, bookkeeping done",
      len(CL.releases()) == n_before and msg.startswith(f"toolsmith: released {CL.latest()}") and not llm.calls
      and "c002_H1" in cyc.reg["codelib"]["considered"] and not CL.DEV.exists(), (msg, CL.releases(), short(llm.calls)))
# stopped after the progress said 'released' but before the registry was saved
reg = lib_reg(["c002_I1", "c002_I2"])
llm = FakeLLM()
cyc = make_cycle(llm, lib=True, reg=reg)
cyc.save = lambda: (_ for _ in ()).throw(Stop("killed before the registry was saved"))
try:
    cyc.toolsmith()
except Stop:
    pass
n_before = len(CL.releases())
cyc, msg = run_toolsmith(FakeLLM(), json.loads(json.dumps(reg)))
check("stopped before the registry was saved: the release is recorded, not repeated",
      len(CL.releases()) == n_before and "c002_I1" in cyc.reg["codelib"]["considered"]
      and cyc.reg["codelib"]["releases"][-1]["version"] == CL.latest(), (msg, CL.releases()))

print("--- the toolsmith continues a version that was set aside")
kinds_of = lambda llm: [k for k, t, u in llm.calls]
fail = lambda subject: {f"c001_codelib_numerics:{subject}#{r}": "fix" for r in range(3)}   # all three reviews


def set_aside(ids):
    """A library run whose reviews keep asking for changes. -> (cycle, its FakeLLM, its log entry)."""
    llm = FakeLLM(lib_review=fail("library"))
    cyc, msg = run_toolsmith(llm, lib_reg(ids))
    return cyc, llm, cyc.reg["codelib"]["log"][-1]


def continuing(prev, **kw):
    """A FakeLLM for the run after `prev` (whose repair rounds rewrite prev's module)."""
    llm = FakeLLM(**kw)
    llm.k = prev.k
    return llm


cyc, llm, entry = set_aside(["c002_J1", "c002_J2"])
check("a version set aside is logged with its directory, verdict, base and implementations",
      entry.get("verdict") == "fix" and entry.get("base") == CL.latest() and entry.get("algorithms") == ["c002_J1", "c002_J2"]
      and (C.WORKSPACE / entry.get("attempt", "-") / "REVIEW.md").is_file() and "continued" not in entry, entry)
att = entry["attempt"]
cyc.reg["proposals"]["c002_J3"] = lib_reg(["c002_J3"])["proposals"]["c002_J3"]     # passed review since
before, llm2 = CL.latest(), continuing(llm)
cyc, msg = run_toolsmith(llm2, cyc.reg)
first = llm2.calls[0] if llm2.calls else ("", "", "")
sub = f"library_{Path(att).name}"
check("the next run continues it: no new first version; a repair round given the last review as written",
      kinds_of(llm2)[:1] == ["toolsmith_fix"] and "toolsmith" not in kinds_of(llm2) and first[1] == f"c001_toolsmith_fix:{sub}#0"
      and "set aside at the end of cycle 1" in first[2] and "issue from c001_codelib_numerics:library#2" in first[2]
      and "stopped before it finished" not in first[2], short(llm2.calls))
check("... reviewed and released, from the set-aside files, for the attempt's implementations only",
      msg.startswith("toolsmith: released") and CL.latest() != before and f"lib_x{llm.k}" in msg
      and CL.manifest(CL.latest())["algorithms_considered"] == ["c002_J1", "c002_J2"]
      and cyc.reg["codelib"]["considered"] == ["c002_J1", "c002_J2"]
      and any("set aside in cycle 1" in m and "1 newer implementation(s) wait for the next run" in m for m in logged),
      (msg, logged))
check("... as one run in the ledger (tag subject library_<attempt>); the release and the log say what it continued",
      all(t.split(":")[1].split("#")[0] == sub for k, t, u in llm2.calls)
      and f"Continues the version set aside in cycle 1 (`{att}/`)" in (CL.RELEASES / CL.latest() / "REVIEW.md").read_text()
      and cyc.reg["codelib"]["log"][-1].get("continued") == att and cyc.reg["codelib"]["log"][-1].get("continuations") == 1
      and (C.WORKSPACE / att / "REVIEW.md").is_file(), [t for k, t, u in llm2.calls])

cyc, llm, entry = set_aside(["c002_K1", "c002_K2"])
llm2 = continuing(llm, lib_review=fail(f"library_{Path(entry['attempt']).name}"))
cyc, msg = run_toolsmith(llm2, cyc.reg)
again = cyc.reg["codelib"]["log"][-1]
check("a continuation that still fails after its two repair rounds is set aside in turn",
      "no release" in msg and kinds_of(llm2).count("toolsmith_fix") == 2 and again.get("continued") == entry["attempt"]
      and again.get("continuations") == 1 and again.get("attempt") not in (None, entry["attempt"]), (msg, again))
llm3 = FakeLLM()
cyc, msg = run_toolsmith(llm3, cyc.reg)
check("... and the run after it starts afresh (continue_attempts: 1)",
      kinds_of(llm3)[:1] == ["toolsmith"] and msg.startswith("toolsmith: released")
      and CL.manifest(CL.latest())["algorithms_considered"] == ["c002_K1", "c002_K2"], (msg, short(llm3.calls)))

llm = FakeLLM(lib_review={"c001_codelib_review:library#0": "reject"})
cyc, msg = run_toolsmith(llm, lib_reg(["c002_L1", "c002_L2"]))
llm2 = FakeLLM()
cyc, msg2 = run_toolsmith(llm2, cyc.reg)
check("a rejected version is not continued: the next run writes a new one",
      "(reject, round 1)" in msg and kinds_of(llm2)[:1] == ["toolsmith"] and msg2.startswith("toolsmith: released"), (msg, msg2))



class TooLong(FakeLLM):
    """Its library session ends in an error of the API after it has written its files, as in cycle 8 (2026-12-24)."""

    def agent(self, role, system, user, toolset, max_turns, tag="", server_tools=None):
        super().agent(role, system, user, toolset, max_turns, tag, server_tools)
        raise RuntimeError("Error code: 400 - prompt is too long: 1012841 tokens > 1000000 maximum")


llm = TooLong()
cyc, msg = run_toolsmith(llm, lib_reg(["c002_Q1", "c002_Q2"]))
entry = cyc.reg["codelib"]["log"][-1]
check("an error breaks a library run off: no release, its files are kept", "no release: orchestrator error" in msg
      and entry.get("verdict") is None and (C.WORKSPACE / entry.get("attempt", "-") / f"lib_x{llm.k}.py").is_file(), (msg, entry))
sub = f"library_{Path(entry['attempt']).name}"
llm2 = continuing(llm, lib_review={f"c001_codelib_numerics:{sub}#0": "fix"})
cyc, msg = run_toolsmith(llm2, cyc.reg)
fixes = [u for k, t, u in llm2.calls if k == "toolsmith_fix"]
check("... the next run starts with its reviews, not with a new version, and releases it after the repair they ask for",
      msg.startswith("toolsmith: released") and f"lib_x{llm.k}" in msg and "toolsmith" not in kinds_of(llm2)
      and kinds_of(llm2)[0].startswith("codelib_") and len(fixes) == 1 and f"issue from c001_codelib_numerics:{sub}#0" in fixes[0]
      and CL.manifest(CL.latest())["algorithms_considered"] == ["c002_Q1", "c002_Q2"], (msg, short(llm2.calls), fixes[:1]))

# two runs in a row that an error broke off (cycles 8 and 9 of 2026-12, before versions broken off were continued)
llm = TooLong()
cyc, msg = run_toolsmith(llm, lib_reg(["c002_R1", "c002_R2"]))
later, msg = run_toolsmith(TooLong(), lib_reg(["c002_R3", "c002_R4"]))
cyc.reg["codelib"]["log"] += later.reg["codelib"]["log"]
cyc.reg["proposals"].update(later.reg["proposals"])
first, llm2 = cyc.reg["codelib"]["log"][0]["attempt"], continuing(llm)
cyc, msg = run_toolsmith(llm2, cyc.reg)
llm3 = FakeLLM()
cyc, msg3 = run_toolsmith(llm3, cyc.reg)
check("of two versions that errors broke off the earlier is continued; then the later one's implementations are harvested afresh",
      msg.startswith("toolsmith: released") and "toolsmith" not in kinds_of(llm2)
      and all(Path(first).name in t for k, t, u in llm2.calls) and kinds_of(llm3)[:1] == ["toolsmith"]
      and CL.manifest(CL.latest())["algorithms_considered"] == ["c002_R3", "c002_R4"], (msg, msg3, short(llm2.calls), short(llm3.calls)))

cyc, llm, entry = set_aside(["c002_M1", "c002_M2"])
llm2 = FakeLLM()
cyc, msg = run_toolsmith(llm2, cyc.reg, cont=0)
check("continue_attempts: 0 -- never continued", kinds_of(llm2)[:1] == ["toolsmith"] and msg.startswith("toolsmith: released"),
      (msg, short(llm2.calls)))

# logged before 2026-12-03 (trial 2's run): only the outcome line; the run's implementations are those of its cycle
cyc, llm, entry = set_aside(["c002_N1", "c002_N2"])
cyc.reg["codelib"]["log"][-1] = {"cycle": 1, "outcome": entry["outcome"]}
cyc.reg["proposals"]["c002_N3"] = dict(lib_reg(["c002_N3"])["proposals"]["c002_N3"], cycle=2)
llm2 = continuing(llm)
cyc, msg = run_toolsmith(llm2, cyc.reg, n=2)
check("a version set aside under the old log format is continued too, for the implementations of its cycle",
      kinds_of(llm2)[:1] == ["toolsmith_fix"] and llm2.calls[0][1].startswith("c002_toolsmith_fix:library_c001")
      and msg.startswith("toolsmith: released")
      and CL.manifest(CL.latest())["algorithms_considered"] == ["c002_N1", "c002_N2"], (msg, short(llm2.calls)))

cyc, llm, entry = set_aside(["c002_P1", "c002_P2"])
sub = f"library_{Path(entry['attempt']).name}"
llm2 = continuing(llm, stop_in=f"c001_toolsmith_fix:{sub}#0")
cyc, msg = run_toolsmith(llm2, cyc.reg, stop_ok=True)
saved = json.loads((C.STATE / "codelib_progress.json").read_text())
llm2.calls.clear()
cyc, msg = run_toolsmith(llm2, cyc.reg)
first = llm2.calls[0] if llm2.calls else ("", "", "")
check("stopped inside the continuation's first repair: redone with the same review, told its files are there",
      saved.get("stage") == "fixing" and saved.get("continues", {}).get("attempt") == entry["attempt"]
      and first[1] == f"c001_toolsmith_fix:{sub}#0" and "set aside at the end of cycle 1" in first[2]
      and "stopped before it finished" in first[2] and msg.startswith("toolsmith: released"), (msg, short(llm2.calls)))

reg = lib_reg(["c002_U2", "c002_U3"])
llm = Outage("c001_toolsmith")
cyc = make_cycle(llm, lib=True, reg=reg)
logged.clear()
try:
    cyc.toolsmith()
    msg = logged[-1] if logged else ""
except L.ApiUnavailable:
    msg = "stopped"
check("an API outage in the toolsmith's run stops the cycle; the run does not end without a release",
      msg == "stopped", msg)
llm.calls.clear()
cyc, msg = run_toolsmith(llm, cyc.reg)
check("  once the API answers again the run resumes and releases", msg.startswith("toolsmith: released"),
      (msg, short(llm.calls)))

print("--- batched calls with different roles (fake Batches API)")
cfg = C.load_cfg()
check("config: threshold 4 core-hours, batched reviews, library on, toolsmith roles",
      cfg["cycle"]["optimise_min_core_hours"] == 4 and cfg["api"]["batch_reviews"] is True
      and cfg["codelib"]["enabled"] is True and cfg["roles"]["codelib_review"]["max_tokens"] == 96000)
tier = lambda role: cfg["models"][cfg["roles"][role]["model"]]
check("models: implementer, performance engineer and toolsmith on Opus 5.6 (toolsmith at xhigh); proposers, skeptics and all reviewers on Fable 5.2",
      all(tier(r) == "claude-opus-5-6" for r in ("implement", "performance", "toolsmith")) and cfg["roles"]["toolsmith"]["effort"] == "xhigh"
      and all(tier(r) == "claude-fable-5-2" for r in ("propose", "critique", "revise", "review", "numerics", "codelib_review")),
      {r: (tier(r), cfg["roles"][r]["effort"]) for r in ("implement", "review", "numerics", "performance", "toolsmith", "codelib_review")})
usage = types.SimpleNamespace(input_tokens=1000, output_tokens=2000, cache_read_input_tokens=0,
                              cache_creation_input_tokens=0, cache_creation=None, server_tool_use=None)
msg = lambda text, stop="end_turn": types.SimpleNamespace(model="claude-fable-5-2", usage=usage, stop_reason=stop,
                                                          content=[types.SimpleNamespace(type="text", text=text)])
created = []
llm = L.LLM(cfg, tmp / "llm_state")
llm.mock, llm.cycle = None, 1


def results(bid):
    return iter([types.SimpleNamespace(custom_id="r0000", result=types.SimpleNamespace(
                    type="succeeded", message=msg('{"verdict": "pass", "fidelity_issues": [], "correctness_issues": [], '
                                                  '"integrity_issues": [], "summary": "s"}'))),
                 types.SimpleNamespace(custom_id="r0001", result=types.SimpleNamespace(
                    type="succeeded", message=msg('{"verdict": "fix", "numerical_issues": ["x"], "summary": "n"}')))])


llm.client = types.SimpleNamespace(messages=types.SimpleNamespace(batches=types.SimpleNamespace(
    create=lambda requests: created.append(requests) or types.SimpleNamespace(id=f"b{len(created)}"),
    retrieve=lambda bid: types.SimpleNamespace(processing_status="ended"), results=results)))
reqs = {"review": {"role": "review", "system": "s", "user": "u1", "schema": prompts.REVIEW_SCHEMA,
                   "tag": "c001_review:c001_X#0"},
        "numerics": {"role": "numerics", "system": "s", "user": "u2", "schema": prompts.NUMERICS_SCHEMA,
                     "tag": "c001_numerics:c001_X#0"}}
out = llm.call_set(reqs, "c001_reviews:c001_X#0")
rows = [json.loads(l) for l in (tmp / "llm_state" / "ledger.jsonl").read_text().splitlines()]
check("one batch with both requests, each with its own role's settings",
      len(created) == 1 and len(created[0]) == 2 and created[0][0]["params"]["max_tokens"] == 96000
      and created[0][1]["params"]["output_config"]["format"]["schema"] == prompts.NUMERICS_SCHEMA)
check("replies parsed per request", out["review"]["verdict"] == "pass" and out["numerics"]["verdict"] == "fix")
check("ledger: one row per request, its own role and tag, at batch price",
      [(r["role"], r["tag"], r["batch"]) for r in rows] == [("review", "c001_review:c001_X#0", True),
                                                            ("numerics", "c001_numerics:c001_X#0", True)]
      and abs(rows[0]["usd"] - (1000 * 8 + 2000 * 40) / 1e6 / 2) < 1e-9, rows)
check("batch record kept as done", (tmp / "llm_state" / "batches" / "c001_reviews_c001_X_0.done.json").exists())
# a request the batch did not answer is redone live; a refusal there raises from call_set
llm.client.messages.batches.results = lambda bid: iter([
    types.SimpleNamespace(custom_id="r0000", result=types.SimpleNamespace(type="errored", message=None))])
llm.call = lambda role, system, user, schema=None, tag="", max_tokens=None: (_ for _ in ()).throw(L.Refused(f"{tag} declined"))
try:
    llm.call_set({"performance": {"role": "performance", "system": "s", "user": "u", "schema": None,
                                  "tag": "c001_performance:c001_X"}}, "c001_performance:c001_X")
    check("a declined request raises from call_set", False)
except L.Refused as e:
    check("a single request also goes through a batch; declined on the live retry: raises", len(created) == 2
          and "c001_performance:c001_X#live declined" in str(e), str(e))

print("--- replies that break the schema, and the refusal fallback (fake live API)")
del llm.call                                           # the real one again
BROKEN = ('{"verdict": "ok"}', L.SCHEMA_FAILED)        # valid JSON, but not what the schema asks for
GOOD = ('{"verdict": "ok", "summary": "s"}', "end_turn")
sent, replies = [], []


class FakeStream:
    def __init__(self, **kw):
        sent.append(kw)

    __enter__ = lambda self: self
    __exit__ = lambda self, *a: False
    get_final_message = lambda self: msg(*replies.pop(0))


llm.client.beta = types.SimpleNamespace(messages=types.SimpleNamespace(stream=FakeStream))
ask = lambda tag: llm.call_set({"performance": {"role": "performance", "system": "s", "user": "u",
                                                "schema": prompts.PERFORMANCE_SCHEMA, "tag": tag}}, tag)["performance"]
llm.client.messages.batches.results = lambda bid: iter([
    types.SimpleNamespace(custom_id="r0000", result=types.SimpleNamespace(type="succeeded", message=msg(*BROKEN)))])
replies[:] = [GOOD]
got = ask("c001_performance:c001_Y")
check("a batch reply that breaks the schema is not used but asked for again live",
      got == json.loads(GOOD[0]) and len(sent) == 1, (got, len(sent)))
sent.clear()
replies[:] = [BROKEN, GOOD]
got = llm.call("performance", "s", "u", prompts.PERFORMANCE_SCHEMA, tag="t")
check("a live reply that breaks the schema is asked for once more, at the models' output limit",
      got == json.loads(GOOD[0]) and [kw["max_tokens"] for kw in sent] == [32000, L.MAX_OUTPUT], (got, len(sent)))
replies[:] = [BROKEN, BROKEN]
try:
    got = llm.call("performance", "s", "u", prompts.PERFORMANCE_SCHEMA, tag="t")
    check("breaking it twice raises instead of returning the broken reply", False, got)
except ValueError as e:
    check("breaking it twice raises instead of returning the broken reply", "schema" in str(e), str(e))
sent.clear()
tiers = {t: next(r for r, v in cfg["roles"].items() if v["model"] == t) for t in cfg["models"] if t != "clerical"}
replies[:] = [("text", "end_turn")] * len(tiers)
for role in tiers.values():
    llm.call(role, "s", "u", tag="t")
check("every tier but the clerical one (Haiku has no fallback) is sent with the refusal fallback",
      len(sent) == len(tiers) == len(cfg["models"]) - 1 and all(kw.get("fallbacks") == "default" and kw.get("betas") == [L.FALLBACK_BETA]
                                           for kw in sent), [(kw["model"], kw.get("fallbacks")) for kw in sent])

finish(tmp)
