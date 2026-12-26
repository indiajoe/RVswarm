"""The swarm's progress as tables, for the humans' dashboard page (RUNBOOK section 8.1).

    bin/py.sh -m swarm.progress --out DIR

writes one JSON file per table into DIR, each {"rows": [...], "meta": [...]}, the form the
dashboard reads, and then DIR/EXPORTED with the time of the export. `bin/swarm.sh loop` keeps a
copy in state/progress/ up to date: after each cycle, and between cycles whenever the tables changed.

  algorithms.json  every proposal, baseline and canary: cycle, family, outcome, the result of each
                   stage (effective RMS, ratio to the pipeline, smallest planet transfer, gate) and
                   the API cost of its proposal and of its implementation
  bands.json       planet transfer and leakage per injected period band, per algorithm and stage
  families.json    the approach families, and the proposer slots steered into each next cycle
  spend.json       API spending per cycle and kind of work
  facts.json       the thresholds of config/harness.yaml and the state of the swarm

It reads only workspace/registry/registry.json, the metrics.json of the finished runs in
workspace/results/ (also of those that finished after the cycle last copied results into the
registry, which it does only at the start of the next cycle), state/ledger.jsonl,
state/swarm_state.json, state/sealed_log.jsonl, the evaluation ticket folders and
config/harness.yaml: never secrets/, state/truth/ or state/sealed_diagnostics/. It writes nothing
but DIR, and refuses a DIR inside workspace/: the tables hold results on the sealed data, which
only the humans may see.
"""
from __future__ import annotations

import argparse
import json
import math
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from harness import config

from .cycle import refresh_results

STAGES = ("screen", "full", "sealed")
# Kinds of API call (ledger roles) as the dashboard groups its spending; any other role is "Other".
WORK_OF_ROLE = {
    "propose": "Debate", "classify": "Debate", "critique": "Debate", "revise": "Debate",
    "moderate": "Debate", "reproduce": "Debate",
    "implement": "Implementation", "review": "Implementation", "numerics": "Implementation",
    "performance": "Implementation",
    "toolsmith": "Code library", "codelib_review": "Code library",
    "literature": "Learning", "postmortem": "Learning", "seminar": "Learning", "minutes": "Learning",
    "crosspollinate": "Learning",
}
IDEA_ROLES = {"propose", "classify", "critique", "revise"}             # cost of one proposal
BUILD_ROLES = {"implement", "review", "numerics", "performance"}       # cost of one implementation


def _num(x):
    """A finite float, else None (JSON has no NaN or infinity)."""
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def _read_json(path: Path, default=None):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return default


def _ratio(r: dict):
    """Effective RMS over the pipeline's RMS on the same data: what promotion compares."""
    raw, eff = _num(r.get("rms_raw_daily")), _num(r.get("effective_rms"))
    return eff / raw if raw and eff is not None else None


def _kind(pid: str, p: dict) -> str:
    if pid.startswith("canary_"):
        return "canary"
    if pid.startswith("baseline_") or p.get("kind") == "reference":
        return "reference"
    return "idea"


def outcome(kind: str, p: dict, res: dict, promo: dict) -> tuple[str, str]:
    """(How far the algorithm got, in words; the group the page colours by)."""
    stages = [s for s in STAGES if s in res]
    if kind == "canary":
        if not stages:
            return "Canary, not yet run", "pending"
        caught = all(not res[s].get("gate_pass") for s in stages)
        return ("Canary caught", "canary") if caught else ("Canary NOT caught", "failed")
    if kind == "reference":
        if not stages:
            return "Reference, not yet run", "pending"
        s = stages[-1]
        return f"Reference, gate {'passed' if res[s].get('gate_pass') else 'failed'} at {s}", "reference"
    status = p.get("status") or ""
    if not stages:
        if status == "not_selected":
            return "Not selected", "not_selected"
        if status == "implementation_failed":
            return "Implementation failed", "failed"
        if status == "waiting_for_environment":
            return "Waiting for a package", "pending"
        if status.startswith("withdrawn"):
            return "Withdrawn (breaks a rule)", "failed"
        if status.startswith("queued:"):
            return f"Waiting for {status.split(':', 1)[1]} evaluation", "pending"
        return "Being implemented", "pending"
    s = stages[-1]
    r = res[s]
    if r.get("status") != "ok":
        return f"Run failed at {s}", "failed"
    if not r.get("gate_pass"):
        if any("pre-check" in str(g) for g in r.get("gate_reasons") or []):
            return "Stopped at screen (pre-check)", "stopped_screen"
        return f"Failed planet gate at {s}", "failed"
    ratio = _ratio(r)
    if s == "screen":
        if ratio is not None and ratio <= promo["screen_to_full_max_ratio"]:
            return "Promoted to full", "pending"
        return "Stopped at screen", "stopped_screen"
    if s == "full":
        if ratio is not None and ratio <= promo["full_to_sealed_max_ratio"]:
            return "Promoted to sealed", "to_sealed"
        return "Stopped at full", "stopped_full"
    return "Passed sealed", "passed_sealed"


def _band_rows(pid: str, stage: str, m: dict, gates: dict) -> list[dict]:
    lo_ok, hi_ok = gates["transfer_range"]
    rows = []
    for key, b in sorted((m.get("bands") or {}).items(), key=lambda kv: int(kv[0])):
        lo, hi = (b.get("band_days") or [None, None])[:2]
        tr = [t for t in map(_num, b.get("transfer") or []) if t is not None]
        qu = [abs(q) for q in map(_num, b.get("quadrature") or []) if q is not None]
        rows.append({
            "key": f"{pid}|{stage}|{key}", "id": pid, "stage": stage, "band": f"{lo:g}–{hi:g} d",
            "band_lo": lo, "band_hi": hi, "planets": len(tr),
            "transfer_worst": max(tr, key=lambda t: abs(t - 1)) if tr else None,
            "transfer_min": min(tr) if tr else None, "transfer_max": max(tr) if tr else None,
            "quadrature_max": max(qu) if qu else None,
            "within_gate": bool(tr) and all(lo_ok <= t <= hi_ok for t in tr)
                           and all(q <= gates["max_quadrature"] for q in qu),
        })
    return rows


def build() -> dict[str, list[dict]]:
    cfg = config.load()
    gates, promo = cfg["gates"], cfg["promotion"]
    reg = _read_json(config.WORKSPACE / "registry" / "registry.json", {}) or {}
    props, fams = reg.get("proposals", {}), reg.get("families", {})
    # results finished since the cycle's sync_results last copied them into the registry: the same
    # rule (a run counts once its DONE is written), applied to this copy only; the registry stays as it is
    for pid, p in props.items():
        refresh_results(pid, p)
    ledger = []
    lf = config.STATE / "ledger.jsonl"
    if lf.exists():
        ledger = [json.loads(line) for line in lf.read_text().splitlines() if line.strip()]

    # API cost of each proposal (debate) and of each implementation, from the ledger's tags
    # ('c001_critique_r1:c001_P03@skeptic_phy', 'c001_fix:c001_P03#0#t4')
    cost = defaultdict(lambda: {"idea": 0.0, "build": 0.0})
    spend = defaultdict(lambda: {"usd": 0.0, "calls": 0, "first": None, "last": None})
    for r in ledger:
        role, usd = r.get("role", ""), float(r.get("usd") or 0.0)
        subject = r.get("tag", "").partition("#")[0].partition(":")[2].split("@")[0].split("__")[0]
        if subject in props and role in IDEA_ROLES:
            cost[subject]["idea"] += usd
        elif subject in props and role in BUILD_ROLES:
            cost[subject]["build"] += usd
        s = spend[(r.get("cycle"), WORK_OF_ROLE.get(role, "Other"))]
        s["usd"] += usd
        s["calls"] += 1
        t = str(r.get("t", ""))[:10]
        s["first"] = min(s["first"] or t, t)
        s["last"] = max(s["last"] or t, t)

    algorithms, bands = [], []
    for pid, p in props.items():
        kind, res = _kind(pid, p), p.get("results") or {}
        fam = p.get("family") or ""
        words, group = outcome(kind, p, res, promo)
        row = {"id": pid, "cycle": int(p.get("cycle") or 0), "slot": p.get("slot") or "", "kind": kind,
               "family": fam, "family_name": (fams.get(fam) or {}).get("name", ""),
               "title": p.get("title", ""), "selected": bool(p.get("selected")), "status": p.get("status", ""),
               "outcome": words, "group": group, "stage": next((s for s in reversed(STAGES) if s in res), "")}
        for s in STAGES:
            r = res.get(s) or {}
            row[f"{s}_eff"] = _num(r.get("effective_rms"))
            row[f"{s}_rms"] = _num(r.get("rms_null_daily"))
            row[f"{s}_raw"] = _num(r.get("rms_raw_daily"))
            row[f"{s}_ratio"] = _ratio(r) if r else None
            row[f"{s}_transfer"] = _num(r.get("min_transfer"))
            row[f"{s}_gate"] = ("pass" if r.get("gate_pass") else "fail") if r else ""
            if r.get("run_dir"):
                m = _read_json(config.WORKSPACE / "results" / pid / str(r["run_dir"]) / "metrics.json", {}) or {}
                bands += _band_rows(pid, s, m, gates)
        dev = next((s for s in ("full", "screen") if s in res), "")      # the furthest development stage
        row["dev_stage"] = dev
        for k in ("eff", "ratio", "transfer", "gate"):
            row[f"dev_{k}"] = row[f"{dev}_{k}"] if dev else (None if k != "gate" else "")
        row["idea_usd"] = round(cost[pid]["idea"], 2) if cost[pid]["idea"] else None
        row["build_usd"] = round(cost[pid]["build"], 2) if cost[pid]["build"] else None
        algorithms.append(row)
    algorithms.sort(key=lambda a: (a["cycle"], a["id"]))

    families = []
    steered = defaultdict(list)
    for slot, d in (reg.get("redirects") or {}).items():
        steered[d.get("family")].append((d.get("cycle"), f"{slot} (from {d.get('from_family')})"))
    for fid, f in sorted(fams.items()):
        nxt = sorted(steered.get(fid, []))
        families.append({"family": fid, "name": f.get("name", ""), "description": f.get("description", ""),
                         "origin": f.get("origin", ""), "steered_cycle": nxt[0][0] if nxt else None,
                         "steered_slots": ", ".join(s for _, s in nxt)})

    spend_rows = [{"key": f"{c}|{w}", "cycle": c, "work": w, "usd": round(v["usd"], 2), "calls": v["calls"],
                   "first": v["first"], "last": v["last"]} for (c, w), v in sorted(spend.items())]

    # the data the stages score on, as the pipeline's own numbers show it
    def ref(stage):
        for pid in ["baseline_pipeline"] + sorted(props):
            r = (props.get(pid) or {}).get("results", {}).get(stage)
            if r and r.get("run_dir"):
                m = _read_json(config.WORKSPACE / "results" / pid / str(r["run_dir"]) / "metrics.json", {}) or {}
                return _num(r.get("rms_raw_daily")), m.get("n_obs"), m.get("n_days")
        return None, None, None
    dev_rms, dev_obs, dev_days = ref("full")
    sealed_rms, sealed_obs, sealed_days = ref("sealed")
    st = _read_json(config.STATE / "swarm_state.json", {}) or {}
    month = time.strftime("%Y-%m")
    log = config.STATE / "sealed_log.jsonl"
    used = 0
    if log.exists():
        used = sum(1 for line in log.read_text().splitlines() if line.strip()
                   and json.loads(line).get("month") == month
                   and not json.loads(line).get("alg_id", "").startswith("baseline_"))
    last = st.get("last_finished")
    facts = [
        ("goal_rms", gates["target_rms_ms"], "m/s", "The goal: effective RMS per epoch below this"),
        ("screen_to_full_max_ratio", promo["screen_to_full_max_ratio"], "x pipeline",
         "Promotion from screen to full: effective RMS at most this times the pipeline's"),
        ("full_to_sealed_max_ratio", promo["full_to_sealed_max_ratio"], "x pipeline",
         "Promotion from full to sealed: effective RMS at most this times the pipeline's"),
        ("transfer_min", gates["transfer_range"][0], "", "Planet gate: recovered over injected amplitude, every band"),
        ("transfer_max", gates["transfer_range"][1], "", "Planet gate: recovered over injected amplitude, every band"),
        ("max_quadrature", gates["max_quadrature"], "", "Planet gate: out-of-phase leakage, every band"),
        ("sealed_runs_per_month", promo["sealed_runs_per_month"], "runs", "Sealed-stage runs allowed per month"),
        ("sealed_runs_used", used, "runs", f"Sealed-stage runs of swarm algorithms in {month}"),
        ("dev_pipeline_rms", dev_rms, "m/s", "Daily RMS of the pipeline RVs on the development data"),
        ("dev_obs", dev_obs, "spectra", "Development data (screen and full stages)"),
        ("dev_days", dev_days, "days", "Development data (screen and full stages)"),
        ("sealed_pipeline_rms", sealed_rms, "m/s", "Daily RMS of the pipeline RVs on the sealed days"),
        ("sealed_obs", sealed_obs, "spectra", "Sealed data (scored only at the sealed stage)"),
        ("sealed_days", sealed_days, "days", "Sealed data (scored only at the sealed stage)"),
        ("cycle", st.get("cycle"), "", "The cycle the orchestrator runs now or next"),
        ("cycle_phases_done", len(st.get("done") or []), "phases", "Phases of that cycle already done"),
        ("last_cycle_finished", datetime.fromtimestamp(last, timezone.utc).strftime("%Y-%m-%d") if last else None,
         "", "When the last cycle finished (UTC)"),
        ("evaluations_queued", len(list((config.STATE / "eval_queue").glob("*.json"))), "",
         "Evaluation tickets waiting for bin/submit_eval.sh"),
        ("evaluations_running", len(list((config.STATE / "eval_submitted").glob("*.json"))), "",
         "Evaluations submitted to the cluster and not yet done"),
        ("api_usd_total", round(sum(float(r.get("usd") or 0) for r in ledger), 2), "USD",
         "API spending so far (state/ledger.jsonl)"),
        ("exported", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "", "When these tables were exported"),
    ]
    return {"algorithms": algorithms, "bands": bands, "families": families, "spend": spend_rows,
            "facts": [{"name": n, "value": v, "unit": u, "meaning": m} for n, v, u, m in facts]}


def _comparable(tables: dict) -> dict:
    """The tables as two exports compare: plain JSON values, without the time of export."""
    t = json.loads(json.dumps(tables, allow_nan=False))
    t["facts"] = [r for r in t.get("facts", []) if r.get("name") != "exported"]
    return t


def write(out: Path, only_if_changed: bool = False) -> dict[str, int] | None:
    """Write one JSON file per table into `out`, each swapped in whole, then `EXPORTED`, the time of the
    export, last: when EXPORTED changes, a complete set is there. With only_if_changed (as `loop` calls it,
    every poll), nothing is written and None returned if the tables are those already in `out`."""
    out = Path(out).resolve()
    ws = config.WORKSPACE.resolve()
    if out == ws or ws in out.parents:
        raise SystemExit("refusing to write into workspace/: the tables hold sealed-data results, for humans only")
    tables = build()
    if only_if_changed and (out / "EXPORTED").exists():
        try:
            old = {name: json.loads((out / f"{name}.json").read_text())["rows"] for name in tables}
            if _comparable(old) == _comparable(tables):
                return None
        except (OSError, ValueError, KeyError, TypeError):    # missing or damaged: write them again
            pass
    made = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    meta = [{"label": "progress.py", "value": Path(__file__).read_text(), "type": "code", "lang": "python"},
            {"label": "Input", "value": "workspace/registry/registry.json, workspace/results/<algorithm>/<run>/"
                                        "metrics.json and DONE, state/ledger.jsonl, state/swarm_state.json, "
                                        "state/sealed_log.jsonl, state/eval_queue/, state/eval_submitted/, "
                                        "config/harness.yaml"},
            {"label": "Made", "value": made}]
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in tables.items():
        part = out / f".{name}.json.part"
        part.write_text(json.dumps({"rows": rows, "meta": meta}, indent=1, allow_nan=False))
        part.replace(out / f"{name}.json")
    (out / "EXPORTED").write_text(made + "\n")
    return {name: len(rows) for name, rows in tables.items()}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", required=True, help="folder for the JSON files (outside workspace/)")
    a = ap.parse_args(argv)
    for name, n in write(Path(a.out)).items():
        print(f"{name}.json: {n} rows")


if __name__ == "__main__":
    main()
