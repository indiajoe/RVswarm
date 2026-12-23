#!/usr/bin/env bash
# The cluster plumbing, offline: the container command built by config/cluster.env, the pre-flight
# check bin/check_cluster.sh (harness/cluster_check.py), the refusals of bin/submit_eval.sh and the
# exit status of an evaluation job. Works in a scratch clone; needs no apptainer, sbatch or data.
#   tests/cluster_check.sh
set -u
source "$(dirname "$0")/swarm/_scratch_clone.sh"
scratch_clone cluster || exit 1
# tests/run_all.sh exports the real repository as RVSWARM_ROOT; the evaluation job and the harness
# would follow it and write into the real swarm (they did: an empty workspace/results/no_such_alg)
check "the scratch clone is the root of everything run in it (RVSWARM_ROOT)" $([ "${RVSWARM_ROOT:-}" = "$T" ]; echo $?)
unset RVSWARM_MOCK_LLM RVSWARM_SWARM_OVERLAY RVSWARM_SANDBOX_CMD RVSWARM_SANDBOX_IMAGE RVSWARM_SANDBOX_NET \
      RVSWARM_ALLOW_UNSANDBOXED NEID_DATA_DIR RVSWARM_STORE CUDA_VISIBLE_DEVICES RVSWARM_NAME \
      RVSWARM_SBATCH_ACCOUNT RVSWARM_SBATCH_PARTITION RVSWARM_SBATCH_EXTRA
F="$T/fake"                     # a fake apptainer, sbatch and image, a fake data set and store
mkdir -p "$F/bin" "$F/sbin" "$F/l2" state/eval_queue workspace/algorithms/x
printf '#!/bin/sh\nexit 0\n' > "$F/bin/apptainer" && chmod +x "$F/bin/apptainer"
printf '#!/bin/sh\necho "$@" > "%s/sbatch_args"\necho "Submitted batch job 1"\n' "$F" > "$F/sbin/sbatch"
mkdir -p "$F/nosb" && printf '#!/bin/sh\necho "sbatch: error: refused (test)" >&2\nexit 1\n' > "$F/nosb/sbatch"
chmod +x "$F/sbin/sbatch" "$F/nosb/sbatch"
export PATH="$F/nosb:$PATH"                # a test never submits a real job, even on a login node
touch "$F/image.sif" "$F/l2/neidL2_20240101T120000.fits" "$F/l2/neidL2_20240102T120000.fits"
.venv/bin/python - "$F" <<'PY'
import json, sys, numpy as np
from pathlib import Path
s = Path("data_store/fake"); s.mkdir(parents=True)
np.savez(s / "index.npz", relpath=np.array(["neidL2_20240101T120000.fits", "neidL2_20240102T120000.fits"]))
(s / "manifest.json").write_text(json.dumps({"n_obs": 2, "n_days": 2}))
PY
echo 'print("x")' > workspace/algorithms/x/algorithm.py
echo '{"alg_id": "x", "stage": "screen", "cpus": 1, "mem_gb": 4, "gpus": 0, "minutes": 60}' > state/eval_queue/x__screen.json

# --- the container command (config/cluster.env)
cmd() { bash -c 'set -u; source bin/_common.sh; printf %s "$RVSWARM_SANDBOX_CMD"'; }
c=$(PATH="$F/bin:$PATH" RVSWARM_SANDBOX_IMAGE="$F/image.sif" NEID_DATA_DIR="$F/l2" RVSWARM_STORE=data_store/fake cmd)
ok=1
for want in "apptainer exec --containall --no-mount bind-paths --net --network none " \
            ' --workdir $RVSWARM_RUN_WORK ' ' --env PYTHONPATH=$PYTHONPATH ' ' --env OMP_NUM_THREADS=$OMP_NUM_THREADS ' \
            ' --bind $RVSWARM_RUN_WORK:$RVSWARM_RUN_WORK ' ' --bind $RVSWARM_RUN_SNAP:$RVSWARM_RUN_SNAP:ro ' \
            ' --bind $RVSWARM_RUN_STORE:$RVSWARM_RUN_STORE:ro ' ' --bind $RVSWARM_RUN_L2:$RVSWARM_RUN_L2:ro ' \
            " $F/image.sif"; do
  case "$c" in *"$want"*) ;; *) ok=0; echo "  missing: [$want] in [$c]";; esac
done
case "$c" in *" --nv "*|*"data_store/fake"*|*"$F/l2"*) ok=0;; esac
check "container command built from the image: contained, no site mounts, no network, only the run's data, read-only" $((1 - ok))
r=$(C="$c" .venv/bin/python - <<'PY'
import os, tempfile
from pathlib import Path
os.environ["RVSWARM_SANDBOX_CMD"] = os.environ["C"]
from harness import evaluate
run = Path(tempfile.mkdtemp())
a = evaluate.sandbox_prefix(evaluate.run_env(run, Path("/s"), 1, ("/d/toy_store", "/d/toy_l2")))
b = evaluate.sandbox_prefix(evaluate.run_env(run, Path("/s"), 1))
print("/d/toy_store:/d/toy_store:ro" in a and "/d/toy_l2:/d/toy_l2:ro" in a
      and f"{run}/no_store:{run}/no_store:ro" in b and f"{run}/no_l2:{run}/no_l2:ro" in b
      and (run / "no_store").is_dir() and (run / "no_l2").is_dir())
PY
)
check "each run's container shows its own store and L2 files, a run without them two empty directories" $([ "$r" = True ]; echo $?)
c=$(PATH="$F/bin:$PATH" CUDA_VISIBLE_DEVICES=0 RVSWARM_SANDBOX_IMAGE="$F/image.sif" cmd)
case "$c" in *" --nv --env CUDA_VISIBLE_DEVICES=0 "*) r=0;; *) r=1;; esac
check "a GPU job adds --nv and its CUDA_VISIBLE_DEVICES" $r
c=$(PATH="$F/bin:$PATH" RVSWARM_SANDBOX_IMAGE="$F/missing.sif" RVSWARM_SANDBOX_CMD="inherited from the login node" cmd)
check "a missing image leaves no command, even one inherited from the submitting shell" $([ -z "$c" ]; echo $?)
c=$(PATH="$F/bin:$PATH" RVSWARM_SANDBOX_IMAGE="$F/image.sif" RVSWARM_SANDBOX_NET="" cmd)
case "$c" in *"--net"*) r=1;; *) r=0;; esac
check "RVSWARM_SANDBOX_NET=\"\" drops the network flags" $r
r=$(.venv/bin/python - <<'PY'
import os
from pathlib import Path
os.environ["RVSWARM_SANDBOX_CMD"] = "wrap --bind $RVSWARM_RUN_WORK:$RVSWARM_RUN_WORK:ro --env N=$OMP_NUM_THREADS"
from harness import evaluate
print(evaluate.sandbox_prefix(evaluate.run_env(Path("/r"), Path("/s"), 3, ("/st", "/l2"))) == ["wrap", "--bind", "/r:/r:ro", "--env", "N=3"])
PY
)
check "the harness fills in the run's directories and thread count" $([ "$r" = True ]; echo $?)

# --- the pre-flight check
out=$(bin/check_cluster.sh 2>&1); rc=$?
check "no container: the check fails" $([ $rc = 1 ] && grep -q "^FAIL  container  none" <<<"$out"; echo $?)
echo stale > state/cluster_check.ok
mkdir -p "$F/toy" && touch "$F/toy/neidL2_20240103T120000.fits"
out=$(RVSWARM_SANDBOX_CMD=env RVSWARM_TOY_DATA_DIR="$F/toy" bin/check_cluster.sh 2>&1); rc=$?
r=1; [ $rc = 1 ] && grep -q "^FAIL  container  CAN SEE .*secrets/.*another run's directory, the test spectra" <<<"$out" \
  && grep -q "^FAIL  container  sees the job's environment" <<<"$out" \
  && grep -q "^OK    container  builds and loads native code: C" <<<"$out" && r=0
check "a container that hides nothing: the check fails and says what is visible (also the test spectra); C code builds" $r
[ $r = 0 ] || echo "$out" | sed 's/^/    /'
check "a failed check removes the record of an earlier pass" $([ ! -e state/cluster_check.ok ]; echo $?)
L=$(mktemp -d "$TMPDIR/rvswarm_l2links_XXXXXX"); ln -s "$F/l2/neidL2_20240101T120000.fits" "$L/"
out=$(NEID_DATA_DIR="$L" .venv/bin/python -m harness.cluster_check 2>&1)
check "data files that are links out of the data directory fail" $(grep -q "^FAIL  data .*links that lead out" <<<"$out"; echo $?)
rm -rf "$L"

# --- bin/submit_eval.sh refuses until the check passed, and while a spectrum of the store is missing
export RVSWARM_SANDBOX_CMD=env NEID_DATA_DIR="$F/l2" RVSWARM_STORE=data_store/fake
out=$(bin/submit_eval.sh 2>&1); rc=$?
check "submit refuses before the check has passed; the ticket stays queued" \
  $([ $rc = 1 ] && grep -q "has not passed" <<<"$out" && [ -f state/eval_queue/x__screen.json ]; echo $?)
bin/py.sh -m harness.cluster_check --stamp > state/cluster_check.ok        # as a passed check records it
out=$(PATH="$F/sbin:$PATH" bin/submit_eval.sh 2>&1); rc=$?
args=$(cat "$F/sbatch_args" 2>/dev/null)
r=1; [ $rc = 0 ] && grep -q "submitted: x / screen" <<<"$out" && [ -f state/eval_submitted/x__screen.json ] \
  && grep -q -- "--job-name=rv_screen_x --cpus-per-task=1 --mem=4G --time=60 --nodes=1 --ntasks=1" <<<"$args" \
  && grep -q -- "--account=sqm107_b --partition=sla-prio --get-user-env --open-mode=append bin/eval_job.sbatch x screen state/eval_submitted/x__screen.json" <<<"$args" && r=0
check "after a pass it submits one job per ticket, with the ticket's resources and the account's flags" $r
[ $r = 0 ] || echo "    rc=$rc out=[$out] args=[$args]"
mv state/eval_submitted/x__screen.json state/eval_queue/ 2>/dev/null
out=$(bin/submit_eval.sh 2>&1); rc=$?                                      # the fake sbatch refuses
check "sbatch failing: the ticket goes back to the queue and the exit status says so" \
  $([ $rc = 1 ] && grep -q "ticket returned to the queue" <<<"$out" && [ -f state/eval_queue/x__screen.json ]; echo $?)
RVSWARM_SANDBOX_CMD="env -i" bin/submit_eval.sh > /dev/null 2>&1
check "a different container command needs a new check" $([ $? = 1 ]; echo $?)
rm "$F/l2/neidL2_20240102T120000.fits"
out=$(bin/submit_eval.sh 2>&1); rc=$?
check "a spectrum of the store missing (scratch purge): submit refuses" \
  $([ $rc = 1 ] && grep -q "1 of the 2 spectra of the store are missing" <<<"$out"; echo $?)
unset RVSWARM_SANDBOX_CMD NEID_DATA_DIR RVSWARM_STORE

# --- an evaluation job fails when the harness fails (not when an algorithm fails), and cleans up
RVSWARM_ALLOW_UNSANDBOXED=1 SLURM_JOB_ID=77 bash bin/eval_job.sbatch no_such_alg screen state/eval_submitted/none.json \
  > /dev/null 2>&1
rc=$?
check "a harness failure fails the job; it ran in this clone and its working directory is removed" \
  $([ $rc != 0 ] && [ -d workspace/results/no_such_alg ] && [ -d state/scratch ] && [ ! -e state/scratch/job_77 ]; echo $?)

# --- bin/watch_evals.sh, with a stand-in for bin/submit_eval.sh (tested above) that exits with $FAKE_RC.
#     A watcher still running is stopped by timeout (124); its output goes to a file, since the sleep it
#     leaves behind would keep a $(...) waiting for a minute.
cp bin/submit_eval.sh "$F/submit_eval.sh.real"
printf '#!/bin/sh\nexit "${FAKE_RC:-0}"\n' > bin/submit_eval.sh
rm -f state/eval_queue/*.json state/eval_submitted/*.json state/watcher_heartbeat
W="$F/watch.out"
timeout 60 bin/watch_evals.sh 1 > "$W" 2>&1; rc=$?
check "watcher: with nothing queued or running it stops after one round, and the round is in its heartbeat" \
  $([ $rc = 0 ] && grep -q "nothing queued or running" "$W" \
    && grep -q "^time=.* epoch=[0-9]* host=.* rc=0 queued=0 submitted=0 every=1$" state/watcher_heartbeat; echo $?)
FAKE_RC=1 timeout 60 bin/watch_evals.sh 1 > "$W" 2>&1; rc=$?
check "watcher: a failed round stops it (exit 1); the heartbeat says the round failed" \
  $([ $rc = 1 ] && grep -q " rc=1 " state/watcher_heartbeat; echo $?)
timeout 8 bin/watch_evals.sh --forever 1 > "$W" 2>&1; rc=$?
check "watcher --forever: with nothing queued or running it keeps watching for new tickets" \
  $([ $rc = 124 ] && grep -q "looking for new tickets every 1 min" "$W" && grep -q " rc=0 " state/watcher_heartbeat; echo $?)
FAKE_RC=1 timeout 8 bin/watch_evals.sh --forever 1 > "$W" 2>&1; rc=$?
check "watcher --forever: a failed round is reported and tried again the next round" \
  $([ $rc = 124 ] && grep -q "failed (exit 1); trying again in 1 min" "$W" && grep -q " rc=1 " state/watcher_heartbeat; echo $?)
timeout 60 bin/watch_evals.sh --forever 0 > "$W" 2>&1; rc=$?
check "watcher: an interval that is not a whole number of minutes from 1 is refused" $([ $rc = 2 ]; echo $?)
cp "$F/submit_eval.sh.real" bin/submit_eval.sh
finish
