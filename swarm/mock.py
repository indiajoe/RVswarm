"""Canned replies for offline tests of the orchestration (RVSWARM_MOCK_LLM=1). No science here."""
from __future__ import annotations

import hashlib
import re

PROPOSAL = """---
title: Mock proposal {tag}
family_hint: indicator decorrelation
parents: []
uses: [indices]
reduction: {red}
resources: {{cpus: 2, mem_gb: 8, gpus: 0, hours: 1}}
predicted: {{rms_null_daily_ms: 0.5, min_transfer: 0.97, confidence: 0.3}}
---
# Mock proposal {tag}

## 1. The idea
Decorrelate the pipeline RV against FWHM, BIS and Ca II H&K.

## 3. Algorithm specification
1. Standardise the three indicators. 2. Least-squares fit on daily means. 3. Subtract per observation.

## Notebook
Remember this was a mock run.
"""

ALGO = '''"""Mock implementation: linear decorrelation against three indicators."""
import numpy as np


def run(ctx):
    ds = ctx.target
    X = np.column_stack([ds.scalar("FWHMMOD"), ds.scalar("BISMOD"), ds.activity("CaIIHK")[0]])
    X = (X - X.mean(0)) / (X.std(0) + 1e-12)
    A = np.column_stack([X, np.ones(ds.n_obs)])
    coef, *_ = np.linalg.lstsq(A, ds.rv_pipeline, rcond=None)
    ctx.metric("coef_fwhm", coef[0])
    return {"rv_clean": ds.rv_pipeline - X @ coef[:3]}
'''


RED = '''"""Mock reduction step. Products: fwhm, bis, cahk (one value per observation)."""
import numpy as np


def reduce(ctx):
    ds = ctx.target
    return {"fwhm": np.array(ds.scalar("FWHMMOD")), "bis": np.array(ds.scalar("BISMOD")),
            "cahk": np.array(ds.activity("CaIIHK")[0])}
'''

ALGO_RED = '''"""Mock implementation on top of a reduction step: linear decorrelation against its products."""
import numpy as np


def run(ctx):
    ds, p = ctx.target, ctx.reduction()
    X = np.column_stack([p["fwhm"], p["bis"], p["cahk"]])
    X = (X - X.mean(0)) / (X.std(0) + 1e-12)
    A = np.column_stack([X, np.ones(ds.n_obs)])
    coef, *_ = np.linalg.lstsq(A, ds.rv_pipeline, rcond=None)
    return {"rv_clean": ds.rv_pipeline - X @ coef[:3]}
'''


ALGO_LIB = '''"""Mock implementation using the code library: linear decorrelation against three indicators."""
import numpy as np
from lib_mock import standardise


def run(ctx):
    ds = ctx.target
    X = standardise(np.column_stack([ds.scalar("FWHMMOD"), ds.scalar("BISMOD"), ds.activity("CaIIHK")[0]]))
    A = np.column_stack([X, np.ones(ds.n_obs)])
    coef, *_ = np.linalg.lstsq(A, ds.rv_pipeline, rcond=None)
    return {"rv_clean": ds.rv_pipeline - X @ coef[:3]}
'''

LIB_MOCK = '''"""Mock library module: column standardisation. Harvested from the mock implementations."""
import numpy as np

from lib_mock_base import centre


def standardise(X):
    """Columns of X [n, k] centred on their means and divided by their standard deviations (float64)."""
    X = centre(np.asarray(X, dtype=np.float64))
    return X / (X.std(0) + 1e-12)
'''

LIB_MOCK_BASE = '''"""Mock library module imported by lib_mock (to exercise the copying of what a module imports)."""
import numpy as np


def centre(X):
    """Columns of X [n, k] minus their means."""
    return X - np.nanmean(X, axis=0)
'''

TEST_LIB_MOCK = '''import numpy as np

from lib_mock import standardise


def test_standardise_unit_variance():
    X = standardise(np.arange(12.0).reshape(6, 2))
    assert np.allclose(X.mean(0), 0) and np.allclose(X.std(0), 1)
'''

TEST_LIB_MOCK_BASE = '''import numpy as np

from lib_mock_base import centre


def test_centre():
    assert np.allclose(centre(np.ones((3, 2))), 0)
'''


def _reduction_choice(user: str, tag: str) -> str:
    m = re.search(r"<reductions>(.*?)</reductions>", user, re.S)
    ids = re.findall(r"^\| `([A-Za-z0-9_]+)` \|", m.group(1), re.M) if m else []
    k = _h(tag, 3)
    if k == 0:
        return "new"
    if k == 1 and ids:
        return f"reuse {ids[_h(tag, len(ids))]}"
    return "none"


def _h(s: str, n: int) -> int:
    return int(hashlib.md5(s.encode()).hexdigest(), 16) % n


def respond(role: str, user: str, schema, tag: str):
    if role == "classify":
        return {"family": f"F{1 + _h(tag, 9):02d}", "new_family_name": "", "new_family_description": "",
                "novelty": _h(tag, 100) / 100, "closest_existing": [], "one_line_summary": f"mock summary {tag}"}
    if role == "moderate":
        ids = re.findall(r'<proposal id="([^"]+)"', user)
        ids = sorted(ids, key=lambda i: _h(i + tag, 1000))
        return {"ranking": [{"id": i, "rationale": "mock rationale"} for i in ids],
                "portfolio_comment": "mock portfolio comment", "human_suggestions_response": "mock response",
                "seminar_topics": ["Why does decorrelation plateau?"]}
    if role == "review":
        return {"verdict": "pass", "fidelity_issues": [], "correctness_issues": [], "integrity_issues": [],
                "summary": "mock review: fine"}
    if role == "numerics":
        return {"verdict": "pass", "numerical_issues": [], "summary": "mock numerics review: fine"}
    if role == "performance":                      # optimise and worth it / optimise but cheap / ok
        k = _h(tag, 3)
        return {"verdict": "optimise" if k < 2 else "ok",
                "changes": ["mock: read each spectrum once"] if k < 2 else [],
                "recommended_resources": {"cpus": 1, "mem_gb": 4, "hours": 0.5, "parallel_runs": False},
                "estimated_core_hours_screen": 6.0 if k == 0 else 0.1, "summary": "mock performance advice"}
    if role == "codelib_review":
        return {"verdict": "pass", "issues": [], "summary": "mock library review: fine"}
    if role in ("propose", "reproduce", "revise"):
        extra = f"\n\n## Response to reviewers\nmock revision {_h(user, 10**6)}\n" if role == "revise" else ""
        if role == "revise":                       # keep the declaration of the proposal being revised
            m = re.search(r"^reduction: (.+)$", user, re.M)
            red = m.group(1).strip() if m else "none"
        else:
            red = _reduction_choice(user, tag) if role == "propose" else "none"
        return PROPOSAL.format(tag=tag.split(":")[-1], red=red) + extra
    if role == "critique":
        settled = "review round 1 " not in user and _h(tag, 3) != 0
        return f"VERDICT: {'SETTLED' if settled else 'OPEN'}\n1. Failure modes: mock.\n5. RULES: OK"
    return f"(mock {role} text for {tag})"


def agent(role: str, user: str, toolset, tag: str) -> str:
    if role == "literature":
        for name in ("scalpels", "fiesta", "lbl"):
            toolset.execute("write_file", {"path": f"literature/{name}.md", "content": f"# {name}\nmock card\n"})
        toolset.execute("write_file", {"path": "literature/INDEX.md", "content": "# Index\n- scalpels\n- fiesta\n- lbl\n"})
        return "mock library written"
    if role == "toolsmith":
        if "were found:" not in user and "as it was set aside" not in user:   # the first pass, not a repair round
            for path, content in (("lib_mock.py", LIB_MOCK), ("lib_mock_base.py", LIB_MOCK_BASE),
                                  ("tests/test_lib_mock.py", TEST_LIB_MOCK),
                                  ("tests/test_lib_mock_base.py", TEST_LIB_MOCK_BASE)):
                toolset.execute("write_file", {"path": f"codelib/dev/{path}", "content": content})
            toolset.execute("append_file", {"path": "codelib/dev/CHANGES.md", "content": "- lib_mock: standardise\n"})
            toolset.execute("write_file", {"path": "algorithms/x/hack.py", "content": "must be refused"})
        else:
            toolset.execute("append_file", {"path": "codelib/dev/CHANGES.md", "content": "- repaired\n"})
        toolset.execute("run_library_tests", {})
        return "mock toolsmith done"
    m = re.search(r"algorithms/([A-Za-z0-9_]+)/", user)
    alg = m.group(1)
    if "asked for changes" not in user and "performance engineer recommends" not in user:
        if "REUSES the preliminary reduction step" in user:
            code = ALGO_RED
            # must be refused: the reused step is read-only
            toolset.execute("write_file", {"path": f"algorithms/{alg}/reduction/reduce.py", "content": "# changed\n"})
        elif "has a NEW preliminary reduction step" in user:
            code = ALGO_RED
            toolset.execute("write_file", {"path": f"algorithms/{alg}/reduction/reduce.py", "content": RED})
        elif "codelib/CATALOG.md" in user:         # a library release exists: use it
            code = ALGO_LIB
            # must be refused: lib_*.py names are reserved for the copies the orchestrator makes
            toolset.execute("write_file", {"path": f"algorithms/{alg}/lib_mock.py", "content": "# own copy\n"})
        else:
            code = ALGO
        toolset.execute("write_file", {"path": f"algorithms/{alg}/algorithm.py", "content": code})
        toolset.execute("write_file", {"path": f"algorithms/{alg}/algorithm.yaml",
                                       "content": "name: mock\nfamily: F03\nresources: {cpus: 2, mem_gb: 8, hours: 1, gpus: 0}\n"})
        toolset.execute("write_file", {"path": f"algorithms/{alg}/IMPLEMENTATION_NOTES.md", "content": "mock notes\n"})
        toolset.execute("write_file", {"path": "docs/HACK.md", "content": "should be refused"})
    if toolset.allow_tests:
        toolset.execute("run_tests", {})
    return "mock implementation done"
