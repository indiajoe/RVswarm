"""Offline checks of `bin/swarm.sh loop`, the driver that runs cycle after cycle (fake cycles and a fake
clock; nothing is billed):
  * the human's pause file (state/pause_swarm) keeps the next cycle from starting, also between cycles,
    and the loop goes on by itself once the file is removed;
  * an API outage is waited out instead of ending the loop; `run` stops with exit 2 and says so;
    other errors and the budget limits still end it, and the monthly limit is waited out as before;
  * the progress page's tables are exported after each cycle and between cycles, also while paused,
    and a failed export does not stop the loop;
  * the watcher's heartbeat (state/watcher_heartbeat) in the log while evaluations are pending and in
    `status`, which also names the configuration files in use and the pause.
The swarm is a scratch copy: RVSWARM_ROOT points at it before anything from swarm/ is imported, so
every path the swarm computes lies inside it."""
from _common import REPO, SMALL_SWARM, check, finish, setup

tmp = setup("loop")

import contextlib                     # noqa: E402
import io                             # noqa: E402
import json                           # noqa: E402
import os                             # noqa: E402
import shutil                         # noqa: E402
import time                           # noqa: E402
import types                          # noqa: E402

(tmp / "config").mkdir()
for f in (REPO / "config").glob("*.yaml"):
    if f.name != "local_swarm.yaml":                  # a developer's own overrides stay out
        shutil.copy(f, tmp / "config" / f.name)
shutil.copytree(REPO / "workspace" / "docs", tmp / "workspace" / "docs")
os.environ["RVSWARM_ROOT"] = str(tmp)
os.environ["RVSWARM_STATE_DIR"] = str(tmp / "state")
os.environ["RVSWARM_SWARM_OVERLAY"] = str(REPO / SMALL_SWARM)
os.environ["RVSWARM_MOCK_LLM"] = "1"

import anthropic                      # noqa: E402
try:
    import httpx2 as httpx            # what anthropic 2.x is built on
except ImportError:
    import httpx
from swarm import cycle as C          # noqa: E402
from swarm import llm as L            # noqa: E402

paths = (C.ROOT, C.STATE, C.PAUSE_FILE, C.PROGRESS_DIR, C.WATCHER_HEARTBEAT, C.hconfig.STATE)
inside = (C.ROOT == tmp and all(p == tmp / "state" or tmp / "state" in p.parents for p in paths[1:]))
check("the swarm's paths all lie in the scratch copy", inside, paths)
if not inside:                        # nothing below may run against the repository's own swarm
    finish(tmp)
C.STATE.mkdir(exist_ok=True)

logged, events = [], []
C.log = lambda *a: logged.append(" ".join(map(str, a)))
REAL = {name: getattr(C, name) for name in ("Cycle", "export_progress", "hold_reason")}
POLL = C.load_cfg()["cycle"]["poll_minutes"] * 60


class Done(BaseException):
    """Ends a test's loop. Not an Exception, so the loop's own handlers let it through."""


class FakeCycle:
    """Records what the loop asks of a cycle. `script` has one entry per call of run(): None finishes the
    cycle, an exception is raised; when the script is used up, run() ends the test."""
    script: list = []

    def __init__(self):
        events.append("new")

    def sync_results(self):
        events.append("sync")

    def submit(self):
        events.append("submit")

    def run(self, only=None):
        events.append("run")
        if not FakeCycle.script:
            raise Done()
        step = FakeCycle.script.pop(0)
        if step is not None:
            raise step
        st = C.load_state()
        st.update(cycle=st["cycle"] + 1, done=[], last_finished=time.time())
        C.save_state(st)


class FakeTime:
    """The real clock, with a sleep that returns at once and calls `on_sleep(seconds)` instead."""
    on_sleep = staticmethod(lambda s: None)

    def __getattr__(self, name):
        return getattr(time, name)

    def sleep(self, s):
        events.append(f"sleep {s:.0f}")
        FakeTime.on_sleep(s)


C.Cycle, C.time = FakeCycle, FakeTime()
C.export_progress = lambda: events.append("export")
holds: list = []                      # what hold_reason answers, one entry per call; then None
C.hold_reason = lambda cfg, st: holds.pop(0) if holds else None


def loop(script, on_sleep=lambda s: None, hold=()):
    """Run the loop on a fresh swarm until the script is used up; return what it raised (None for Done)."""
    C.STATE_FILE.unlink(missing_ok=True)
    events.clear()
    logged.clear()
    FakeCycle.script, FakeTime.on_sleep = list(script), on_sleep
    holds[:] = list(hold)
    try:
        C._loop()
    except Done:
        return None
    except BaseException as e:        # noqa: BLE001  (the checks look at what ended the loop)
        return e
    return "returned"


# 1. paused from the start: nothing happens but a minute's wait, until the file is removed
C.PAUSE_FILE.touch()


def remove_after_three(s):
    if sum(e.startswith("sleep") for e in events) == 3:
        C.PAUSE_FILE.unlink()


end = loop([None], remove_after_three)
check("paused: while state/pause_swarm exists no cycle starts and nothing is taken in; it checks every minute, "
      "and exports the page's tables at the pause (then at most once per poll interval)",
      end is None and events[:4] == ["export", "sleep 60", "sleep 60", "sleep 60"], events)
check("paused: the log says PAUSED once and RESUMED once the file is removed",
      sum(m.startswith("PAUSED: state/pause_swarm exists") for m in logged) == 1
      and sum(m.startswith("RESUMED: state/pause_swarm was removed") for m in logged) == 1, logged)
check("resumed: the cycle runs, its tables are exported, then the next cycle starts after taking results in",
      events[4:] == ["new", "run", "export", "new", "sync", "submit", "export", "new", "run"], events)

# 1b. the human edits the configuration while the loop is paused; a half-saved, broken file must not end it
SWARM_YAML = tmp / "config" / "swarm.yaml"
good = SWARM_YAML.read_text()
C.PAUSE_FILE.touch()


def edit_while_paused(s):
    n = sum(e.startswith("sleep") for e in events)
    if n == 1:
        SWARM_YAML.write_text(good + "\ncycle: [half-saved\n")
    elif n == 2:
        SWARM_YAML.write_text(good)
        C.PAUSE_FILE.unlink()


end = loop([None], edit_while_paused)
SWARM_YAML.write_text(good)
check("paused: a configuration file broken while the loop waits (an edit in progress) does not end it",
      end is None and events.count("run") == 2, (end, events))

# 2. the file appears while the loop waits for evaluations between cycles: no results are taken in and
#    no cycle starts until it is gone


def pause_then_resume(s):
    if s == POLL and not C.PAUSE_FILE.exists() and events.count(f"sleep {POLL:.0f}") == 1:
        C.PAUSE_FILE.touch()                      # made by the human while the loop waits
    elif s == 60 and events.count("sleep 60") == 2:
        C.PAUSE_FILE.unlink()


end = loop([None], pause_then_resume, hold=["waiting for 3 evaluation(s)"])
cut = events.index(f"sleep {POLL:.0f}") if f"sleep {POLL:.0f}" in events else len(events)
check("paused between cycles: nothing is taken in or submitted while the file exists, then the loop goes on",
      end is None and events[:cut] == ["new", "run", "export", "new", "sync", "submit", "export"]
      and events[cut + 1:] == ["export", "sleep 60", "sleep 60", "new", "sync", "submit", "export", "new", "run"],
      events)

# 3. an API outage is waited out; the cycle then goes on where it stopped
req = httpx.Request("POST", "https://api.anthropic.com/v1/messages")


def api_error(cls, status, message):
    body = {"type": "error", "error": {"type": "api_error", "message": message}}
    return cls(f"Error code: {status} - {body}", response=httpx.Response(status, request=req), body=body)


outages = [L.ApiUnavailable("request c005_implement:c005_P01#t3 failed after repeated retries"),
           anthropic.APIConnectionError(request=req), api_error(anthropic.OverloadedError, 529, "Overloaded")]
end = loop(outages + [None])
waits = [m for m in logged if m.startswith("the API did not answer")]
check("an API outage (no answer after the retries, no connection, overloaded) is waited out, a poll interval "
      "each time, and the cycle is run again",
      end is None and len(waits) == 3 and events.count("run") == 5 and events.count(f"sleep {POLL:.0f}") == 3
      and "trying again in" in waits[0], (events, logged))

# 4. what still ends the loop
for name, exc in (("a programming error", ValueError("a bug")),
                  ("the per-cycle limit", L.BudgetExceeded("usd_per_cycle reached: spent $600.10 of $600")),
                  ("an account without credit", L.AccountExhausted("the API refused c005_propose:P01: credit")),
                  ("rejected credentials", api_error(anthropic.AuthenticationError, 401, "invalid x-api-key"))):
    end = loop([exc])
    check(f"the loop ends on {name}", end is exc and events.count("run") == 1, (end, events))
end = loop([L.BudgetExceeded("usd_per_month reached: spent $3000.20 of $3000"), None])
check("the monthly limit is waited out (6 h) and the cycle run again, as before",
      end is None and "sleep 21600" in events and events.count("run") == 3, events)

# 5. `run` (one cycle by hand) stops on an outage with exit 2 and says what to do
FakeCycle.script = [L.ApiUnavailable("request c005_moderate:M1 failed after repeated retries")]
logged.clear()
try:
    C._run_or_loop(types.SimpleNamespace(cmd="run", only=None))
    code = None
except SystemExit as e:
    code = e.code
check("`run` stops on an API outage with exit 2: the work is saved, run it again later",
      code == 2 and "STOPPED: the API did not answer" in logged[-1] and "again later" in logged[-1], (code, logged))

# 5b. a budget stop names the file in which raising the limit takes effect: the last one in use
overlay = os.environ.pop("RVSWARM_SWARM_OVERLAY")
local = tmp / "config" / "local_swarm.yaml"
named = {}
for case in ("swarm.yaml alone", "with local_swarm.yaml", "with an overlay as well"):
    if case != "swarm.yaml alone":
        local.write_text("budget: {usd_per_cycle: 600}\n")
    if case == "with an overlay as well":
        os.environ["RVSWARM_SWARM_OVERLAY"] = overlay
    FakeCycle.script = [L.BudgetExceeded("usd_per_cycle reached: spent $600.10 of $600")]
    logged.clear()
    with contextlib.suppress(SystemExit):
        C._run_or_loop(types.SimpleNamespace(cmd="run", only=None))
    named[case] = logged[-1].partition("raise the limit in ")[2].partition(" and re-run")[0]
local.unlink()
check("a budget stop names the last configuration file in use, where raising the limit takes effect",
      list(named.values()) == ["config/swarm.yaml", "config/local_swarm.yaml", overlay], named)
end = loop([L.BudgetExceeded("usd_per_month reached: spent $3000.20 of $3000"), None])
check("the monthly pause names that file too",
      any(m.startswith("PAUSED: usd_per_month") and overlay in m for m in logged), logged)

# 6. the real export: a failure is logged and does not stop the loop; it writes into state/progress/
C.Cycle, C.export_progress, C.hold_reason = REAL["Cycle"], REAL["export_progress"], REAL["hold_reason"]
from swarm import progress as P       # noqa: E402
real_write = P.write
P.write = lambda out, only_if_changed=False: (_ for _ in ()).throw(KeyError("no registry"))
logged.clear()
C.export_progress()
check("a failed export is logged and nothing is raised", logged and "progress tables not exported: KeyError" in logged[-1],
      logged)
calls = []
P.write = lambda out, only_if_changed=False: calls.append((out, only_if_changed)) or None
C.export_progress()
check("the loop exports into state/progress/, only when the tables changed", calls == [(C.PROGRESS_DIR, True)], calls)
P.write = real_write

# 7. the watcher's heartbeat in the waiting message and in `status`
hb = C.WATCHER_HEARTBEAT
(C.STATE / "eval_queue").mkdir(exist_ok=True)
(C.STATE / "eval_queue" / "c004_P05__screen.json").write_text(json.dumps({"alg_id": "c004_P05", "stage": "screen"}))
cfg = C.load_cfg()
st = {"cycle": 5, "done": [], "last_finished": time.time() - 3600}


def beat(age_min, rc=0, every=5):
    hb.write_text(f"time=x epoch={time.time() - 60 * age_min:.0f} host=submit02 rc={rc} queued=1 submitted=0 every={every}\n")


hb.unlink(missing_ok=True)
check("no heartbeat (cron or submit_command may submit): no note", "Note:" not in C.hold_reason(cfg, st))
beat(2)
check("a recent, successful round: no note", "Note:" not in C.hold_reason(cfg, st))
beat(200)
msg = C.hold_reason(cfg, st)
check("no round for 3.3 h: the waiting message asks whether the watcher still runs",
      "bin/watch_evals.sh last ran a round 3.3 h ago on submit02: is it still running?" in msg, msg)
beat(40, every=30)
check("40 minutes is not stale for a watcher every 30 minutes", "Note:" not in C.hold_reason(cfg, st))
beat(3, rc=1)
msg = C.hold_reason(cfg, st)
check("a failed round: the waiting message says so", "last round failed (exit 1)" in msg, msg)
beat(1)
C.PAUSE_FILE.touch()
out = io.StringIO()
with contextlib.redirect_stdout(out):
    C.status()
text = out.getvalue()
check("status names the configuration files, the pause, the watcher's last round and the export",
      f"configuration: config/swarm.yaml + {REPO / SMALL_SWARM} (RVSWARM_SWARM_OVERLAY)" in text
      and "PAUSED: state/pause_swarm exists" in text and "evaluation watcher: last round 1 min ago on submit02 (exit 0"
      in text and "progress tables: not exported by `loop` yet" in text, text)
C.PAUSE_FILE.unlink()

print("--- 8. `reevaluate`: every algorithm again after a change of the harness or the data")
from swarm import registry as R       # noqa: E402
from swarm import trials as TR        # noqa: E402

WS = C.WORKSPACE
for d in ("eval_queue", "eval_submitted"):             # tickets left by the checks above
    for f in (C.STATE / d).glob("*.json"):
        f.unlink()
for pid, eff in (("c001_P01", 1.9), ("c001_P02", 2.1), ("baseline_x", 2.7)):
    (WS / "algorithms" / pid).mkdir(parents=True)
    (WS / "algorithms" / pid / "algorithm.py").write_text("def run(ctx):\n    return {}\n")
    (WS / "algorithms" / pid / "algorithm.yaml").write_text("name: x\nfamily: F01\nresources: {cpus: 1, mem_gb: 4, hours: 0.2}\n")


def result(pid, stage, eff):
    d = WS / "results" / pid / f"{stage}_01"
    d.mkdir(parents=True)
    (d / "metrics.json").write_text(json.dumps({"stage": stage, "status": "ok", "run_dir": d.name, "effective_rms": eff}))
    (d / "DONE").write_text("ok")


reg = {"families": {}, "redirects": {}, "assignments": {}, "notes": [], "proposals": {
    p: {"title": p, "status": "queued:screen", "cycle": 1, "family": "F01", "postmortems": ["screen"]}
    for p in ("c001_P01", "c001_P02", "baseline_x", "c001_P03")}}
for pid, eff in (("c001_P01", 1.9), ("c001_P02", 2.1), ("baseline_x", 2.7)):
    result(pid, "screen", eff)
result("c001_P01", "full", 1.8)
for pid, p in reg["proposals"].items():
    C.refresh_results(pid, p)
R.save(reg)
(C.STATE / "success.json").write_text("{}")


def refused(name="again"):
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            TR.reevaluate(name)
    except SystemExit as e:
        return str(e)
    return ""


C.save_state({"cycle": 2, "done": ["sync_results"], "seminar_topics": [], "last_finished": 1.0})
check("refused while a cycle is under way", "under way" in refused(), refused())
C.save_state({"cycle": 2, "done": [], "seminar_topics": [], "last_finished": 1.0})
(C.STATE / "eval_queue").mkdir(exist_ok=True)
(C.STATE / "eval_queue" / "t.json").write_text(json.dumps({"alg_id": "c001_P01", "stage": "full"}))
check("refused while an evaluation is queued or running", "1 evaluation(s)" in refused(), refused())
(C.STATE / "eval_queue" / "t.json").unlink()
check("and nothing was moved by the refusals", (WS / "results" / "c001_P01" / "full_01").is_dir()
      and not (C.STATE / "archive" / "again").exists())
C.PAUSE_FILE.touch()
said = refused()
reg = R.load()
queued = sorted(p.stem for p in (C.STATE / "eval_queue").glob("*.json"))
check("the old results and the old registry are kept in state/archive, out of the agents' reach", said == ""
      and (C.STATE / "archive" / "again" / "results" / "c001_P01" / "full_01" / "metrics.json").exists()
      and (C.STATE / "archive" / "again" / "state" / "success.json").exists()
      and "results" in json.loads((C.STATE / "archive" / "again" / "registry.json").read_text())["proposals"]["c001_P02"]
      and not list((WS / "results").iterdir()), said)
check("every algorithm that had a result is queued at screen, one without is not",
      queued == ["baseline_x__screen", "c001_P01__screen", "c001_P02__screen"]
      and all("results" not in p for p in reg["proposals"].values()), queued)
result("c001_P01", "screen", 2.6)                      # the new evaluation: same directory name, another number
C.refresh_results("c001_P01", reg["proposals"]["c001_P01"])
check("the registry takes in the new number and has no trace of a stage that is not reached again",
      {s: r["effective_rms"] for s, r in reg["proposals"]["c001_P01"]["results"].items()} == {"screen": 2.6},
      reg["proposals"]["c001_P01"].get("results"))
R.save(reg)
(C.STATE / "eval_queue" / "c001_P01__screen.json").unlink()


def withdrawn(pid, reason):
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            TR.withdraw(pid, reason)
    except SystemExit as e:
        return "refused: " + str(e)
    return out.getvalue()


check("withdraw needs a reason and an algorithm with results", "refused" in withdrawn("c001_P01", " ")
      and "refused" in withdrawn("c001_P03", "x") and "results" in R.load()["proposals"]["c001_P01"])
C.save_state({"cycle": 2, "done": ["sync_results"], "seminar_topics": [], "last_finished": 1.0})
check("withdraw is refused while a cycle is under way", "under way" in withdrawn("c001_P01", "x"))
C.save_state({"cycle": 2, "done": [], "seminar_topics": [], "last_finished": 1.0})
said = withdrawn("c001_P01", "fits a trend in time")
gone = R.load()["proposals"]["c001_P01"]
keep = C.STATE / "archive" / "withdrawn" / "c001_P01"
check("a withdrawn algorithm has no results in the registry or the workspace; both are kept in state/archive",
      "out of the ranking" in said and "results" not in gone and gone["status"] == "withdrawn: fits a trend in time"
      and not (WS / "results" / "c001_P01").exists() and (keep / "results" / "screen_01" / "metrics.json").exists()
      and json.loads((keep / "registry_entry.json").read_text())["results"]["screen"]["effective_rms"] == 2.6, (said, gone))
C.refresh_results("c001_P01", gone)
check("and the next look at the results does not bring it back", "results" not in gone and gone["status"].startswith("withdrawn"))
check("a name in use is refused", "already exists" in refused() or "evaluation(s)" in refused(), refused())
C.PAUSE_FILE.unlink()

finish(tmp)
