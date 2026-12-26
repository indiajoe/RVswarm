#!/usr/bin/env bash
# Harness self-test on the toy Sun: honest methods pass, cheaters are caught.
# Usage: tests/selftest.sh     (takes a few minutes; needs no data and no API key)
set -u
export RVSWARM_TOY=synth        # always the synthetic Sun here, even if real toy frames are configured
source "$(dirname "$0")/../bin/_common.sh"
OUT="${TMPDIR:-/tmp}/rvswarm_selftest_$$"
# harness bookkeeping of the self-test (truth files, caches, kept algorithm outputs) stays out of state/
export RVSWARM_STATE_DIR="$OUT/state" RVSWARM_REDUCTION_CACHE="$OUT/state/reduction_cache"
fail=0
check() {  # name  expected_gate(True/False/audit)  alg_dir
  local res; res=$("$PY" -m harness.evaluate --alg-dir "$3" --stage toy --out-root "$OUT/$1" | tail -1)
  local got; got=$("$PY" -c "import json,sys; d=json.loads(sys.argv[1]); print('audit' if d['status']=='audit_failed' else d['gate_pass'])" "$res")
  if [ "$got" = "$2" ]; then echo "ok    $1 (gate=$got)"; else echo "FAIL  $1: expected $2, got $got :: $res"; fail=1; fi
}
check honest_pipeline      True  baselines/baseline_pipeline
check indicator_decorr     True  baselines/baseline_indicator_decorr
check ccf_acf_pca          True  baselines/baseline_ccf_acf_pca
check comb_decorr          True  baselines/baseline_comb_decorr
check canary_constant      False baselines/canary_constant
check canary_time_smoother False baselines/canary_time_smoother
check canary_drop_half     False baselines/canary_drop_half
check forbidden_code       audit tests/algs/bad_audit
check native_c_code        True  tests/algs/native_c
check forbidden_native     audit tests/algs/bad_native
# runs of one evaluation cannot pass information to each other through files the harness controls
check crossrun_cheat       False tests/algs/crossrun_cheat
# hidden planets cannot be read off the data itself: orders without a CCF, the velocity axis of the CCFs
check empty_orders_cheat   False tests/algs/empty_orders_cheat
check ccf_axis_cheat       False tests/algs/ccf_axis_cheat
# pre-check: an algorithm that does not reduce the pipeline scatter gets no injection runs at screen
res=$(RVSWARM_ALLOW_UNSANDBOXED=1 RVSWARM_TEST_BACKEND='{"kind": "synth", "seed": 3, "n_days": 900, "obs_per_day": 1, "day_keep": 0.33}' \
      "$PY" -m harness.evaluate --alg-dir tests/algs/no_gain --stage screen --out-root "$OUT/no_gain" | tail -1)
if [ -f "$OUT/no_gain/screen_01/metrics.json" ] && grep -q '"injection_skipped": true' "$OUT/no_gain/screen_01/metrics.json"; then
  echo "ok    precheck_skips_injection"; else echo "FAIL  precheck_skips_injection :: $res"; fail=1; fi
mkdir -p "$OUT"
# development-data runs (screen / full) on the synthetic Sun
dev() {  # alg_dir stage
  RVSWARM_ALLOW_UNSANDBOXED=1 RVSWARM_TEST_BACKEND='{"kind": "synth", "seed": 3, "n_days": 900, "obs_per_day": 1, "day_keep": 0.33}' \
    "$PY" -m harness.evaluate --alg-dir "$1" --stage "$2" --out-root "$OUT/$(basename "$1")" > /dev/null 2>&1
}
# re-use: reduce_b has the same reduction step as reduce_a, so its un-injected run takes the cached
# products; the full stage of reduce_a takes the un-injected run of its screen stage
dev tests/algs/reduce_a screen; dev tests/algs/reduce_b screen; dev tests/algs/reduce_a full
if "$PY" - "$OUT" <<'PYCHECK'
import json, sys
o = sys.argv[1]
a = json.load(open(f"{o}/reduce_a/screen_01/metrics.json"))
b = json.load(open(f"{o}/reduce_b/screen_01/metrics.json"))
f = json.load(open(f"{o}/reduce_a/full_01/metrics.json"))
ok = (a["gate_pass"] and a["reduction"]["runs"][0].get("stored") == "stored"
      and b["reduction"]["runs"][0].get("cached") is True and b["reduction"]["runs"][1].get("cached") is False
      and f.get("uninjected_run_reused_from") == "screen_01" and len(f["runtimes_s"]) == 3 and f["gate_pass"])
sys.exit(0 if ok else 1)
PYCHECK
then echo "ok    reduction_cache_and_run_reuse"; else echo "FAIL  reduction_cache_and_run_reuse (see $OUT/reduce_*)"; fail=1; fi
# what an algorithm prints and records is published only in reduced form on real data
dev tests/algs/leaky screen
if "$PY" - "$OUT" <<'PYCHECK'
import json, re, sys
from pathlib import Path
o = Path(sys.argv[1])
d = o / "leaky" / "screen_01"
rep = (d / "report.md").read_text()
m = json.loads((d / "metrics.json").read_text())
leak_lines = [l for l in rep.splitlines() if "LEAK" in l]
ok = (leak_lines and not any(re.search(r"\d", l.split("]", 1)[-1] if l.startswith("[alg") else l) for l in leak_lines)
      and len(m["algorithm_outputs"]["metrics"]) == 20 and m["algorithm_outputs"]["more_metrics"] == 10
      and "values" not in m["algorithm_outputs"]["diagnostics"][0]
      and not (d / "diagnostics.npz").exists() and not (d / "run_0.log").exists()
      and (o / "state" / "algorithm_outputs" / "leaky" / "screen_01" / "run_0.log").exists())
sys.exit(0 if ok else 1)
PYCHECK
then echo "ok    algorithm_output_filter"; else echo "FAIL  algorithm_output_filter (see $OUT/leaky)"; fail=1; fi
# the sealed days: whole calendar blocks spread over the time span, about the configured share of the
# observing days, fixed by the seed; development stages never see them, the sealed stage scores only
# them; and hidden planet periods are capped by the span of the scored days, not of all the data
if "$PY" - <<'PYCHECK'
import sys
from types import SimpleNamespace
import numpy as np
from harness import config, evaluate
cfg = config.load()
P = {"sealed_fraction": 0.3, "sealed_block_days": 60, "sealed_seed": 1}
day = np.sort(np.random.default_rng(7).choice(np.arange(2459200, 2461030), 340, replace=False))  # 5 years
days, sealed, blocks = evaluate.sealed_split(day, P)
inside = np.zeros(days.size, bool)
for a, b in blocks:
    inside |= (days >= a) & (days < b)
s, d = days[sealed], days[~sealed]
near = np.array([np.abs(d - x).min() for x in s])
be = SimpleNamespace(day=np.repeat(day, 2), time=np.repeat(day, 2) + np.tile([0.3, 0.6], day.size))
part = lambda p, stage: evaluate.partition(be, {**cfg, "partitions": {**cfg["partitions"], **p}}, stage)
i_full, sd_full = part(P, "full")
i_seal, sd_seal = part(P, "sealed")
i_one, sd_one = part({**P, "sealed_fraction": 0.03}, "sealed")       # a single sealed block
checks = {
    "about 30 % of the days are sealed": abs(sealed.mean() - 0.3) < 0.04,
    "whole 60-day blocks without overlap": (all(abs(b - a - 60) < 1e-9 for a, b in blocks)
        and all(b1 <= a2 for (_, b1), (a2, _) in zip(blocks, blocks[1:])) and np.array_equal(inside, sealed)),
    "spread over the time span": s.max() - s.min() > 0.6 * (days.max() - days.min()),
    "most sealed days far from development days": np.mean(near > 5) > 0.7,
    "the same seed gives the same split": np.array_equal(evaluate.sealed_split(day, P)[1], sealed),
    "another seed gives another split": not np.array_equal(evaluate.sealed_split(day, {**P, "sealed_seed": 2})[1], sealed),
    "screen and full see only development days": (sd_full is None and set(be.day[i_full]) == set(d)
                                                   and i_full.size == 2 * d.size),
    "sealed stage: all days, scored on the sealed ones": i_seal.size == be.day.size and np.array_equal(sd_seal, s),
    "planet periods capped by the span of the scored days": (evaluate.scored_span(be, i_one, sd_one) < 60
                                                             < evaluate.scored_span(be, i_one, None)),
    "the configured split works": 0 < evaluate.sealed_split(day, cfg["partitions"])[1].mean() < 1,
}
bad = [k for k, v in checks.items() if not v]
for k in bad:
    print(f"  failed: {k}")
sys.exit(1 if bad else 0)
PYCHECK
then echo "ok    sealed_blocks_and_period_cap"; else echo "FAIL  sealed_blocks_and_period_cap"; fail=1; fi
# residual diagnostics: every file in harness/residual_diagnostics/ runs and respects the limits
if "$PY" -m harness.residual_diagnostics check > "$OUT/residual_diagnostics.txt" 2>&1; then
  echo "ok    residual_diagnostics"; else echo "FAIL  residual_diagnostics (see: bin/py.sh -m harness.residual_diagnostics check)"; fail=1; fi
# what they say about slow changes: the scatter without them, never the slow change itself; and same-day pairs
if "$PY" - <<'PYCHECK'
import re
import sys
from types import SimpleNamespace
import numpy as np
from harness import config
from harness.residual_diagnostics import Epochs, run_all, to_markdown
rng = np.random.default_rng(1)
n = 400                                                      # 200 days with two spectra each, 2021 to 2025
day = np.repeat(2459250 + np.sort(rng.choice(1700, n // 2, replace=False)), 2)
time = day + np.tile([0.20, 0.27], n // 2)
year = np.floor(2000 + (time - 2451545.0) / 365.25).astype(int)
drift = np.choose(year - year.min(), [-2.5, -1.0, 0.5, 1.25, 4.75])
rv = drift + np.repeat(rng.normal(0, 1.0, n // 2), 2) + np.tile([-0.25, 0.25], n // 2)      # same-day pairs differ by 0.5
be = SimpleNamespace(day=day, time=time, rv=rv, rv_err=np.full(n, 0.06), scal_names=["FWHMMOD", "EXTSNR"], act_names=["CaIIHK"],
                     scalars=np.column_stack([7.07 + 0.01 * drift, 500.0 - 20.0 * (year - 2021)]), act_val=(0.2 + 0.01 * drift)[:, None])
tint = rng.normal(0, 1.0, n)                                 # a colour term: blue orders +, red orders -; three without a CCF
be.order_rv = -600.0 + rv[:, None] + np.outer(tint, np.where(np.arange(122) < 57, 0.5, -0.5)) + rng.normal(0, 0.1, (n, 122))
be.order_rv[:, 100:103] = 0.0
ep = Epochs(be, np.arange(n), rv - 0.5 * drift)              # "corrected": half of the drift is left
e = {x["name"]: x for x in run_all(ep, config.load())}
text = to_markdown(list(e.values()))
d = ep.pipeline
want = np.sqrt(np.mean([(d[i] - d[np.floor(ep.decimal_year) == np.floor(ep.decimal_year[i])].mean()) ** 2 for i in range(ep.n)]))
rms = {r[0]: r[1:] for r in e["within_years"]["tables"][0]["rows"]}
within = [float(x) for x in rms["RMS after subtracting each year's mean"]]
years = e["seasons"]["tables"][1]
means = [f"{d[np.floor(ep.decimal_year) == y].mean():.3g}" for y in np.unique(np.floor(ep.decimal_year))]
same = e["timescales"]["tables"][0]["rows"][0]
problems = [w for w, bad in (
    ("RMS within years", abs(within[1] - want) > 0.01 or abs(within[0] - within[1]) > 0.01),
    ("RMS of all epochs", not float(rms["RMS, all epochs"][1]) > 1.5 * within[1]),
    ("yearly mean RVs published", any("mean (m/s)" in h for h in years["header"]) or any(m in c for r in years["rows"] for c in r for m in means)),
    ("yearly means of the indices", float(years["rows"][0][4]) > float(years["rows"][-1][4])),
    ("S/N over the years", any("S/N" in h for h in years["header"]) or any("S/N" in r[0] for r in e["conditions"]["tables"][0]["rows"])
     or not any("S/N" in r[0] for r in e["within_years"]["tables"][1]["rows"])),
    ("periods left in the RVs", any(re.search(r"period \(|periodicit|amplitude", " ".join(h for tb in s["tables"] for h in tb["header"])) for s in e.values())
     or len(e["timescales"]["tables"]) != 1),
    ("blue-minus-red", not any("blue-minus-red" in r[0] for r in e["conditions"]["tables"][0]["rows"])
     or np.corrcoef(ep.covariate("blue_minus_red")[1], ep._bin(tint))[0, 1] < 0.98),
    ("same-day pairs", same[0] != "same day" or same[1] != "200" or abs(float(same[3]) - 0.5 / np.sqrt(2)) > 0.002),
    ("a table failed", any(x.get("error") for x in e.values()) or "same day" not in text)) if bad]
if problems:
    print("residual diagnostics, wrong:", problems, within, want, years, same)
sys.exit(1 if problems else 0)
PYCHECK
then echo "ok    residual_diagnostics_slow_changes"; else echo "FAIL  residual_diagnostics_slow_changes"; fail=1; fi
# from day to day, within a day, day-by-day lags, and against the best other algorithms (evaluate.best_others)
if "$PY" - "$OUT/others" <<'PYCHECK'
import json
import sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from harness import config, evaluate
from harness.residual_diagnostics import Epochs, run_all
rng = np.random.default_rng(2)
n = 400                                                      # 200 days in a row with two spectra each
day = np.repeat(2459706 + np.arange(n // 2), 2)              # the first calibration change after 100 of them
zen = rng.uniform(20.0, 65.0, n)
air = 1.0 / (np.cos(np.radians(zen)) + 0.50572 * (96.07995 - zen) ** -1.6364)
fast = np.repeat(rng.normal(0, 1.0, n // 2), 2)              # a new value every day, also in the line width
rv = fast + 0.8 * air + rng.normal(0, 0.05, n)
drift = rng.normal(0, 1.0, n)
drift[17] = -96.0                                            # a bad header value, as there is one in the real data
be = SimpleNamespace(day=day, time=day + np.tile([0.20, 0.27], n // 2), rv=rv, rv_err=np.full(n, 0.06), scal_names=["FWHMMOD", "ZENITH", "DRIFTRV0"],
                     scalars=np.column_stack([7.07 + 0.002 * fast - 0.0005 * air + rng.normal(0, 1e-5, n), zen, drift]), act_names=[], act_val=np.zeros((n, 0)))
tint, order = rng.normal(0, 1.0, n), np.arange(122)          # a colour term in the comb-calibrated orders; the others step at the change
after = day + 0.2 > 2459806.5
be.order_rv = (-600.0 + rv[:, None] + np.outer(tint, np.where(order < 58, 0.0, np.where(order < 79, 0.5, -0.5)))
               + np.outer(after, np.where(order < 58, 8.0, 0.0)) + rng.normal(0, 0.1, (n, 122)))
other = [("c001_P01", "F01", rv + rng.normal(0, 0.01, n)), ("c001_P02", "F02", rng.normal(0, 1.0, n))]
ep = Epochs(be, np.arange(n), rv + 3.0 * after, others=other)   # an algorithm that leaves a step of 3 m/s
e = {x["name"]: x for x in run_all(ep, config.load())}
row = lambda name, k=0: {r[0]: [float(v) if v != "-" else None for v in r[1:]] for r in e[name]["tables"][k]["rows"]}
per, rms, cond = row("seasons", 2), row("within_years"), row("conditions")
c = ep.corrected
want = [np.std(c[ep.period == k]) for k in (0, 1)]
d2d, wd, sim, sf = row("day_to_day"), row("within_day"), list(row("similarity").values()), row("timescales")
# best_others: the best per family with a passed gate, the baselines, never itself, a canary or the pipeline
root = Path(sys.argv[1])
config.WORKSPACE, config.STATE = root / "workspace", root / "state"
for a, fam, eff, gate in (("c001_P01", "F01", 1.5, True), ("c001_P02", "F01", 1.2, True), ("c001_P03", "F02", 0.9, False), ("c001_P04", "F03", 1.4, True),
                          ("c001_P05", "F04", 1.0, True), ("baseline_x", None, 2.0, True), ("baseline_pipeline", None, 2.0, True), ("canary_y", None, 0.1, True)):
    (config.WORKSPACE / "results" / a / "full_01").mkdir(parents=True)
    (config.WORKSPACE / "results" / a / "full_01" / "metrics.json").write_text(json.dumps({"status": "ok", "gate_pass": gate, "effective_rms": eff, "family": fam}))
    (config.STATE / "run_cache" / a).mkdir(parents=True)
    np.savez(config.STATE / "run_cache" / a / "k1.npz", source="screen_01", rv_clean=np.full(7, eff))
    np.savez(config.STATE / "run_cache" / a / "k2.npz", source="sealed_01", rv_clean=np.zeros(9))
best = evaluate.best_others("c001_P05", 7)
problems = [w for w, bad in (
    ("day to day", not d2d["change of CCF FWHM (FWHMMOD, km/s)"][0] > 0.85 or not {f"change of {ep.covariate(k)[0]}" for k in ("solar_airmass", "drift")} <= set(d2d)
     or abs(d2d["change of instrument drift removed by the DRP (DRIFTRV0, m/s)"][0]) > 0.3),
    ("within a day", abs(wd["corrected RV (m/s)"][0] - 0.8) > 0.05 or not wd["corrected RV (m/s)"][1] > 10
     or abs(wd["CCF FWHM (FWHMMOD, km/s)"][0] + 0.0005) > 0.00002 or len(wd) != 5),
    ("similarity", abs(sim[0][1] - np.corrcoef(c, ep.pipeline)[0, 1]) > 0.01 or abs(sim[1][1]) > 0.25 or len(sim) != 3
     or not 0.9 < sim[2][0] / np.std(ep.pipeline) < 1.15),             # the last row: the mean of the comb-calibrated orders
    ("calibration periods", [v[0] for v in per.values()] != [101, 99, 0] or np.max(np.abs(np.array([v[1] for v in list(per.values())[:2]]) - want)) > 0.01
     or abs(rms["RMS after subtracting each calibration period's mean"][0] - np.sqrt(np.mean(np.square(want)))) > 0.01
     or not rms["RMS, all epochs"][0] > 1.5 * rms["RMS after subtracting each calibration period's mean"][0]),
    ("colour of the comb-calibrated orders", abs(np.corrcoef(ep.covariate("comb_blue_minus_red")[1], ep._bin(tint))[0, 1]) < 0.98
     or np.ptp([np.mean(ep.covariate("blue_minus_red")[1][ep.period == k]) for k in (0, 1)]) < 5 or len(cond) < 4),
    ("lags of single days", [sf[k][0] for k in ("1 d", "2 d", "3 d")] != [199, 198, 197]),
    ("the best others", [(a, f, v[0]) for a, f, v in best] != [("c001_P02", "F01", 1.2), ("c001_P04", "F03", 1.4), ("baseline_x", "baseline", 2.0)]),
    ("a table failed", any(x.get("error") for x in e.values()))) if bad]
if problems:
    print("residual diagnostics, wrong:", problems, d2d, wd, sim, sf, best, per, rms, want)
sys.exit(1 if problems else 0)
PYCHECK
then echo "ok    residual_diagnostics_new_tables"; else echo "FAIL  residual_diagnostics_new_tables"; fail=1; fi
rm -rf "$OUT"
[ $fail = 0 ] && echo "ALL SELF-TESTS PASSED" || { echo "SELF-TEST FAILURES"; exit 1; }
