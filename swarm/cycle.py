"""The research cycle. Stateless agents, all state on disk, every phase resumable.

    python -m swarm.cycle init            install reference algorithms, create folders
    python -m swarm.cycle run             run the current cycle (resumes where it stopped)
    python -m swarm.cycle run --only propose
    python -m swarm.cycle loop            cycle after cycle, each starting when the previous cycle's
                                          evaluation results are in, until the budget ends
    python -m swarm.cycle status
    python -m swarm.cycle costs [--ledger FILE]   spending per kind of call, per algorithm, in total
    python -m swarm.cycle timing          rank algorithms, proposers and families by CPU time
    python -m swarm.cycle move --to DIR   move proposers or families to another swarm (swarm/transfer.py)
    python -m swarm.cycle archive NAME [--reset [--keep-literature]]
                                          keep workspace/ and state/ in trials/NAME (swarm/trials.py)
    python -m swarm.cycle codelib [--check vNNN|dev]
                                          releases of the code library (swarm/codelib.py); re-run a
                                          release's audit and tests
"""
from __future__ import annotations

import argparse
import ast
import difflib
import errno
import fcntl
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path

import anthropic
import yaml

from harness import cache as hcache
from harness import config as hconfig
from harness import promote

from . import codelib, prompts, registry
from .llm import LLM, AccountExhausted, BudgetExceeded, Refused, transient
from .settings import ConfigError, last_file, load_cfg, write_local_cfg  # noqa: F401  (also used by transfer.py)
from .tools import ROOT, WORKSPACE, Toolset, run_toy, toy_fingerprint

STATE = ROOT / "state"
STATE_FILE = STATE / "swarm_state.json"
PAUSE_FILE = STATE / "pause_swarm"            # made and removed by a human: `loop` starts no cycle while it exists
PROGRESS_DIR = STATE / "progress"             # the progress page's tables, refreshed by `loop` (RUNBOOK 8.1)
WATCHER_HEARTBEAT = STATE / "watcher_heartbeat"   # written by bin/watch_evals.sh after each of its rounds
PHASES = ["sync_results", "literature", "postmortem", "seminar", "propose", "classify", "debate",
          "moderate", "implement", "toolsmith", "crosspollinate", "digest", "submit"]
RESULT_KEYS = ("status", "rms_raw_daily", "rms_null_daily", "min_transfer", "max_transfer",
               "effective_rms", "gate_pass", "gate_reasons", "meets_target", "run_dir", "improvement_over_raw")
_reg_lock = threading.Lock()


def log(*a) -> None:
    print(time.strftime("[%m-%d %H:%M:%S]"), *a, flush=True)


@contextmanager
def swarm_lock():
    """Held by every process that changes this swarm's state (run, loop, move, import), so that
    a second one is refused instead of corrupting the registry."""
    STATE.mkdir(exist_ok=True)
    fh = open(STATE / "orchestrator.lock", "a+")
    try:
        try:
            fcntl.lockf(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as e:
            if e.errno in (errno.EACCES, errno.EAGAIN):
                fh.seek(0)
                raise SystemExit(f"Another orchestrator process is working on this swarm ({ROOT}; "
                                 f"pid and start time: {fh.read().strip() or 'unknown'}): bin/swarm.sh "
                                 "run / loop / move / import. Stop it first.") from None
            log(f"warning: no file locking on this file system ({e}); nothing stops two orchestrators")
        fh.seek(0)
        fh.truncate()
        fh.write(f"{os.getpid()} {time.strftime('%Y-%m-%dT%H:%M:%S')}\n")
        fh.flush()
        yield
    finally:
        fh.close()


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text())
    return {"cycle": 1, "done": [], "seminar_topics": [], "last_finished": 0}


def save_state(st: dict) -> None:
    STATE.mkdir(exist_ok=True)
    STATE_FILE.write_text(json.dumps(st, indent=1))


def front_matter(text: str) -> tuple[dict, str]:
    m = re.match(r"\s*(?:```\w*\s*)?---\s*\n(.*?)\n---\s*\n(.*)", text, re.S)
    if not m:
        return {}, text
    # A colon inside a title ("Panel model: blind regime breaks") is no valid YAML and would cost the whole header:
    # then read it again with such values in quotes.
    quoted = re.sub(r"^(\w+): +([^\s\[{\"'|>&*].*:(?: .*)?)$",
                    lambda q: f"{q[1]}: {json.dumps(q[2].strip(), ensure_ascii=False)}", m.group(1), flags=re.M)
    fm = {}
    for head in (m.group(1), quoted):
        try:
            fm = yaml.safe_load(head) or {}
            break
        except yaml.YAMLError:
            continue
    return (fm if isinstance(fm, dict) else {}), m.group(2)


def reduction_decl(fm: dict) -> tuple[str, str | None]:
    """The `reduction` front matter of a specification: ('none' | 'new' | 'reuse', algorithm id or None)."""
    v = fm.get("reduction")
    if isinstance(v, dict):
        if v.get("reuse"):
            return "reuse", str(v["reuse"]).strip().strip("`")
        v = "new" if v.get("new") else "none"
    txt = str(v or "none").strip()
    m = re.match(r"(?i)reuse\b[\s:=`]*([A-Za-z0-9_:.\-]+)", txt)
    if m:
        return "reuse", m.group(1).strip("`")
    return ("new", None) if txt.lower().startswith("new") else ("none", None)


def _uses_list(v) -> list[str]:
    v = v or []
    if isinstance(v, str):
        v = [u for u in re.split(r"[,\s\[\]]+", v) if u]
    return [str(u).strip().lower() for u in v]


def reduction_doc(red_dir: Path, cap: int = 700) -> str:
    """The module docstring of reduction/reduce.py on one line: what the step returns."""
    try:
        doc = ast.get_docstring(ast.parse((red_dir / "reduce.py").read_text())) or ""
    except (OSError, SyntaxError):
        doc = ""
    doc = " ".join(doc.split()).replace("|", "/")
    return (doc[:cap] + " ...") if len(doc) > cap else (doc or "(no docstring)")


_CUT: set[Path] = set()


def read(p: Path, cap: int | None = None) -> str:
    """A document for a prompt, at most `cap` characters of it. A cut is logged (once per file and process): the
    reader misses the end, which is where a post-mortem has its next step and a report the algorithm's own numbers."""
    if not p.exists():
        return ""
    s = p.read_text(errors="replace")
    if cap is None or len(s) <= cap:
        return s
    if p not in _CUT:
        _CUT.add(p)
        log(f"note: {p.relative_to(ROOT) if p.is_relative_to(ROOT) else p} has {len(s)} characters; only the first {cap} "
            "are passed on to the agents")
    return s[:cap] + "\n... (truncated)"


def _code_sha(alg_dir: Path) -> str:
    """Hash of what the implementer wrote (without REVIEW.md, SPEC.md and byte-code caches): tells
    whether an algorithm's code changed after a saved review."""
    h = hashlib.sha256()
    for f in sorted(alg_dir.rglob("*")):
        rel = f.relative_to(alg_dir)
        if (not f.is_file() or rel.as_posix() in ("REVIEW.md", "SPEC.md") or "__pycache__" in rel.parts
                or f.suffix == ".pyc"):
            continue
        h.update(rel.as_posix().encode() + b"\0" + f.read_bytes() + b"\0")
    return h.hexdigest()


def _finite(x) -> float | None:
    """A non-negative finite number, or None."""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) and v >= 0 else None


def last_critiques(d: Path) -> list[Path]:
    """The reviews of the last debate round a proposal went through."""
    files = sorted(d.glob("CRITIQUE_r*_*.md"))
    if not files:
        return []
    rnd = max(int(f.name.split("_")[1][1:]) for f in files)
    return [f for f in files if f.name.startswith(f"CRITIQUE_r{rnd}_")]


def _verdict(text: str) -> str:
    m = re.search(r"VERDICT:\s*\**\s*(SETTLED|OPEN)", text.upper())
    return m.group(1) if m else "OPEN"


def pdir(pid: str, reg: dict) -> Path:
    return WORKSPACE / "proposals" / f"c{reg['proposals'][pid]['cycle']:03d}" / pid


def spec_text(pid: str, reg: dict) -> str:
    d = pdir(pid, reg)
    return read(d / "SPEC.md") or read(d / "PROPOSAL.md")


def fmt(x, nd=4) -> str:
    return "-" if x is None or (isinstance(x, float) and not math.isfinite(x)) else f"{x:.{nd}f}"


def result_line(pid: str, stage: str, r: dict) -> str:
    return (f"{pid} [{stage}] status={r.get('status')} raw={fmt(r.get('rms_raw_daily'))} "
            f"rms={fmt(r.get('rms_null_daily'))} min_transfer={fmt(r.get('min_transfer'), 3)} "
            f"effective_rms={fmt(r.get('effective_rms'))} gate={'PASS' if r.get('gate_pass') else 'FAIL'}")


def refresh_results(pid: str, p: dict) -> int:
    """Copy the finished evaluation results of one proposal into its registry entry.
    -> number of new results. A proposal moved to another swarm keeps its results as a record."""
    root = WORKSPACE / "results" / pid
    if not root.exists() or p.get("moved_to"):
        return 0
    new = 0
    order = {"screen": 0, "full": 1, "sealed": 2}             # so the status names the most advanced stage
    for mf in sorted(root.glob("*/metrics.json"),
                     key=lambda f: (order.get(f.parent.name.rsplit("_", 1)[0], 9), f.parent.name)):
        if not (mf.parent / "DONE").exists():
            continue
        m = json.loads(mf.read_text())
        stage = m.get("stage")
        if stage not in ("screen", "full", "sealed") or m.get("status") == "no_sandbox":
            continue
        res = p.setdefault("results", {})
        if res.get(stage, {}).get("run_dir") != m.get("run_dir"):
            res[stage] = {k: m.get(k) for k in RESULT_KEYS}
            p["status"] = f"evaluated:{stage}" if m.get("status") == "ok" else f"failed:{stage}"
            new += 1
    return new


# ================================================================================================
class Cycle:
    def __init__(self):
        self.cfg = load_cfg()
        self.c = self.cfg["cycle"]
        self.st = load_state()
        self.n = self.st["cycle"]
        self.llm = LLM(self.cfg, STATE)
        self.llm.cycle = self.n
        self.reg = registry.load()
        self.slots = {s["id"]: s for s in self.cfg["proposer_slots"]}
        self._system = None
        # local self-tests of parallel implementers share at most cycle.selftest_cores of this host's
        # cores (harness/evaluate.py); an RVSWARM_TOY_CPUS set by the operator wins
        cores = min(os.cpu_count() or 1, int(self.cfg["cycle"]["selftest_cores"]))
        os.environ.setdefault("RVSWARM_TOY_CPUS",
                              str(max(1, cores // max(1, int(self.cfg["api"]["max_concurrency"])))))

    @property
    def system(self) -> str:
        if self._system is None:
            self._system = prompts.system_prompt()
        return self._system

    def save(self) -> None:
        with _reg_lock:
            registry.save(self.reg)

    def tag(self, phase: str) -> str:
        return f"c{self.n:03d}_{phase}"

    def this_cycle(self, kinds=("idea", "human", "reference")) -> list[str]:
        return sorted(p for p, v in self.reg["proposals"].items()
                      if v["cycle"] == self.n and v.get("kind") in kinds and not p.startswith(("baseline_", "canary_")))

    # ------------------------------------------------------------------------------ helpers
    def library(self, knowledge: str) -> str:
        cards = sorted(p for p in (WORKSPACE / "literature").glob("*.md") if p.name != "INDEX.md")
        if knowledge == "none" or not cards:
            return ""
        if knowledge == "A":
            cards = cards[0::2]
        elif knowledge == "B":
            cards = cards[1::2]
        body = "\n\n".join(f"### card: {p.name}\n{read(p, 9000)}" for p in cards)
        if knowledge == "full":
            body = read(WORKSPACE / "literature" / "INDEX.md", 60000) + "\n\n" + body
        # The curated library of 2026-12-23 (INDEX + 80 cards) is about 497k characters, ~125k tokens, in the
        # "full" slice: far inside the reasoning model's context. The cap leaves room for librarian refreshes.
        return body[:600000]

    def scope_text(self) -> str:
        """What this swarm works on (config `scope`, usually set in config/local_swarm.yaml)."""
        sc = self.cfg.get("scope") or {}
        parts = [str(sc["note"]).strip()] if sc.get("note") else []
        if sc.get("allowed_uses"):
            parts.append("A proposal is selected only if every data product listed in its `uses` front matter is "
                         "one of: " + ", ".join(map(str, sc["allowed_uses"])) + ".")
        return " ".join(parts)

    def out_of_scope(self, pid: str) -> list[str]:
        """Data products a proposal declares in `uses` that this swarm's scope does not allow
        (a reused reduction step brings the data products of the proposal it came from)."""
        allowed = {str(u).strip().lower() for u in ((self.cfg.get("scope") or {}).get("allowed_uses") or [])}
        if not allowed:
            return []
        fm, _ = front_matter(spec_text(pid, self.reg))
        uses = set(_uses_list(fm.get("uses")))
        mode, src = reduction_decl(fm)
        if mode == "reuse" and src in self.reg["proposals"] and self.reg["proposals"][src].get("cycle") is not None:
            uses |= set(_uses_list(front_matter(spec_text(src, self.reg))[0].get("uses")))
        return sorted(uses - allowed)

    # ---- preliminary reduction steps (interface section 2a) ---------------------------------------
    def reduction_of(self, pid: str) -> tuple[str, str | None]:
        return reduction_decl(front_matter(spec_text(pid, self.reg))[0])

    def reuse_problem(self, pid: str) -> str:
        """Why a declared `reduction: reuse <id>` cannot be honoured, or ''."""
        mode, src = self.reduction_of(pid)
        if mode == "reuse" and not (WORKSPACE / "algorithms" / str(src) / "reduction" / "reduce.py").is_file():
            return (f"declares `reduction: reuse {src}`, but this swarm has no algorithm `{src}` with a "
                    "reduction step")
        return ""

    def reductions_md(self, slot: str | None = None) -> str:
        """Table of the distinct reduction steps in this swarm (byte-identical code counts once).
        slot: only those that occur in this proposer's own algorithms."""
        groups: dict[str, list[str]] = {}
        for f in sorted((WORKSPACE / "algorithms").glob("*/reduction/reduce.py")):
            alg = f.parent.parent.name
            if not self.reg["proposals"].get(alg, {}).get("moved_to"):
                groups.setdefault(hcache.tree_sha(f.parent), []).append(alg)
        rows = []
        for sha, algs in groups.items():
            algs.sort(key=lambda a: (self.reg["proposals"].get(a, {}).get("cycle", 0), a))
            if slot and not any(self.reg["proposals"].get(a, {}).get("slot") == slot for a in algs):
                continue
            secs = []
            for a in algs:
                for mf in (WORKSPACE / "results" / a).glob("*/metrics.json"):
                    try:
                        red = json.loads(mf.read_text()).get("reduction") or {}
                    except (OSError, ValueError):
                        continue
                    secs += [float(x["seconds"]) for x in red.get("runs") or []
                             if x and not x.get("cached") and not x.get("failed") and x.get("seconds") is not None]
            cost = f"about {sorted(secs)[len(secs) // 2] / 60:.2g} min per run" if secs else "not measured yet"
            p = self.reg["proposals"].get(algs[0], {})
            rows.append(f"| `{algs[0]}` | {p.get('family') or '-'} | {reduction_doc(WORKSPACE / 'algorithms' / algs[0] / 'reduction')} "
                        f"| {cost} | {', '.join(f'`{a}`' for a in algs[1:]) or '-'} |")
        if not rows:
            return ""
        return "\n".join(["| reuse with | family | what it returns (from its docstring) | CPU time on the development data | also used by |",
                          "|---|---|---|---|---|"] + rows)

    def informed_slots(self) -> set[str]:
        if self.n <= self.c["independence_cycles"]:
            return set()
        ids = sorted(self.slots)
        k = max(1, round(self.c["informed_fraction"] * len(ids)))
        return {ids[(self.n * k + j) % len(ids)] for j in range(k)}

    def human_suggestions(self, priority: bool | None = None) -> dict[str, str]:
        out = {}
        for p in sorted((WORKSPACE / "human_suggestions").glob("*.md")):
            if p.name == "README.md":
                continue
            is_prio = p.name.upper().startswith("PRIORITY")
            if priority is None or priority == is_prio:
                out[p.name] = read(p, 8000)
        return out

    def references(self) -> str:
        rows = [result_line(pid, s, r) for pid, p in sorted(self.reg["proposals"].items())
                if pid.startswith("baseline_") for s, r in (p.get("results") or {}).items()]
        return "\n".join(rows) or "(reference baselines have not been evaluated yet)"

    def history(self, slot: str) -> str:
        mine = sorted((v["cycle"], pid) for pid, v in self.reg["proposals"].items() if v.get("slot") == slot)
        out = []
        for i, (cyc, pid) in enumerate(mine):
            p = self.reg["proposals"][pid]
            o = p.get("origin")
            when = (f"cycle {cyc}" if not o else
                    f"brought over from swarm {o['swarm']}, where it was {o['id']} of cycle {o.get('cycle')}")
            head = (f"#### {pid} ({when}) \"{p.get('title', '')}\" -- family {p.get('family')}, "
                    f"{'selected' if p.get('selected') else 'not selected'}, status: {p.get('status')}")
            lines = [head, p.get("summary", "")]
            lines += [result_line(pid, s, r) for s, r in (p.get("results") or {}).items()]
            if o and p.get("origin_results"):
                lines.append(f"Measured in swarm {o['swarm']}, on a DIFFERENT curated set of spectra (compare with "
                             "care; this swarm evaluates the code again on its own data):")
                lines += ["  " + result_line(pid, s, r) for s, r in p["origin_results"].items()]
            if i >= len(mine) - 4:
                if p.get("decision"):
                    lines.append(f"Selection decision: {p['decision']}")
                lines += [f"Moderator {w}"[:1500] for w in p.get("moderator_notes", [])]
                if i >= len(mine) - 2:                     # reviewers' last word on the final draft's predecessor
                    for cf in last_critiques(pdir(pid, self.reg)):
                        lines.append(f"Reviewer's final-round critique ({cf.stem.split('_', 2)[-1]}):\n" + read(cf, 6000))
                for pm in sorted((WORKSPACE / "postmortems").glob(f"{pid}__*.md")):
                    lines.append(f"Post-mortem ({pm.stem.split('__')[1]}):\n" + read(pm, 10000))
            out.append("\n".join(l for l in lines if l))
        return "\n\n".join(out)

    def leaderboard_md(self) -> str:
        L = ["| algorithm | family | stage | raw RMS | RMS | min transfer | effective RMS | gate |", "|---|---|---|---|---|---|---|---|"]
        rows = []
        for pid, p in self.reg["proposals"].items():
            b = registry.best_result(p)
            if b:
                e = b.get("effective_rms")
                rows.append(((not b.get("gate_pass")), e if e is not None and math.isfinite(e) else 1e9, pid, p, b))
        for _, _, pid, p, b in sorted(rows, key=lambda r: r[:3]):
            L.append(f"| {pid} | {p.get('family')} | {b['stage']} | {fmt(b.get('rms_raw_daily'))} | "
                     f"{fmt(b.get('rms_null_daily'))} | {fmt(b.get('min_transfer'), 3)} | "
                     f"{fmt(b.get('effective_rms'))} | {'PASS' if b.get('gate_pass') else 'fail'} |")
        return "\n".join(L)

    # ------------------------------------------------------------------------------ phases
    def sync_results(self) -> None:
        new = sum(refresh_results(pid, p) for pid, p in self.reg["proposals"].items())
        (WORKSPACE / "registry").mkdir(exist_ok=True)
        (WORKSPACE / "registry" / "LEADERBOARD.md").write_text(
            "# Leaderboard (best stage reached per algorithm)\n\n" + self.leaderboard_md() + "\n")
        (WORKSPACE / "registry" / "REDUCTIONS.md").write_text(
            "# Preliminary reduction steps in this swarm\n\nA proposal reuses one with `reduction: reuse <id>` "
            "(interface section 2a). Its products on the un-injected data are cached by the harness.\n\n"
            + (self.reductions_md() or "None yet.") + "\n")
        self.save()
        log(f"sync_results: {new} new result(s)")

    def literature(self) -> None:
        lit = WORKSPACE / "literature"
        lit.mkdir(exist_ok=True)
        due = not (lit / "INDEX.md").exists() or (self.n > 1 and (self.n - 1) % self.c["literature_refresh_every"] == 0)
        if not due:
            return
        lc = self.cfg["literature"]
        existing = [p.name for p in sorted(lit.glob("*.md")) if p.name != "INDEX.md"]
        ts = Toolset(read_roots=["docs"], write_roots=["literature"])
        server = []
        if lc["web"]:
            server = [{"type": "web_search_20260209", "name": "web_search", "max_uses": 60,
                       "allowed_domains": lc["allowed_domains"]},
                      {"type": "web_fetch_20260209", "name": "web_fetch", "max_uses": 80,
                       "allowed_domains": lc["allowed_domains"]}]
        try:
            self.llm.agent("literature", self.system, prompts.literature_prompt(lc["topics"], existing, bool(server)),
                           ts, lc["max_tool_turns"], tag=self.tag("literature"), server_tools=server)
        except Exception as e:                       # web tools unavailable for this account etc.
            if isinstance(e, BudgetExceeded) or not server or transient(e):
                raise
            log(f"literature: web tools failed ({type(e).__name__}: {e}); falling back to model memory")
            self.llm.agent("literature", self.system, prompts.literature_prompt(lc["topics"], existing, False),
                           ts, lc["max_tool_turns"], tag=self.tag("literature_noweb"))
        log(f"literature: {len(list(lit.glob('*.md')))} files in the library")

    def postmortem(self) -> None:
        todo = []
        for pid, p in self.reg["proposals"].items():
            if pid.startswith(("baseline_", "canary_")):
                continue
            for stage in ("sealed", "full", "screen"):
                if stage in (p.get("results") or {}) and stage not in p.get("postmortems", []):
                    todo.append((pid, stage))
                    break
        todo = todo[: self.c["max_postmortems_per_cycle"]]
        items = {}
        for pid, stage in todo:
            p = self.reg["proposals"][pid]
            reports = "\n\n".join(
                f"--- stage {s} ---\n" + read(WORKSPACE / "results" / pid / r["run_dir"] / "report.md", 40000)
                for s, r in p["results"].items() if s not in p.get("postmortems", []))
            items[f"{pid}__{stage}"] = prompts.postmortem_prompt(
                self.slots.get(p.get("slot")), pid, spec_text(pid, self.reg),
                read(WORKSPACE / "algorithms" / pid / "IMPLEMENTATION_NOTES.md", 20000), reports, self.references())
        out = self.llm.call_many("postmortem", self.system, items, phase_tag=self.tag("postmortem"))
        (WORKSPACE / "postmortems").mkdir(exist_ok=True)
        requests = []
        for key, text in out.items():
            pid, stage = key.split("__")
            (WORKSPACE / "postmortems" / f"{key}.md").write_text(f"# Post-mortem: {pid} ({stage})\n\n{text}\n")
            p = self.reg["proposals"][pid]
            p.setdefault("postmortems", [])
            p["postmortems"] += [s for s in p["results"] if s not in p["postmortems"]]
            requests += [f"- from `{pid}`: {l.strip()}" for l in text.splitlines() if "REQUEST TO HUMANS" in l.upper()]
        if requests:
            d = WORKSPACE / "diagnostic_requests"
            d.mkdir(exist_ok=True)
            (d / f"c{self.n:03d}_requests.md").write_text(
                "# Requests from post-mortems (for the human harness maintainer)\n\n" + "\n".join(requests) + "\n")
        self.save()
        log(f"postmortem: {len(out)} written")

    def seminar(self) -> None:
        topics = self.st.get("seminar_topics", [])[: self.c["seminar_topics"]]
        evaluated = [pid for pid, p in self.reg["proposals"].items() if p.get("results")]
        if self.n == 1 or not topics or len(evaluated) < 3:
            return
        pms = sorted((WORKSPACE / "postmortems").glob("*.md"), key=lambda p: p.stat().st_mtime)[-8:]
        material = ("## Registry\n" + registry.render(self.reg) + "\n## Recent post-mortems\n"
                    + "\n\n".join(read(p, 10000) for p in pms))[:200000]
        personas = [k for k in prompts.PERSONAS if not k.startswith("skeptic")]
        out_dir = WORKSPACE / "seminars"
        out_dir.mkdir(exist_ok=True)
        for k, topic in enumerate(topics, 1):
            dest = out_dir / f"c{self.n:03d}_seminar_{k}.md"
            if dest.exists():
                continue
            panel = [personas[(self.n + k + j * 3) % len(personas)] for j in range(self.c["seminar_panel"])]
            panel = list(dict.fromkeys(panel))
            r1 = self.llm.call_many("seminar", self.system,
                                    {p: prompts.seminar_round1(p, topic, material) for p in panel},
                                    phase_tag=self.tag(f"seminar{k}_r1"))
            pos = "\n\n".join(f"[{p}]\n{t}" for p, t in r1.items())
            r2 = self.llm.call_many("seminar", self.system,
                                    {p: prompts.seminar_round2(p, topic, pos) for p in r1},
                                    phase_tag=self.tag(f"seminar{k}_r2"))
            transcript = pos + "\n\n--- round 2 ---\n\n" + "\n\n".join(f"[{p}]\n{t}" for p, t in r2.items())
            minutes = self.llm.call("minutes", self.system, prompts.minutes_prompt(topic, transcript),
                                    tag=self.tag(f"seminar{k}_minutes"))
            dest.write_text(f"# Seminar, cycle {self.n}: {topic}\n\n{minutes}\n\n---\n\n"
                            f"<details><summary>Full transcript</summary>\n\n{transcript}\n\n</details>\n")
        log(f"seminar: {len(topics)} topic(s)")

    def propose(self) -> None:
        items, meta = {}, {}
        informed = self.informed_slots()
        ids = sorted(self.slots)
        human_all = self.human_suggestions(priority=False)
        for i, sid in enumerate(ids):
            slot = self.slots[sid]
            for j in range(self.c["proposals_per_slot"]):
                pid = f"c{self.n:03d}_{sid}" + ("" if j == 0 else "abcdefgh"[j])
                if pid in self.reg["proposals"]:
                    continue
                directive = ""
                rd = self.reg.get("redirects", {}).get(sid)
                if rd and rd["cycle"] == self.n:
                    f = self.reg["families"][rd["family"]]
                    directive = (f"Several proposers have converged on similar approaches. For this cycle, "
                                 f"take your expertise to a direction the collaboration has barely explored: "
                                 f"**{f['name']}** -- {f['description']} Bring your own angle to it; you will "
                                 f"be free to return to your earlier line afterwards.")
                shared = []
                asg = self.reg.get("assignments", {}).get(sid)
                if asg and asg["cycle"] == self.n:
                    shared.append("Cross-pollination brief addressed to you:\n" + read(WORKSPACE / asg["path"]))
                if sid in informed:
                    shared.append("Results so far across all families (you are one of the few proposers shown "
                                  "this picture this cycle; use it to combine or contrast, not to imitate):\n"
                                  + self.leaderboard_md())
                    sems = sorted((WORKSPACE / "seminars").glob("*.md"))[-2:]
                    shared += [read(s).split("<details>")[0] for s in sems]            # the minutes, not the transcript
                human = "\n\n".join(human_all.values()) if (i + self.n) % 3 == 0 else ""
                nb = read(WORKSPACE / "agents" / sid / "notebook.md")[-6000:]
                # during the independent opening cycles a proposer sees only its own reduction steps
                reds = self.reductions_md(sid if self.n <= self.c["independence_cycles"] else None)
                items[pid] = prompts.proposer_prompt(slot, self.n, self.library(slot["knowledge"]), nb,
                                                     self.history(sid), directive, "\n\n".join(shared), human,
                                                     scope=self.scope_text(), reductions=reds)
                meta[pid] = {"slot": sid, "kind": "idea", "redirected": bool(directive)}
        # recorded before the next request, so that a stop there does not pay for these twice
        n_ideas = self._record_proposals(self.llm.call_many("propose", self.system, items,
                                                            phase_tag=self.tag("propose")), meta)

        ref_items = {}
        if self.n == 1:
            for k, method in enumerate(self.cfg.get("bootstrap_reproductions", []), 1):
                pid = f"ref_{k:02d}"
                if pid not in self.reg["proposals"]:
                    ref_items[pid] = prompts.reproduce_prompt(method, self.library("full"))
                    meta[pid] = {"slot": None, "kind": "reference"}
        # A request from the humans (PRIORITY_*.md) counts as done only once it has become a proposal.
        done_h = self.reg.setdefault("human_done", [])
        asked = [(name, text) for name, text in self.human_suggestions(priority=True).items() if name not in done_h]
        for j, (name, text) in enumerate(asked, 1):
            pid = f"c{self.n:03d}_H{len(done_h) + j:02d}"
            ref_items[pid] = prompts.reproduce_prompt(
                "A method requested by the human scientists (turn their note into a full specification, "
                "keeping their intent):\n" + text, self.library("full"))
            meta[pid] = {"slot": None, "kind": "human", "source": name}
        out = self.llm.call_many("reproduce", self.system, ref_items, phase_tag=self.tag("reproduce"))
        for pid in ref_items:
            if meta[pid]["kind"] != "human":
                continue
            if pid in out:
                done_h.append(meta[pid]["source"])
            else:
                log(f"propose: the request human_suggestions/{meta[pid]['source']} got no usable reply (declined, "
                    "or not a specification); it is tried again next cycle")
        n_refs = self._record_proposals(out, meta)
        log(f"propose: {n_ideas + n_refs} proposal(s)")

    def _record_proposals(self, out: dict[str, str], meta: dict[str, dict]) -> int:
        """Write each reply as a proposal (PROPOSAL.md, its registry entry, a note in the proposer's
        notebook), then save the registry, whose entry marks the proposal as done. -> how many."""
        for pid, text in out.items():
            body, _, note = text.partition("## Notebook")
            fm, _ = front_matter(body)
            m = meta[pid]
            self.reg["proposals"][pid] = {"cycle": self.n, "slot": m["slot"], "kind": m["kind"],
                                          "title": str(fm.get("title", pid))[:160], "status": "proposed",
                                          "family": None, "redirected": m.get("redirected", False),
                                          "predicted": fm.get("predicted"), "source": m.get("source")}
            d = pdir(pid, self.reg)
            d.mkdir(parents=True, exist_ok=True)
            (d / "PROPOSAL.md").write_text(body.strip() + "\n")
            if note.strip() and m["slot"]:
                nb = WORKSPACE / "agents" / m["slot"] / "notebook.md"
                nb.parent.mkdir(parents=True, exist_ok=True)
                with open(nb, "a") as fh:
                    fh.write(f"\n## Cycle {self.n}\n{note.strip()}\n")
        self.save()
        return len(out)

    def classify(self) -> None:
        todo = [p for p in self.this_cycle() if not self.reg["proposals"][p].get("family")]
        fams = "\n".join(f"{f}: {v['name']} -- {v['description']}" for f, v in self.reg["families"].items())
        existing = "\n".join(f"{pid} [{p.get('family')}]: {p.get('summary') or p.get('title')}"
                             for pid, p in self.reg["proposals"].items() if p.get("family"))[-100000:]
        items = {pid: prompts.classify_prompt(pid, read(pdir(pid, self.reg) / "PROPOSAL.md", 30000), fams, existing)
                 for pid in todo}
        out = self.llm.call_many("classify", self.system, items, prompts.CLASSIFY_SCHEMA, self.tag("classify"))
        for pid in todo:
            r = out.get(pid) or {"family": "F10", "novelty": 0.5, "one_line_summary": ""}
            fam = str(r.get("family", "")).strip()
            if fam not in self.reg["families"]:
                name = (r.get("new_family_name") or "").strip()
                same = [f for f, v in self.reg["families"].items() if v["name"].lower() == name.lower()]
                fam = same[0] if same else (registry.add_family(
                    self.reg, name, r.get("new_family_description", ""), self.n) if name else "F10")
            p = self.reg["proposals"][pid]
            p["family"], p["novelty"] = fam, float(r.get("novelty", 0.5))
            p["summary"] = r.get("one_line_summary", "")
            p["closest"] = r.get("closest_existing", [])
        self.save()
        log(f"classify: {len(todo)} classified; families now {len(self.reg['families'])}")

    # ---- debate: skeptics <-> proposer, `debate_rounds` times ------------------------------------
    def _finalize(self, pid: str, text: str) -> None:
        """Make `text` the specification of `pid`. SPEC.md marks its debate as finished (debate() skips
        proposals that have one), so it is written only after the registry has been saved."""
        fm, _ = front_matter(text)
        p = self.reg["proposals"][pid]
        p["title"] = str(fm.get("title", p["title"]))[:160]
        p["predicted"] = fm.get("predicted", p.get("predicted"))
        par = fm.get("parents") or []
        p["parents"] = [str(x) for x in par if str(x) in self.reg["proposals"]] if isinstance(par, list) else []
        req = fm.get("requires") or []
        p["requires"] = [str(x) for x in (req if isinstance(req, list) else [req])]
        p["status"] = "specified"
        self.save()
        (pdir(pid, self.reg) / "SPEC.md").write_text(text.strip() + "\n")

    def debate(self) -> None:
        R = max(1, int(self.c.get("debate_rounds", 1)))
        sks = self.cfg["skeptics"]
        for r in range(1, R + 1):
            active = [pid for pid in self.this_cycle() if not (pdir(pid, self.reg) / "SPEC.md").exists()]
            if not active:
                break
            cur = {pid: read(pdir(pid, self.reg) / ("PROPOSAL.md" if r == 1 else f"DRAFT_r{r - 1}.md"))
                   for pid in active}
            items = {}
            for pid in active:
                d = pdir(pid, self.reg)
                for sk in sks:
                    if not (d / f"CRITIQUE_r{r}_{sk}.md").exists():
                        items[f"{pid}@{sk}"] = prompts.critique_prompt(
                            sk, pid, cur[pid], r, R, read(d / f"CRITIQUE_r{r - 1}_{sk}.md") if r > 1 else "")
            out = self.llm.call_many("critique", self.system, items, phase_tag=self.tag(f"critique_r{r}"))
            for key, text in out.items():
                pid, sk = key.split("@")
                (pdir(pid, self.reg) / f"CRITIQUE_r{r}_{sk}.md").write_text(
                    f"# Review of {pid} by {sk} (round {r})\n\n{text}\n")
            items, settled = {}, 0
            for pid in active:
                d = pdir(pid, self.reg)
                crits = [read(d / f"CRITIQUE_r{r}_{sk}.md") for sk in sks]
                if all(_verdict(c) == "SETTLED" for c in crits):      # nothing left to argue about
                    self._finalize(pid, cur[pid])
                    settled += 1
                elif not (d / f"DRAFT_r{r}.md").exists():
                    items[pid] = prompts.revise_prompt(self.slots.get(self.reg["proposals"][pid].get("slot")),
                                                       pid, cur[pid], "\n\n".join(c for c in crits if c), r, R)
            out = self.llm.call_many("revise", self.system, items, phase_tag=self.tag(f"revise_r{r}"))
            for pid in items:
                (pdir(pid, self.reg) / f"DRAFT_r{r}.md").write_text((out.get(pid) or cur[pid]).strip() + "\n")
            if r == R:
                for pid in active:
                    d = pdir(pid, self.reg)
                    if not (d / "SPEC.md").exists():
                        self._finalize(pid, read(d / f"DRAFT_r{r}.md"))
            self.save()
            log(f"debate round {r}/{R}: {len(active)} proposal(s), {settled} settled, {len(items)} revised")
        self._debate_summary()

    def _debate_summary(self) -> None:
        """How much each round still changed: the evidence for tuning cycle.debate_rounds."""
        root = WORKSPACE / "proposals" / f"c{self.n:03d}"
        rows, per = defaultdict(lambda: {"n": 0, "open": 0, "viol": 0, "chg": []}), []
        for pid in self.this_cycle():
            d = pdir(pid, self.reg)
            prev, line, r = read(d / "PROPOSAL.md"), [], 1
            while list(d.glob(f"CRITIQUE_r{r}_*.md")):
                crits = [read(c) for c in sorted(d.glob(f"CRITIQUE_r{r}_*.md"))]
                n_open = sum(_verdict(c) != "SETTLED" for c in crits)
                row = rows[r]
                row["n"] += 1
                row["open"] += n_open
                row["viol"] += sum("RULES: VIOLATION" in c.upper() for c in crits)
                draft = read(d / f"DRAFT_r{r}.md")
                if draft:
                    chg = 1.0 - difflib.SequenceMatcher(None, prev.split(), draft.split(), autojunk=False).quick_ratio()
                    row["chg"].append(chg)
                    line.append(f"r{r}: {n_open} open, {100 * chg:.0f}% changed")
                    prev = draft
                else:
                    line.append(f"r{r}: {n_open} open, settled")
                r += 1
            per.append(f"| `{pid}` | " + " / ".join(line) + " |")
        L = [f"# Debate summary, cycle {self.n}", "",
             f"`cycle.debate_rounds` = {self.c.get('debate_rounds', 1)}. A reviewer verdict is OPEN while it still "
             "has a substantive point; a proposal is settled early when all reviewers say SETTLED. 'Text changed' "
             "is the share of words that differ between consecutive drafts. Rounds in which few verdicts are "
             "open and little text changes are not buying anything.", "",
             "| round | proposals debated | open reviewer verdicts | rule violations flagged | mean text changed | max text changed |",
             "|---|---|---|---|---|---|"]
        for r in sorted(rows):
            v = rows[r]
            mean = f"{100 * sum(v['chg']) / len(v['chg']):.0f}%" if v["chg"] else "-"
            mx = f"{100 * max(v['chg']):.0f}%" if v["chg"] else "-"
            L.append(f"| {r} | {v['n']} | {v['open']} of {v['n'] * len(self.cfg['skeptics'])} | {v['viol']} | {mean} | {mx} |")
        L += ["", "## Per proposal", "", "| proposal | rounds |", "|---|---|"] + per
        if root.exists():
            (root / "DEBATE_SUMMARY.md").write_text("\n".join(L) + "\n")

    def moderate(self) -> None:
        sel_file = WORKSPACE / "selected" / f"c{self.n:03d}_SELECTION.md"
        if sel_file.exists():
            return
        cands = self.this_cycle(kinds=("idea",))
        forced = self.this_cycle(kinds=("reference", "human"))
        blocked, rules = set(), []
        for pid in cands:
            viol = [c.name for c in last_critiques(pdir(pid, self.reg)) if "RULES: VIOLATION" in read(c).upper()]
            rules.append(f"{pid}: " + (f"VIOLATION flagged by {len(viol)} reviewer(s)" if viol else "OK"))
            if len(viol) >= 2:
                blocked.add(pid)
        oos = {pid: x for pid in cands if (x := self.out_of_scope(pid))}
        bad_reuse = {pid: x for pid in cands if (x := self.reuse_problem(pid))}
        specs = "\n\n".join(f"<proposal id=\"{pid}\" family=\"{self.reg['proposals'][pid]['family']}\" "
                            f"novelty=\"{self.reg['proposals'][pid].get('novelty', 0.5):.2f}\">\n"
                            f"{spec_text(pid, self.reg)}\n</proposal>" for pid in cands)
        human = "\n\n".join(f"[{k}]\n{v}" for k, v in self.human_suggestions().items())
        early = self.n <= self.c["independence_cycles"]
        K = self.c["select_per_cycle"]
        items = {f"M{k}": prompts.moderate_prompt(k, K, specs, registry.render(self.reg), "\n".join(rules), human, early,
                                                  scope=self.scope_text())
                 for k in range(1, self.cfg["moderators"] + 1)} if cands else {}
        out = self.llm.call_many("moderate", self.system, items, prompts.MODERATE_SCHEMA, self.tag("moderate"))

        borda, why = Counter(), defaultdict(list)
        for mk, r in out.items():
            order = [x["id"] for x in r.get("ranking", []) if x["id"] in cands]
            order += [c for c in cands if c not in order]
            for rank, pid in enumerate(order):
                borda[pid] += len(cands) - rank
            for x in r.get("ranking", []):
                why[x["id"]].append(f"{mk}: {x['rationale']}")
        ranked = sorted((c for c in cands if c not in blocked and c not in oos and c not in bad_reuse),
                        key=lambda c: (-borda[c], c))
        stats = registry.family_stats(self.reg)
        fam = lambda pid: self.reg["proposals"][pid]["family"]
        cap = max(1, math.ceil(self.c["max_family_share"] * K))
        chosen, reason, per_fam = [], {}, Counter()
        untried = [p for p in ranked if stats.get(fam(p), {}).get("evaluated", 0) == 0
                   and stats.get(fam(p), {}).get("selected", 0) == 0]
        for pid in sorted(untried, key=lambda p: (-self.reg["proposals"][p].get("novelty", 0.5), -borda[p])):
            if len(chosen) < self.c["wildcard_slots"] and per_fam[fam(pid)] < 1:
                chosen.append(pid)
                per_fam[fam(pid)] += 1
                reason[pid] = "wildcard: novel idea in a family with no selected or evaluated member"
        for pid in ranked:
            if len(chosen) >= K:
                break
            if pid in chosen:
                continue
            if per_fam[fam(pid)] >= cap:
                reason[pid] = f"not selected: family {fam(pid)} already holds its maximum of {cap} places"
                continue
            chosen.append(pid)
            per_fam[fam(pid)] += 1
            reason[pid] = "selected on moderators' combined ranking"
        for pid in ranked:                                   # caps left places unfilled: relax them
            if len(chosen) >= K:
                break
            if pid not in chosen:
                chosen.append(pid)
                reason[pid] = "selected (family cap relaxed: too few proposals in other families)"
        for pid in cands:
            reason.setdefault(pid, "blocked: rule violation flagged by two or more reviewers" if pid in blocked
                              else (f"out of this swarm's scope (uses {', '.join(oos[pid])})" if pid in oos
                                    else (f"not implementable: it {bad_reuse[pid]}" if pid in bad_reuse
                                          else "not selected this cycle (ranked below the cut)")))
        for pid in forced:
            chosen.append(pid)
            reason[pid] = "selected automatically (reference reproduction or human priority request)"
        for pid in cands + forced:
            p = self.reg["proposals"][pid]
            p["selected"] = pid in chosen
            p["status"] = "selected" if pid in chosen else "not_selected"
            p["decision"] = reason[pid]
            p["moderator_notes"] = why.get(pid, [])
        self.reg["redirects"] = registry.compute_redirects(
            self.reg, self.n, self.cfg["proposer_slots"], self.c["redirect_share"], self.c["redirect_window_cycles"])
        topics = [t for r in out.values() for t in r.get("seminar_topics", [])]
        self.st["seminar_topics"] = topics[0::2][:2] + topics[1::2][:2]

        L = [f"# Selection for cycle {self.n}", "",
             f"{len(chosen)} specification(s) go to implementers. Places per family are capped at {cap}; "
             f"{self.c['wildcard_slots']} place(s) are reserved for novel ideas in untried families.", "",
             "| proposal | family | title | combined rank score | decision |", "|---|---|---|---|---|"]
        for pid in sorted(cands + forced, key=lambda c: (c not in chosen, -borda[c], c)):
            p = self.reg["proposals"][pid]
            L.append(f"| `{pid}` | {p['family']} | {p['title'][:60]} | {borda[pid] or '-'} | {reason[pid]} |")
        L += ["", "## Moderators' rationales", ""]
        for pid in cands:
            L += [f"**{pid}**"] + [f"- {w}" for w in why.get(pid, [])] + [""]
        for mk, r in out.items():
            L += [f"## {mk}: portfolio comment", "", r.get("portfolio_comment", ""), "",
                  f"## {mk}: response to human suggestions", "", r.get("human_suggestions_response", ""), ""]
        if self.reg["redirects"]:
            L += ["## Redirects for next cycle (computed from family shares)", ""]
            L += [f"- slot {s}: asked to explore {r['family']} ({self.reg['families'][r['family']]['name']}), "
                  f"away from over-represented {r['from_family']}" for s, r in self.reg["redirects"].items()]
        # SELECTION.md marks moderation as done (see the start of this method), so it is written last
        self.save()
        save_state(self.st)
        sel_file.parent.mkdir(exist_ok=True)
        sel_file.write_text("\n".join(L) + "\n")
        log(f"moderate: selected {len(chosen)} of {len(cands) + len(forced)}")

    # ---- implementation -------------------------------------------------------------------------
    def _alg_files(self, alg_dir: Path, reused_from: str | None = None, library: str | None = None) -> str:
        """The code and notes the reviewers read. Library modules copied in from the code library (only
        for an algorithm pinned to a release) appear as their documented interfaces."""
        lib = lambda p: bool(library) and p.name.startswith("lib_") and p.suffix == ".py"
        parts = []
        for p in sorted(alg_dir.iterdir()):
            if p.suffix in (".py", ".yaml", ".md") and p.name not in ("SPEC.md", "REVIEW.md") and not lib(p):
                parts.append(f"===== {p.name} =====\n{read(p, 60000)}")
        if (alg_dir / "native").is_dir():
            for p in sorted((alg_dir / "native").iterdir()):
                if p.is_file():
                    parts.append(f"===== native/{p.name} =====\n{read(p, 60000)}")
        red = alg_dir / "reduction"
        if red.is_dir() and reused_from:
            parts.append(f"===== reduction/ =====\nReused unchanged from `{reused_from}` (reviewed with that algorithm; "
                         f"not part of this review). What it returns, from reduce.py:\n{reduction_doc(red, 4000)}")
        elif red.is_dir():
            for p in sorted(red.rglob("*")):
                if p.is_file() and "__pycache__" not in p.parts and not (p.parent == red and lib(p)):
                    parts.append(f"===== reduction/{p.relative_to(red)} =====\n{read(p, 60000)}")
        if library:
            for d, label in ((alg_dir, ""), (red, "reduction/")):
                if d.is_dir() and not (d == red and reused_from) and codelib.modules(d):
                    parts.append(f"===== {label}lib_*.py: code library, release {library} (interfaces only; reviewed "
                                 f"when released, not part of this review) =====\n{codelib.interface(d, library)}")
        return "\n\n".join(parts)

    @staticmethod
    def _apply_resources(alg_dir: Path, rec) -> str:
        """Set algorithm.yaml's resource request to the performance engineer's recommendation, within the
        harness's caps. -> the changes made, for REVIEW.md ('' if none)."""
        if not isinstance(rec, dict):
            return ""
        caps = hconfig.load()["resources"]
        new = {}
        try:
            if rec.get("cpus") is not None:
                new["cpus"] = int(min(max(int(rec["cpus"]), 1), int(caps["max_cpus"])))
            if rec.get("mem_gb") is not None:
                new["mem_gb"] = int(min(max(int(math.ceil(float(rec["mem_gb"]))), 4), int(caps["max_mem_gb"])))
            if rec.get("hours") is not None and math.isfinite(float(rec["hours"])):
                new["hours"] = float(min(max(float(rec["hours"]), 0.1), float(caps["max_hours"]["screen"])))
            if rec.get("parallel_runs") is not None:
                new["parallel_runs"] = bool(rec["parallel_runs"])
        except (TypeError, ValueError, KeyError):
            return ""
        mf = alg_dir / "algorithm.yaml"
        try:
            man = (yaml.safe_load(mf.read_text()) if mf.exists() else {}) or {}
        except yaml.YAMLError:
            man = {}
        man = man if isinstance(man, dict) else {}
        res = dict(man.get("resources") or {}) if isinstance(man.get("resources"), dict) else {}
        changed = {k: (res.get(k), v) for k, v in new.items() if res.get(k) != v}
        if not changed:
            return ""
        res.update(new)
        man["resources"] = res
        mf.write_text(yaml.safe_dump(man, sort_keys=False))
        return ", ".join(f"{k} {a if a is not None else '(unset)'} -> {b}" for k, (a, b) in changed.items())

    @staticmethod
    def _missing_requirements(p: dict) -> list[str]:
        """Packages / languages a specification needs that the cluster environment does not offer yet."""
        a = hconfig.load()["audit"]
        nat = a.get("native") or {}
        have = {str(x).lower() for x in a["allowed_imports"]} | {str(x).lower() for x in nat.get("languages", [])} \
            | {str(x).lower() for x in nat.get("extra_imports", [])} | {"python", "c++"}
        if "cpp" not in have:
            have.discard("c++")
        out = []
        for r in p.get("requires") or []:
            name = re.split(r"[\s<>=!~\[(]", str(r).strip().lower(), 1)[0].replace("-", "_")
            if name and name not in have and name.split(".")[0] not in have:
                out.append(str(r))
        return out

    @staticmethod
    def _vendor_reduction(src: str, alg_dir: Path) -> bool:
        """Put an unchanged copy of algorithm `src`'s reduction step into alg_dir/reduction/ (again, if
        it was changed). -> False if `src` has none."""
        sdir = WORKSPACE / "algorithms" / src / "reduction"
        if not (sdir / "reduce.py").is_file():
            return False
        dst = alg_dir / "reduction"
        if not dst.is_dir() or hcache.tree_sha(dst) != hcache.tree_sha(sdir):
            shutil.rmtree(dst, ignore_errors=True)
            shutil.copytree(sdir, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        return True

    def _implement_one(self, pid: str) -> str:
        p = self.reg["proposals"][pid]
        alg_dir = WORKSPACE / "algorithms" / pid
        alg_dir.mkdir(parents=True, exist_ok=True)
        (alg_dir / "SPEC.md").write_text(spec_text(pid, self.reg))
        parents = [x for x in p.get("parents", []) if (WORKSPACE / "algorithms" / x).exists()]
        refs = [f"algorithms/{d.name}" for d in (WORKSPACE / "algorithms").glob("baseline_*")]
        # `reduction: reuse <id>`: the orchestrator, not the implementer, copies that step in, unchanged
        red_mode, red_src = self.reduction_of(pid)
        reused = red_src if red_mode == "reuse" else None
        if reused and not self._vendor_reduction(reused, alg_dir):
            (alg_dir / "REVIEW.md").write_text(f"# Not implemented\n\nThe specification reuses the reduction step "
                                               f"of `{reused}`, which does not exist in this swarm.\n")
            with _reg_lock:
                p["status"] = "implementation_failed"
            self.save()
            return "implementation_failed"
        extra_read = [f"algorithms/{reused}"] if reused else []
        review, num, toy_ok, toy_report = {}, {}, False, ""
        use_num, use_perf = self.c.get("numerics_review", True), self.c.get("performance_review", True)
        batch_rev = bool(self.cfg["api"].get("batch_reviews", True))     # reviews at half price, minutes slower
        max_rounds = self.c["implement_fix_rounds"]
        backup = STATE / "pre_optimisation" / pid       # the reviewed code, kept while it is being optimised
        perf, perf_note, before, rnd = None, "", None, 0
        # Progress is saved after every step that costs money (first version, review round, repair round,
        # optimisation pass), so that a run stopped at the spending cap, by the account running dry or by a
        # crash continues the implementation from its last completed step instead of starting it over.
        prog_file = STATE / "implementation_progress" / f"{pid}.json"
        try:
            prog = json.loads(prog_file.read_text()) if prog_file.exists() else None
        except (OSError, ValueError) as e:
            log(f"implement {pid}: saved progress unreadable ({e}); starting over")
            prog = None
        reviewed = None                                  # a saved verdict to continue from
        # The code library: an implementation is pinned to the release that is current when it starts
        # (none for one that started before the library existed), so a later release never changes it.
        lib_ver = (prog.get("library") if prog is not None else
                   (codelib.latest() if (self.cfg.get("codelib") or {}).get("enabled") else None))
        lib_read = ["codelib/README.md", "codelib/CATALOG.md", f"codelib/releases/{lib_ver}"] if lib_ver else []

        def sync_lib() -> str:
            """Copy in exactly the library modules the code imports; before every test run and review."""
            if not lib_ver:
                return ""
            notes = [codelib.sync_note(codelib.sync(alg_dir, lib_ver), f"algorithms/{pid}/")]
            if (alg_dir / "reduction").is_dir() and not reused:
                notes.append(codelib.sync_note(codelib.sync(alg_dir / "reduction", lib_ver),
                                               f"algorithms/{pid}/reduction/"))
            return "\n".join(n for n in notes if n)

        def lib_used() -> list[str]:
            """Library modules in this algorithm's own code (a reused reduction step brings its own)."""
            if not lib_ver:
                return []
            names = set(codelib.modules(alg_dir))
            if (alg_dir / "reduction").is_dir() and not reused:
                names |= set(codelib.modules(alg_dir / "reduction"))
            return sorted(names)

        ts = Toolset(read_roots=["docs", "literature"] + refs + [f"algorithms/{x}" for x in parents] + extra_read
                     + lib_read, write_roots=[f"algorithms/{pid}"], alg_dir=alg_dir, allow_tests=True,
                     read_only={f"algorithms/{pid}/reduction": f"the reduction step reused unchanged from {reused}"}
                     if reused else None, reserved_names=codelib.RESERVED, before_tests=sync_lib)

        def save_progress(stage: str, **extra) -> None:
            prog_file.parent.mkdir(parents=True, exist_ok=True)
            tmp = prog_file.with_suffix(".tmp")
            tmp.write_text(json.dumps(dict(stage=stage, round=rnd, max_rounds=max_rounds, perf=perf,
                                           perf_note=perf_note, before=before, library=lib_ver, **extra), indent=1))
            tmp.replace(prog_file)

        def write_review() -> None:
            (alg_dir / "REVIEW.md").write_text(
                f"# Review of {pid} (round {rnd + 1})\n\nVerdict: **{review['verdict']}**; test run "
                f"{'completed' if toy_ok else 'FAILED'}\n\n## Code reviewer\n\n{review['summary']}\n\n"
                + "\n".join(f"- [{k.split('_')[0]}] {i}" for k in ("integrity_issues", "fidelity_issues",
                                                                   "correctness_issues") for i in review.get(k, []))
                + f"\n\n## Numerical analyst\n\n{num.get('summary', '')}\n\n"
                + "\n".join(f"- [numerical] {i}" for i in review.get("numerical_issues", []))
                + perf_note + "\n")

        def optimise() -> None:                          # the performance engineer's changes; reviewed code kept aside
            nonlocal before, rnd, max_rounds
            shutil.rmtree(backup, ignore_errors=True)
            shutil.copytree(alg_dir, backup, ignore=shutil.ignore_patterns("__pycache__"))
            if before is None:
                before = toy_fingerprint(alg_dir)
            save_progress("optimising")
            self.llm.agent("implement", self.system, prompts.optimise_prompt(pid, perf), ts,
                           self.c["implement_max_turns"] // 2, tag=f"{self.tag('optimise')}:{pid}")
            rnd += 1
            max_rounds = max(max_rounds, rnd + 1)         # the optimised code gets one repair round
            save_progress("written")

        redo_optimise = False
        if prog is None:
            shutil.rmtree(backup, ignore_errors=True)
        else:
            rnd, max_rounds = prog["round"], prog["max_rounds"]
            perf, perf_note, before = prog.get("perf"), prog.get("perf_note", ""), prog.get("before")
            if prog["stage"] == "reviewed" and (not prog["passed"] or prog["code_sha"] == _code_sha(alg_dir)):
                reviewed = prog                          # (code changed after a passing review: review it again)
            elif prog["stage"] == "optimising" and backup.is_dir():
                shutil.rmtree(alg_dir)                   # drop the half-done optimisation; redo it on the reviewed code
                shutil.copytree(backup, alg_dir)
                redo_optimise = True
            log(f"implement {pid}: continuing from saved progress (stage '{prog['stage']}', round {rnd + 1})")
        try:
            if prog is None:
                # files already here are from an attempt that was stopped before its first review
                again = (alg_dir / "algorithm.py").exists() or (alg_dir / "IMPLEMENTATION_NOTES.md").exists()
                self.llm.agent("implement", self.system,
                               prompts.implement_prompt(pid, parents, (red_mode, red_src), resumed=again,
                                                        library=lib_ver), ts,
                               self.c["implement_max_turns"], tag=f"{self.tag('implement')}:{pid}")
                save_progress("written")
            elif redo_optimise:
                optimise()
            while True:
                fix_started = False
                if reviewed is not None:                 # continue after the saved review round
                    review, num = reviewed["review"], reviewed["num"]
                    toy_ok, toy_report, passed = reviewed["toy_ok"], reviewed["toy_report"], reviewed["passed"]
                    fix_started = reviewed["code_sha"] != _code_sha(alg_dir)
                    spec, files = read(alg_dir / "SPEC.md", 60000), self._alg_files(alg_dir, reused, lib_ver)
                    reviewed = None
                else:
                    if reused:
                        self._vendor_reduction(reused, alg_dir)      # read-only for the agent; checked anyway
                    sync_lib()
                    if not (alg_dir / "algorithm.py").exists():
                        toy_ok, toy_report = False, "algorithm.py was never written"
                    else:
                        self._fix_manifest(alg_dir, p, reused, lib_ver)
                        toy_report, toy_ok = run_toy(alg_dir)
                    if before is not None:               # first test after the optimisation pass
                        after = toy_fingerprint(alg_dir)
                        if after is None or len(after) != len(before):
                            change = "could not be compared (the test run failed or changed shape)"
                        else:
                            d = max((abs(x - y) for x, y in zip(before, after) if x == x and y == y), default=0.0)
                            change = f"largest change of any reported number: {d:.3g} (m/s for RVs)"
                        toy_report += ("\n\nHARNESS CHECK after the performance optimisation pass, same test data "
                                       f"before and after: {change}. An optimisation must change results by "
                                       "rounding only.")
                        before = None
                    spec, files = read(alg_dir / "SPEC.md", 60000), self._alg_files(alg_dir, reused, lib_ver)
                    uses_lib = bool(lib_used())
                    # code reviewer and numerical analyst, independently; one batch (half price) or live
                    reqs = {"review": {"role": "review", "system": self.system, "schema": prompts.REVIEW_SCHEMA,
                                       "user": prompts.review_prompt(pid, spec, files, toy_report, uses_lib),
                                       "tag": f"{self.tag('review')}:{pid}#{rnd}"}}
                    if use_num:
                        reqs["numerics"] = {"role": "numerics", "system": self.system, "schema": prompts.NUMERICS_SCHEMA,
                                            "user": prompts.numerics_prompt(pid, spec, files, toy_report, uses_lib),
                                            "tag": f"{self.tag('numerics')}:{pid}#{rnd}"}
                    got = self.llm.call_set(reqs, f"{self.tag('reviews')}:{pid}#{rnd}", batch=batch_rev)
                    review = got["review"]
                    num = got.get("numerics") or {"verdict": "pass", "numerical_issues": [], "summary": "not run"}
                    review["numerical_issues"] = num.get("numerical_issues", [])
                    if num["verdict"] == "fix" and review["verdict"] == "pass":
                        review["verdict"] = "fix"
                    passed = review["verdict"] == "pass" and toy_ok
                    write_review()
                    save_progress("reviewed", passed=passed, review=review, num=num, toy_ok=toy_ok,
                                  toy_report=toy_report, code_sha=_code_sha(alg_dir))
                if passed and use_perf and perf is None:
                    perf = self.llm.call_set({"performance": {
                        "role": "performance", "system": self.system, "schema": prompts.PERFORMANCE_SCHEMA,
                        "user": prompts.performance_prompt(pid, spec, files, toy_report, bool(lib_used())),
                        "tag": f"{self.tag('performance')}:{pid}"}}, f"{self.tag('performance')}:{pid}",
                        batch=batch_rev)["performance"]
                    # The optimisation pass (an implementer pass and a fresh review) costs API money: run it only
                    # when the engineer's estimate of the cluster time at stake reaches the threshold.
                    est = _finite(perf.get("estimated_core_hours_screen"))
                    need = float(self.c.get("optimise_min_core_hours", 0) or 0)
                    wants = perf["verdict"] == "optimise" and bool(perf.get("changes"))
                    run_pass = wants and est is not None and est >= need
                    perf_note = (f"\n\n## Performance engineer\n\nVerdict: **{perf['verdict']}**. {perf.get('summary', '')}\n\n"
                                 f"- recommended resources: {perf.get('recommended_resources')}\n"
                                 f"- estimated CPU time of a screen evaluation: {perf.get('estimated_core_hours_screen')} core-hours\n"
                                 + "\n".join(f"- [performance] {c}" for c in perf.get("changes", [])))
                    if wants and not run_pass:
                        perf_note += ("\n\nThe optimisation pass was not run: the estimated CPU time of a screen "
                                      f"evaluation ({'not given' if est is None else f'{est:g} core-hours'}) is below "
                                      f"the threshold of {need:g} core-hours (`cycle.optimise_min_core_hours`), so the "
                                      "cluster time it could save does not justify the cost of the pass and of a "
                                      "second review.")
                    applied = self._apply_resources(alg_dir, perf.get("recommended_resources"))
                    if applied:
                        perf_note += f"\n\nResource request in `algorithm.yaml` set to the engineer's recommendation: {applied}."
                    write_review()
                    if run_pass:
                        optimise()
                        continue
                    save_progress("reviewed", passed=passed, review=review, num=num, toy_ok=toy_ok,
                                  toy_report=toy_report, code_sha=_code_sha(alg_dir))
                if passed or review["verdict"] == "reject" or rnd >= max_rounds:
                    break
                if not toy_ok:
                    review.setdefault("correctness_issues", []).append(
                        "The test run does not complete. Report:\n" + toy_report[-3000:])
                self.llm.agent("implement", self.system, prompts.fix_prompt(pid, review, resumed=fix_started), ts,
                               self.c["implement_max_turns"] // 2, tag=f"{self.tag('fix')}:{pid}#{rnd}")
                rnd += 1
                save_progress("written")
        except Refused as e:
            review = {"verdict": "reject", "summary": f"model declined: {e}"}
        except (BudgetExceeded, anthropic.AuthenticationError, anthropic.PermissionDeniedError):
            raise
        except Exception as e:                      # one broken implementation must not stop the cycle
            if transient(e):                        # but an API outage must not reject it: the work is saved,
                raise                               # and `loop` resumes it once the API answers again
            log(f"implement {pid}: {type(e).__name__}: {e}")
            review = {"verdict": "reject", "summary": f"orchestrator error: {type(e).__name__}: {e}"}
        if backup.exists() and not (review.get("verdict") == "pass" and toy_ok):
            # the optimised code did not pass review again: evaluate the reviewed, slower code
            shutil.rmtree(alg_dir)
            shutil.copytree(backup, alg_dir)
            with open(alg_dir / "REVIEW.md", "a") as fh:
                fh.write("\n## Optimisation withdrawn\n\nThe code changed in the performance pass did not "
                         "pass review again, so the reviewed code from before that pass was restored and "
                         "is the one evaluated.\n")
            review, toy_ok = {"verdict": "pass", "summary": "restored pre-optimisation code"}, True
            log(f"implement {pid}: optimisation withdrawn, reviewed code restored")
        shutil.rmtree(backup, ignore_errors=True)
        if review.get("verdict") == "pass" and toy_ok:
            promote.enqueue(pid, "screen")
            status = "queued:screen"
        else:
            status = "implementation_failed"
        with _reg_lock:
            p["status"] = status
            if lib_ver:
                p["library"], p["library_modules"] = lib_ver, lib_used()
        self.save()
        prog_file.unlink(missing_ok=True)
        return status

    @staticmethod
    def _fix_manifest(alg_dir: Path, p: dict, reused: str | None = None, library: str | None = None) -> None:
        """Make sure algorithm.yaml exists, parses and carries the registry's family id (and, for the
        humans, where a reduction step comes from and which code-library release the code uses)."""
        mf = alg_dir / "algorithm.yaml"
        try:
            man = yaml.safe_load(mf.read_text()) if mf.exists() else {}
        except yaml.YAMLError:
            man = {}
        man = man if isinstance(man, dict) else {}
        man.setdefault("name", p.get("title", alg_dir.name))
        man["family"] = p.get("family")
        man.setdefault("resources", {})
        if (alg_dir / "reduction" / "reduce.py").is_file():
            man["reduction"] = f"reuse {reused}" if reused else "own"
        else:
            man.pop("reduction", None)
        own_lib = codelib.modules(alg_dir) or (not reused and codelib.modules(alg_dir / "reduction"))
        if library and own_lib:
            man["library"] = f"code library release {library}"
        else:
            man.pop("library", None)
        mf.write_text(yaml.safe_dump(man, sort_keys=False))

    def implement(self) -> None:
        todo, waiting = [], []
        for pid, p in self.reg["proposals"].items():      # includes earlier cycles' specs that were waiting
            if not p.get("selected") or p.get("status") not in ("selected", "waiting_for_environment"):
                continue
            miss = self._missing_requirements(p)
            if miss:
                p["status"] = "waiting_for_environment"
                waiting.append((pid, miss))
            else:
                p["status"] = "selected"
                todo.append(pid)
        d = WORKSPACE / "environment_requests"
        d.mkdir(exist_ok=True)
        L = ["# Environment requests (for the human who maintains the cluster environment)", "",
             "_Generated each cycle. A specification listed here is selected but NOT implemented until what "
             "it needs is available: install it in the cluster environment (and the sandbox container, and "
             "the orchestrator host for the toy self-test), then add the import name to "
             "`audit.allowed_imports`, or the language to `audit.native.languages`, in `config/harness.yaml`. "
             "It is then implemented in the next cycle automatically._", ""]
        L += [f"- `{pid}` ({self.reg['proposals'][pid].get('title', '')[:70]}) needs: **{', '.join(m)}**"
              for pid, m in waiting] or ["Nothing is waiting."]
        (d / "PENDING.md").write_text("\n".join(L) + "\n")
        self.save()
        if waiting:
            log(f"implement: {len(waiting)} specification(s) waiting for environment: "
                + ", ".join(f"{pid} [{', '.join(m)}]" for pid, m in waiting))
        if not todo:
            return
        with ThreadPoolExecutor(self.cfg["api"]["max_concurrency"]) as ex:
            results = list(ex.map(self._implement_one, todo))
        log("implement: " + ", ".join(f"{k}={v}" for k, v in Counter(results).items()))

    # ---- the code library (swarm/codelib.py) ----------------------------------------------------
    def _lib_eligible(self) -> list[str]:
        """Algorithms of this swarm whose implementation passed review (queued or evaluated, not crashed on
        the cluster, not moved away), oldest first. Hand-written baselines and canaries are not harvested.
        Evaluation results play no part: the library is chosen for reuse, not for scores."""
        out = []
        for pid, p in self.reg["proposals"].items():
            st = str(p.get("status") or "")
            if (pid.startswith(("baseline_", "canary_")) or p.get("moved_to")
                    or not st.startswith(("queued:", "evaluated:"))
                    or not (WORKSPACE / "algorithms" / pid / "algorithm.py").is_file()):
                continue
            out.append(pid)
        return sorted(out, key=lambda x: (self.reg["proposals"][x].get("cycle") or 0, x))

    def _library_reviews(self, base: str | None, checks: str, rnd: int, subject: str) -> dict:
        """Code reviewer and numerical analyst on the changes to the library (one batch, or live)."""
        material = codelib.review_material(base, codelib.DEV)
        mk = lambda kind, user: {"role": "codelib_review", "system": self.system, "user": user,
                                 "schema": prompts.CODELIB_REVIEW_SCHEMA, "tag": f"{self.tag(kind)}:{subject}#{rnd}"}
        got = self.llm.call_set({"review": mk("codelib_review", prompts.codelib_review_prompt(material, checks)),
                                 "numerics": mk("codelib_numerics", prompts.codelib_numerics_prompt(material, checks))},
                                f"{self.tag('codelib_reviews')}:{subject}#{rnd}",
                                batch=bool(self.cfg["api"].get("batch_reviews", True)))
        r, n = got["review"], got["numerics"]
        verdict = ("reject" if r["verdict"] == "reject" else
                   "pass" if r["verdict"] == "pass" and n["verdict"] == "pass" else "fix")
        return {"verdict": verdict, "summary": f"Code reviewer: {r.get('summary', '')}\n\nNumerical analyst: "
                f"{n.get('summary', '')}", "issues": [f"[code reviewer] {i}" for i in r.get("issues", [])]
                + [f"[numerical analyst] {i}" for i in n.get("issues", [])], "review": r, "numerics": n}

    def _library_review_md(self, v: dict, rnd: int, note: str = "") -> str:
        L = [f"# Review of the code library changes (cycle {self.n}, round {rnd + 1})", ""] + ([note, ""] if note else [])
        L += [f"Verdict: **{v['verdict']}**", "", "## Automatic checks", "", "```", v.get("checks", "").strip(), "```", ""]
        if "review" not in v:
            L += ["Not reviewed: the automatic checks failed.", ""]
        for key, who in (("review", "Code reviewer"), ("numerics", "Numerical analyst")):
            if key in v:
                L += [f"## {who}", "", f"Verdict: {v[key]['verdict']}. {v[key].get('summary', '')}", ""]
                L += [f"- {i}" for i in v[key].get("issues", [])] + [""]
        return "\n".join(L)

    def _attempt_to_continue(self, state: dict, lc: dict) -> dict | None:
        """The version of the library that an earlier run set aside, if this run should continue it instead of
        starting afresh: its reviewers asked for changes (`fix`, not a rejection), or an error broke that run off
        (`broken_off`), so that it was never reviewed; no release came out since, and it has been continued fewer
        than `codelib.continue_attempts` times. Of several, the earliest: once it is released, the implementations
        of the later ones are harvested afresh on top of it.
        -> {attempt, cycle, count, algorithms, review, broken_off} or None."""
        runs, limit = state.get("log") or [], int(lc["continue_attempts"])
        if limit <= 0:
            return None
        released = [i for i, r in enumerate(runs) if r.get("outcome", "").startswith("released")]
        continued = {r.get("continued") for r in runs}
        for run in runs[released[-1] + 1 if released else 0:]:
            att, verdict = run.get("attempt"), run.get("verdict")
            if att is None:          # a run logged before 2026-12-03 left only its outcome line
                m = re.search(r"did not pass review \((\w+), round \d+\); kept in (\S+)$", run.get("outcome", ""))
                att, verdict = (m.group(2), m.group(1)) if m else (None, None)
            count = int(run.get("continuations", 0))
            broken = verdict is None and "orchestrator error" in run.get("outcome", "")
            if (att is None or att in continued or not (verdict == "fix" or broken) or count >= limit
                    or run.get("base", codelib.latest()) != codelib.latest()
                    or not (WORKSPACE / att / "REVIEW.md").is_file()):
                continue
            algs = run.get("algorithms")
            if algs is None:         # as that run chose them: what had passed review by its cycle
                algs = [x for x in self._lib_eligible() if x not in set(state["considered"])
                        and (self.reg["proposals"][x].get("cycle") or 0) <= run["cycle"]][-int(lc["max_algorithms"]):]
            return {"attempt": att, "cycle": run["cycle"], "count": count + 1, "algorithms": algs, "broken_off": broken,
                    "review": read(WORKSPACE / att / "REVIEW.md", 60000)}
        return None

    def toolsmith(self) -> None:
        """The next release of the code library, built from the implementations that passed review since
        the last one: the toolsmith (an engineer-tier agent) -> automatic checks (audit, documentation,
        stability, tests) -> code reviewer and numerical analyst -> up to `codelib.fix_rounds` repair rounds
        -> release. A version that still fails is set aside in codelib/attempts/; the next run continues it
        with a repair round against its last review (`_attempt_to_continue`), for the implementations it was
        built from only. Resumes from its last completed step. A failure here never stops the cycle."""
        lc = self.cfg.get("codelib") or {}
        if not lc.get("enabled"):
            return
        codelib.write_docs(self.reg)
        state = self.reg.setdefault("codelib", {"considered": [], "releases": []})
        prog_file = STATE / "codelib_progress.json"
        try:
            prog = json.loads(prog_file.read_text()) if prog_file.exists() else None
        except (OSError, ValueError):
            prog = None
        if prog is not None and (prog.get("cycle") != self.n
                                 or (prog.get("stage") != "released" and not codelib.DEV.is_dir())):
            prog = None
        resumed = prog is not None

        def save(**kw) -> None:
            prog.update(kw)
            prog_file.parent.mkdir(parents=True, exist_ok=True)
            tmp = prog_file.with_suffix(".tmp")
            tmp.write_text(json.dumps(prog, indent=1))
            tmp.replace(prog_file)

        att = self._attempt_to_continue(state, lc) if prog is None else None
        if att:
            # never reviewed: the checks and the reviews come first; else a repair round against its last review
            prog = {"cycle": self.n, "stage": "written" if att["broken_off"] else "fixing", "round": 0,
                    "new": att["algorithms"], "base": codelib.latest(),
                    "continues": {k: att[k] for k in ("attempt", "cycle", "count", "review")}}
            codelib.prepare_dev(prog["base"], attempt=WORKSPACE / att["attempt"])
            save()
            newer = [x for x in self._lib_eligible() if x not in set(state["considered"]) | set(prog["new"])]
            how = "which an error broke off, with its checks and reviews" if att["broken_off"] else "from its last review"
            log(f"toolsmith: continuing the version set aside in cycle {att['cycle']} ({att['attempt']}), {how}"
                + (f"; {len(newer)} newer implementation(s) wait for the next run" if newer else ""))
        elif prog is None:
            new = [x for x in self._lib_eligible() if x not in set(state["considered"])]
            new = new[-int(lc.get("max_algorithms", 16)):]
            if len(new) < int(lc.get("min_new_algorithms", 2)):
                log(f"toolsmith: {len(new)} new implementation(s) since the last release; the library waits for "
                    f"{lc.get('min_new_algorithms', 2)}")
                return
            prog = {"cycle": self.n, "stage": "started", "round": 0, "new": new, "base": codelib.latest()}
            codelib.prepare_dev(prog["base"])
            save()
        else:
            log(f"toolsmith: continuing from saved progress (stage '{prog['stage']}', round {prog['round'] + 1})")
        new, base, att = prog["new"], prog["base"], prog.get("continues")
        subject = f"library_{Path(att['attempt']).name}" if att else "library"   # names this run in the ledger
        note = f"Continues the version set aside in cycle {att['cycle']} (`{att['attempt']}/`)." if att else ""
        readable = sorted(set(self._lib_eligible()) | set(new))
        ts = Toolset(read_roots=["docs", "literature", "codelib/README.md", "codelib/CATALOG.md", "codelib/releases"]
                     + [f"algorithms/{x}" for x in readable], write_roots=["codelib/dev"], library_tests=codelib.DEV)
        turns, max_rounds = int(lc.get("max_turns", 60)), int(lc.get("fix_rounds", 2))
        fix_resumed = resumed and prog["stage"] == "fixing"
        outcome, kept, verdict = "", None, None
        try:
            if prog["stage"] == "started":
                titles = {x: self.reg["proposals"].get(x, {}).get("title", "") for x in new}
                inv = codelib.inventory([WORKSPACE / "algorithms" / x for x in new], titles)
                self.llm.agent("toolsmith", self.system, prompts.toolsmith_prompt(new, inv, base, resumed=resumed),
                               ts, turns, tag=f"{self.tag('toolsmith')}:library")
                save(stage="written")
            while True:
                rnd = prog["round"]
                if prog["stage"] == "fixing":
                    if att and prog.get("verdict") is None:      # a set-aside version: its last review, as written
                        user = prompts.toolsmith_attempt_prompt(att["review"], att["cycle"], fix_resumed)
                    else:
                        user = prompts.toolsmith_fix_prompt(prog["verdict"], fix_resumed)
                    self.llm.agent("toolsmith", self.system, user, ts, max(10, turns // 2),
                                   tag=f"{self.tag('toolsmith_fix')}:{subject}#{rnd}")
                    fix_resumed = False
                    save(stage="written", round=rnd + 1)
                    continue
                if prog["stage"] == "written":
                    ch = codelib.changes(base, codelib.DEV)
                    if not (ch["new"] or ch["changed"]):
                        outcome = "nothing worth adding this time"
                        state["considered"] = sorted(set(state["considered"]) | set(new))
                        shutil.rmtree(codelib.DEV, ignore_errors=True)
                        break
                    checks, ok = codelib.check(codelib.DEV, base=base, timeout_s=int(lc.get("test_timeout_s", 600)))
                    if ok:
                        v = self._library_reviews(base, checks, rnd, subject)
                    else:                                # not worth a review: straight back to the toolsmith
                        v = {"verdict": "fix", "summary": "The automatic checks failed, so the changes were not "
                             "reviewed.", "issues": ["Automatic checks (audit, documentation, stability, tests):\n"
                                                     + checks[-8000:]]}
                    v["checks"] = checks
                    (codelib.DEV / "REVIEW.md").write_text(self._library_review_md(v, rnd, note))
                    save(stage="reviewed", verdict=v)
                    continue
                if prog["stage"] == "released":
                    ver = prog["version"]
                    state["considered"] = sorted(set(state["considered"]) | set(new))
                    if not any(r.get("version") == ver for r in state["releases"]):
                        state["releases"].append({"version": ver, "cycle": self.n, "harvested_from": new})
                    shutil.rmtree(codelib.DEV, ignore_errors=True)
                    outcome = f"released {ver}: {', '.join(codelib.modules(codelib.RELEASES / ver))}"
                    break
                v = prog["verdict"]                      # stage 'reviewed'
                if v["verdict"] == "pass":
                    (codelib.DEV / "REVIEW.md").unlink(missing_ok=True)
                    last = codelib.latest()              # released already, just before a stop?
                    m = codelib.manifest(last) if last else {}
                    if last and (m.get("cycle"), m.get("base"), m.get("algorithms_considered")) == (self.n, base, new):
                        ver = last
                    else:
                        ver = codelib.release(self.n, base, self._library_review_md(v, rnd, note), new)
                    save(stage="released", version=ver)
                    continue
                if v["verdict"] == "reject" or rnd >= max_rounds:
                    kept, verdict = codelib.keep_attempt(self.n, self._library_review_md(v, rnd, note)), v["verdict"]
                    outcome = (f"no release: the changes did not pass review ({v['verdict']}, round {rnd + 1}); kept "
                               f"in {kept.relative_to(WORKSPACE)}")
                    break
                save(stage="fixing")
        except Refused as e:
            outcome = f"no release: model declined ({e})"
        except (BudgetExceeded, anthropic.AuthenticationError, anthropic.PermissionDeniedError):
            raise
        except Exception as e:                          # the library must never stop the cycle
            if transient(e):                            # an API outage does: the run resumes from its progress file
                raise
            outcome = f"no release: orchestrator error {type(e).__name__}: {e}"
        if outcome.startswith("no release") and codelib.DEV.is_dir():
            kept = codelib.keep_attempt(self.n, f"# Not released (cycle {self.n})\n\n{outcome}\n")
        entry = {"cycle": self.n, "outcome": outcome, "base": base, "algorithms": new}   # read by _attempt_to_continue
        if kept:
            entry.update(attempt=str(kept.relative_to(WORKSPACE)), verdict=verdict)
        if att:
            entry.update(continued=att["attempt"], continuations=att["count"])
        state.setdefault("log", []).append(entry)
        self.save()
        codelib.write_docs(self.reg)
        prog_file.unlink(missing_ok=True)
        log(f"toolsmith: {outcome}")

    def crosspollinate(self) -> None:
        if self.n <= self.c["independence_cycles"] or self.n % self.c["crosspollinate_every"] != 0:
            return
        stats = registry.family_stats(self.reg)
        tops = [(f, s["best_alg"]) for f, s in stats.items() if s["best_alg"]]
        if len(tops) < 2:
            return
        parts = []
        for f, pid in tops:
            p = self.reg["proposals"][pid]
            b = registry.best_result(p)
            pms = sorted((WORKSPACE / "postmortems").glob(f"{pid}__*.md"))
            parts.append(f"### Family {f} ({self.reg['families'][f]['name']}): {pid} \"{p['title']}\"\n"
                         f"{result_line(pid, b['stage'], b)}\n\nSpecification (start):\n{spec_text(pid, self.reg)[:5000]}"
                         f"\n\nPost-mortem:\n{read(pms[-1], 10000) if pms else '(none yet)'}")
        sems = sorted((WORKSPACE / "seminars").glob("*.md"))[-2:]
        parts += [read(s).split("<details>")[0] for s in sems]
        ids = sorted(self.slots)
        k = max(1, round(self.c["informed_fraction"] * len(ids)))
        text = self.llm.call("crosspollinate", self.system,
                             prompts.crosspollinate_prompt("\n\n".join(parts)[:160000], k), tag=self.tag("crosspollinate"))
        briefs = [b.strip() for b in text.split("=====") if b.strip()]
        d = WORKSPACE / "crosspollination"
        d.mkdir(exist_ok=True)
        targets = [ids[((self.n + 1) * k + j + 1) % len(ids)] for j in range(len(briefs))]
        self.reg["assignments"] = {}
        for j, (b, sid) in enumerate(zip(briefs, targets), 1):
            path = d / f"c{self.n:03d}_brief_{j}.md"
            path.write_text(f"# Cross-pollination brief {j} (cycle {self.n}, addressed to {sid})\n\n{b}\n")
            self.reg["assignments"][sid] = {"cycle": self.n + 1, "path": str(path.relative_to(WORKSPACE))}
        self.save()
        log(f"crosspollinate: {len(briefs)} brief(s)")

    def digest(self) -> None:
        self.sync_results()                                  # first: the digest reports every result that is in
        dest = WORKSPACE / "digests" / f"c{self.n:03d}_DIGEST.md"
        spent = self.llm.ledger.spent(self.n)
        stats = registry.family_stats(self.reg)
        success = read(STATE / "success.json") or "{}"
        rows = [f"- {pid} | {p.get('kind')} | slot {p.get('slot')} | family {p.get('family')} | {p.get('title')} "
                f"| status {p.get('status')} | spec: proposals/c{self.n:03d}/{pid}/SPEC.md"
                for pid, p in sorted(self.reg["proposals"].items()) if p["cycle"] == self.n]
        newres = [result_line(pid, s, r) for pid, p in sorted(self.reg["proposals"].items())
                  for s, r in (p.get("results") or {}).items()]
        reqs = sorted((WORKSPACE / "diagnostic_requests").glob(f"c{self.n:03d}_*.md"))
        lib_runs = [x["outcome"] for x in (self.reg.get("codelib") or {}).get("log", []) if x.get("cycle") == self.n]
        facts = "\n".join([
            f"code library (workspace/codelib/CATALOG.md): latest release {codelib.latest() or 'none'}; this cycle: "
            + ("; ".join(lib_runs) or "no toolsmith run"),
            f"cycle: {self.n}", f"date: {time.strftime('%Y-%m-%d')}",
            f"spending USD: this cycle {spent['cycle']:.2f}, this month {spent['month']:.2f}, total {spent['total']:.2f}"
            f" (limits: {self.cfg['budget']})",
            f"goal status (from harness): {success}",
            "proposals this cycle:", *rows,
            "all evaluation results so far:", *(newres or ["(none yet)"]),
            "family portfolio (proposed/selected/evaluated/passed gate/best effective rms):",
            *[f"- {f} {self.reg['families'][f]['name']}: {s['proposed']}/{s['selected']}/{s['evaluated']}/"
              f"{s['gate_pass']}/{fmt(s['best_eff'])}" for f, s in stats.items()],
            "redirects for next cycle: " + json.dumps(self.reg.get("redirects", {})),
            "requests to humans: " + (", ".join(str(r.relative_to(WORKSPACE)) for r in reqs) or "none"),
            f"selection document: selected/c{self.n:03d}_SELECTION.md",
            f"pending evaluation tickets: {ticket_count('eval_queue', 'queued')}, "
            f"{ticket_count('eval_submitted', 'running')}",
        ])
        try:
            text = self.llm.call("digest", "You write concise, accurate status reports for scientists.",
                                 prompts.digest_prompt(facts), tag=self.tag("digest"))
        except (Refused, ValueError):
            text = "```\n" + facts + "\n```"
        dest.parent.mkdir(exist_ok=True)
        dest.write_text(f"# Digest, cycle {self.n}\n\n{text}\n")
        log(f"digest: {dest.relative_to(ROOT)}")

    def submit(self) -> None:
        cmd = (self.c.get("submit_command") or "").strip()
        if not cmd:
            log("submit: no submit_command configured -- run bin/submit_eval.sh on a node with sbatch")
            return
        pr = subprocess.run(cmd, shell=True, cwd=str(ROOT), capture_output=True, text=True)
        log("submit:", (pr.stdout + pr.stderr).strip()[-800:])

    # ------------------------------------------------------------------------------ driver
    def run(self, only: str | None = None) -> None:
        log(f"=== cycle {self.n} ===  spent so far: ${self.llm.ledger.spent(self.n)['total']:.2f}")
        for ph in PHASES:
            if only and ph != only:
                continue
            if not only and ph in self.st["done"]:
                continue
            log(f"--- phase {ph}")
            getattr(self, ph)()
            if not only:
                self.st["done"].append(ph)
                save_state(self.st)
        if not only:
            self.st.update(cycle=self.n + 1, done=[], last_finished=time.time())
            self.st.pop("idle_since", None)
            save_state(self.st)
            log(f"=== cycle {self.n} complete ===")


# ================================================================================================
def pending_tickets(stages=None) -> list[str]:
    """Evaluations queued or running on the cluster, as 'alg/stage' strings."""
    out = []
    for d in ("eval_queue", "eval_submitted"):
        for p in (STATE / d).glob("*.json"):
            try:
                t = json.loads(p.read_text())
            except (OSError, json.JSONDecodeError):               # ticket being moved right now
                continue
            if stages is None or t.get("stage") in stages:
                out.append(f"{t.get('alg_id')}/{t.get('stage')}")
    return sorted(out)


def ticket_count(where: str, word: str) -> str:
    """The tickets in state/<where> (eval_queue or eval_submitted), for the digest: '12 queued (5 for the
    swarm's algorithms, 7 for the hand-written baselines and canaries)'. Those are evaluated as well, but
    are no cycle's proposals, so without the split the counts seem not to match."""
    ids = []
    for p in (STATE / where).glob("*.json"):
        try:
            ids.append(str(json.loads(p.read_text()).get("alg_id") or ""))
        except (OSError, json.JSONDecodeError):               # ticket being moved right now
            continue
    ref = sum(i.startswith(("baseline_", "canary_")) for i in ids)
    return f"{len(ids)} {word}" + (f" ({len(ids) - ref} for the swarm's algorithms, {ref} for the hand-written "
                                   "baselines and canaries)" if ref else "")


def hold_reason(cfg: dict, st: dict) -> str | None:
    """Why the next cycle must not start yet (None: start it). Purely mechanical: tickets and clocks."""
    c, now = cfg["cycle"], time.time()
    since = st.get("last_finished", 0)
    left = since + c.get("min_days_between_cycles", 0) * 86400 - now
    if left > 0:
        return f"next cycle in {left / 3600:.1f} h (min_days_between_cycles)"
    mode = c.get("wait_for_results", "all")
    if mode == "none":
        return None
    pend = pending_tickets(("screen",) if mode == "screen" else None)
    if now - since > c.get("max_days_waiting", 10) * 86400:
        if pend:
            log(f"max_days_waiting reached with {len(pend)} evaluation(s) still out; starting the next cycle anyway")
        return None
    if pend:
        if st.pop("idle_since", None) is not None:
            save_state(st)
        queued = len(list((STATE / "eval_queue").glob("*.json")))
        hint = (f" ({queued} not yet submitted: is bin/submit_eval.sh being run?)"
                if queued and not (c.get("submit_command") or "").strip() else "")
        note = watcher_note()
        return (f"waiting for {len(pend)} evaluation(s){hint}: " + ", ".join(pend[:6]) + (" ..." if len(pend) > 6 else "")
                + (f". Note: {note}" if note else ""))
    if mode == "all":                                             # a finished stage may still be promoted
        if "idle_since" not in st:
            st["idle_since"] = now
            save_state(st)
        settle = c.get("settle_minutes", 45) * 60 - (now - st["idle_since"])
        if settle > 0:
            return f"all evaluations reported; allowing {settle / 60:.0f} more min for promotions to be queued"
    return None


def heartbeat() -> dict | None:
    """The last round of bin/watch_evals.sh as it wrote it into state/watcher_heartbeat (time, epoch, host,
    rc, queued, submitted, every = its interval in minutes), plus its age in minutes; None if there is none."""
    try:
        hb = dict(kv.split("=", 1) for kv in WATCHER_HEARTBEAT.read_text().split() if "=" in kv)
        hb["age_min"] = (time.time() - float(hb["epoch"])) / 60
        return hb
    except (OSError, KeyError, ValueError):
        return None


def watcher_note() -> str:
    """A note for the log while evaluations are pending, when the watcher needs a human: its last round
    failed, or it has missed three rounds. Empty when it is fine or has never run in this swarm (tickets
    may be submitted by cron or cycle.submit_command instead)."""
    hb = heartbeat()
    if not hb:
        return ""
    where = f"on {hb.get('host', '?')}"
    if hb.get("rc", "0") != "0":
        return (f"bin/watch_evals.sh's last round failed (exit {hb['rc']}) {hb['age_min']:.0f} min ago {where}; "
                "it tries again every round. Its screen says why")
    try:
        every = float(hb.get("every", 5))
    except ValueError:
        every = 5.0
    if hb["age_min"] > max(15.0, 3 * every):
        return f"bin/watch_evals.sh last ran a round {hb['age_min'] / 60:.1f} h ago {where}: is it still running?"
    return ""


def init() -> None:
    for d in ("docs", "literature", "proposals", "selected", "algorithms", "results", "postmortems", "registry",
              "human_suggestions", "diagnostic_requests", "environment_requests", "digests", "agents", "crosspollination",
              "seminars", "codelib"):
        (WORKSPACE / d).mkdir(parents=True, exist_ok=True)
    readme = WORKSPACE / "human_suggestions" / "README.md"
    if not readme.exists():
        readme.write_text(
            "# Human suggestions\n\nDrop a Markdown file here to steer the collaboration.\n\n"
            "- `anything.md` -- shown to the moderators every cycle (they must respond in the selection "
            "document) and to a rotating third of the proposers.\n"
            "- `PRIORITY_anything.md` -- turned into a full specification and implemented in the next cycle, "
            "outside the normal quota.\n\nMove a file to `archive/` when it has served its purpose.\n")
    reg = registry.load()
    for src in sorted((ROOT / "baselines").iterdir()):
        dst = WORKSPACE / "algorithms" / src.name
        if not dst.exists():
            shutil.copytree(src, dst)
        if src.name not in reg["proposals"]:
            reg["proposals"][src.name] = {"cycle": 0, "slot": None, "kind": "reference", "family": None,
                                          "title": (src / "algorithm.py").read_text().split('"""')[1].split("\n")[0],
                                          "status": "queued:screen", "selected": True}
        if not (WORKSPACE / "results" / src.name).exists():
            promote.enqueue(src.name, "screen")
    registry.save(reg)
    codelib.write_docs(reg)
    if not STATE_FILE.exists():
        save_state(load_state())
    print("initialised. Reference algorithms queued for evaluation: run bin/submit_eval.sh on the cluster.")


def status() -> None:
    st, cfg = load_state(), load_cfg()
    from .llm import Ledger
    led = Ledger(STATE / "ledger.jsonl", cfg["pricing"], cfg["budget"])
    s = led.spent(st["cycle"])
    from .settings import LOCAL
    overlay = os.environ.get("RVSWARM_SWARM_OVERLAY")
    print("configuration: config/swarm.yaml" + (" + config/local_swarm.yaml" if LOCAL.exists() else "")
          + (f" + {overlay} (RVSWARM_SWARM_OVERLAY)" if overlay else ""))
    if PAUSE_FILE.exists():
        since = time.strftime("%Y-%m-%d %H:%M", time.localtime(PAUSE_FILE.stat().st_mtime))
        print(f"PAUSED: {PAUSE_FILE.relative_to(ROOT)} exists (since {since}); `loop` starts no cycle until it is removed")
    print(f"cycle {st['cycle']}; phases done: {st['done'] or 'none'}")
    print(f"spent: cycle ${s['cycle']:.2f} / month ${s['month']:.2f} / total ${s['total']:.2f}  limits {cfg['budget']}")
    print(f"tickets: {len(list((STATE / 'eval_queue').glob('*.json')))} queued, "
          f"{len(list((STATE / 'eval_submitted').glob('*.json')))} submitted")
    hb = heartbeat()
    print("evaluation watcher: " + (f"last round {hb['age_min']:.0f} min ago on {hb.get('host', '?')} (exit "
                                    f"{hb.get('rc', '?')}, every {hb.get('every', '?')} min)" if hb else
                                    f"no rounds recorded in {WATCHER_HEARTBEAT.relative_to(ROOT)}"))
    made = read(PROGRESS_DIR / "EXPORTED").strip()
    print("progress tables: " + (f"{PROGRESS_DIR.relative_to(ROOT)}/, exported {made}" if made else
                                 "not exported by `loop` yet"))
    print(read(STATE / "success.json"))
    lb = WORKSPACE / "registry" / "LEADERBOARD.md"
    print(read(lb, 6000))


IMPL_ROLES = ("implement", "review", "numerics", "performance")
LIB_ROLES = ("toolsmith", "codelib_review")


def _tag_parts(tag: str) -> tuple[str, str, str]:
    """'c001_fix:c001_P07#1#t3' -> ('fix', 'c001_P07', '1'): kind of job, its subject, round."""
    head, _, rest = tag.partition("#")
    phase, _, subject = head.partition(":")
    return phase.split("_", 1)[-1], subject, rest.split("#", 1)[0]


def _unit(r: dict) -> str:
    """One unit of work: one proposal, critique, revision, moderator ranking or literature build; for
    the implementation roles one algorithm (all its passes and rounds); for the toolsmith and the
    library's reviewers one library run (all its rounds: subject `library`, or `library_cNNN` for a run
    that continues the attempt cNNN). Turns of an agent and repeated attempts of a call carry '#...'
    suffixes and belong to the same unit."""
    return _tag_parts(r["tag"])[1] if r["role"] in IMPL_ROLES + LIB_ROLES else r["tag"].split("#", 1)[0]


def costs(ledger: str | Path | None = None) -> None:
    """Spending by kind of call, per implemented algorithm and in total, from state/ledger.jsonl or
    another ledger (an archived trial's): the numbers to scale the full run from."""
    path = Path(ledger) if ledger else STATE / "ledger.jsonl"
    rows = [json.loads(l) for l in read(path, 10**9).splitlines() if l.strip()]
    if not rows:
        print(f"no API calls recorded in {path}")
        return
    print(f"ledger: {path}")
    agg: dict = {}
    for r in rows:
        a = agg.setdefault((r["cycle"], r["role"], r["model"]), {"calls": 0, "units": set(), "in": 0, "out": 0,
                                                                 "cr": 0, "cw": 0, "ws": 0, "usd": 0.0})
        a["calls"] += 1
        a["units"].add(_unit(r))
        for k, f in (("in", "in"), ("out", "out"), ("cr", "cache_read"), ("cw", "cache_write"), ("ws", "web_searches")):
            a[k] += r.get(f, 0)
        a["usd"] += r["usd"]
    print("\nPer kind of call. A unit is one job: one proposal, critique, revision, moderator ranking or literature "
          "build;\nfor implement, review, numerics and performance it is one algorithm with all its passes and rounds; "
          "for toolsmith\nand codelib_review one library run with all its rounds. USD/unit is what to scale.")
    print(f"{'cycle':>5} {'role':<15} {'model':<19} {'calls':>6} {'units':>6} {'in kTok':>9} {'cache-rd kTok':>13} "
          f"{'cache-wr kTok':>13} {'out kTok':>9} {'searches':>8} {'USD':>9} {'USD/unit':>9}")
    for (cyc, role, model), a in sorted(agg.items(), key=lambda kv: (kv[0][0], -kv[1]["usd"])):
        n = len(a["units"])
        print(f"{cyc:>5} {role:<15} {model:<19} {a['calls']:>6} {n:>6} {a['in']/1e3:>9.1f} {a['cr']/1e3:>13.1f} "
              f"{a['cw']/1e3:>13.1f} {a['out']/1e3:>9.1f} {a['ws']:>8} {a['usd']:>9.2f} {a['usd']/n:>9.2f}")

    algs: dict = {}
    for r in rows:
        if r["role"] not in IMPL_ROLES:
            continue
        kind, pid, rnd = _tag_parts(r["tag"])
        a = algs.setdefault(pid, {"implement": 0.0, "fix": 0.0, "optimise": 0.0, "review": 0.0, "numerics": 0.0,
                                  "performance": 0.0, "turns": 0, "fixes": set(), "reviews": set()})
        if r["role"] == "implement":
            a[kind if kind in ("fix", "optimise") else "implement"] += r["usd"]
            a["turns"] += 1
            if kind == "fix":
                a["fixes"].add(rnd)
        else:
            a[r["role"]] += r["usd"]
            if r["role"] == "review":
                a["reviews"].add(rnd)
    if algs:
        reg_file = path.parent.parent / "workspace" / "registry" / "registry.json"
        reg = json.loads(reg_file.read_text()).get("proposals", {}) if reg_file.exists() else {}
        money = lambda x: f"{x:.2f}" if x else "-"
        print("\nPer implemented algorithm (USD). first pass, repairs (number of passes), optimisation pass: the "
              "implementer;\nreview (rounds), numerics, performance: the code reviewer, the numerical analyst and "
              "the performance engineer.")
        print(f"{'algorithm':<14} {'turns':>5} {'first pass':>10} {'repairs':>11} {'optimise':>8} {'review':>11} "
              f"{'numerics':>8} {'perform.':>8} {'total':>8}  outcome")
        totals = []
        for pid, a in sorted(algs.items()):
            tot = sum(a[k] for k in ("implement", "fix", "optimise", "review", "numerics", "performance"))
            totals.append(tot)
            print(f"{pid:<14} {a['turns']:>5} {money(a['implement']):>10} "
                  f"{money(a['fix']) + ' (' + str(len(a['fixes'])) + ')':>11} {money(a['optimise']):>8} "
                  f"{money(a['review']) + ' (' + str(len(a['reviews'])) + ')':>11} {money(a['numerics']):>8} "
                  f"{money(a['performance']):>8} {tot:>8.2f}  {(reg.get(pid) or {}).get('status', '')}")
        print(f"all-in cost of one implementation: mean {sum(totals) / len(totals):.2f} USD "
              f"(lowest {min(totals):.2f}, highest {max(totals):.2f}; {len(totals)} algorithms)")
    lib = [r for r in rows if r["role"] in LIB_ROLES]
    if lib:
        runs: dict = {}                                  # (cycle, run) -> USD, in the order the runs began
        for r in lib:
            key = (r["cycle"], _unit(r))
            runs[key] = runs.get(key, 0.0) + r["usd"]
        print(f"\ncode library: {sum(r['usd'] for r in lib):.2f} USD in {len(runs)} run(s) "
              f"(toolsmith {sum(r['usd'] for r in lib if r['role'] == 'toolsmith'):.2f}, its reviews "
              f"{sum(r['usd'] for r in lib if r['role'] == 'codelib_review'):.2f}): "
              + "; ".join(f"cycle {c}" + (f", continuing {s.split('_', 1)[1]}" if s != "library" else "") + f" {u:.2f}"
                          for (c, s), u in runs.items()))

    tok = lambda k: sum(r.get(k, 0) for r in rows) / 1e6
    usd = sum(r["usd"] for r in rows)
    print(f"\ntokens (millions): input {tok('in'):.2f}, cache read {tok('cache_read'):.2f}, cache write "
          f"{tok('cache_write'):.2f} (1-hour: {tok('cache_write_1h'):.2f}), output {tok('out'):.2f}; "
          f"web searches: {int(tok('web_searches') * 1e6)}")
    for cyc in sorted({r["cycle"] for r in rows}):
        rc = [r for r in rows if r["cycle"] == cyc]
        print(f"cycle {cyc}: {sum(r['usd'] for r in rc):.2f} USD in {len(rc)} calls, first {rc[0]['t']}, last {rc[-1]['t']}")
    print(f"total: {usd:.2f} USD in {len(rows)} calls, {sum(r['usd'] for r in rows if r.get('batch')):.2f} USD of it "
          "through the Batches API at half price\n(a local estimate from the prices in config/swarm.yaml; the Console "
          "usage page is authoritative)")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["init", "run", "loop", "status", "costs", "timing", "move", "import", "archive",
                                    "reevaluate", "withdraw", "codelib"])
    ap.add_argument("target", nargs="?", help="import: the bundle directory written by `move`; "
                                              "archive: a name for the copy in trials/; "
                                              "reevaluate: a name for the old results in state/archive/; "
                                              "withdraw: the algorithm")
    ap.add_argument("--reason", help="withdraw: which rule the algorithm breaks; its proposer reads this")
    ap.add_argument("--only", choices=PHASES)
    ap.add_argument("--slow-minutes", type=float, help="timing: split proposers and families at this many minutes per run")
    ap.add_argument("--to", help="move: the destination swarm directory")
    ap.add_argument("--slot", action="append", default=[], help="move: a proposer to move (repeatable)")
    ap.add_argument("--family", action="append", default=[], help="move: a family whose proposals move (repeatable)")
    ap.add_argument("--alg", action="append", default=[], help="move: a single proposal / algorithm id (repeatable)")
    ap.add_argument("--copy", action="store_true", help="move: copy instead (nothing changes in this swarm)")
    ap.add_argument("--reevaluate", choices=["passed", "all", "none"], default="passed",
                    help="move: which moved algorithms the destination evaluates again (default: those that passed "
                         "the gate here or were not evaluated yet)")
    ap.add_argument("--apply", action="store_true", help="move: do it (without this: a dry run)")
    ap.add_argument("--name", help="move: name of this swarm if config/local.env has none")
    ap.add_argument("--ledger", help="costs: read this ledger instead of state/ledger.jsonl, "
                                     "e.g. trials/NAME/state/ledger.jsonl")
    ap.add_argument("--reset", action="store_true",
                    help="archive: afterwards empty state/ and workspace/ and run init (the next run is cycle 1)")
    ap.add_argument("--keep-literature", action="store_true",
                    help="archive --reset: keep workspace/literature, so cycle 1 skips the literature build")
    ap.add_argument("--check", metavar="VERSION",
                    help="codelib: run the audit, documentation checks and tests of a release again (vNNN, or dev)")
    a = ap.parse_args(argv)
    if a.cmd == "init":
        return init()
    if a.cmd == "codelib":
        print(codelib.status())
        if a.check:
            sys.exit(codelib.check_cli(a.check))
        return
    if a.cmd == "status":
        return status()
    if a.cmd == "costs":
        return costs(a.ledger)
    if a.cmd == "archive":
        if not a.target:
            ap.error("archive needs a NAME, e.g. trial2_2026-11-21")
        from . import trials
        return trials.archive(a.target, a.reset, a.keep_literature)
    if a.cmd == "reevaluate":
        from . import trials
        return trials.reevaluate(a.target)
    if a.cmd == "withdraw":
        from . import trials
        return trials.withdraw(a.target or "", a.reason or "")
    if a.cmd in ("timing", "move", "import"):
        from . import transfer
        if a.cmd == "timing":
            return transfer.timing(a.slow_minutes)
        if a.cmd == "move":
            if not a.to:
                ap.error("move needs --to DIR")
            return transfer.move(a.to, a.slot, a.family, a.copy, a.reevaluate, a.apply, a.name, a.alg)
        if not a.target:
            ap.error("import needs the bundle directory")
        return transfer.import_bundle(a.target)
    with swarm_lock():
        _run_or_loop(a)


def export_progress() -> None:
    """Refresh the progress page's tables in state/progress/ if they changed (RUNBOOK 8.1). It only reads
    the swarm's files, so it runs while the loop is paused too. A failure is logged; it never stops the loop."""
    try:
        from . import progress                    # progress imports this module, so import it here
        if progress.write(PROGRESS_DIR, only_if_changed=True):
            log(f"progress tables exported to {PROGRESS_DIR.relative_to(ROOT)}/ for the progress page")
    except Exception as e:
        log(f"progress tables not exported: {type(e).__name__}: {e}")


def _loop() -> None:
    """Cycle after cycle until a deliberate stop (RUNBOOK 6.2 and 6.5). Before each cycle: wait while the
    human's pause file exists; take in finished evaluations; wait while hold_reason says so. The monthly
    limit and API outages are waited out; everything else ends the loop."""
    paused, exported = False, 0.0
    poll = max(0.01, load_cfg()["cycle"].get("poll_minutes", 15)) * 60
    while True:
        # the pause file first: while it exists the loop reads nothing, not even the configuration,
        # which the human may be editing in the meantime
        if PAUSE_FILE.exists():
            if not paused:
                log(f"PAUSED: {PAUSE_FILE.relative_to(ROOT)} exists, so no cycle starts. Evaluations go on, and so does "
                    "the export for the progress page. Remove the file to continue.")
                paused = True
            if time.time() - exported >= poll:
                export_progress()
                exported = time.time()
            time.sleep(min(60.0, poll))
            continue
        if paused:
            log(f"RESUMED: {PAUSE_FILE.relative_to(ROOT)} was removed")
            paused = False
        cfg, st = load_cfg(), load_state()
        poll = max(0.01, cfg["cycle"].get("poll_minutes", 15)) * 60
        try:
            if st.get("last_finished") and not st["done"]:        # between cycles
                c = Cycle()
                c.sync_results()
                c.submit()
                export_progress()
                why = hold_reason(cfg, st)
                if why:
                    log(why)
                    time.sleep(poll)
                    continue
            try:
                Cycle().run()
            except BudgetExceeded as e:
                if "usd_per_month" not in str(e):
                    raise
                log(f"PAUSED: {e}. Resuming when the calendar month changes (or raise the limit in {last_file()}; "
                    "it is read again every 6 hours).")
                time.sleep(6 * 3600)
                continue
            export_progress()
        except Exception as e:
            if not transient(e):
                raise
            log(f"the API did not answer ({type(e).__name__}: {e}). The work so far is saved; trying again in "
                f"{poll / 60:.0f} min.")
            time.sleep(poll)


def _run_or_loop(a) -> None:
    try:
        if a.cmd == "run":
            Cycle().run(a.only)
            return
        _loop()
    except AccountExhausted as e:
        log(f"STOPPED: {e}. State is saved; add credit to the account (Claude Console, Billing) and "
            "re-run the same command to continue.")
        sys.exit(2)
    except BudgetExceeded as e:
        log(f"STOPPED: {e}. State is saved; raise the limit in {last_file()} and re-run to continue.")
        sys.exit(2)
    except (anthropic.AuthenticationError, anthropic.PermissionDeniedError) as e:
        log(f"STOPPED: the API rejected the credentials or the account limit was reached ({e}). "
            "State is saved; fix the key / limit and re-run to continue.")
        sys.exit(3)
    except Exception as e:                    # `run` only: `loop` waits an outage out itself
        if not transient(e):
            raise
        log(f"STOPPED: the API did not answer ({type(e).__name__}: {e}). The work so far is saved; run the same "
            "command again later.")
        sys.exit(2)


if __name__ == "__main__":
    try:
        main()
    except ConfigError as e:
        sys.exit("Configuration problem; nothing was run:\n  " + str(e).replace("\n", "\n  "))
