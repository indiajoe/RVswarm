"""This swarm's code library: reviewed, tested building blocks that implementers import instead of
writing the same code again (RUNBOOK section 7.1).

    workspace/codelib/
        README.md         the rules, for agents and humans
        CATALOG.md        modules and functions of the latest release; which algorithms use which release
        releases/v001/    a release: lib_*.py, tests/, CHANGES.md, REVIEW.md and MANIFEST.json (the SHA-256
                          of every file). A release is never changed once written.
        dev/              the toolsmith's working copy of the next release, while it is built and reviewed
        attempts/cNNN/    a toolsmith's work that did not pass review, with its last REVIEW.md; the next
                          library run may continue from it (Cycle.toolsmith)

An implementation is pinned to the latest release when it starts. Before every test run and every review
the orchestrator copies into the algorithm's directory (and into its own `reduction/`) exactly the library
modules its code imports -- directly or through other library modules -- from that release, and removes
any others. The copies are flat local modules, so the harness audits, hashes and runs them like the
algorithm's own code: the harness does not change, and a later release never changes an algorithm that
has already been implemented. The library is pure Python (NumPy, Numba, ... from the allow-list).
"""
from __future__ import annotations

import ast
import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from .tools import WORKSPACE, algorithm_python

CODELIB = WORKSPACE / "codelib"
RELEASES = CODELIB / "releases"
DEV = CODELIB / "dev"
ATTEMPTS = CODELIB / "attempts"
MODULE_RX = re.compile(r"lib_[a-z0-9_]+\.py")
VERSION_RX = re.compile(r"v\d{3}")
RESERVED = {"lib_*.py": "file names lib_*.py are reserved for the code library: before every test run the "
                        "orchestrator copies the library modules your code imports into your directory. "
                        "To change a library function, copy it into a module of your own with another name."}


# ------------------------------------------------------------------------------------------------ releases
def releases() -> list[str]:
    """Complete releases, oldest first."""
    if not RELEASES.is_dir():
        return []
    return sorted(p.name for p in RELEASES.iterdir()
                  if p.is_dir() and VERSION_RX.fullmatch(p.name) and (p / "MANIFEST.json").is_file())


def latest() -> str | None:
    r = releases()
    return r[-1] if r else None


def manifest(version: str) -> dict:
    return json.loads((RELEASES / version / "MANIFEST.json").read_text())


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify(version: str) -> None:
    """A release must be exactly what was reviewed: every file as listed in its MANIFEST.json."""
    d = RELEASES / version
    listed = manifest(version)["files"]
    bad = [f for f, h in listed.items() if not (d / f).is_file() or _sha(d / f) != h]
    bad += [p.name for p in d.glob("lib_*.py") if p.name not in listed]
    if bad:
        raise RuntimeError(f"code library release {version} differs from its MANIFEST.json ({', '.join(sorted(bad))}). "
                           "A release must never be edited: restore its files, or make a new release.")


def modules(d: Path) -> dict[str, Path]:
    """{module name: file} of the library modules lying flat in d."""
    return {p.stem: p for p in sorted(d.glob("lib_*.py")) if p.is_file()}


# ------------------------------------------------------------------------------------------------ vendoring
def _imports(src: str) -> set[str]:
    """Top-level names of the modules a source imports (absolute imports only)."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return set()
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            out |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
            out.add(n.module.split(".")[0])
    return out


def needed(code_dir: Path, version: str) -> tuple[list[str], list[str]]:
    """The release's modules that the own *.py files of code_dir import, directly or through each other.
    -> (modules found in the release, names imported but not in it)."""
    rel = RELEASES / version
    todo = set()
    for p in code_dir.glob("*.py"):
        if not p.name.startswith("lib_"):
            todo |= {m for m in _imports(p.read_text(errors="replace")) if m.startswith("lib_")}
    found, missing = set(), set()
    while todo:
        m = todo.pop()
        if m in found or m in missing:
            continue
        f = rel / f"{m}.py"
        if f.is_file():
            found.add(m)
            todo |= {x for x in _imports(f.read_text(errors="replace")) if x.startswith("lib_")}
        else:
            missing.add(m)
    return sorted(found), sorted(missing)


def sync(code_dir: Path, version: str | None) -> dict:
    """Make the lib_*.py files of code_dir exactly the release modules its code needs. An algorithm that
    is not pinned to a release (version None: implemented before the library existed) is left alone."""
    if not version or not code_dir.is_dir():
        return {"version": None, "modules": [], "missing": []}
    verify(version)
    found, missing = needed(code_dir, version)
    for p in code_dir.glob("lib_*.py"):
        if p.stem not in found:
            p.unlink()
    for m in found:
        src, dst = RELEASES / version / f"{m}.py", code_dir / f"{m}.py"
        if not dst.is_file() or dst.read_bytes() != src.read_bytes():
            shutil.copyfile(src, dst)
    return {"version": version, "modules": found, "missing": missing}


def sync_note(res: dict, where: str) -> str:
    """One line for a test report."""
    if not res.get("version") or not (res["modules"] or res["missing"]):
        return ""
    s = f"Code library release {res['version']}: "
    s += (f"copied {', '.join(m + '.py' for m in res['modules'])} into {where}" if res["modules"] else "")
    if res["missing"]:
        s += ("; " if res["modules"] else "") + (f"NOT IN THE RELEASE: {', '.join(res['missing'])} (imported by the "
                                                 "code in " + where + "; check the names in codelib/CATALOG.md)")
    return s + "."


def used_modules(alg_dir: Path) -> list[str]:
    """Library modules vendored into an algorithm (its directory and its reduction step)."""
    names = set(modules(alg_dir))
    if (alg_dir / "reduction").is_dir():
        names |= set(modules(alg_dir / "reduction"))
    return sorted(names)


# ------------------------------------------------------------------------------------------------ reading code
def _first_sentence(doc: str, cap: int = 160) -> str:
    doc = " ".join((doc or "").split())
    m = re.match(r"(.+?[.!?])(\s|$)", doc)
    s = m.group(1) if m else doc
    return s if len(s) <= cap else s[:cap - 3] + "..."


def _signature(node) -> str:
    if isinstance(node, ast.ClassDef):
        init = next((n for n in node.body if isinstance(n, ast.FunctionDef) and n.name == "__init__"), None)
        args = ast.unparse(init.args) if init else ""
        args = re.sub(r"^self,?\s*", "", args)
        return f"class {node.name}({args})"
    ret = f" -> {ast.unparse(node.returns)}" if node.returns else ""
    return f"{node.name}({ast.unparse(node.args)}){ret}"


def api(src: str, private: bool = False) -> tuple[str, list[tuple[str, int, str, str]]]:
    """(module docstring, [(name, line, signature, docstring)]) of the top-level functions and classes."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return "", []
    out = []
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if private or not n.name.startswith("_"):
                out.append((n.name, n.lineno, _signature(n), ast.get_docstring(n) or ""))
    return ast.get_docstring(tree) or "", out


def interface(code_dir: Path, version: str | None, cap: int = 60000) -> str:
    """The documented interface of the library modules in code_dir, for the reviewers of the code there (not
    the library's code): in full for what that code names, by name only for the rest. A whole release is far
    longer than a review needs, and cutting it off hid the functions in use."""
    mods = modules(code_dir)
    if not mods:
        return ""
    named = set()
    for p in code_dir.rglob("*.py"):
        if p.stem not in mods:
            named |= set(re.findall(r"[A-Za-z_]\w*", p.read_text(errors="replace")))
    parts = []
    for name, p in mods.items():
        doc, items = api(p.read_text(errors="replace"))
        rest = [n for n, _, _, _ in items if n not in named]
        parts.append(f"#### {name} (release {version})\n{doc}\n\n" + "\n\n".join(
            [f"`{sig}`\n{d}" for n, _, sig, d in items if n in named]
            + ([f"Not used by this code: {', '.join(rest)}."] if rest else [])))
    s = "\n\n".join(parts)
    return s if len(s) <= cap else s[:cap] + "\n... (truncated)"


def inventory(alg_dirs: list[Path], titles: dict[str, str]) -> str:
    """For the toolsmith: every function and class of each algorithm's own code, with its line."""
    L = []
    for d in alg_dirs:
        L.append(f"### `{d.name}`: {titles.get(d.name, '')}")
        files = [p for p in sorted(d.glob("*.py")) if not p.name.startswith("lib_")]
        if (d / "reduction").is_dir():
            files += [p for p in sorted((d / "reduction").glob("*.py")) if not p.name.startswith("lib_")]
        for p in files:
            src = p.read_text(errors="replace")
            L.append(f"- `algorithms/{d.name}/{p.relative_to(d)}` ({src.count(chr(10)) + 1} lines)")
            for _, line, sig, doc in api(src, private=True)[1]:
                sig = sig if len(sig) <= 150 else sig[:147] + "..."
                L.append(f"  - line {line}: `{sig}`" + (f" -- {_first_sentence(doc, 140)}" if doc else ""))
        if (d / "native").is_dir():
            L.append(f"- `native/`: {', '.join(p.name for p in sorted((d / 'native').iterdir()))} (not harvested: "
                     "the library is pure Python)")
        used = used_modules(d)
        if used:
            L.append(f"- already uses the library: {', '.join(used)}")
        L.append("")
    return "\n".join(L)


# ------------------------------------------------------------------------------------------------ checks
def _arg_names(node) -> tuple[list[str], set[str]]:
    """(all parameter names, names that have a default)"""
    a = node.args
    pos = [x.arg for x in a.posonlyargs + a.args]
    names = pos + [x.arg for x in a.kwonlyargs]
    with_default = set(pos[len(pos) - len(a.defaults):]) if a.defaults else set()
    with_default |= {x.arg for x, d in zip(a.kwonlyargs, a.kw_defaults) if d is not None}
    if a.vararg:
        names.append("*" + a.vararg.arg)
    if a.kwarg:
        names.append("**" + a.kwarg.arg)
    return names, with_default


def _public_defs(src: str) -> dict[str, ast.AST]:
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return {}
    return {n.name: n for n in tree.body
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and not n.name.startswith("_")}


def _stability(base: str | None, d: Path) -> list[str]:
    """Released modules and public functions must stay, with their parameters (new ones need defaults)."""
    if not base:
        return []
    out = []
    old = modules(RELEASES / base)
    new = modules(d)
    for m, p in old.items():
        if m not in new:
            out.append(f"{m}.py: a released module was removed; keep it (algorithms and implementers rely on it)")
            continue
        o, n = _public_defs(p.read_text(errors="replace")), _public_defs(new[m].read_text(errors="replace"))
        for name, node in o.items():
            if name not in n:
                out.append(f"{m}.py: released `{name}` was removed or renamed; keep it (deprecate it in its "
                           "docstring if it should no longer be used)")
            elif not isinstance(node, ast.ClassDef) and not isinstance(n[name], ast.ClassDef):
                (on, _), (nn, nd) = _arg_names(node), _arg_names(n[name])
                gone = [x for x in on if x not in nn]
                extra = [x for x in nn if x not in on and x not in nd and not x.startswith("*")]
                if gone:
                    out.append(f"{m}.py: `{name}` lost released parameter(s) {gone}")
                if extra:
                    out.append(f"{m}.py: `{name}` has new parameter(s) without a default {extra}: old calls would break")
    return out


def _doc_problems(src: str, name: str) -> list[str]:
    doc, items = api(src)
    out = [] if doc.strip() else [f"{name}: the module has no docstring (what it is for, where it came from)"]
    out += [f"{name}:{line}: `{n}` has no docstring" for n, line, _, d in items if not d.strip()]
    return out


def check(d: Path, base: str | None = None, timeout_s: int = 600) -> tuple[str, bool]:
    """Audit (the rules for algorithm code), documentation and stability checks, then every test function.
    -> (report, everything passed)."""
    from harness import audit
    from harness import config as hconfig
    a = hconfig.load()["audit"]
    allowed, forbidden = set(a["allowed_imports"]), list(a["forbidden_submodules"])
    mods = modules(d)
    problems = []
    if not d.is_dir():
        return f"{d} does not exist", False
    for p in sorted(d.iterdir()):
        if p.is_dir():
            if p.name not in ("tests", "__pycache__"):
                problems.append(f"sub-directory {p.name}/ is not allowed: modules lie flat, tests go in tests/")
        elif p.suffix == ".py" and not MODULE_RX.fullmatch(p.name):
            problems.append(f"{p.name}: library modules are named lib_<topic>.py (lower case, digits, '_')")
        elif p.suffix not in (".py", ".md") and p.name != "MANIFEST.json":
            problems.append(f"{p.name}: only lib_*.py modules and Markdown files belong here")
    for name, p in mods.items():
        src = p.read_text(errors="replace")
        problems += audit.audit_source(src, p.name, allowed, forbidden, set(mods))
        problems += _doc_problems(src, p.name)
    tdir = d / "tests"
    tests = sorted(tdir.glob("test_*.py")) if tdir.is_dir() else []
    for p in tests:
        src = p.read_text(errors="replace")
        problems += audit.audit_source(src, f"tests/{p.name}", allowed, forbidden, set(mods) | {q.stem for q in tests})
        if not any(n.startswith("test_") for n in _public_defs(src)):
            problems.append(f"tests/{p.name}: no test_* function")
    if tdir.is_dir():
        problems += [f"tests/{p.name}: test files are named test_lib_<topic>.py" for p in sorted(tdir.glob("*.py"))
                     if not p.name.startswith("test_")]
    untested = [m for m in mods if not (tdir / f"test_{m}.py").is_file()]
    if untested:
        problems.append("no test file tests/test_<module>.py for: " + ", ".join(untested))
    problems += _stability(base, d)
    head = f"Modules: {', '.join(mods) or 'none'}; test files: {len(tests)}.\n"
    if problems:
        return head + "AUDIT / DOCUMENTATION / STABILITY: FAILED\n" + "\n".join(f"- {x}" for x in problems), False
    head += "Audit, documentation and stability checks: OK.\n"
    if not tests:
        return head + "No tests to run.", not mods
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    env.update(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", NUMBA_NUM_THREADS="1",
               PYTHONHASHSEED="0")
    with tempfile.TemporaryDirectory(prefix="codelib_tests_") as work:
        try:
            pr = subprocess.run([algorithm_python(), "-I", "-B", str(Path(__file__).with_name("codelib_runner.py")),
                                 str(d.resolve())], cwd=work, env=env, capture_output=True, text=True,
                                timeout=timeout_s)
        except subprocess.TimeoutExpired:
            return head + f"TESTS: FAILED -- they did not finish within {timeout_s} s (tests must take seconds).", False
    out = (pr.stdout + ("\n" + pr.stderr if pr.stderr.strip() else "")).strip()
    if len(out) > 12000:
        out = out[:3000] + "\n... (cut) ...\n" + out[-9000:]
    return head + ("TESTS: passed\n" if pr.returncode == 0 else "TESTS: FAILED\n") + out, pr.returncode == 0


# ------------------------------------------------------------------------------------------------ building a release
def prepare_dev(base: str | None, attempt: Path | None = None) -> None:
    """A fresh working copy: the modules and tests of the latest release, and an empty CHANGES.md. Or, to
    continue a version that an earlier run set aside, a copy of that attempt (with its CHANGES.md and
    REVIEW.md); the attempt itself is left as it is."""
    shutil.rmtree(DEV, ignore_errors=True)
    if attempt is not None:
        shutil.copytree(attempt, DEV, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        (DEV / "tests").mkdir(exist_ok=True)
        return
    (DEV / "tests").mkdir(parents=True)
    if base:
        src = RELEASES / base
        for p in src.glob("lib_*.py"):
            shutil.copyfile(p, DEV / p.name)
        for p in (src / "tests").glob("*.py"):
            shutil.copyfile(p, DEV / "tests" / p.name)
    (DEV / "CHANGES.md").write_text(f"# Changes in the next release (based on {base or 'nothing: the first release'})\n\n")


def _files(d: Path) -> dict[str, Path]:
    out = {p.name: p for p in d.glob("lib_*.py")}
    if (d / "tests").is_dir():
        out.update({f"tests/{p.name}": p for p in (d / "tests").glob("test_*.py")})
    return out


def changes(base: str | None, d: Path) -> dict[str, list[str]]:
    """{'new': [...], 'changed': [...], 'unchanged': [...]} files of d against the base release."""
    old = _files(RELEASES / base) if base else {}
    out = {"new": [], "changed": [], "unchanged": []}
    for rel, p in sorted(_files(d).items()):
        if rel not in old:
            out["new"].append(rel)
        elif old[rel].read_bytes() != p.read_bytes():
            out["changed"].append(rel)
        else:
            out["unchanged"].append(rel)
    return out


def review_material(base: str | None, d: Path, cap: int = 600000) -> str:
    """What the library's reviewers read: CHANGES.md, new files in full, changed files as diffs."""
    ch = changes(base, d)
    parts = [f"===== CHANGES.md =====\n{(d / 'CHANGES.md').read_text(errors='replace') if (d / 'CHANGES.md').exists() else '(missing)'}"]
    for rel in ch["new"]:
        parts.append(f"===== {rel} (new) =====\n{(d / rel).read_text(errors='replace')}")
    for rel in ch["changed"]:
        old = (RELEASES / base / rel).read_text(errors="replace").splitlines(keepends=True)
        new = (d / rel).read_text(errors="replace").splitlines(keepends=True)
        diff = "".join(difflib.unified_diff(old, new, f"{base}/{rel}", f"next/{rel}", n=5))
        parts.append(f"===== {rel} (changed since {base}; unified diff) =====\n{diff}")
    if ch["unchanged"]:
        parts.append("===== unchanged since " + str(base) + " (already reviewed) =====\n" + ", ".join(ch["unchanged"]))
    s = "\n\n".join(parts)
    return s if len(s) <= cap else s[:cap] + "\n... (truncated)"


def release(cycle: int, base: str | None, review_md: str, considered: list[str]) -> str:
    """Freeze DEV as the next release. -> its version."""
    nums = [int(v[1:]) for v in releases()]
    ver = f"v{(max(nums) if nums else 0) + 1:03d}"
    part = RELEASES / f".{ver}.partial"
    shutil.rmtree(part, ignore_errors=True)
    (part / "tests").mkdir(parents=True)
    for rel, p in _files(DEV).items():
        shutil.copyfile(p, part / rel)
    for name in ("CHANGES.md",):
        if (DEV / name).exists():
            shutil.copyfile(DEV / name, part / name)
    (part / "REVIEW.md").write_text(review_md)
    files = {rel: _sha(part / rel) for rel in sorted(_files(part))}
    files.update({n: _sha(part / n) for n in ("CHANGES.md", "REVIEW.md") if (part / n).exists()})
    (part / "MANIFEST.json").write_text(json.dumps(
        {"version": ver, "cycle": cycle, "date": time.strftime("%Y-%m-%d %H:%M"), "base": base,
         "algorithms_considered": considered, "files": files}, indent=1))
    part.rename(RELEASES / ver)
    return ver


def keep_attempt(cycle: int, review_md: str) -> Path:
    """Move a working copy that did not pass review out of the way, with its last review. The humans can
    read it, and the next library run may continue from it (Cycle.toolsmith). -> its directory."""
    ATTEMPTS.mkdir(parents=True, exist_ok=True)
    dest = ATTEMPTS / f"c{cycle:03d}"
    k = 2
    while dest.exists():
        dest = ATTEMPTS / f"c{cycle:03d}_{k}"
        k += 1
    (DEV / "REVIEW.md").write_text(review_md)
    shutil.move(str(DEV), str(dest))
    return dest


# ------------------------------------------------------------------------------------------------ documents
README = """# Code library of this swarm

Reviewed and tested building blocks -- observing geometry, robust statistics, regression with
cross-validation, CCF utilities and the like -- harvested from this swarm's implementations, so that
later implementations import them instead of writing them again. Written by the toolsmith, reviewed by
a code reviewer and a numerical analyst before each release. Pure Python (NumPy, SciPy, Numba and the
rest of the allow-list); no native code.

* `CATALOG.md` -- the modules and functions of the latest release, and which algorithms use which release.
* `releases/vNNN/` -- a release: flat modules `lib_<topic>.py`, their tests in `tests/`, `CHANGES.md`,
  the reviews (`REVIEW.md`) and `MANIFEST.json` with the SHA-256 of every file. A release never changes.
* `dev/` -- the toolsmith's working copy of the next release while it is built and reviewed.
* `attempts/` -- work that did not pass review, kept for reference.

## For implementers

1. Import a module by its name: `from lib_stats import huber_location`. Do not copy library code into
   your files and do not write files named `lib_*.py`. Before every test run and review the orchestrator
   copies the modules your code imports (and the library modules they import) from the release your
   implementation is pinned to -- the latest one when it started -- into your directory, and into
   `reduction/` for imports there. They are then audited, hashed and run with your code.
2. Use a library function only where its documentation matches what your specification asks. Otherwise
   write your own code and say why in your notes. To change a library function, copy it into a module of
   your own under another name.
3. Reviewers see only the documented interfaces of the library modules you use and check that you use
   them as documented.

## For the toolsmith

* Building blocks only, never a whole method from one specification.
* The rules for algorithm code apply (`docs/ALGORITHM_INTERFACE.md` section 5): allow-listed packages
  only; no file, process, network or environment access; only information contained in the NEID L2
  files, so no external data tables (an atomic line list typed in with its citation and textbook
  formulae are fine); deterministic, with randomness only from a `seed` argument.
* Flat modules named `lib_<topic>.py`, which may import each other and nothing else that is local.
* Every public function documented: what it computes; every argument and result with shape, units and
  conventions (indices 0-based, times BJD_TDB in days, velocities in m/s unless stated); behaviour on
  NaN and on very few observations; where it came from (the algorithms it was harvested from) and the
  published method it implements.
* Every module tested in `tests/test_lib_<topic>.py`: `test_*` functions with plain `assert`, against
  known answers (analytic cases, invariances), running in seconds.
* Released functions keep their behaviour and parameters: add a new function, or a keyword argument
  whose default keeps the old behaviour. A bug fix is declared in `CHANGES.md`.

## Outside the swarm

A release is a folder of plain Python modules. Put it on the path
(`sys.path.insert(0, ".../workspace/codelib/releases/v003")`) and import. `bin/swarm.sh codelib --check
v003` runs a release's audit and tests again.
"""


def write_docs(reg: dict) -> None:
    """README.md and CATALOG.md (the latest release, and who uses which release)."""
    CODELIB.mkdir(parents=True, exist_ok=True)
    (CODELIB / "README.md").write_text(README)
    ver = latest()
    L = ["# Code library: catalog", ""]
    if not ver:
        L += ["No release yet. The toolsmith builds the first one at the end of a cycle in which at least two "
              "implementations passed review.", ""]
        (CODELIB / "CATALOG.md").write_text("\n".join(L))
        return
    man = manifest(ver)
    L += [f"Latest release: **{ver}** (cycle {man.get('cycle')}, {man.get('date')}). Code in `codelib/releases/{ver}/`; "
          "rules in `codelib/README.md`. Import a module by its name; the orchestrator copies it into your "
          "directory.", ""]
    for name, p in modules(RELEASES / ver).items():
        doc, items = api(p.read_text(errors="replace"))
        L += [f"## {name}", "", " ".join(doc.split("\n\n")[0].split()) or "(no docstring)", "",
              "| function | line | what it does |", "|---|---|---|"]
        L += [f"| `{sig.replace('|', '/')}` | {line} | {_first_sentence(d).replace('|', '/')} |" for _, line, sig, d in items]
        L.append("")
    used: dict[str, list[str]] = {}
    for pid, p in sorted((reg.get("proposals") or {}).items()):
        if p.get("library"):
            used.setdefault(p["library"], []).append(f"`{pid}` ({', '.join(p.get('library_modules') or []) or 'no modules'})")
    L += ["## Releases", "", "| release | cycle | date | new or changed files | algorithms pinned to it |", "|---|---|---|---|---|"]
    for v in reversed(releases()):
        m = manifest(v)
        ch = changes(m.get("base"), RELEASES / v)
        L.append(f"| {v} | {m.get('cycle')} | {m.get('date')} | {', '.join(ch['new'] + ch['changed']) or '-'} | "
                 f"{'; '.join(used.get(v, [])) or '-'} |")
    (CODELIB / "CATALOG.md").write_text("\n".join(L) + "\n")


def status() -> str:
    vers = releases()
    if not vers:
        return f"code library: no release yet ({CODELIB})"
    L = [f"code library: {len(vers)} release(s), latest {vers[-1]}; catalog: {CODELIB / 'CATALOG.md'}"]
    for v in vers:
        m = manifest(v)
        L.append(f"  {v}: cycle {m.get('cycle')}, {m.get('date')}, modules: {', '.join(modules(RELEASES / v))}")
    if DEV.is_dir():
        L.append(f"  a working copy is in {DEV} (a release in progress, or left by a stopped run)")
    return "\n".join(L)


def check_cli(which: str) -> int:
    """`bin/swarm.sh codelib --check vNNN|dev`"""
    if which != "dev" and which not in releases():
        print(f"no release {which}; releases: {', '.join(releases()) or 'none'}")
        return 1
    d = DEV if which == "dev" else RELEASES / which
    if which != "dev":
        verify(which)
    text, ok = check(d, base=latest() if which == "dev" else None)
    print(text)
    return 0 if ok else 1
