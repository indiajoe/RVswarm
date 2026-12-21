#!/usr/bin/env bash
# The implementers' self-test (`harness.evaluate --stage toy`) on the humans' real test spectra: one
# run without injected planets, nothing scored, a report of bounded length, on a few whole days of the
# test set (more if algorithm.yaml asks for them); in a container, shown those spectra and nothing of
# the evaluation data. And the scratch clones of
# the tests ignore the test spectra that the real swarm's config/local.env names. The checks on real
# spectra use the sample files of the development container (data.l2_dir in config/harness.yaml) and
# are skipped where those are missing.
#   tests/toy_check.sh
set -u
# as if the real swarm's config/local.env named test spectra (tests/run_all.sh loads that file)
export RVSWARM_TOY_DATA_DIR=/nonexistent/test_spectra_of_the_real_swarm
unset NEID_DATA_DIR RVSWARM_STORE
source "$(dirname "$0")/swarm/_scratch_clone.sh"
scratch_clone toy || exit 1

# py_true FILE EXPR: 0 if the Python expression EXPR is true of the JSON in FILE (as d), else 1
py_true() {
  bin/py.sh -c "import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if ($2) else 1)" "$1" > /dev/null 2>&1
  echo $?
}

# Without the clone's RVSWARM_TOY=synth, this run looked for the real swarm's test spectra, found no
# store and stopped (no_toy_store), and the mock cycles' implementations failed their self-tests.
bin/py.sh -m harness.evaluate --alg-dir baselines/baseline_pipeline --stage toy --out-root "$T/out_synth" \
  > synth.log 2>&1
check "in a scratch clone the self-test uses the synthetic Sun, not the real swarm's test spectra" \
  "$(py_true "$T/out_synth/toy_01/metrics.json" "d['status'] == 'ok' and not d.get('smoke') and len(d['runtimes_s']) == 2")"

L2=$(bin/py.sh -c "import yaml; print(yaml.safe_load(open('config/harness.yaml'))['data']['l2_dir'])" 2>/dev/null)
n=$(find "${L2:-/nonexistent}" -name 'neidL2_*.fits' 2>/dev/null | wc -l)
if [ "$n" -gt 0 ]; then
  export RVSWARM_TOY_DATA_DIR="$L2"
  unset RVSWARM_TOY
  bin/py.sh -m harness.ingest toy > ingest.log 2>&1
  check "the store of the $n test spectra in $L2 is built" $([ -f data_store/toy/manifest.json ]; echo $?)
  # an algorithm that asks for its injected runs in parallel: here there is only the one run
  cp -r baselines/baseline_pipeline "$T/par_alg"
  sed -i 's/gpus: 0}/gpus: 0, parallel_runs: true}/' "$T/par_alg/algorithm.yaml"
  grep -q "parallel_runs: true" "$T/par_alg/algorithm.yaml" || echo "(set-up: parallel_runs could not be set)"
  bin/py.sh -m harness.evaluate --alg-dir "$T/par_alg" --stage toy --out-root "$T/out_real" > real.log 2>&1
  M="$T/out_real/toy_01/metrics.json"
  R="$T/out_real/toy_01/report.md"
  check "test spectra: one run without injected planets and no score, also when parallel runs are asked for" \
    "$(py_true "$M" "d['status'] == 'ok' and d.get('smoke') is True and len(d['runtimes_s']) == 1 and 'bands' not in d")"
  check "test spectra: one row of time, pipeline RV and corrected RV for each spectrum used" \
    "$(py_true "$M" "len(d['smoke_rows']) == d['n_obs'] >= min(10, $n) and all(len(r) == 3 for r in d['smoke_rows'])")"
  check "test spectra: the report says nothing is scored and gives the cluster's threshold for finite outputs" \
    $(grep -q "^## Check on real NEID spectra" "$R" && grep -q "nothing is scored" "$R" \
      && grep -q "gate needs at least" "$R" && ! grep -qi "injected shift" "$R"; echo $?)

  # How many test spectra a self-test uses. The sample files are all from one day: split the store's
  # day shard into days of two spectra, three days apart, and rebuild its index (the spectra are the
  # same files).
  bin/py.sh - data_store/toy > split.log 2>&1 <<'EOF'
import sys
from pathlib import Path
import numpy as np
store = Path(sys.argv[1])
per_obs = {"obs_id", "relpath", "jd", "rv", "rv_sum", "rv_err", "order_rv", "order_wt", "ssbz", "ccf",
           "ccf_start", "ccf_step", "scalars", "act_val", "act_unc"}
(f,) = sorted((store / "days").glob("[0-9]*.npz"))
z = dict(np.load(f, allow_pickle=False))
f.unlink()
for k in range(len(z["jd"]) // 2):
    np.savez_compressed(store / "days" / f"{int(f.stem) + 3 * k}.npz",
                        **{key: (v[2 * k:2 * k + 2] if key in per_obs else v) for key, v in z.items()})
EOF
  bin/py.sh -m harness.ingest finalize --store data_store/toy >> split.log 2>&1
  check "set-up: a test store of 16 spectra on 8 days" \
    "$(py_true data_store/toy/manifest.json "d['n_obs'] == 16 and d['n_days'] == 8")"
  # self_test NAME: the self-test of the algorithm in $T/NAME; its metrics in $T/out_NAME/toy_01
  self_test() {
    bin/py.sh -m harness.evaluate --alg-dir "$T/$1" --stage toy --out-root "$T/out_$1" > "$1.log" 2>&1
  }
  for a in dflt ask3 ask1000 askbad; do cp -r baselines/baseline_pipeline "$T/$a"; done
  echo "test_spectra: 3" >> "$T/ask3/algorithm.yaml"
  echo "test_spectra: 1000" >> "$T/ask1000/algorithm.yaml"
  echo "test_spectra: many" >> "$T/askbad/algorithm.yaml"
  printf 'import numpy as np\n\n\ndef run(ctx):\n    rv = ctx.target.rv_pipeline.copy()\n    return {"rv_clean": rv + 0.01 * np.arange(rv.size)}\n' \
    > "$T/ask3/algorithm.py"
  for a in dflt ask3 ask1000 askbad; do self_test $a; done
  check "test spectra: by default whole days, evenly spread, until there are 10 (10 of the 16, on 5 of the 8 days)" \
    "$(py_true "$T/out_dflt/toy_01/metrics.json" "d['status'] == 'ok' and (d['n_obs'], d['n_days'], d['test_set_size']) == (10, 5, 16)")"
  check "test spectra: the report says how many were used and warns that the output is the pipeline RV plus a constant" \
    $(grep -q "on 10 of the 16 real test spectra (5 days)" "$T/out_dflt/toy_01/report.md" \
      && grep -q "at least 10 spectra (the default)" "$T/out_dflt/toy_01/report.md" \
      && grep -q "are the pipeline RVs plus a constant" "$T/out_dflt/toy_01/report.md"; echo $?)
  check "test spectra: an algorithm that asks for 3 gets whole days (4 spectra on 2 days), and no warning for its own RVs" \
    $(bin/py.sh -c "import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if d['status'] == 'ok' and (d['n_obs'], d['n_days']) == (4, 2) and d['equals_pipeline'] is False else 1)" \
        "$T/out_ask3/toy_01/metrics.json" > /dev/null 2>&1 \
      && grep -q 'as `test_spectra: 3` in algorithm.yaml asks' "$T/out_ask3/toy_01/report.md" \
      && ! grep -q "plus a constant" "$T/out_ask3/toy_01/report.md"; echo $?)
  check "test spectra: asking for more than the set holds gets all of it; an unusable request gets the default, with a note" \
    $(bin/py.sh -c "import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if d['n_obs'] == 16 else 1)" \
        "$T/out_ask1000/toy_01/metrics.json" > /dev/null 2>&1 \
      && bin/py.sh -c "import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if d['n_obs'] == 10 and d['test_spectra_invalid'] else 1)" \
        "$T/out_askbad/toy_01/metrics.json" > /dev/null 2>&1 \
      && grep -q "is not a whole number of at least 1" "$T/out_askbad/toy_01/report.md"; echo $?)

  # In a container (config/cluster.env) a self-test is shown the test spectra and their store, and
  # nothing of the evaluation data. The container here records what it is told to show and runs the
  # process as it is. Before, the command showed only the evaluation data: the store and files named
  # by NEID_DATA_DIR and RVSWARM_STORE, which a self-test does not read.
  printf '#!/bin/sh\nwhile [ "$1" != "--" ]; do echo "$1" >> "%s/shown"; shift; done\nshift\nexec "$@"\n' "$T" > "$T/box"
  chmod +x "$T/box"
  cp -r baselines/baseline_pipeline "$T/boxed"
  RVSWARM_SANDBOX_CMD="$T/box "'--bind $RVSWARM_RUN_STORE:$RVSWARM_RUN_STORE:ro --bind $RVSWARM_RUN_L2:$RVSWARM_RUN_L2:ro --' \
    NEID_DATA_DIR=/evaluation/l2 RVSWARM_STORE=/evaluation/store self_test boxed
  check "test spectra in a container: it shows the self-test their store and files, nothing of the evaluation data" \
    $([ "$(py_true "$T/out_boxed/toy_01/metrics.json" "d['status'] == 'ok' and d['sandboxed'] is True")" = 0 ] \
      && grep -qx -- "$T/data_store/toy:$T/data_store/toy:ro" "$T/shown" && grep -qx -- "$L2:$L2:ro" "$T/shown" \
      && ! grep -q -e evaluation -e '\$' "$T/shown"; echo $?)
else
  echo "skip  the checks on real test spectra: no sample files in '${L2}' (data.l2_dir of config/harness.yaml)"
fi

# The implementer sees the first 14,000 characters of the report: a long table must not push out
# the log tail that follows it.
bin/py.sh - > rows.log 2>&1 <<'EOF'
import sys, tempfile
from pathlib import Path
from harness import config, evaluate
k = evaluate.SMOKE_ROWS_SHOWN
n = 3 * k
m = {"status": "ok", "smoke": True, "n_obs": n, "n_days": n, "valid_fraction": 1.0, "code_sha": "x",
     "smoke_rows": [[float(i), -640.0, 0.1 * i] for i in range(n)]}
out = Path(tempfile.mkdtemp(dir="."))
evaluate.write_report(out, "a", "toy", m, {"resources": {}}, [], True, config.load())
text = (out / "report.md").read_text()
rows = [l for l in text.splitlines() if l.startswith("| ") and not l.startswith("| time")]
ok = (len(rows) == k and rows[0].startswith("| 0.0000 |") and rows[-1].startswith(f"| {n - 1:.4f} |")
      and f"{k} of the {n} spectra are shown" in text)
print(len(rows), "rows shown;", "ok" if ok else "WRONG")
sys.exit(0 if ok else 1)
EOF
check "a long table of test spectra is cut to evenly spaced rows, keeping the first and the last" $?

# The choice of days, worked by hand: 8 days holding 1, 2, 3, 4, 1, 2, 3, 4 spectra. For 10 spectra:
# 1, 2 and 3 evenly spread days (0; 0, 7; 0, 4, 7) hold 1, 5 and 6; 4 days (0, 2, 5, 7) hold 10.
# And what algorithm.yaml may ask for.
bin/py.sh - > choice.log 2>&1 <<'EOF'
import sys, tempfile
from pathlib import Path
import numpy as np
from harness import config, evaluate
day = np.repeat(np.arange(8), [1, 2, 3, 4, 1, 2, 3, 4])
got = {w: evaluate.test_days(day, w).tolist() for w in (1, 5, 6, 10, 20, 1000)}
want = {1: [0], 5: [0, 7], 6: [0, 4, 7], 10: [0, 2, 5, 7], 20: list(range(8)), 1000: list(range(8))}
asks = {}
for text in ("test_spectra: 40", "test_spectra: 12.0", "test_spectra: many", "test_spectra: true",
             "test_spectra: 0", "name: x"):
    d = Path(tempfile.mkdtemp(dir="."))
    (d / "algorithm.yaml").write_text(text + "\n")
    m = evaluate.read_manifest(d, config.load())
    asks[text] = (m["test_spectra"], m["test_spectra_invalid"])
asked = {"test_spectra: 40": (40, False), "test_spectra: 12.0": (12, False), "test_spectra: many": (None, True),
         "test_spectra: true": (None, True), "test_spectra: 0": (None, True), "name: x": (None, False)}
print(got, asks)
sys.exit(0 if got == want and asks == asked else 1)
EOF
check "the days of a self-test: the fewest evenly spread whole days that hold enough spectra; what algorithm.yaml may ask" $?
finish
