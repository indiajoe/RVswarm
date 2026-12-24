# Tests

Everything here runs offline: no API key, no cluster, no data set, nothing billed. The real swarm's
`state/` and `workspace/` are never read or changed; each test works in a scratch directory under
`$TMPDIR`, deleted when it passes and kept (and named) when it fails.

```bash
tests/run_all.sh            # everything, about 20 minutes
tests/run_all.sh --quick    # without the two mock cycles, about 7 minutes
```

Run it before and after every change to the code. Each test prints one `ok` or `FAIL` line per check
and exits with a non-zero status if any check failed; `run_all.sh` prints one line per test.

| test | what it checks | time |
|---|---|---|
| `selftest.sh` | the harness on a synthetic Sun: honest baselines pass the gate; the canary cheaters, forbidden code, an attempt to pass results between runs and two attempts to read the hidden planets off the data (orders without a CCF, the CCF velocity axis) fail; the pre-check; the reduction cache; the filter on what algorithms print; the residual diagnostics, which show the scatter without the slow change over the years but never that change; the sealed days (whole random 60-day blocks spread over the time span, fixed by the seed, never seen by the screen and full stages) and the cap on planet periods by the span of the days scored | 3 min |
| `cluster_check.sh` | the cluster plumbing, without apptainer, sbatch or data: everything run in its scratch clone writes there, even when started from `run_all.sh`; the container command `config/cluster.env` builds from an image (contained, none of the site's mounts, no network, only the run's own data and read-only, empty directories for a run without data files; `--nv` in GPU jobs; none without the image); the pre-flight check `bin/check_cluster.sh` failing without a container and with one that hides nothing (naming the test spectra too), and on data files that are links; `bin/submit_eval.sh` with a fake `sbatch`: one job per ticket with the ticket's resources and the account's flags, a failed `sbatch` returning the ticket, and its refusals (before the check passed, after the container changed, while a spectrum of the store is missing); an evaluation job failing when the harness fails; `bin/watch_evals.sh` with a stand-in for `submit_eval.sh`: stopping when nothing is left or a round fails, and with `--forever` going on in both cases; its heartbeat file; refusing a bad interval | 1 min |
| `toy_check.sh` | the implementers' self-test on the humans' real test spectra: one run without injected planets, also for an algorithm that asks for parallel runs, nothing scored, and a report whose table of spectra is cut to 40 evenly spaced rows; how many spectra it uses (whole days, evenly spread, until there are 10, or as many as `test_spectra` in `algorithm.yaml` asks for; the day choice worked by hand) and the warning when the output is the pipeline RV plus a constant; in a (recording) container, a self-test shown the test spectra and their store and nothing of the evaluation data; and a scratch clone's self-tests use the synthetic Sun even when the real swarm's `config/local.env` names test spectra. The checks on real spectra need the sample files of `data.l2_dir` (the development container) and are skipped elsewhere | 1 min |
| `swarm/test_config.py` | `swarm/settings.py`: overlays may only change settings that exist in `config/swarm.yaml`, with values of the same kind; roles, model tiers, prices and limits fit together; every overlay in `config/` is valid; every setting is read by the code; the literature library reaches the proposers uncut | 1.5 min |
| `swarm/test_codelib.py` | `swarm/codelib.py`, the code library: its checks, releases, copying modules into algorithms, catalog; reviewers see the full documentation of every library function the code uses, and large library changes whole | 0.5 min |
| `swarm/test_budget_stop.py` | the spending caps, an account without credit, a request that gets no answer (8 tries, then `ApiUnavailable`), which API errors pass by themselves (`llm.transient`), Batches API records and their resumption (also when the requests changed in between) | 1 min |
| `swarm/test_phases.py` | how phases record their work so that a stop anywhere resumes correctly: human `PRIORITY` requests count as done only once they are proposals; proposals are saved before the next request; `SPEC.md` and `SELECTION.md`, which mark a step as done, are written after the registry and the state are saved | 1 min |
| `swarm/test_implement.py` | the implementation and toolsmith phases with a fake model: resuming after a stop at every step, the optimisation threshold, reviews as one batch, pinning to a library release, the toolsmith's release, repair, rejection and resume paths, and continuing a version that was set aside (once, not after a rejection, also from a run logged in the old format); an API outage during an implementation or a library run stops it, to resume, instead of recording it as failed; a reply that breaks its schema is asked for again, not used, and every tier but Haiku is sent with the refusal fallback | 1 min |
| `swarm/test_reports.py` | what the operators read: `costs` counts one library run as one unit and lists each run; the digest counts the tickets of the baselines and canaries apart from the swarm's algorithms; `swarm/progress.py` exports the progress page's tables (outcomes against the promotion thresholds, costs, period bands, steered slots, facts) as plain JSON, including runs that finished after the registry last took results in (once their `DONE` is written) and without changing the registry, without reading `secrets/` or `state/truth/` and never into `workspace/`; the copy `loop` keeps, written only when the tables changed | 0.5 min |
| `swarm/test_loop.py` | `bin/swarm.sh loop` with fake cycles and a fake clock: the pause file `state/pause_swarm` (no cycle and nothing taken in while it exists, also between cycles; going on once it is removed; a configuration file broken during the pause does not end it); API outages waited out, `run` stopping on one with exit 2; the limits, an account without credit, a rejected key and programming errors still ending the loop, the monthly limit still waited out; the progress export after cycles, between them and while paused, a failed export not stopping the loop; a budget stop and the monthly pause naming the configuration file in which to raise the limit; the watcher's heartbeat in the waiting message and in `status`; `bin/swarm.sh reevaluate` (old results archived and forgotten, everything queued at screen, refused during a cycle or while evaluations run) | 0.5 min |
| `swarm/mock_cycles.sh` | two whole cycles with canned replies in a scratch clone: every phase, real audits and self-tests; cycle 2 imports the library release made by cycle 1 | 7 min |
| `swarm/mock_resume.sh` | one whole cycle killed (`kill -9`) during the implementations and run again | 4 min |

Times are from the development container; most of each is importing the scientific Python stack
and running algorithms on the synthetic Sun.

The swarm's tests use a fake model (`RVSWARM_MOCK_LLM=1` or a fake API client) and the small test
swarm in `swarm/small_swarm.yaml`. Shared set-up: `swarm/_common.py` (Python: `setup`, `check`,
`finish`) and `swarm/_scratch_clone.sh` (a scratch clone of the repository, with the working tree's
changes, for the mock cycles and the cluster test; it is `RVSWARM_ROOT` for everything run in it,
so nothing follows the real repository's `RVSWARM_ROOT` that `run_all.sh` exports, and its
self-tests always use the synthetic Sun). `algs/` holds small algorithms the harness self-test uses.

To add a check, put it in the test that covers that part of the code; a new test file goes into
`run_all.sh` as well.
