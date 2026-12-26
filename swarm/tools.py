"""File tools handed to tool-using agents. Every path is confined to explicit roots
inside `workspace/`; the harness, its configuration and the data are unreachable."""
from __future__ import annotations

import fnmatch
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.environ.get("RVSWARM_ROOT") or Path(__file__).resolve().parents[1])
WORKSPACE = ROOT / "workspace"


def _schema(props: dict, required: list[str]) -> dict:
    return {"type": "object", "properties": props, "required": required, "additionalProperties": False}


class Toolset:
    """read_roots / write_roots are directories (or single files) relative to workspace/."""

    def __init__(self, read_roots: list[str], write_roots: list[str], alg_dir: Path | None = None,
                 allow_tests: bool = False, read_only: dict[str, str] | None = None,
                 reserved_names: dict[str, str] | None = None, before_tests=None,
                 library_tests: Path | None = None):
        """read_only: {path relative to workspace/: reason} -- readable, never writable, even inside
        a write root (e.g. a reduction step reused unchanged from another algorithm).
        reserved_names: {file-name pattern: reason} -- names nobody may write anywhere (the modules
        the orchestrator copies in from the code library, `lib_*.py`).
        before_tests: called before every `run_tests`; text it returns heads the report.
        library_tests: a code-library directory; adds the tool `run_library_tests` for it."""
        self.read_roots = [(WORKSPACE / r).resolve() for r in read_roots + write_roots]
        self.write_roots = [(WORKSPACE / r).resolve() for r in write_roots]
        self.read_only = {(WORKSPACE / r).resolve(): why for r, why in (read_only or {}).items()}
        self.reserved = dict(reserved_names or {})
        self.alg_dir = alg_dir
        self.allow_tests = allow_tests
        self.before_tests = before_tests
        self.library_tests = library_tests
        self.tests_run = 0
        self.last_test_ok = False

    # -- definitions ---------------------------------------------------------------------
    def definitions(self) -> list[dict]:
        s = {"type": "string"}
        d = [
            {"name": "list_files", "description": "List files under a directory of the shared workspace "
             "(path relative to workspace/).", "input_schema": _schema({"path": s}, ["path"])},
            {"name": "read_file", "description": "Read a text file from the shared workspace (path relative "
             "to workspace/). Optional 1-based line range.",
             "input_schema": _schema({"path": s, "start_line": {"type": "integer"},
                                      "end_line": {"type": "integer"}}, ["path"])},
            {"name": "write_file", "description": "Create or overwrite a text file inside your own writable "
             "directory (path relative to workspace/). Keep each call under ~400 lines; use append_file for "
             "the rest of a long file.", "input_schema": _schema({"path": s, "content": s}, ["path", "content"])},
            {"name": "append_file", "description": "Append text to a file you created.",
             "input_schema": _schema({"path": s, "content": s}, ["path", "content"])},
            {"name": "edit_file", "description": "Replace one exact, unique occurrence of old_text by new_text "
             "in a file you may write.", "input_schema": _schema({"path": s, "old_text": s, "new_text": s},
                                                                 ["path", "old_text", "new_text"])},
        ]
        if self.allow_tests:
            d.append({"name": "run_tests", "description": "Run the static code audit and then your algorithm "
                      "end-to-end on the local test data, as the real harness would. The test data is either "
                      "real NEID spectra of the kind evaluated on the cluster (about 10, or as many as "
                      "`test_spectra` in algorithm.yaml asks for; one run without injected planets, nothing "
                      "scored: does the code run on real data?) or a small synthetic "
                      "Sun (one run as it is and one with injected planets, scored); the report says which. "
                      "Returns the audit result, the result report and the log tail. It runs on the "
                      "orchestrator host, a small machine shared with other users: run it when the code is "
                      "complete and after each fix, not to explore. Takes a few minutes for heavy algorithms.",
                      "input_schema": _schema({}, [])})
        if self.library_tests is not None:
            d.append({"name": "run_library_tests", "description": "Check the code library in your writable "
                      "directory: the static code audit of every module and test file (the rules for algorithm "
                      "code), the documentation checks, and then every test function. Returns the report.",
                      "input_schema": _schema({}, [])})
        return d

    # -- execution -----------------------------------------------------------------------
    def _resolve(self, path: str, write: bool) -> Path:
        p = (WORKSPACE / str(path).lstrip("/")).resolve()
        roots = self.write_roots if write else self.read_roots
        if not any(p == r or r in p.parents for r in roots):
            allowed = ", ".join(str(r.relative_to(WORKSPACE)) for r in roots)
            raise PermissionError(f"'{path}' is outside what you may {'write' if write else 'read'}: {allowed}")
        for r, why in self.read_only.items():
            if write and (p == r or r in p.parents):
                raise PermissionError(f"'{path}' is read-only: {why}")
        for pat, why in self.reserved.items():
            if write and fnmatch.fnmatchcase(p.name, pat):
                raise PermissionError(f"'{path}': {why}")
        return p

    def execute(self, name: str, args: dict) -> tuple[str, bool]:
        try:
            return getattr(self, "_t_" + name)(**(args or {})), False
        except AttributeError:
            return f"unknown tool {name}", True
        except Exception as e:                          # tool errors go back to the model as text
            return f"{type(e).__name__}: {e}", True

    def _t_list_files(self, path: str) -> str:
        p = self._resolve(path, False)
        if not p.is_dir():
            return f"{path} is not a directory"
        rows = [f"{'d' if q.is_dir() else '-'} {q.relative_to(WORKSPACE)}"
                + ("" if q.is_dir() else f"  ({q.stat().st_size} bytes)")
                for q in sorted(p.iterdir()) if not q.name.startswith(".")]
        return "\n".join(rows[:400]) or "(empty)"

    def _t_read_file(self, path: str, start_line: int = 1, end_line: int | None = None) -> str:
        p = self._resolve(path, False)
        lines = p.read_text(errors="replace").splitlines()
        end = min(len(lines), end_line or len(lines))
        body = "\n".join(lines[max(0, start_line - 1):end])
        if len(body) > 50000:
            body = body[:50000] + "\n... (truncated; read a line range)"
        return body

    def _t_write_file(self, path: str, content: str) -> str:
        p = self._resolve(path, True)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
        return f"wrote {len(content)} characters to {path}"

    def _t_append_file(self, path: str, content: str) -> str:
        p = self._resolve(path, True)
        with open(p, "a") as fh:
            fh.write(content)
        return f"appended {len(content)} characters to {path}"

    def _t_edit_file(self, path: str, old_text: str, new_text: str) -> str:
        p = self._resolve(path, True)
        s = p.read_text()
        n = s.count(old_text)
        if n != 1:
            raise ValueError(f"old_text occurs {n} times; it must occur exactly once")
        p.write_text(s.replace(old_text, new_text))
        return "edited"

    def _t_run_tests(self) -> str:
        if not self.allow_tests:
            raise AttributeError("run_tests")
        self.tests_run += 1
        head = self.before_tests() if self.before_tests else ""
        text, ok = run_toy(self.alg_dir)
        self.last_test_ok = ok
        return (head + "\n\n" + text) if head else text

    def _t_run_library_tests(self) -> str:
        if self.library_tests is None:
            raise AttributeError("run_library_tests")
        from . import codelib
        self.tests_run += 1
        text, ok = codelib.check(self.library_tests)
        self.last_test_ok = ok
        return text


def toy_fingerprint(alg_dir: Path) -> list[float] | None:
    """The numbers the last local test run of this algorithm produced (corrected RVs on the
    real test spectra, or the headline numbers on the synthetic Sun). Used to check that a
    performance optimisation left the results unchanged."""
    runs = sorted((ROOT / "state" / "toy_runs" / alg_dir.name).glob("toy_*/metrics.json"))
    if not runs:
        return None
    m = json.loads(runs[-1].read_text())
    if m.get("status") != "ok":
        return None
    if m.get("smoke"):
        return [float(r[2]) for r in m.get("smoke_rows", [])]
    return [float(m.get(k) or 0.0) for k in ("rms_null_daily", "min_transfer", "max_transfer")]


def algorithm_python() -> str:
    """The Python that tests algorithms and library modules here: the environment that the evaluations on the
    cluster use (RVSWARM_ALGORITHM_PYTHON, set by config/cluster.env), or the orchestrator's own without one."""
    return os.environ.get("RVSWARM_ALGORITHM_PYTHON") or sys.executable


def run_toy(alg_dir: Path, timeout_s: int = 2400) -> tuple[str, bool]:
    """Audit + toy evaluation in a subprocess. -> (report text, ran without error)."""
    out_root = ROOT / "state" / "toy_runs" / alg_dir.name
    shutil.rmtree(out_root, ignore_errors=True)
    work = ROOT / "state" / "toy_runs" / "_work"
    work.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONPATH=str(ROOT), RVSWARM_ROOT=str(ROOT), RVSWARM_WORKDIR=str(work))
    env.pop("ANTHROPIC_API_KEY", None)
    try:
        pr = subprocess.run([algorithm_python(), "-m", "harness.evaluate", "--alg-dir", str(alg_dir),
                             "--stage", "toy", "--out-root", str(out_root)], cwd=str(ROOT), env=env,
                            capture_output=True, text=True, timeout=timeout_s)
    except subprocess.TimeoutExpired:
        return f"run_tests timed out after {timeout_s} s: the algorithm is too slow on the toy data.", False
    runs = sorted(out_root.glob("toy_*"))
    if not runs:
        return "harness crashed before producing a report:\n" + (pr.stderr or pr.stdout)[-3000:], False
    report = (runs[-1] / "report.md").read_text()
    metrics = json.loads((runs[-1] / "metrics.json").read_text())
    ok = metrics.get("status") == "ok"
    note = ""
    if ok and not metrics.get("gate_pass"):
        note = ("\n\nNOTE: the run completed but the planet-preservation gate FAILED on the toy data ("
                + "; ".join(metrics.get("gate_reasons", [])) + "). An algorithm that absorbs injected "
                "planets on the toy will almost certainly do so on the real data.")
    return report[:14000] + note, ok
