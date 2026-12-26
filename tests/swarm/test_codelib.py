"""Offline checks of swarm/codelib.py, the code library: its checks, releases, copying into
algorithms, documents. Everything happens in a scratch directory; the real workspace is not touched."""
from _common import check, finish, setup

tmp = setup("codelib")

import json                         # noqa: E402
import os                           # noqa: E402
import shutil                       # noqa: E402
import subprocess                   # noqa: E402
import sys                          # noqa: E402
import types                        # noqa: E402
from pathlib import Path            # noqa: E402

from swarm import codelib as CL     # noqa: E402
from swarm import tools as T        # noqa: E402

ws = tmp / "workspace"
CL.CODELIB = ws / "codelib"
CL.RELEASES, CL.DEV, CL.ATTEMPTS = CL.CODELIB / "releases", CL.CODELIB / "dev", CL.CODELIB / "attempts"
T.WORKSPACE = ws


def write(p: Path, s: str):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s)


LIB_A = '''"""Robust statistics."""
import numpy as np

from lib_b import centre


def spread(x, scale=1.4826):
    """Median absolute deviation of x times `scale` (float64)."""
    x = centre(np.asarray(x, dtype=np.float64))
    return scale * np.nanmedian(np.abs(x))


def _helper(x):
    return x
'''
LIB_B = '''"""Centring."""
import numpy as np


def centre(x):
    """x minus its median, ignoring NaN."""
    return x - np.nanmedian(x)
'''
TEST_A = '''import numpy as np
from lib_a import spread


def test_spread():
    assert abs(spread(np.array([1.0, 2.0, 3.0])) - 1.4826) < 1e-12
'''
TEST_B = '''import numpy as np
from lib_b import centre


def test_centre():
    assert np.allclose(centre(np.array([1.0, 2.0, 3.0])), [-1, 0, 1])
'''

# 1. a first release from a working copy
CL.prepare_dev(None)
check("prepare_dev without a release: empty tests/ and CHANGES.md",
      (CL.DEV / "tests").is_dir() and (CL.DEV / "CHANGES.md").exists() and not CL.modules(CL.DEV))
write(CL.DEV / "lib_a.py", LIB_A)
write(CL.DEV / "lib_b.py", LIB_B)
write(CL.DEV / "tests" / "test_lib_a.py", TEST_A)
write(CL.DEV / "tests" / "test_lib_b.py", TEST_B)
text, good = CL.check(CL.DEV)
check("a correct working copy passes the checks and its tests", good and "2 passed, 0 failed" in text, text)
ch = CL.changes(None, CL.DEV)
check("changes against no release: everything new", sorted(ch["new"]) == ["lib_a.py", "lib_b.py", "tests/test_lib_a.py",
                                                                         "tests/test_lib_b.py"], ch)
v = CL.release(1, None, "# review\n", ["c001_P05", "c001_P09"])
check("first release is v001 and complete", v == "v001" and CL.latest() == "v001" and CL.releases() == ["v001"])
m = CL.manifest("v001")
check("MANIFEST lists every file with its hash", set(m["files"]) == {"lib_a.py", "lib_b.py", "tests/test_lib_a.py",
                                                                    "tests/test_lib_b.py", "CHANGES.md", "REVIEW.md"}
      and m["algorithms_considered"] == ["c001_P05", "c001_P09"])
CL.verify("v001")
check("a .partial directory is not a release", (CL.RELEASES / ".v002.partial").mkdir() is None and CL.releases() == ["v001"])
shutil.rmtree(CL.RELEASES / ".v002.partial")

# 2. copying into an algorithm: exactly what is imported, through lib_a -> lib_b
alg = ws / "algorithms" / "c002_P01"
write(alg / "algorithm.py", "import numpy as np\nfrom lib_a import spread\n\ndef run(ctx):\n    pass\n")
write(alg / "lib_stale.py", "# left over\n")
res = CL.sync(alg, "v001")
check("sync copies the imported module and what it imports", res["modules"] == ["lib_a", "lib_b"]
      and (alg / "lib_b.py").read_text() == LIB_B and not res["missing"], res)
check("sync removes library files that are not imported", not (alg / "lib_stale.py").exists())
write(alg / "helper.py", "import lib_zzz\n")
res = CL.sync(alg, "v001")
check("a module not in the release is reported", res["missing"] == ["lib_zzz"] and "NOT IN THE RELEASE: lib_zzz"
      in CL.sync_note(res, "algorithms/c002_P01/"), res)
(alg / "helper.py").unlink()
write(alg / "algorithm.py", "def run(ctx):\n    pass\n")
res = CL.sync(alg, "v001")
check("no import: no library file left", res["modules"] == [] and not list(alg.glob("lib_*.py")))
check("an algorithm not pinned to a release is left alone",
      CL.sync(alg, None)["version"] is None and (write(alg / "lib_own.py", "x = 1\n") or True)
      and CL.sync(alg, None) and (alg / "lib_own.py").exists())
(alg / "lib_own.py").unlink()

# 3. a changed release is refused
write(alg / "algorithm.py", "from lib_b import centre\n")
with open(CL.RELEASES / "v001" / "lib_b.py", "a") as fh:
    fh.write("# edited\n")
try:
    CL.sync(alg, "v001")
    check("an edited release is refused", False)
except RuntimeError as e:
    check("an edited release is refused", "differs from its MANIFEST" in str(e), str(e))
(CL.RELEASES / "v001" / "lib_b.py").write_text(LIB_B)
CL.verify("v001")

# 4. the automatic checks catch what they should
def bad(name, files, expect, base=None):
    shutil.rmtree(CL.DEV, ignore_errors=True)
    CL.prepare_dev(base)
    for rel, s in files.items():
        if s is None:
            (CL.DEV / rel).unlink()
        else:
            write(CL.DEV / rel, s)
    text, good = CL.check(CL.DEV, base=base, timeout_s=8)
    check(f"checks: {name}", not good and expect in text, text[-600:])


bad("module without docstring", {"lib_c.py": "def f(x):\n    '''doc'''\n    return x\n",
                                 "tests/test_lib_c.py": "from lib_c import f\ndef test_f():\n    assert f(1) == 1\n"},
    "the module has no docstring")
bad("public function without docstring", {"lib_c.py": '"""m"""\ndef f(x):\n    return x\n',
                                          "tests/test_lib_c.py": "def test_f():\n    pass\n"}, "`f` has no docstring")
bad("forbidden import", {"lib_c.py": '"""m"""\nimport os\n', "tests/test_lib_c.py": "def test_f():\n    pass\n"},
    "import of 'os' is not allowed")
bad("file access in a test", {"lib_c.py": '"""m"""\n', "tests/test_lib_c.py": "def test_f():\n    open('x')\n"},
    "use of builtin 'open' is not allowed")
bad("module without tests", {"lib_c.py": '"""m"""\n'}, "no test file tests/test_<module>.py for: lib_c")
bad("wrong module name", {"helpers.py": '"""m"""\n'}, "library modules are named lib_<topic>.py")
bad("sub-directory", {"sub/lib_x.py": '"""m"""\n'}, "sub-directory sub/ is not allowed")
bad("failing test", {"lib_c.py": '"""m"""\n', "tests/test_lib_c.py": "def test_f():\n    assert 1 == 2\n"},
    "TESTS: FAILED")
bad("slow tests", {"lib_c.py": '"""m"""\n', "tests/test_lib_c.py": "import time\ndef test_f():\n    time.sleep(30)\n"},
    "did not finish within 8 s")
bad("released module removed", {"lib_b.py": None, "lib_a.py": LIB_A.replace("from lib_b import centre", "")},
    "lib_b.py: a released module was removed", base="v001")
bad("released function removed", {"lib_b.py": '"""Centring."""\n'}, "released `centre` was removed", base="v001")
bad("released parameter removed", {"lib_a.py": LIB_A.replace("def spread(x, scale=1.4826)", "def spread(x)")},
    "lost released parameter(s) ['scale']", base="v001")
bad("new parameter without default", {"lib_a.py": LIB_A.replace("def spread(x, scale=1.4826)",
                                                                "def spread(x, w, scale=1.4826)")},
    "new parameter(s) without a default ['w']", base="v001")
shutil.rmtree(CL.DEV)
CL.prepare_dev("v001")
write(CL.DEV / "lib_a.py", LIB_A.replace("def spread(x, scale=1.4826)", "def spread(x, scale=1.4826, axis=None)")
      + '\n\ndef iqr(x):\n    """Inter-quartile range of x."""\n    return 0.0\n')
text, good = CL.check(CL.DEV, base="v001")
check("checks: a new keyword argument with a default and a new function are fine", good, text)

# 5. what the reviewers read, the second release
mat = CL.review_material("v001", CL.DEV)
check("review material: changed module as a diff, unchanged ones listed",
      "lib_a.py (changed since v001; unified diff)" in mat and "+def iqr(x):" in mat
      and "unchanged since v001" in mat and "lib_b.py" in mat.split("unchanged since v001")[1], mat[-800:])
v2 = CL.release(2, "v001", "# review 2\n", ["c002_P01"])
check("second release is v002 with base v001", v2 == "v002" and CL.manifest("v002")["base"] == "v001")

# 6. interfaces for reviewers, the inventory for the toolsmith, the catalog
write(alg / "algorithm.py", "from lib_a import spread\n\ndef run(ctx):\n    '''Entry.'''\n    return spread([1.0])\n")
CL.sync(alg, "v002")
iface = CL.interface(alg, "v002")
check("interface: signatures and docstrings, not the code",
      "`spread(x, scale=1.4826, axis=None)`" in iface and "Median absolute deviation" in iface
      and "np.nanmedian(np.abs" not in iface and "_helper" not in iface, iface)
big = tmp / "big_library"                              # a release far longer than a review needs
write(big / "lib_long.py", '"""Long module."""\n' + "".join(
    f'\n\ndef f{i:03d}(x):\n    """Function {i}. {"Its documentation. " * 60}"""\n    return x\n' for i in range(300)))
write(big / "algorithm.py", "import lib_long\n\n\ndef run(ctx):\n    return lib_long.f299(1.0)\n")
iface = CL.interface(big, "v002")
check("interface: whatever the code uses is documented in full, however long the library; the rest by name",
      "`f299(x)`\nFunction 299." in iface and "truncated" not in iface and "Function 298." not in iface
      and "Not used by this code: f000, f001" in iface and "f298." in iface, (len(iface), iface[-300:]))
mat = CL.review_material(None, big)
check("review material: a large new module reaches the library's reviewers whole",
      len(mat) > 300000 and "def f299(x):" in mat and "truncated" not in mat[-40:], (len(mat), mat[-80:]))
inv = CL.inventory([alg], {"c002_P01": "a title"})
check("inventory: own functions with lines, library modules named but not listed",
      "line 3: `run(ctx)` -- Entry." in inv and "already uses the library: lib_a, lib_b" in inv and "spread(x" not in inv, inv)
reg = {"proposals": {"c002_P01": {"library": "v002", "library_modules": ["lib_a", "lib_b"]}}}
CL.write_docs(reg)
cat = (CL.CODELIB / "CATALOG.md").read_text()
check("catalog: latest release, its functions, releases with who uses them",
      "Latest release: **v002**" in cat and "| `iqr(x)` |" in cat and "| v002 | 2 |" in cat
      and "`c002_P01` (lib_a, lib_b)" in cat and "| v001 | 1 |" in cat, cat)
check("README written", "## For implementers" in (CL.CODELIB / "README.md").read_text())

# 7. agent tools: lib_*.py names reserved; run_library_tests on the working copy
ts = T.Toolset(read_roots=[], write_roots=["algorithms/c002_P01"], reserved_names=CL.RESERVED)
body, err = ts.execute("write_file", {"path": "algorithms/c002_P01/lib_a.py", "content": "x"})
check("an implementer cannot write lib_*.py", err and "reserved for the code library" in body, body)
body, err = ts.execute("write_file", {"path": "algorithms/c002_P01/mylib.py", "content": "x = 1\n"})
check("other names stay writable", not err, body)
ts2 = T.Toolset(read_roots=[], write_roots=["codelib/dev"], library_tests=CL.DEV)
names = [d["name"] for d in ts2.definitions()]
body, err = ts2.execute("run_library_tests", {})
check("the toolsmith has run_library_tests and it reports", "run_library_tests" in names and "run_tests" not in names
      and "TESTS: passed" in body, body[-400:])
body, err = ts2.execute("run_tests", {})
check("run_tests is not available to the toolsmith", err, body)

# 8. a rejected working copy is kept aside
dest = CL.keep_attempt(3, "# rejected\n")
check("keep_attempt moves the working copy", dest.name == "c003" and not CL.DEV.exists()
      and (dest / "REVIEW.md").read_text() == "# rejected\n")
print(CL.status())

print("--- which Python tests algorithms and library modules")
real_run, real_root, seen = subprocess.run, T.ROOT, []
subprocess.run = lambda cmd, **kw: (seen.append(cmd[0]), types.SimpleNamespace(stdout="", stderr="", returncode=1))[1]
T.ROOT = tmp                                                 # run_toy clears ROOT/state/toy_runs/<algorithm>
try:
    for value in ("/shared/env/bin/python", ""):             # set by config/cluster.env; empty: no such environment here
        os.environ["RVSWARM_ALGORITHM_PYTHON"] = value
        T.run_toy(ws / "algorithms" / "c001_X1")
        CL.check(CL.RELEASES / CL.latest())
finally:
    subprocess.run, T.ROOT = real_run, real_root
    del os.environ["RVSWARM_ALGORITHM_PYTHON"]
check("self-tests and library tests use the cluster's environment if it is there, else the orchestrator's Python",
      seen == ["/shared/env/bin/python"] * 2 + [sys.executable] * 2, seen)

finish(tmp)
