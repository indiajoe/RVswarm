"""Runs the test functions of a code library directory (swarm/codelib.py calls it in a subprocess):

    python -I -B swarm/codelib_runner.py LIBRARY_DIR

Imports each tests/test_*.py with the library's modules importable by name and calls every function whose
name starts with test_. Prints one line per test and a summary; exit status 1 if any test failed.
"""
import importlib
import sys
import time
import traceback
from pathlib import Path


def main() -> int:
    lib = Path(sys.argv[1]).resolve()
    tests = sorted((lib / "tests").glob("test_*.py"))
    sys.path[:0] = [str(lib), str(lib / "tests")]
    passed, failed = 0, []
    t_all = time.time()
    for f in tests:
        try:
            mod = importlib.import_module(f.stem)
        except Exception:                                   # noqa: BLE001 -- reported, not raised
            failed.append(f"{f.stem} (import)")
            print(f"FAIL  {f.stem}: the test file does not import\n{traceback.format_exc(limit=8)}", flush=True)
            continue
        for name in sorted(n for n in vars(mod) if n.startswith("test_") and callable(vars(mod)[n])):
            t0 = time.time()
            try:
                vars(mod)[name]()
            except Exception:                               # noqa: BLE001
                failed.append(f"{f.stem}.{name}")
                print(f"FAIL  {f.stem}.{name}\n{traceback.format_exc(limit=8)}", flush=True)
                continue
            passed += 1
            print(f"ok    {f.stem}.{name} ({time.time() - t0:.2f} s)", flush=True)
    print(f"{passed} passed, {len(failed)} failed in {time.time() - t_all:.1f} s"
          + (": " + ", ".join(failed) if failed else ""), flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
