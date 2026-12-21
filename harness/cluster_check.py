"""Check the set-up on the cluster before evaluations are submitted (RUNBOOK section 4.2).

    bin/check_cluster.sh          on a login node of the cluster

It prints one line per finding, OK, WARN or FAIL, and exits with status 1 if anything failed:

  python     the Python that runs the harness
  slurm      sbatch, and the account and partitions the jobs go to
  data       the curated L2 directory: its neidL2_*.fits files, none of them a link out of it
  store      the compact store holds exactly those files; its development and sealed parts
  resources  the caps per evaluation; the evaluations waiting to be submitted
  container  one process started exactly as an algorithm is started in an evaluation
             (harness/evaluate.py). It must be able to run its Python, import the packages
             algorithms may use, build and load C, C++ and Fortran code as ctx.native_library
             does, and read the store and the L2 files. It must NOT see the rest of this
             repository (secrets/, state/, workspace/, config/), the directories around it, your
             home and scratch directories, another run's directory, or the job's environment.
             A reachable network is a warning.

When nothing failed, state/cluster_check.ok records the set-up that passed (container command and
image, data directory, store). bin/submit_eval.sh submits nothing while the set-up differs from it.
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import importlib
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
from pathlib import Path

from . import config

OK_FILE = "cluster_check.ok"                       # in state/
REQUIRED = ("numpy", "scipy", "astropy")           # what the harness's runner itself imports
LANG_OF = {".c": "c", ".cpp": "cpp", ".cc": "cpp", ".cxx": "cpp", ".f": "fortran", ".for": "fortran",
           ".f90": "fortran", ".f95": "fortran", ".f03": "fortran", ".f08": "fortran", ".jl": "julia"}
LANG_NAME = {"c": "C", "c_openmp": "C with OpenMP", "cpp": "C++", "fortran": "Fortran", "julia": "Julia"}
# one function probe_add(a, b) = a + b per language, built and loaded the way ctx.native_library does it
SOURCES = {
    "c": ("probe.c", "int probe_add(int a, int b) { return a + b; }\n"),
    "c_openmp": ("probe.c", "#include <omp.h>\nint probe_add(int a, int b) {\n  int n = 0;\n"
                 "#pragma omp parallel reduction(+:n)\n  n += 1;\n"
                 "  return (n > 0 && omp_get_max_threads() > 0) ? a + b : -1;\n}\n"),
    "cpp": ("probe.cpp", "#include <vector>\nextern \"C\" int probe_add(int a, int b) {\n"
            "  std::vector<int> v{a, b};\n  return v[0] + v[1];\n}\n"),
    "fortran": ("probe.f90", "function probe_add(a, b) bind(c, name='probe_add') result(r)\n"
                "  use iso_c_binding\n  integer(c_int), value :: a, b\n  integer(c_int) :: r\n"
                "  r = a + b\nend function probe_add\n"),
}


def _err(e: BaseException, n: int = 400) -> str:
    return f"{type(e).__name__}: {e}"[-n:]


# ============================================================ inside the container (the probe)
def probe(spec: dict) -> dict:
    """What an algorithm process can do and see. Runs inside the container."""
    r: dict = {"python": sys.version.split()[0], "executable": sys.executable}
    r["env"] = {k: os.environ.get(k) for k in ("PYTHONPATH", "OMP_NUM_THREADS")}
    r["env_leaks"] = sorted(k for k in os.environ if k.startswith(("RVSWARM", "NEID", "ANTHROPIC", "SLURM")))
    try:
        r["processes_visible"] = sum(1 for x in os.listdir("/proc") if x.isdigit())
    except OSError:
        r["processes_visible"] = None
    r["packages"] = {}
    for name in spec["packages"]:
        try:
            importlib.import_module(name)
            r["packages"][name] = "ok"
        except BaseException as e:                 # an import can raise anything, even SystemExit
            r["packages"][name] = _err(e, 200)
    r["native"] = {}
    try:
        from harness.runner import Context
        for lang, alg_dir in spec["native"].items():
            scratch = Path(spec["scratch"]) / lang     # one library file per language: dlopen caches by path
            try:
                scratch.mkdir(exist_ok=True)
                ctx = Context(None, scratch, 1, False, 60.0, 0, 1000, alg_dir=Path(alg_dir))
                f = ctx.native_library(openmp=(lang == "c_openmp")).probe_add
                f.restype, f.argtypes = ctypes.c_int, [ctypes.c_int, ctypes.c_int]
                r["native"][lang] = "ok" if f(2, 3) == 5 else "the compiled function returned a wrong result"
            except BaseException as e:
                r["native"][lang] = _err(e)
        r["harness"] = "ok"
    except BaseException as e:
        r["harness"] = _err(e)
    if spec.get("store_dir"):
        try:
            from harness.backends import StoreBackend
            be = StoreBackend(spec["store_dir"], spec["l2_dir"])
            be.ccf([0])
            be.spectrum(0, orders=[60])
            r["data"] = f"ok: {be.time.size} observations; CCFs and a spectrum read"
        except BaseException as e:
            r["data"] = _err(e)
    r["visible"] = []                              # these are files: a container shows them only if it mounts them
    for label, path in spec["hidden"]:
        try:
            os.stat(path)                          # nothing is read
            r["visible"].append(label)
        except OSError:
            pass
    r["writable"] = {}
    for label, d in (("run directory", spec["scratch"]), ("home", os.path.expanduser("~")), ("/tmp", "/tmp")):
        try:
            p = Path(d) / f".rvswarm_probe_{os.getpid()}"
            p.write_text("x")
            p.unlink()
            r["writable"][label] = True
        except OSError:
            r["writable"][label] = False
    r["network"] = []
    for host in ("1.1.1.1", "8.8.8.8"):
        try:
            socket.create_connection((host, 53), timeout=3).close()
            r["network"].append(host)
        except OSError:
            pass
    if spec.get("gpu"):
        try:
            import torch
            r["gpu"] = f"torch sees {torch.cuda.device_count()} GPU(s)" if torch.cuda.is_available() else "torch sees no GPU"
        except BaseException as e:
            r["gpu"] = "torch not importable: " + _err(e, 200)
    return r


# ============================================================ on the host
class Report:
    def __init__(self):
        self.fails = 0

    def __call__(self, level: str, what: str, text: str) -> None:
        self.fails += level == "FAIL"
        print(f"{level:5s} {what:10s} {text}", flush=True)


def _real(p) -> str:
    return os.path.realpath(str(p))


def _within(p, top) -> bool:
    a, b = _real(p), _real(top)
    return a == b or a.startswith(b.rstrip(os.sep) + os.sep)


def first_file(top: Path, avoid: list, max_entries: int = 3000) -> Path | None:
    """A regular file under top (breadth first, links not followed) outside every path in avoid."""
    queue, seen = [Path(top)], 0
    while queue and seen < max_entries:
        d = queue.pop(0)
        try:
            entries = sorted(os.scandir(d), key=lambda e: e.name)
        except OSError:
            continue
        for e in entries:
            seen += 1
            p = Path(e.path)
            if any(_within(p, a) for a in avoid):
                continue
            try:
                if e.is_file(follow_symlinks=False):
                    return p
                if e.is_dir(follow_symlinks=False):
                    queue.append(p)
            except OSError:
                continue
    return None


def stamp(cfg: dict | None = None) -> str:
    """Identity of the set-up a check passes: container command and image, data directory, store."""
    cfg = cfg or config.load()
    parts = [os.environ.get("RVSWARM_SANDBOX_CMD", "").strip(), os.environ.get("RVSWARM_ALLOW_UNSANDBOXED", ""),
             cfg["data"]["l2_dir"], cfg["data"]["store_dir"]]
    img = os.environ.get("RVSWARM_SANDBOX_IMAGE", "").strip()
    if img and os.path.exists(img):
        st = os.stat(img)
        parts += [str(st.st_size), str(int(st.st_mtime))]
    mf = Path(cfg["data"]["store_dir"]) / "manifest.json"
    parts.append(mf.read_text() if mf.exists() else "")
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()[:16]


def before_submit() -> int:
    """Called by bin/submit_eval.sh: 0 if the check passed with the present set-up and the store's
    spectra are all still there (Roar's scratch purges files unread for 30 days), else 1."""
    import numpy as np
    cfg = config.load()
    ok = config.STATE / OK_FILE
    if not ok.exists() or ok.read_text().strip() != stamp(cfg):
        print("Refusing to submit: bin/check_cluster.sh has not passed with the present container, data set and\n"
              "store. Run it, fix what it reports, and submit again (RUNBOOK section 4.2).", file=sys.stderr)
        return 1
    l2 = Path(cfg["data"]["l2_dir"])
    rel = np.load(Path(cfg["data"]["store_dir"]) / "index.npz", allow_pickle=False)["relpath"]
    missing = [str(r) for r in rel if not (l2 / str(r)).is_file()]
    if missing:
        print(f"Refusing to submit: {len(missing)} of the {len(rel)} spectra of the store are missing from {l2}\n"
              f"(for example {missing[0]}). Scratch purges files that have not been read for 30 days: copy them\n"
              "back from your other copy (RUNBOOK section 4.0).", file=sys.stderr)
        return 1
    return 0


def languages_in_use() -> dict[str, list[str]]:
    """Native languages of the algorithms in workspace/algorithms -> the algorithms using them."""
    use: dict[str, set] = {}
    for d in sorted((config.WORKSPACE / "algorithms").glob("*")):
        for nat in (d / "native", d / "reduction" / "native"):
            if nat.is_dir():
                for p in nat.iterdir():
                    if p.suffix.lower() in LANG_OF:
                        use.setdefault(LANG_OF[p.suffix.lower()], set()).add(d.name)
    return {k: sorted(v) for k, v in use.items()}


def check_slurm(R: Report) -> None:
    env = os.environ.get
    acct, part = env("RVSWARM_SBATCH_ACCOUNT", ""), env("RVSWARM_SBATCH_PARTITION", "")
    if not shutil.which("sbatch"):
        R("WARN", "slurm", "sbatch not found here: submit from a login node of the cluster")
        return
    R("OK", "slurm", f"sbatch found; jobs go to account {acct or '(default)'}, partition {part or '(default)'}; "
                     f"GPU jobs to partition {env('RVSWARM_SBATCH_GPU_PARTITION', '') or '(default)'} with "
                     f"{env('RVSWARM_SBATCH_GPU_FLAG', '')} (GPU settings unverified)")
    user = env("USER") or env("LOGNAME") or ""
    if acct and user and shutil.which("sacctmgr"):
        try:
            out = subprocess.run(["sacctmgr", "-nP", "show", "assoc", f"user={user}", "format=account"],
                                 capture_output=True, text=True, timeout=60).stdout.split()
            if out and acct not in out:
                R("WARN", "slurm", f"account {acct} is not among your SLURM accounts ({', '.join(sorted(set(out)))})")
        except (OSError, subprocess.SubprocessError):
            pass


def check_data(R: Report, cfg: dict) -> list[Path] | None:
    from . import l2io
    l2 = Path(cfg["data"]["l2_dir"])
    if not l2.is_dir():
        R("FAIL", "data", f"{l2} does not exist here. Set NEID_DATA_DIR in config/local.env (RUNBOOK 3.2).")
        return None
    files = sorted(l2.rglob("neidL2_*.fits"))
    if not files:
        R("FAIL", "data", f"no neidL2_*.fits under {l2}")
        return None
    days = sorted({int(l2io.jd_from_filename(f) + 0.5) for f in files})      # civil days, for the summary
    names = sorted(f.name for f in files)
    R("OK", "data", f"{len(files)} files neidL2_*.fits in {l2} ({names[0][7:15]} to {names[-1][7:15]}, "
                    f"{len(days)} different dates)")
    if str(l2) == "/workspace/NEIDData":
        R("WARN", "data", "these are the development sample files, not this swarm's curated set (NEID_DATA_DIR)")
    out = [f for f in files if f.is_symlink() and not _within(f, l2)]
    if out:
        R("FAIL", "data", f"{len(out)} files are links that lead out of {l2} (for example {out[0].name} -> "
                          f"{_real(out[0])}). The ingest and the container cannot use them: copy the files in.")
    bad = [f for f in files if not os.access(f, os.R_OK)]
    if bad:
        R("FAIL", "data", f"{len(bad)} files cannot be read (for example {bad[0]})")
    return files


def check_store(R: Report, cfg: dict, files: list[Path] | None) -> bool:
    import numpy as np
    store, l2 = Path(cfg["data"]["store_dir"]), Path(cfg["data"]["l2_dir"])
    mf = store / "manifest.json"
    if not mf.exists():
        R("FAIL", "store", f"{store} has not been built yet: bin/submit_ingest.sh 10 (RUNBOOK 4)")
        return False
    m = json.loads(mf.read_text())
    z = np.load(store / "index.npz", allow_pickle=False)
    if files is not None and int(m["n_obs"]) != len(files):
        R("FAIL", "store", f"{store} holds {m['n_obs']} observations but {l2} has {len(files)} files: it was "
                           f"built from other data. Delete {store} and build it again (bin/submit_ingest.sh).")
        return False
    missing = [str(r) for r in z["relpath"] if not (l2 / str(r)).exists()]
    if missing:
        R("FAIL", "store", f"{len(missing)} files of the store are not in {l2} (for example {missing[0]})")
        return False
    from . import evaluate
    p = cfg["partitions"]
    days, sealed_d, blocks = evaluate.sealed_split(z["day"], p)
    sealed = np.isin(z["day"], days[sealed_d])
    R("OK", "store", f"{store}: {m['n_obs']} observations on {m['n_days']} observing days; development data "
                     f"(screen and full stages) {int((~sealed).sum())} observations on {int((~sealed_d).sum())} "
                     f"days, sealed {int(sealed.sum())} on {int(sealed_d.sum())} days")
    R("OK", "store", f"sealed: {len(blocks)} blocks of {p['sealed_block_days']} days drawn with seed "
                     f"{p['sealed_seed']} (partitions in config/harness.yaml): "
                     + ", ".join(f"{_date(np.ceil(a))} to {_date(np.ceil(b) - 1)}" for a, b in blocks))
    return True


def _date(day: float) -> str:
    """A day number of the store (JD rolled over at 12 UT) as a calendar date; other numbers as they are."""
    import datetime
    if day < 2_400_000:
        return f"{day:.0f}"
    return str((datetime.datetime(1970, 1, 1) + datetime.timedelta(days=day - 2440587.5)).date())


def check_resources(R: Report, cfg: dict) -> None:
    c = cfg["resources"]
    R("OK", "resources", f"per evaluation at most {c['max_cpus']} CPUs, {c['max_mem_gb']} GB, {c['max_gpus']} GPU, "
                         f"{c['max_hours']['screen']} / {c['max_hours']['full']} / {c['max_hours']['sealed']} h "
                         "(screen / full / sealed)")
    tickets = []
    for p in sorted(config.QUEUE.glob("*.json")):
        try:
            tickets.append(json.loads(p.read_text()))
        except (OSError, json.JSONDecodeError):
            R("WARN", "resources", f"unreadable ticket {p.name}")
    if tickets:
        cpu_h = sum(t["cpus"] * t["minutes"] / 60 for t in tickets)
        R("OK", "resources", f"{len(tickets)} evaluations queued, reserving at most {cpu_h:.0f} core-hours in all "
                             "(most finish far sooner)")
    for t in tickets:
        if t["cpus"] > c["max_cpus"] or t["mem_gb"] > c["max_mem_gb"] or t["gpus"] > c["max_gpus"]:
            R("WARN", "resources", f"{t['alg_id']} / {t['stage']} was queued under larger caps: {t['cpus']} CPUs, "
                                   f"{t['mem_gb']} GB, {t['gpus']} GPU (the job asks SLURM for that)")


def check_container(R: Report, cfg: dict, store_ok: bool) -> None:
    from . import evaluate
    cmd = os.environ.get("RVSWARM_SANDBOX_CMD", "").strip()
    image = os.environ.get("RVSWARM_SANDBOX_IMAGE", "").strip()
    if not cmd:
        why = ""
        if image:
            why = (f" The image {image} does not exist (bin/pull_sandbox_image.sh)." if not os.path.isfile(image)
                   else " The command apptainer was not found.")
        if os.environ.get("RVSWARM_ALLOW_UNSANDBOXED") == "1":
            R("WARN", "container", "none: algorithm code runs WITHOUT a container (RVSWARM_ALLOW_UNSANDBOXED=1)." + why)
        else:
            R("FAIL", "container", "none, so evaluations on real data refuse to run (RUNBOOK 10.3)." + why)
        return
    print(f"{'':16s}command: {cmd}", flush=True)
    # a run directory like those of an evaluation (bin/eval_job.sbatch, harness/evaluate.py), a second
    # run's directory beside it, and a code snapshot with small native sources
    root = Path(os.environ.get("RVSWARM_WORKDIR") or os.environ.get("RVSWARM_SCRATCH") or config.STATE / "scratch")
    work = root / f"rvswarm_check_{os.getpid()}"
    try:
        run, other, snap = work / f"run0_{secrets.token_hex(8)}", work / f"run1_{secrets.token_hex(8)}", work / "snap"
        (run / "scratch").mkdir(parents=True)
        other.mkdir()
        (other / "out.npz").write_text("another run's output")
        langs = [str(x).lower() for x in (cfg["audit"].get("native") or {}).get("languages", [])]
        native = {}
        for lang, (name, src) in SOURCES.items():
            if (lang.split("_")[0]) in langs:
                (snap / lang / "native").mkdir(parents=True)
                (snap / lang / "native" / name).write_text(src)
                native[lang] = str(snap / lang)
        packages = [str(x) for x in cfg["audit"]["allowed_imports"]]
        if "julia" in langs:
            packages.append("juliacall")
        l2, store = cfg["data"]["l2_dir"], cfg["data"]["store_dir"]
        harness_dir, pyenv = config.ROOT / "harness", Path(sys.executable).parent.parent
        bound = [harness_dir, run, snap, l2, store, pyenv]
        hidden: list[tuple[str, str]] = []

        def hide(label: str, p) -> None:
            if p is not None and Path(p).is_file() and not any(_within(p, b) for b in bound):
                hidden.append((label, _real(p)))

        hide("this repository", config.ROOT / "README.md")
        hide("config/", config.ROOT / "config" / "harness.yaml")
        hide("secrets/", config.SECRET_FILE)
        hide("state/", first_file(config.STATE, [root, config.STATE / "truth"]))
        hide("state/truth/ (the hidden planets)", first_file(config.STATE / "truth", []))
        hide("workspace/", config.WORKSPACE / "docs" / "PROBLEM_BRIEF.md")
        hide("the algorithms' code", first_file(config.WORKSPACE / "algorithms", []))
        hide("the directory around the repository", first_file(config.ROOT.parent, [config.ROOT] + bound))
        hide("your home directory", first_file(Path.home(), bound, 300))
        user = os.environ.get("USER") or os.environ.get("LOGNAME") or ""
        for label, d in (("your work directory", f"/storage/work/{user}"), ("your scratch directory", f"/scratch/{user}")):
            if user and os.path.isdir(d):
                hide(label, first_file(Path(d), [config.ROOT] + bound, 1000))
        hide("another run's directory", other / "out.npz")
        toy = cfg["data"].get("toy_l2_dir")      # the implementers' test spectra: never in an evaluation
        if toy and os.path.isdir(toy):
            hide("the test spectra", first_file(Path(toy), [], 300))
        hide("the test spectra's store", Path(cfg["data"]["toy_store_dir"]) / "manifest.json")
        spec = {"packages": packages, "native": native, "scratch": str(run / "scratch"), "hidden": hidden,
                "store_dir": store if store_ok else "", "l2_dir": l2,
                "gpu": bool(os.environ.get("CUDA_VISIBLE_DEVICES"))}
        (run / "spec.json").write_text(json.dumps(spec))
        env = evaluate.run_env(run, snap, 1, (store, l2))      # the data an evaluation sees
        full = evaluate.sandbox_prefix(env) + [sys.executable, "-m", "harness.cluster_check", "--probe",
                                              str(run / "spec.json"), str(run / "report.json")]
        try:
            p = subprocess.run(full, env=env, cwd=str(run), capture_output=True, text=True, timeout=1200)
            err = (p.stderr or p.stdout or "").strip()
        except (OSError, subprocess.TimeoutExpired) as e:
            err = _err(e)
        if not (run / "report.json").exists():
            tail = " | ".join(err.splitlines()[-6:])
            hint = (" Your site may not allow a private network: set RVSWARM_SANDBOX_NET=\"\" in config/local.env."
                    if "net" in err.lower() else "")
            absent = [str(p) for p in (store, l2, pyenv) if not os.path.isdir(p)]
            if absent:
                hint += (" The container cannot mount directories that do not exist: " + ", ".join(absent)
                         + " (the store is built by bin/submit_ingest.sh).")
            R("FAIL", "container", f"the process did not start or did not finish: {tail[-900:]}.{hint}")
            return
        report_container(R, json.loads((run / "report.json").read_text()), spec, langs)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def report_container(R: Report, r: dict, spec: dict, langs: list[str]) -> None:
    pv = r.get("processes_visible")
    R("OK", "container", f"started: Python {r['python']} ({r['executable']})"
                         + (f"; {pv} processes visible" if pv is not None else ""))
    if pv is not None and pv > 50:
        R("WARN", "container", "the host's processes are visible: the command lacks --containall")
    if r.get("harness") != "ok":
        R("FAIL", "container", f"the harness cannot be imported inside: {r.get('harness')}")
    pk = r["packages"]
    bad = [k for k in REQUIRED if pk.get(k) != "ok"]
    if bad:
        R("FAIL", "container", "required packages missing: " + "; ".join(f"{k} ({pk.get(k)})" for k in bad))
    else:
        R("OK", "container", "numpy, scipy and astropy import")
    opt = [k for k, v in pk.items() if v != "ok" and k not in REQUIRED and k != "juliacall"]
    if opt:
        R("WARN", "container", "packages algorithms may import (audit.allowed_imports) but cannot: " + ", ".join(opt)
          + ". Install them in the Python environment, or take them out of audit.allowed_imports in "
            "config/harness.yaml so that ideas needing them wait for you.")
    use = languages_in_use()
    nat = dict(r.get("native") or {})
    if "julia" in langs:
        nat["julia"] = pk.get("juliacall", "not checked")
    good = [LANG_NAME[k] for k, v in nat.items() if v == "ok"]
    if good:
        R("OK", "container", "builds and loads native code: " + ", ".join(good))
    for k, v in nat.items():
        if v == "ok":
            continue
        users = use.get(k.split("_")[0], []) if k != "c_openmp" else []
        R("FAIL" if users else "WARN", "container",
          f"{LANG_NAME[k]} code cannot be built or loaded: {v}"
          + (f" -- needed by {', '.join(users)}" if users else
             f" (no algorithm uses it yet; or remove '{k.split('_')[0]}' from audit.native.languages)"
             if k != "c_openmp" else " (ctx.native_library(openmp=True) would fail)"))
    if spec.get("store_dir"):
        if str(r.get("data", "")).startswith("ok"):
            R("OK", "container", "reads the store and the L2 files: " + r["data"][4:])
        else:
            R("FAIL", "container", f"cannot read the store or the L2 files: {r.get('data')}")
    else:
        R("WARN", "container", "reading the data not checked (no store yet)")
    if r["visible"]:
        R("FAIL", "container", "CAN SEE " + ", ".join(r["visible"]) + ". The container mounts too much (RUNBOOK 10.3).")
    else:
        R("OK", "container", "cannot see " + ", ".join(lbl for lbl, _ in spec["hidden"]))
    leaks = [k for k in r["env_leaks"] if not k.startswith("SLURM")]
    if leaks:
        R("FAIL", "container", "sees the job's environment: " + ", ".join(leaks[:8]) + (" ..." if len(leaks) > 8 else ""))
    elif r["env_leaks"]:
        R("WARN", "container", "sees the SLURM variables of the job: " + ", ".join(r["env_leaks"][:5]))
    if r["env"].get("OMP_NUM_THREADS") != "1" or not r["env"].get("PYTHONPATH"):
        R("WARN", "container", f"the thread counts or PYTHONPATH do not reach the process ({r['env']}): --env missing?")
    w = r["writable"]
    if not w.get("run directory"):
        R("FAIL", "container", "cannot write in its own run directory")
    if not (w.get("home") and w.get("/tmp")):
        R("WARN", "container", f"cannot write in {', '.join(k for k in ('home', '/tmp') if not w.get(k))} "
                               "(caches of numba, jax or torch would fail)")
    if r["network"]:
        R("WARN", "container", "reaches the network (" + ", ".join(r["network"]) + "); RVSWARM_SANDBOX_NET")
    else:
        R("OK", "container", "no network")
    if "gpu" in r:
        R("OK" if r["gpu"].startswith("torch sees") and "no GPU" not in r["gpu"] else "WARN", "container", r["gpu"])


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stamp", action="store_true", help="print the identity of the present set-up and exit")
    ap.add_argument("--before-submit", action="store_true",
                    help="exit 1 (with the reason) unless the check passed with the present set-up and no "
                         "spectrum of the store is missing; used by bin/submit_eval.sh")
    ap.add_argument("--probe", nargs=2, metavar=("SPEC", "OUT"), help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if a.probe:                                    # inside the container
        spec = json.loads(Path(a.probe[0]).read_text())
        Path(a.probe[1]).write_text(json.dumps(probe(spec)))
        return
    if a.stamp:
        print(stamp())
        return
    if a.before_submit:
        sys.exit(before_submit())
    cfg = config.load()
    R = Report()
    R("OK", "python", f"{sys.executable} (Python {sys.version.split()[0]}) runs the harness")
    check_slurm(R)
    files = check_data(R, cfg)
    store_ok = check_store(R, cfg, files)
    if config.SECRET_FILE.exists():
        R("OK", "secret", "the harness secret exists (it seeds the hidden planets)")
    else:
        config.secret()
        R("OK", "secret", f"created the harness secret {config.SECRET_FILE} (it seeds the hidden planets)")
    check_resources(R, cfg)
    check_container(R, cfg, store_ok)
    ok = config.STATE / OK_FILE
    if R.fails:
        ok.unlink(missing_ok=True)
        print(f"\n{R.fails} problem(s): fix them and run bin/check_cluster.sh again. bin/submit_eval.sh submits "
              "nothing until this check passes.")
        sys.exit(1)
    ok.parent.mkdir(parents=True, exist_ok=True)
    ok.write_text(stamp(cfg) + "\n")
    print(f"\nNothing failed. Recorded in {ok}: bin/submit_eval.sh will now submit.")


if __name__ == "__main__":
    main()
