"""Set-up shared by the swarm's offline tests: the repository on sys.path and as working directory,
a scratch directory, no API key, and check() / finish() for the ok / FAIL lines.

    from _common import check, finish, setup
    tmp = setup("codelib")          # before importing anything from swarm/
    ...
    check("what must hold", condition, details_shown_on_failure)
    finish(tmp)                     # exit status 1 if any check failed
"""
import os
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SMALL_SWARM = "tests/swarm/small_swarm.yaml"        # the configuration overlay all swarm tests use
_failed: list[str] = []


def setup(name: str) -> Path:
    """Make the repository importable and the working directory, drop any API key (nothing here
    may reach the real API), and return a new scratch directory under $TMPDIR."""
    os.environ.pop("ANTHROPIC_API_KEY", None)
    sys.path.insert(0, str(REPO))
    os.chdir(REPO)
    return Path(tempfile.mkdtemp(prefix=f"rvswarm_test_{name}_"))


def check(name: str, cond, detail="") -> None:
    """Print one line, `ok    name` or `FAIL  name :: detail`, and remember a failure."""
    print(("ok    " if cond else "FAIL  ") + name + (f" :: {detail}" if detail and not cond else ""), flush=True)
    if not cond:
        _failed.append(name)


def finish(tmp: Path) -> None:
    """Summary line and exit status. The scratch directory is deleted if everything passed and kept
    (and named) for inspection otherwise."""
    if _failed:
        print(f"{len(_failed)} CHECK(S) FAILED (scratch files kept in {tmp})")
        sys.exit(1)
    shutil.rmtree(tmp, ignore_errors=True)
    print("ALL PASSED")
    sys.exit(0)
