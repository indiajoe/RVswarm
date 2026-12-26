"""Offline checks that the phases of a cycle record their work so that a stop at any moment is resumed
correctly (fake model; nothing is billed):
  * a human PRIORITY request counts as done only once it has become a proposal;
  * the proposals of one request are saved before the next request is sent;
  * the file that marks a step as done (SPEC.md for a debate, SELECTION.md for moderation) is written
    only after the registry and the state are saved.
The swarm is a scratch copy: RVSWARM_ROOT points at it before anything from swarm/ is imported, so
every path the swarm computes (configuration, workspace, registry, state) lies inside it."""
from _common import REPO, SMALL_SWARM, check, finish, setup

tmp = setup("phases")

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
from swarm import llm as L            # noqa: E402
from swarm import registry as R       # noqa: E402
from swarm import tools as T          # noqa: E402

WS = tmp / "workspace"
paths = (T.ROOT, C.WORKSPACE, C.STATE, R.REG_FILE, C.hconfig.ROOT, C.hconfig.STATE)
inside = paths == (tmp, WS, tmp / "state", WS / "registry" / "registry.json", tmp, tmp / "state")
check("the swarm's paths all lie in the scratch copy", inside, paths)
if not inside:                        # nothing below may run against the repository's own swarm
    finish(tmp)

logged = []
C.log = lambda *a: logged.append(" ".join(map(str, a)))


class Stop(L.BudgetExceeded):
    """A stop at the spending cap."""


class Crash(Exception):
    """The process dies (power cut, kill -9) at this point."""


def crash(*a, **k):
    raise Crash()


def cycle_with(**fake):
    """A Cycle as a fresh process would build it from disk; `fake` replaces some of its methods."""
    cyc = C.Cycle()
    for name, fn in fake.items():
        setattr(cyc, name, fn)
    return cyc


def on_disk() -> dict:
    return json.loads(R.REG_FILE.read_text()) if R.REG_FILE.exists() else {"proposals": {}}


def this_cycle(reg: dict, n: int, kind: str | None = None) -> list[str]:
    return sorted(p for p, v in reg["proposals"].items() if v["cycle"] == n and kind in (None, v["kind"]))


# --- the propose phase: human requests and a stop between its two requests -----------------------
(WS / "human_suggestions").mkdir(parents=True)
(WS / "human_suggestions" / "PRIORITY_a.md").write_text("Please try method A.\n")
(WS / "human_suggestions" / "PRIORITY_b.md").write_text("Please try method B.\n")

cyc = cycle_with()
real_call_many = cyc.llm.call_many
calls, seen_at_reproduce = [], {}


def stop_at_reproduce(role, system, items, schema=None, phase_tag=""):
    calls.append((role, sorted(items)))
    if role == "reproduce":
        seen_at_reproduce.update(on_disk())
        raise Stop("usd_per_cycle reached")
    return real_call_many(role, system, items, schema, phase_tag)


cyc.llm.call_many = stop_at_reproduce
try:
    cyc.propose()
    check("propose: the stop propagates", False, "no exception")
except Stop:
    pass
ideas = this_cycle(on_disk(), 1, "idea")
check("propose: the proposers' replies are saved before the request for the human ones is sent",
      len(ideas) == 10 and this_cycle(seen_at_reproduce, 1, "idea") == ideas, ideas)
check("propose: stopped at that request, neither human request is recorded as done",
      on_disk().get("human_done", []) == [] and not this_cycle(on_disk(), 1, "human"))

cyc = cycle_with()
real_call_many = cyc.llm.call_many
calls.clear()


def decline_a(role, system, items, schema=None, phase_tag=""):
    calls.append((role, sorted(items)))
    out = real_call_many(role, system, items, schema, phase_tag)
    return {k: v for k, v in out.items() if k != "c001_H01"}   # the model declines request A


cyc.llm.call_many = decline_a
cyc.propose()
reg = on_disk()
check("propose resumed: the proposers are not asked again; both human requests are",
      calls == [("propose", []), ("reproduce", ["c001_H01", "c001_H02"])], calls)
check("propose: the request that got a proposal is recorded as done; the declined one is not",
      reg.get("human_done") == ["PRIORITY_b.md"] and this_cycle(reg, 1, "human") == ["c001_H02"]
      and reg["proposals"]["c001_H02"]["source"] == "PRIORITY_b.md", (reg.get("human_done"), this_cycle(reg, 1, "human")))
check("propose: the log says the declined request is tried again next cycle",
      any("PRIORITY_a.md" in m and "tried again next cycle" in m for m in logged), logged[-3:])

# --- the debate: a crash at a registry save -------------------------------------------------------
cycle_with().classify()
saves = []


def crash_at_second_save(cyc):
    real_save = cyc.save

    def save():
        saves.append(1)
        if len(saves) == 2:          # round 1 saves once; the second save comes in round 2
            raise Crash()
        real_save()
    return save


cyc = cycle_with()
cyc.save = crash_at_second_save(cyc)
try:
    cyc.debate()
    check("debate: the crash propagates", False, "no exception")
except Crash:
    pass
reg = on_disk()
pids = this_cycle(reg, 1)
with_spec = [p for p in pids if (C.pdir(p, reg) / "SPEC.md").exists()]
unsaved = [p for p in with_spec if reg["proposals"][p]["status"] != "specified"]
check("debate: after a crash at a registry save, no SPEC.md exists whose registry entry was not saved",
      not unsaved, f"SPEC.md written but registry not saved: {unsaved}")
cycle_with().debate()
reg = on_disk()
check("debate resumed: every proposal has its SPEC.md and is recorded as specified",
      all((C.pdir(p, reg) / "SPEC.md").exists() and reg["proposals"][p]["status"] == "specified" for p in pids),
      {p: reg["proposals"][p]["status"] for p in pids})

# --- moderation: a crash at the registry save, then at the state save -----------------------------
sel = WS / "selected" / "c001_SELECTION.md"
try:
    cycle_with(save=crash).moderate()
except Crash:
    pass
check("moderate: after a crash at the registry save there is no SELECTION.md, so moderation runs again",
      not sel.exists())
real_save_state, C.save_state = C.save_state, crash
try:
    cycle_with().moderate()
except Crash:
    pass
C.save_state = real_save_state
check("moderate: after a crash at the state save there is no SELECTION.md either", not sel.exists())
cycle_with().moderate()
reg = on_disk()
chosen = [p for p in pids if reg["proposals"][p].get("selected")]
check("moderate resumed: SELECTION.md written, every proposal decided, the human request selected",
      sel.exists() and all(reg["proposals"][p].get("decision") for p in pids) and "c001_H02" in chosen
      and len(chosen) == 5 + 1, chosen)
check("moderate: the seminar topics are in the saved state", bool(C.load_state().get("seminar_topics")))

# --- the next cycle: the declined request is asked for again --------------------------------------
st = C.load_state()
st.update(cycle=2, done=[])
C.save_state(st)
cyc = cycle_with()
real_call_many = cyc.llm.call_many
calls.clear()


def record(role, system, items, schema=None, phase_tag=""):
    calls.append((role, sorted(items)))
    return real_call_many(role, system, items, schema, phase_tag)


cyc.llm.call_many = record
cyc.propose()
reg = on_disk()
check("next cycle: only the declined request is asked for, under a new id",
      ("reproduce", ["c002_H02"]) in calls and reg["proposals"].get("c002_H02", {}).get("source") == "PRIORITY_a.md",
      calls)
check("next cycle: both requests are now recorded as done",
      reg.get("human_done") == ["PRIORITY_b.md", "PRIORITY_a.md"], reg.get("human_done"))

# --- the agents get whole documents ---------------------------------------------------------------
seen = {}


def capture(role, system, items, schema=None, phase_tag=""):
    seen.update(items)
    raise Crash()                    # nothing after the request matters here


def prompts_of(phase, reg):
    """The prompts that a phase would send, for this registry."""
    seen.clear()
    cyc = cycle_with()
    cyc.reg, cyc.llm.call_many = reg, capture
    try:
        getattr(cyc, phase)()
    except Crash:
        pass
    return "\n".join(seen.values())


long = lambda end, n: "x" * n + f"\n{end}\n"
reg = on_disk()
pid = this_cycle(reg, 1)[0]
reg["proposals"][pid].update(results={"full": {"run_dir": "full_01"}}, postmortems=[])
for path, end, n in ((WS / "results" / pid / "full_01" / "report.md", "END OF THE REPORT", 20000),
                     (WS / "algorithms" / pid / "IMPLEMENTATION_NOTES.md", "END OF THE NOTES", 15000)):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(long(end, n))
sent = prompts_of("postmortem", reg)
check("post-mortem: the whole report and the whole notes", "END OF THE REPORT" in sent and "END OF THE NOTES" in sent, len(sent))
pid = this_cycle(reg, 2, "idea")[0]
(C.pdir(pid, reg) / "SPEC.md").write_text(long("END OF THE SPECIFICATION", 40000))
sent = prompts_of("moderate", reg)
check("moderators: the whole specification of each proposal", "END OF THE SPECIFICATION" in sent, len(sent))
logged.clear()
short = C.read(WS / "results" / this_cycle(reg, 1)[0] / "full_01" / "report.md", 5000)
C.read(WS / "results" / this_cycle(reg, 1)[0] / "full_01" / "report.md", 5000)
check("a document that is still cut is named in the log, once",
      len(short) < 5100 and sum("only the first 5000 are passed on" in m for m in logged) == 1, logged)

finish(tmp)
