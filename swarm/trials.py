"""Keep a finished trial (or any other stage of this swarm) and, if asked, start again at cycle 1.
Below that, `reevaluate`: evaluate every algorithm again after a change of the harness or the data; and
`withdraw`: take the results of an algorithm that breaks a rule out of the ranking.

    bin/swarm.sh archive NAME [--reset [--keep-literature]]

1. Copies workspace/ and state/ into trials/NAME/ (outside the agents' file sandbox, not in git),
   together with config/ as it was at the commit in use when the first API call was made, the
   cost report (COSTS.txt), a checksum of every file (MANIFEST.sha256) and a README.
2. Compares every copied file with its original and stops if any differs; nothing is reset then.
3. Makes the copy read-only. To delete it later: chmod -R u+w trials/NAME && rm -rf trials/NAME
4. With --reset: empties state/ and workspace/ and runs `init`, so the next `bin/swarm.sh run`
   starts at cycle 1 with no ledger, proposals, notebooks or algorithms. workspace/docs is kept.
   Files the repository itself holds in workspace/ (the curated literature library) come back as
   committed; with --keep-literature the library is kept as it is instead, including cards the
   librarian added since. Cycle 1 skips the literature build whenever literature/INDEX.md exists.

The harness's caches (state/run_cache, state/reduction_cache) are neither copied nor removed: they
are keyed by code and data, stay valid, and can be large. Stop the orchestrator first; this command
takes its lock. Evaluation jobs still running on the cluster would write into the emptied swarm, so
let them finish (or cancel them) before --reset.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import time
from contextlib import redirect_stdout
from pathlib import Path

from harness import promote

from . import registry
from .cycle import PAUSE_FILE, STATE, costs, init, load_state, pending_tickets, swarm_lock
from .tools import ROOT, WORKSPACE

TRIALS = ROOT / "trials"
KEEP_IN_STATE = {"run_cache", "reduction_cache", "orchestrator.lock"}    # neither copied nor removed
KEEP_IN_WORKSPACE = {"docs"}                                            # tracked by git; always kept


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _entries(root: Path, skip_top: set[str]) -> dict[str, Path]:
    """relative path -> path of every file and symbolic link below root (links are not followed)."""
    out = {}
    for dirpath, dirnames, filenames in os.walk(root):
        d = Path(dirpath)
        if d == root:
            dirnames[:] = [n for n in dirnames if n not in skip_top]
            filenames = [n for n in filenames if n not in skip_top]
        for n in dirnames:
            if (d / n).is_symlink():                 # os.walk lists links to directories but does not enter them
                out[str((d / n).relative_to(root))] = d / n
        for n in filenames:
            out[str((d / n).relative_to(root))] = d / n
    return out


def _copy(src: Path, dst: Path, skip_top: set[str]) -> None:
    shutil.copytree(src, dst, symlinks=True,
                    ignore=lambda d, names: [n for n in names if Path(d) == src and n in skip_top])


def _verify(src: Path, dst: Path, skip_top: set[str], label: str) -> tuple[list[str], list[str]]:
    """-> (manifest lines, problems): every file of src must be in dst with the same content."""
    a, b = _entries(src, skip_top), _entries(dst, set())
    lines, problems = [], []
    for rel in sorted(set(a) | set(b)):
        if rel not in b:
            problems.append(f"missing in the copy: {label}/{rel}")
        elif rel not in a:
            problems.append(f"not in the original: {label}/{rel}")
        elif a[rel].is_symlink() or b[rel].is_symlink():
            if a[rel].is_symlink() and b[rel].is_symlink() and os.readlink(a[rel]) == os.readlink(b[rel]):
                lines.append(f"{'symbolic link -> ' + os.readlink(a[rel]):<64}  {label}/{rel}")
            else:
                problems.append(f"symbolic link differs: {label}/{rel}")
        else:
            h = _sha(a[rel])
            if h != _sha(b[rel]):
                problems.append(f"content differs: {label}/{rel}")
            lines.append(f"{h}  {label}/{rel}")
    return lines, problems


def _git(*args: str) -> str:
    try:
        return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True,
                              check=True, timeout=60).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def _config_snapshot(dst: Path, commit: str) -> str:
    """config/ as it was at `commit`, plus this swarm's untracked local settings as they are now."""
    dst.mkdir(parents=True)
    names = _git("ls-tree", "-r", "--name-only", commit, "config/").split() if commit else []
    for name in names:
        r = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{name}"], capture_output=True)
        if r.returncode == 0:
            (dst / Path(name).name).write_bytes(r.stdout)
    if not names:
        for p in (ROOT / "config").iterdir():
            if p.is_file():
                shutil.copy2(p, dst / p.name)
    for local in ("local.env", "local_swarm.yaml"):            # not tracked by git: as they are now
        p = ROOT / "config" / local
        if p.is_file():
            shutil.copy2(p, dst / local)
    return f"the files of commit {commit[:7]}" if names else "the files as they are now (no git history found)"


def _read_only(root: Path) -> None:
    for dirpath, dirnames, filenames in os.walk(root, topdown=False):
        for n in filenames + dirnames:
            p = Path(dirpath) / n
            if not p.is_symlink():
                os.chmod(p, stat.S_IMODE(p.stat().st_mode) & ~0o222)
    os.chmod(root, stat.S_IMODE(root.stat().st_mode) & ~0o222)


def _empty(root: Path, keep: set[str]) -> list[str]:
    gone = []
    for p in sorted(root.iterdir()):
        if p.name in keep:
            continue
        if p.is_dir() and not p.is_symlink():
            shutil.rmtree(p)
        else:
            p.unlink()
        gone.append(p.name)
    return gone


def _readme(name: str, rows: list[dict], commit: str, cfg_src: str, n_files: int) -> str:
    st_file, reg_file = STATE / "swarm_state.json", WORKSPACE / "registry" / "registry.json"
    st = json.loads(st_file.read_text()) if st_file.exists() else {}
    reg = json.loads(reg_file.read_text()) if reg_file.exists() else {}
    props = {k: v for k, v in (reg.get("proposals") or {}).items() if not k.startswith(("baseline_", "canary_"))}
    usd = sum(r.get("usd", 0.0) for r in rows)
    L = [f"# Archived swarm state: {name}", "",
         f"Archived on {time.strftime('%Y-%m-%d %H:%M')} from `{ROOT}` with `bin/swarm.sh archive`. "
         "Everything here is read-only.", ""]
    if rows:
        L.append(f"* API calls: {len(rows)}, from {rows[0]['t']} to {rows[-1]['t']}, estimated {usd:.2f} USD "
                 "(`COSTS.txt`; the Console usage page is authoritative).")
    else:
        L.append("* API calls: none recorded.")
    L += [f"* Code: commit `{commit[:7] or 'unknown'}` was the current commit when the first call was made "
          "(changes that were not committed are not recorded).",
          f"* `config/`: {cfg_src}; `local.env` and `local_swarm.yaml`, if present, as they were when archived. "
          "Which overlay the run used (`RVSWARM_SWARM_OVERLAY`, e.g. `trial.yaml`) is not recorded by the "
          "orchestrator; see RUNBOOK section 6.0.",
          f"* Swarm state when archived: cycle {st.get('cycle', '?')}, phases done in it: "
          f"{', '.join(st.get('done') or []) or 'none'}.",
          f"* {n_files} files, each with its SHA-256 in `MANIFEST.sha256`, checked against the originals.", "",
          "| path | what |", "|---|---|",
          "| `workspace/` | everything the agents wrote: literature, proposals with every critique and draft, "
          "selection, algorithms with reviews, registry, digest, notebooks |",
          "| `state/` | `ledger.jsonl` (every API call, priced), `swarm_state.json`, the run log if it was "
          "written there, batch records, evaluation tickets, implementers' test runs, injection truth "
          "(caches excluded) |",
          "| `config/` | the configuration (see above) |",
          "| `COSTS.txt` | `bin/swarm.sh costs` on this ledger |", "",
          "Compare with the current swarm: `bin/swarm.sh costs --ledger trials/" + name + "/state/ledger.jsonl`.",
          "To delete: `chmod -R u+w trials/" + name + " && rm -rf trials/" + name + "`.", ""]
    if props:
        L += ["## Proposals", "", "| id | kind | family | status | title |", "|---|---|---|---|---|"]
        for pid, p in sorted(props.items()):
            L.append(f"| `{pid}` | {p.get('kind', '')} | {p.get('family') or ''} | {p.get('status', '')} | "
                     f"{str(p.get('title', '')).replace('|', '/')[:90]} |")
        L.append("")
    return "\n".join(L)


def archive(name: str, reset: bool = False, keep_literature: bool = False) -> None:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,80}", name or ""):
        raise SystemExit("archive needs a NAME of letters, digits, '_', '-' and '.', e.g. trial2_2026-11-21")
    if keep_literature and not reset:
        raise SystemExit("--keep-literature only makes sense with --reset")
    if STATE != ROOT / "state" or WORKSPACE != ROOT / "workspace" or not (ROOT / "swarm").is_dir():
        raise SystemExit(f"unexpected layout under {ROOT}; nothing done")
    dest, part = TRIALS / name, TRIALS / f".{name}.partial"
    if dest.exists():
        raise SystemExit(f"{dest} already exists: choose another name")
    with swarm_lock():
        if part.exists():                            # left over from an interrupted archive: never read-only
            shutil.rmtree(part)
        part.mkdir(parents=True)
        _copy(WORKSPACE, part / "workspace", set())
        _copy(STATE, part / "state", KEEP_IN_STATE)
        lines, problems = [], []
        for label, src, skip in (("workspace", WORKSPACE, set()), ("state", STATE, KEEP_IN_STATE)):
            ln, pr = _verify(src, part / label, skip, label)
            lines += ln
            problems += pr
        if problems:
            raise SystemExit(f"The copy in {part} differs from the original, so nothing was reset:\n  "
                             + "\n  ".join(problems[:30]))
        (part / "MANIFEST.sha256").write_text("\n".join(lines) + "\n")
        ledger = part / "state" / "ledger.jsonl"
        rows = [json.loads(l) for l in ledger.read_text().splitlines() if l.strip()] if ledger.exists() else []
        commit = (_git("rev-list", "-1", f"--before={rows[0]['t'].replace('T', ' ')}", "HEAD") if rows
                  else _git("rev-parse", "HEAD"))
        cfg_src = _config_snapshot(part / "config", commit)
        buf = io.StringIO()
        with redirect_stdout(buf):
            costs(ledger)
        (part / "COSTS.txt").write_text(buf.getvalue().replace(str(part), str(dest)))
        (part / "README.md").write_text(_readme(name, rows, commit, cfg_src, len(lines)))
        part.rename(dest)
        _read_only(dest)
        print(f"archived {len(lines)} files ({sum(r.get('usd', 0.0) for r in rows):.2f} USD of API calls) "
              f"into {dest}; every file checked against its original; read-only.")
        if not reset:
            return
        keep_ws = KEEP_IN_WORKSPACE | ({"literature"} if keep_literature else set())
        gone_s, gone_w = _empty(STATE, KEEP_IN_STATE), _empty(WORKSPACE, keep_ws)
        print(f"reset: removed state/{{{','.join(gone_s)}}} and workspace/{{{','.join(gone_w)}}}; "
              f"kept workspace/{{{','.join(sorted(keep_ws))}}}")
        # what the repository itself holds there (the curated literature library) comes back as committed
        restored = [n for n in gone_w if _git("ls-files", f"workspace/{n}")]
        for n in restored:
            _git("checkout", "--", f"workspace/{n}")
        if restored:
            print(f"restored from git as committed: workspace/{{{','.join(restored)}}}")
        init()
        print("The next `bin/swarm.sh run` starts cycle 1"
              + (" and skips the literature build (a library is in place)."
                 if (WORKSPACE / "literature" / "INDEX.md").exists() else " with the literature build."))


# What belongs to the results: outputs, sealed diagnostics and the record of sealed runs. Finished tickets go too.
RESULTS_IN_STATE = ("eval_done", "sealed_log.jsonl", "success.json", "sealed_diagnostics", "algorithm_outputs")


def reevaluate(name: str) -> None:
    """bin/swarm.sh reevaluate NAME: evaluate every algorithm that has a result again, from `screen` on.

    For a change that makes the old numbers invalid or incomparable: of the harness, the data or the sealed split.
    The results move to state/archive/NAME/, out of the agents' reach, with a copy of the registry. The registry
    forgets them: by itself it takes in only a result from a run directory of another name and never drops one, so
    it would keep the old numbers. One screen ticket per algorithm is queued; the promotion rules queue the later
    stages. Post-mortems stay, and a stage that has one gets no second. No API call is made. The loop must be paused
    between two cycles, or stopped."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,80}", name or ""):
        raise SystemExit("reevaluate needs a NAME of letters, digits, '_', '-' and '.', e.g. new_split_2026-12-23")
    dest = STATE / "archive" / name
    if dest.exists():
        raise SystemExit(f"{dest} already exists: choose another name")
    if load_state()["done"]:
        raise SystemExit("A cycle is under way. Pause the loop (touch state/pause_swarm) and let the cycle finish first.")
    pending = pending_tickets()
    if pending:
        raise SystemExit(f"{len(pending)} evaluation(s) are queued or running ({', '.join(pending[:5])}): let them finish first.")
    if PAUSE_FILE.exists():                          # a paused loop keeps its lock, but touches nothing until it goes on
        return _reevaluate(dest)
    with swarm_lock():
        return _reevaluate(dest)


def _reevaluate(dest: Path) -> None:
    reg = registry.load()
    algs = [pid for pid, p in reg["proposals"].items()
            if p.get("results") and not p.get("moved_to") and (WORKSPACE / "algorithms" / pid / "algorithm.py").exists()]
    if not algs:
        raise SystemExit("No algorithm has a result: nothing to evaluate again.")
    (dest / "state").mkdir(parents=True)
    shutil.copy2(registry.REG_FILE, dest / "registry.json")
    (dest / "results").mkdir()
    for pid in algs:
        if (WORKSPACE / "results" / pid).is_dir():
            (WORKSPACE / "results" / pid).rename(dest / "results" / pid)
    for n in RESULTS_IN_STATE:
        if (STATE / n).exists():
            (STATE / n).rename(dest / "state" / n)
    for pid in algs:
        reg["proposals"][pid].pop("results")
        reg["proposals"][pid]["status"] = "queued:screen"
    registry.save(reg)
    for pid in algs:
        promote.enqueue(pid, "screen")
    print(f"The results of {len(algs)} algorithms are in {dest.relative_to(ROOT)}/. All {len(algs)} are queued at screen; "
          "the promotion rules queue the later stages. bin/watch_evals.sh or bin/submit_eval.sh submits them.")


def withdraw(pid: str, reason: str) -> None:
    """bin/swarm.sh withdraw ALG --reason "...": an algorithm that breaks a rule leaves the ranking.

    Its results move to state/archive/withdrawn/ALG/, out of the agents' reach, together with its registry entry.
    In the registry it loses its results and gets the status "withdrawn: REASON", which its proposer sees in its own
    history. Code and specification stay. Only between two cycles: during one, the orchestrator would write its own
    copy of the registry over the change."""
    if not (reason or "").strip():
        raise SystemExit('withdraw needs a reason: bin/swarm.sh withdraw ALG --reason "..."')
    if load_state()["done"]:
        raise SystemExit("A cycle is under way: withdraw the algorithm when it has finished.")
    reg = registry.load()
    p = reg["proposals"].get(pid)
    if not p or not p.get("results"):
        raise SystemExit(f"{pid} has no results in this swarm's registry.")
    if any(t.startswith(f"{pid}/") for t in pending_tickets()):
        raise SystemExit(f"An evaluation of {pid} is queued or running: let it finish first.")
    dest = STATE / "archive" / "withdrawn" / pid
    if dest.exists():
        raise SystemExit(f"{dest} already exists")
    dest.mkdir(parents=True)
    (dest / "registry_entry.json").write_text(json.dumps(p, indent=1))
    if (WORKSPACE / "results" / pid).is_dir():
        (WORKSPACE / "results" / pid).rename(dest / "results")
    stages = ", ".join(p.pop("results"))
    p["status"] = f"withdrawn: {reason.strip()}"
    registry.save(reg)
    print(f"{pid} is out of the ranking; its results ({stages}) are in {dest.relative_to(ROOT)}/.")
