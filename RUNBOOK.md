# RV-Swarm runbook

A long-running collaboration of Claude agents that invents, implements and tests
algorithms for removing stellar activity from NEID solar radial velocities, with
an evaluation harness the agents cannot influence.

Contents

1. [How it fits together](#1-how-it-fits-together)
2. [Directory map](#2-directory-map)
3. [One-time setup](#3-one-time-setup)
4. [Build the data store](#4-build-the-data-store)
5. [Validate the harness before any agent runs](#5-validate-the-harness-before-any-agent-runs)
6. [Run the swarm](#6-run-the-swarm)
7. [What happens in a cycle](#7-what-happens-in-a-cycle)
8. [Monitoring](#8-monitoring)
9. [Steering it as a human](#9-steering-it-as-a-human)
10. [How the evaluation resists reward hacking](#10-how-the-evaluation-resists-reward-hacking)
11. [Cost control](#11-cost-control)
12. [Troubleshooting](#12-troubleshooting)
13. [What has and has not been tested](#13-what-has-and-has-not-been-tested)

---

## 1. How it fits together

```
                 ORCHESTRATOR HOST (API calls)                         CLUSTER (SLURM)
 ┌──────────────────────────────────────────────────────┐      ┌─────────────────────────────┐
 │ python -m swarm.cycle loop                           │      │ bin/submit_eval.sh  (bash)  │
 │                                                      │      │   1. fixed promotion rules  │
 │ librarian ─► literature/*.md                         │      │   2. one sbatch per ticket  │
 │ 24 proposers (independent) ─► proposals/…/PROPOSAL.md│      │            │                │
 │ registrar ─► family tags, registry                   │      │            ▼                │
 │ 3 skeptics ◄─► proposers, N rounds ─► CRITIQUE_*.md  │      │ harness.evaluate            │
 │ proposers ─► SPEC.md (final)                         │      │   audit code                │
 │ 2 moderators + fixed quota rule ─► SELECTION.md      │      │   run on data (no planets)  │
 │ implementers (tools, toy self-test) ─► algorithms/…  │      │   pre-check: scatter below  │
 │ code reviewer + numerical analyst, then              │      │     pipeline? else stop     │
 │ performance engineer ─► REVIEW.md ──────────────────tickets─►│   run on data + hidden      │
 │ toolsmith ─► codelib/ (reviewed building blocks)     │      │     planets (1-2 times)     │
 │                                                      │      │   score, write report.md    │
 │ proposers ◄─ results/…/report.md ◄──────────────────────────── results/<alg>/<stage>_NN/  │
 │   └► postmortems/*.md ─► seminar ─► next proposals   │      └─────────────────────────────┘
 │ reporter ─► digests/cNNN_DIGEST.md  (for you)        │
 └──────────────────────────────────────────────────────┘
        everything agents read or write lives in  workspace/  (Markdown + code)
```

Two halves that only meet through files:

* **The swarm** (`swarm/`) makes Claude API calls. Agents are stateless: each call is
  given the documents it needs and writes a document back. All state is on disk, so
  the process can be stopped and restarted at any point.
* **The harness** (`harness/`, `bin/`) runs on the cluster. It owns the data, the
  hidden planet injections, the scoring and the promotion rules. Agents cannot read
  or modify it: their file tools are confined to `workspace/`.

The only thing that crosses from swarm to harness is an algorithm directory
(`workspace/algorithms/<id>/`) plus a ticket file. The only thing that comes back is
a result directory (`workspace/results/<id>/<stage>_NN/`).

## 2. Directory map

| path | what | who writes |
|---|---|---|
| `config/harness.yaml` | data paths, partitions, injection, gates, promotion, resource caps | you |
| `config/swarm.yaml` | models, agent roster, cycle shape, budget | you |
| `config/cluster.env` | Python, SLURM account/partitions, the container for algorithm code | you |
| `harness/` | ingest, data API, injection, audit, runner, scoring, promotion; `cluster_check.py`, the pre-flight check | fixed code |
| `harness/residual_diagnostics/` | the residual diagnostics printed in every development-data report, one file each (section 9) | **you** |
| `bin/submit_eval.sh` | the dumb bash script that submits evaluation jobs (`bin/eval_job.sbatch` is one job) | fixed code |
| `bin/watch_evals.sh` | runs `submit_eval.sh` every 5 minutes until every stage is done (section 6.3); with `--forever`, without end (section 6.5) | fixed code |
| `bin/check_cluster.sh` | checks the set-up on the cluster before anything is submitted (section 4.2) | fixed code |
| `bin/pull_sandbox_image.sh` | fetches the container image for algorithm code (section 10.3) | fixed code |
| `bin/submit_ingest.sh` | builds the compact data store with a SLURM array | fixed code |
| `bin/swarm.sh`, `bin/py.sh` | run the orchestrator / any project Python command with this swarm's environment loaded | fixed code |
| `bin/new_swarm.sh` | creates one independent swarm (section 3.5) | fixed code |
| `config/local.env` | this swarm's name, data directory and store, mail settings (not in git) | `bin/new_swarm.sh`, you |
| `config/local_swarm.yaml` | this swarm's own settings: its panel after a move, its scope, its pace (not in git; overrides `swarm.yaml`) | `bin/swarm.sh move`, you |
| `config/trial.yaml`, `config/trial2.yaml` | overlays for the short capped trial runs (section 6.0) | you |
| `trials/<name>/` | finished trials kept read-only: copies of `workspace/` and `state/`, the configuration, the cost report (section 6.0; not in git) | `bin/swarm.sh archive` |
| `baselines/` | 3 reference algorithms + 4 canary cheaters | fixed code |
| `swarm/` | orchestrator: `cycle.py`, `llm.py`, `prompts.py`, `registry.py`, `tools.py`; `settings.py` (reads and checks `config/swarm.yaml` and its overlays); `transfer.py` (timing, moving between swarms); `trials.py` (archiving a trial); `codelib.py`, `codelib_runner.py` (the code library, section 7.1) | fixed code |
| `tests/` | `run_all.sh` runs every offline check (section 13): the harness self-test, the orchestrator's tests with a fake model, whole cycles with canned replies; `tests/README.md` lists them | fixed code |
| `ARCHITECTURE.md`, `CLAUDE.md`, `docs/` | for whoever changes the code: the map of the code and the rules it relies on; the working rules for coding agents; reviews of the design | you, coding agents |
| `workspace/docs/` | problem brief, data description, algorithm interface (what agents are told) | you |
| `workspace/literature/` | method cards with citations: a curated library of 80 cards is kept in git (section 6.4); cards a swarm's librarian adds later stay out of git | librarian agent; the curated cards by the humans |
| `workspace/proposals/cNNN/<id>/` | `PROPOSAL.md`, per round `CRITIQUE_rN_<skeptic>.md` and `DRAFT_rN.md`, final `SPEC.md`; `../DEBATE_SUMMARY.md` | proposers, skeptics |
| `workspace/selected/cNNN_SELECTION.md` | what was chosen, why, quota ledger, redirects | moderators + rule |
| `workspace/algorithms/<id>/` | `SPEC.md`, `algorithm.py`, `algorithm.yaml`, `IMPLEMENTATION_NOTES.md`, `REVIEW.md`; optional `reduction/` (a preliminary reduction step, section 10.2); optional `lib_*.py` (code-library modules, section 7.1) | implementers, reviewer; a reused `reduction/` and the `lib_*.py` files are copied in by the orchestrator |
| `workspace/codelib/` | the swarm's code library: `CATALOG.md`, `README.md`, `releases/vNNN/` (never changed once written), `dev/` (the next release while it is built), `attempts/` (work that failed review) (section 7.1) | toolsmith, orchestrator |
| `workspace/results/<id>/<stage>_NN/` | `report.md`, `metrics.json`, code snapshot | harness only |
| `workspace/postmortems/` | proposer's reading of each result | proposers |
| `workspace/seminars/` | multi-specialist discussions of "why did X behave like that?" | panel + minute-taker |
| `workspace/crosspollination/` | briefs combining strengths of different families | synthesist |
| `workspace/registry/` | `registry.json`, `REGISTRY.md`, `LEADERBOARD.md`, `REDUCTIONS.md` | orchestrator |
| `workspace/digests/` | one page per cycle for humans | reporter |
| `workspace/human_suggestions/` | your steering notes | **you** |
| `workspace/diagnostic_requests/` | agents' requests for harness changes | agents → you |
| `workspace/agents/<slot>/notebook.md` | each proposer's private notes to its future self | proposers |
| `state/` | cycle state, spending ledger, tickets, SLURM logs, injection truth; `TIMING.md`, `moved/` and `moves.log` (moves between swarms), `sealed_diagnostics/`; `algorithm_outputs/` (full logs and arrays of every run, for you), `reduction_cache/` and `run_cache/` (section 10.2); `implementation_progress/` and `codelib_progress.json` (work to resume after a stop); `progress/` (the progress page's tables, section 8.1); `watcher_heartbeat` (the watcher's last round, section 6.5) | orchestrator, harness, `bin/watch_evals.sh` |
| `state/pause_swarm` | your pause file: while it exists, `loop` starts no cycle (section 6.5) | **you** |
| `secrets/harness_secret.key` | seeds the hidden planets (auto-created, mode 600) | harness |

## 3. One-time setup

### 3.1 Python environments

```bash
# The orchestrator (already done in the development container: /workspace/rvswarm/.venv)
python3 -m venv .venv && .venv/bin/pip install -r requirements-orchestrator.txt

# The algorithms: everything they may import, for the evaluation jobs and for the self-tests
conda create --prefix ../pyENV4RVSWARM python && conda activate ../pyENV4RVSWARM
python -m pip install -r requirements-cluster.txt        # install the torch build for your CUDA
```

**One environment for the algorithms, in one place.** Since 2026-12-26 it lies next to the
repository: `~/work/containers/WorkingDirectory/pyENV4RVSWARM` on Roar is
`/workspace/pyENV4RVSWARM` in the development container. The SLURM jobs use it
(`RVSWARM_PYTHON`), and so do the implementers' self-tests and the tests of the code library
(`RVSWARM_ALGORITHM_PYTHON`; both are set in `config/cluster.env`). So the code is tested with the
versions it is evaluated with. Before that, it was tested here with Python 3.11 and evaluated with
Python 3.14. The orchestrator keeps its own environment, `.venv`, with the API client.

* **Change its packages only while the swarm is paused and nothing is being evaluated.** Results
  from before and after a change are otherwise not comparable. Run `bin/check_cluster.sh` afterwards.
* In the development container use `/workspace/pyENV4RVSWARM/bin/python -m pip`, not its `pip`: the
  environment's scripts name the path on Roar in their first line, which does not exist there.
* After changing a path in `config/cluster.env`, restart the loop and `bin/watch_evals.sh`: both keep
  the settings they were started with and pass them on, the watcher also to the jobs it submits.
* The container allows about 2 GB of memory for all processes together, so self-tests can only
  train small models.

### 3.2 `config/cluster.env` and `config/local.env`

`config/cluster.env` holds what every swarm shares. It is pre-filled for Penn State Roar,
following the job scripts used there: the conda environment
`/storage/home/jpn23/work/containers/WorkingDirectory/pyENV4RVSWARM`, account `sqm107_b`, partition `sla-prio`,
`--get-user-env --open-mode=append` on every job, and the container image
`/storage/work/jpn23/rvswarm_images/gcc_13.5.0-bookworm.sif` (section 10.3). The
environment and the image are used only where they exist, so the same file works in the
development container. Not verified on Roar: the GPU partition and flag.

`config/local.env` (not in git, read first) holds what belongs to one swarm. For the swarm in
this directory:

* `NEID_DATA_DIR` -- its curated L2 directory **as compute nodes see it** (searched
  recursively for `neidL2_*.fits`): `/storage/home/jpn23/scratch/RVswarm/DataSetT1`, used
  where it is visible. In the development container it is not, and the sample files are used.
* `RVSWARM_STORE` -- its compact store, `data_store/DataSetT1`.
* `RVSWARM_SBATCH_EXTRA` -- adds `--mail-type=FAIL --mail-user=$USER@psu.edu`, as in your
  job scripts: a mail when an evaluation job fails (time limit, memory, node failure). An
  algorithm that fails its evaluation is a result, not a failed job.

Other settings, in either file:

* `RVSWARM_PYTHON` -- the cluster Python (or add `module load` / `conda activate` lines).
* `RVSWARM_SCRATCH` -- where jobs put the private directories of the runs (default `state/scratch`).
* `RVSWARM_SBATCH_ACCOUNT`, `RVSWARM_SBATCH_PARTITION`, `RVSWARM_SBATCH_GPU_PARTITION`,
  `RVSWARM_SBATCH_GPU_FLAG` -- for your allocation.
* `RVSWARM_SANDBOX_IMAGE` -- the container image, from which the container command
  `RVSWARM_SANDBOX_CMD` is built (section 10.3). **Evaluations on real data refuse to run
  without a container** (or until you set `RVSWARM_ALLOW_UNSANDBOXED=1` to accept the risk
  for first checks).

The repository path differs between hosts (`/workspace/rvswarm` in the development
container, `.../containers/WorkingDirectory/rvswarm` on Roar): every script locates the
repository from its own position, and the store keeps file paths relative to `NEID_DATA_DIR`.

### 3.3 API key

```bash
export ANTHROPIC_API_KEY=sk-ant-...      # on the orchestrator host only
```

Requirements on the Anthropic account: access to `claude-fable-5-2` and `claude-opus-5-6`
(neither is available under zero-data-retention), the Message Batches API, and -- for the
librarian -- web search and web fetch enabled in the Console. If web tools are not
available, set `literature.web: false` in `config/swarm.yaml`; cards are then written
from model memory and marked UNVERIFIED for you to check.

Requests to Fable 5.2, Opus and Sonnet models are sent with server-side refusal
fallbacks (`fallbacks: "default"`), so that a declined request is retried on another
model instead of stalling a cycle. Set `api.refusal_fallbacks: false` to turn that off.

`bin/swarm.sh <command>` runs the orchestrator (`python -m swarm.cycle <command>`) with
`config/cluster.env` and the swarm's own `config/local.env` loaded. Use it rather than
calling Python directly, so that the swarm's data paths are always the ones in effect.

### 3.4 Review `config/harness.yaml`

The defaults are reasonable; the ones worth a conscious decision:

* `partitions`: 30 % of the observing days are sealed, in random blocks of 60 days spread over
  the whole time span (seed 24 for `DataSetT1`). With a new data set, look at the blocks that
  `bin/check_cluster.sh` prints before any evaluation, and pick another seed if a year is
  almost all sealed or not sealed at all. Changing it once results exist means evaluating
  everything again (section 6.3).
* `injection.bands_days`, `k_range_ms`: one hidden planet per band, 8-25 cm/s.
* `gates.transfer_range` ([0.8, 1.2]) and `target_rms_ms` (0.20).
* `precheck` (screen stage, ratio 0.95): no planet injection for an algorithm that does
  not reduce the scatter of the pipeline RVs (section 10.1).
* `data.toy_l2_dir`: the real test spectra for the implementers' self-test (section 4.0);
  usually set through `RVSWARM_TOY_DATA_DIR` in `config/local.env`.
* `resources`: per-evaluation caps on CPUs, memory, GPU, hours.

### 3.5 Three independent swarms

The project runs **three swarms that never see each other**. Each is a separate copy of
this repository with its own `workspace/`, `state/`, harness secret (so its own hidden
planets), data store and **its own curated set of about 500 spectra**. Nothing is shared
except the code and the curated literature library they started from (section 6.4), the
API account and the cluster allocation. If two
swarms arrive at the same kind of method on different data, that is far stronger
evidence than one swarm's leaderboard.

Finish sections 3.1 to 3.4 in this repository first and commit (`git clone` copies
committed files only). Then create the three swarms from it:

```bash
#                NAME  curated spectra of this swarm (cluster path)   ~100 test spectra (orchestrator host)
bin/new_swarm.sh A     /storage/.../curated_set_A                     /path/to/toy_frames_A
bin/new_swarm.sh B     /storage/.../curated_set_B                     /path/to/toy_frames_B
bin/new_swarm.sh C     /storage/.../curated_set_C                     /path/to/toy_frames_C
```

This makes `../rvswarm_A`, `../rvswarm_B`, `../rvswarm_C`. Each has a `config/local.env`
(not tracked by git) holding its name and data directories; `config/cluster.env` reads
it first. SLURM jobs are named `rv_A_screen_<algorithm>` and so on.

Then, **inside each swarm directory**, do sections 4 to 6 exactly as written:

```bash
cd ../rvswarm_A
bin/submit_ingest.sh 10               # build this swarm's data store (section 4)
bin/swarm.sh init                     # queue baselines and canaries
bin/check_cluster.sh                  # data, store and container (section 4.2)
bin/watch_evals.sh                    # evaluate them through the stages; check section 5
bin/py.sh -m harness.ingest toy        # store of this swarm's test frames
tmux new -s swarmA
bin/swarm.sh loop 2>&1 | tee -a state/swarm.log
```

Rules that keep the swarms independent:

* **Never copy files between the `workspace/` directories**, and do not paste one
  swarm's results into another's `human_suggestions/`. Steering advice you give to one
  swarm should not be derived from what another swarm found.
* **Use different spectra** in the three curated sets. Overlapping epochs weaken the
  independence of the evidence.
* **Code fixes go to all three.** Fix this repository, commit, then in each swarm
  `git pull` between cycles. `workspace/`, `state/`, `secrets/` and `config/local.env`
  are untouched by a pull. Git ignores a swarm's own data, so a commit in a swarm's
  directory cannot carry it to the others; the exceptions are `workspace/docs/` and the
  curated library in `workspace/literature/`, which the repository supplies.
* **Budget is per swarm.** `budget:` in `config/swarm.yaml` is a third of the total
  (section 11). Each swarm keeps its own ledger.
* **The test spectra may be shared**: they are only used to check that code runs. None
  of them may be in any of the three curated sets (section 4.0). The evaluation sets
  should not be shared.

To compare the swarms (for you, not for the agents):

```bash
for s in A B C; do echo "== swarm $s"; (cd ../rvswarm_$s && bin/swarm.sh status | head -30); done
```

The cross-swarm comparison is the final scientific product: which method families
reach the target in more than one swarm, and whether an algorithm from swarm A also
works on the data of swarm B. The second test is yours to run at the end, with
`bin/swarm.sh move --to ../rvswarm_B --alg <id> --copy --reevaluate all --apply`
(section 3.6); do it only after swarm B has finished, since it breaks the separation.

### 3.6 Fast and slow swarms: CPU time, and moving proposers or families

After a few cycles you may want to sort the work by speed. Methods built on the CCFs,
per-order RVs and indices run in minutes; methods that read every spectrum can take
hours. A swarm of fast methods can then cycle quickly, and the slow methods go to a swarm
that cycles at its own pace.

**1. See where the CPU time goes.** In each swarm:

```bash
bin/swarm.sh timing                       # tables; also written to state/TIMING.md
bin/swarm.sh timing --slow-minutes 30     # plus a split at 30 min per run and the commands for it
```

It ranks algorithms, proposers and families by the wall time of one un-injected run (at
the screen stage that is the same work for every algorithm), with the core-hours
reserved (what the allocation is charged: CPUs requested x wall time) and used over all
stages, the data products each method declared in `uses`, and each group's share of the
swarm's CPU time. Evaluations from before 2026-11-18 have no per-run timing; their
duration is estimated from the start and end times.

**2. Move proposers or families.** Stop the loops of both swarms between cycles (the
command refuses while one runs or a cycle is half done). Then, in the swarm that gives
them away:

```bash
bin/swarm.sh move --to ../rvswarm_B --slot P05 --slot P12            # dry run: prints the plan
bin/swarm.sh move --to ../rvswarm_B --slot P05 --slot P12 --apply    # does it
bin/swarm.sh move --to ../rvswarm_B --family F05 --apply             # every proposal of a family
bin/swarm.sh move --to ../rvswarm_B --alg c004_P09 --apply           # single proposals
```

* `--slot` moves a proposer: its place in the panel, its notebook, and all of its
  proposals with their debates, specifications, code, reviews and post-mortems. It goes
  on in the destination as `P05A` (old id plus the source swarm's name), continuing from
  its own history.
* `--family` moves every proposal of the family, whoever proposed it. Their proposers
  stay unless you also name them with `--slot`; the destination's reference specialist
  then writes the post-mortems of those algorithms. Reference reproductions stay (every
  swarm has its own).
* Ids change because every swarm has its own P01...P24 and c001_P01...: proposal
  `c003_P05` of swarm A becomes `A_c003_P05` in B. Mentions inside the moved documents are
  rewritten; mentions of what stayed behind become `A:c002_P07`. Families keep their id
  when B has the same family under the same name, otherwise they are added to B's registry.
* **Results do not move as results.** The destination evaluates the code again on its
  own data and hidden planets. `--reevaluate passed` (the default) queues the algorithms
  that passed the gate in the source or were not evaluated yet; `all` and `none` are the
  alternatives. The source's results stay visible to the proposer as history, labelled as
  measured on a different curated set.
* In the source, the moved code leaves `workspace/algorithms/` (so it is no longer
  evaluated there), queued evaluations are cancelled, the proposers leave the panel, and
  the registry marks the proposals as moved. Everything moved is also kept in
  `state/moved/<date>_move_to_B/`, with the id map in `IMPORTED.json`; `state/moves.log`
  lists every move.
* `--copy` imports into the destination and changes nothing in the source.
* Cached products do not move: they belong to the source swarm's data, and the
  destination computes them once on its own. A preliminary reduction step (section 10.2)
  moves as code inside each algorithm, byte for byte, so the destination's proposers can
  reuse it under its new id. Algorithms left in the source that reused a moved one's
  reduction step keep their own copy of it.

After the first move the panel of each swarm lives in `config/local_swarm.yaml` (not in
git), which overrides `proposer_slots` of `config/swarm.yaml`; edit the panel there from
then on. Like every overlay, it may only change settings that exist in `swarm.yaml`, with
values of the same kind: a misspelt key stops the orchestrator with a list of the problems
before anything runs (`swarm/settings.py`). Do not run a move with `RVSWARM_SWARM_OVERLAY` pointing at the trial overlay in
the shell where you later run the loop: the trial overlay replaces the panel.

**3. Keep each swarm to its kind of method.** Otherwise the fast swarm's proposers soon
propose slow methods again. In the fast swarm's `config/local_swarm.yaml`:

```yaml
scope:
  note: "This swarm develops fast methods built on the CCFs, per-order RVs, activity
    indices and telemetry. Methods that read the full spectra are developed in another swarm."
  allowed_uses: [ccf, order_rv, indices, telemetry, time]
cycle:
  wait_for_results: screen
```

The note is shown to proposers and moderators. `allowed_uses` is enforced at selection: a
proposal whose `uses` front matter lists anything else (`spectra`) is not selected, with
that reason in `SELECTION.md`; reference reproductions and your `PRIORITY_` requests are
exempt. It relies on the proposal declaring its inputs honestly; `bin/swarm.sh timing`
shows whether it did. The slow swarm gets a note of its own and usually no
`allowed_uses`.

**The price in independence.** A moved proposer brings what it learnt on the source
swarm's data. After a move the two swarms are no longer independent replications of that
line of work (an untouched third swarm still is). Keep `state/moves.log` in mind when you
compare the swarms at the end.

## 4. Build the data store

Algorithms never open FITS files. `harness.ingest` converts each L2 file into rows of
a per-day compressed archive (scalars, per-order RVs, CCFs, activity indices); full
spectra are read lazily from the original files when an algorithm asks for them.

```bash
# (a) local check with the sample files (16 files -> seconds)
bin/py.sh -m harness.ingest sample

# (b) the swarm's curated set, on a login node of the cluster
bin/submit_ingest.sh 10         # 10 array tasks, then a dependent "finalize" job (500 files: minutes)
#     or, on an interactive node:
bin/submit_ingest.sh --local
```

Ingest is restartable (finished days are skipped). When it is done,
`$RVSWARM_STORE/manifest.json` lists the number of observations and days. Budget
roughly 0.3 s per file. To build it again from scratch (other files), delete the store
directory first.

### 4.0 The curated data set (current setup)

The harness is configured for a curated set that you stage yourself: about 500
averaged L2 spectra (16 frames each, 21.6 minutes; `NCOMBINE` = 16, a few with fewer) spread
over five years (photon noise near 6 cm/s), later perhaps 1000-2000. Point `NEID_DATA_DIR` at
that directory and run the ingest; every algorithm is then tested on exactly those files.
Settings that follow from this in `config/harness.yaml`:

* `data.draw.mode: none` -- the harness selects nothing itself.
* `data.min_obs_per_day: 1` -- each spectrum is one epoch; the score is the RMS over epochs.
* `gates.target_rms_ms: 0.20` -- the goal. Each report also gives the planet amplitude
  detectable at 5 sigma for that RMS and number of epochs, `5 * rms * sqrt(2/N)`
  (a white-noise estimate; red residuals make the real figure larger).
* `partitions.screen_days: 100000` -- the screen stage uses all development data
  (1 injection run); `full` repeats it with 2 injection runs. The sealed days (30 %, in
  random 60-day blocks over the whole time span) are left out of both.

The averaged files must look like NEID L2 files to the ingest: named `neidL2_*.fits`
with a timestamp, the same extensions (`SCIFLUX`, `SCIVAR`, `SCIWAVE`, `SCIBLAZE`,
`TELLURIC`, `CCFS`, `ACTIVITY`) and header keywords (`CCFRVMOD`, `DVRMSMOD`,
`CCFJDMOD`, per-order `CCFRVnnn`/`CCFWTnnn`, `SSBZnnn`, ...).

**The harness makes no selection of its own.** There are no S/N, airmass or data-quality
cuts: every staged file is used exactly as curated. A file that cannot be read, or has no
finite `CCFRVMOD`/`CCFJDMOD`/`DVRMSMOD`, stops the ingest with an error naming the file.

**The first set, `DataSetT1`**, was staged on 2026-12-18 in
`/storage/home/jpn23/scratch/RVswarm/DataSetT1` and is this swarm's (`config/local.env`). Ten
of its files, copied into the development container, were read with the harness's own reader:
every extension and keyword is there, `NCOMBINE` is 16 (14 in one file), the CCFs have 122
orders x 804 velocities with RVs in 113 orders, all 34 activity indices and the telluric model
are present, and the pipeline RV uncertainty is near 6 cm/s. A file is 126 MB, so the 500
take about 63 GB.

**Keep the files.** The store holds the CCFs, header values and activity indices; algorithms
that use the full spectra read them from the L2 files at every evaluation, for the whole
project. Roar's scratch deletes files that have not been read for 30 days, without backup,
and its policy forbids touching files to prevent that. So keep a second copy of the set in
work or group storage, and copy files back when they disappear. `bin/submit_eval.sh` refuses
to submit while any spectrum of the store is missing, and names one, so a purge stops the
evaluations instead of failing the algorithms.

**Test spectra on the orchestrator host.** The implementers' `run_tests` runs on the
orchestrator host, usually a cluster submit node, so it is kept light: it only checks
that an algorithm will run on the cluster. Give it real spectra:

* **About 100 spectra**, averaged like the curated set and chosen by the same criteria:
  mostly one per day, some days with two to four (as in the curated set), over at least
  four months. A self-test uses only about 10 of them: whole days, evenly spread over the
  set, until it has `data.toy_test_spectra` (10, `config/harness.yaml`). An algorithm
  whose main path needs more observations asks for more with `test_spectra: N` in its
  `algorithm.yaml`; the 100 are there for those. All ten algorithms of cycles 1 and 2
  return the pipeline RV below 30 to 80 observations, so on 10 spectra they would test
  only that fallback (the report warns when the output is the pipeline RV plus a
  constant). Since 2026-12-20 the proposal template asks for every size that grows with
  the data to scale with the number of observations and for a minimum only where the
  mathematics needs one, so that every step runs on 10; the skeptics check it, and
  implementers add no minimums of their own. The setting affects only the self-test,
  never the cluster. The agents'
  documents say the test set holds "about a hundred"; if you stage a very different
  number, have those texts changed (`workspace/docs/ALGORITHM_INTERFACE.md` section 7
  and `DATA_DESCRIPTION.md`, `swarm/prompts.py`, `swarm/tools.py`).
* **None of them in any curated set**, now or later. Best are spectra at least two months
  after the end of every curated set. The self-test shows the implementer everything the
  algorithm prints (section 9). Spectra on or near evaluation days therefore show per-day
  values that the cluster's reports hide, and activity stays correlated for days to
  weeks. `ToySetT1` (staged 2026-12-21) is not from such a later period. Its 100
  spectra were drawn from the same period as `DataSetT1` (2020-12 to 2025-12), but none
  of them is in it, because no later spectra were at hand. That is acceptable. To use such values on the
  cluster, an algorithm would have to carry dated numbers in its code. The rules forbid
  this, the self-test rewards nothing (it scores nothing), and the code review would show
  it. Nor can an algorithm read them during an evaluation: the container shows each run
  only its own data (section 10.3). When later spectra are at hand, stage them, change the `_TOY` paths in
  `config/local.env` and rebuild the store. Shuffling or shifting the time stamps of the files would not hide
  the dates: other header values still hold them, and each spectrum's barycentric velocity
  gives the time of year. It would also make the self-test see a time series unlike the
  one on the cluster.
* **Copies, not links, on storage that is not purged**: a directory outside the
  repository; on Roar in work storage, not scratch (about 13 GB for 100 files).
  Algorithms that use the full spectra read these files at every self-test.
* **Visible where the orchestrator runs.** If it runs in the development container, they
  must be visible inside that container: under `WorkingDirectory`, which the container
  sees as `/workspace`. The trial swarm's `ToySetT1` is kept there, and
  `config/local.env` gives its path both inside the container and on Roar. Where the
  directory is not visible, the self-tests use the synthetic Sun without a warning. The
  development container has no apptainer, so self-tests there run outside the container,
  with only the static code check between agent code and the harness secret (section
  10.3).

Set `RVSWARM_TOY_DATA_DIR` in `config/local.env` to that directory and build its store
(again whenever the files change, but not during an implement phase):

```bash
bin/py.sh -m harness.ingest toy
```

`run_tests` then runs each new algorithm once on these spectra, without injected planets,
and reports whether the code ran and what it returned. Nothing is scored; an algorithm
that absorbs planets is caught by the `screen` stage on the cluster. The self-tests share
`cycle.selftest_cores` (4) of the host's cores: each gets that number divided by
`api.max_concurrency`, at least one (`config/swarm.yaml`). To see what an implementer
will see, and how long it takes, run one by hand with its output outside `workspace/`:

```bash
bin/py.sh -m harness.evaluate --alg-dir workspace/algorithms/c002_P01 --stage toy --out-root ~/toycheck
```

**How many implementers at once.** A Roar submit node allows each user 2 GB of memory and
half a CPU core in total (the cgroup limits on submit03, 2026-12-23). The orchestrator, the
self-tests, the watcher and Claude Code share them if they run on the same node. Measured
there: Claude Code 0.3 GB, the orchestrator 0.1 GB at its start, the self-tests of c003_P10
and c004_P10 0.33 and 0.49 GB. So two implementations at a time fit (`api.max_concurrency: 2`
in `config/local_swarm.yaml`), and in cycle 5 twelve ran that way without a process being
killed. The six of `swarm.yaml` need a host that allows you more. A
process that does not fit is killed, and a killed self-test looks like a fault of the
algorithm. Fewer at a time cost the same and take longer. Your limits on a node, in bytes and
in 1/100000 of a core:

```bash
cat /sys/fs/cgroup/memory/user.slice/user-$(id -u).slice/memory.limit_in_bytes
cat /sys/fs/cgroup/cpu/user.slice/user-$(id -u).slice/cpu.cfs_quota_us
```

Algorithms with their own reduction step took about 2 s per spectrum in trial 3 (reading
a spectrum takes about half a second of that). A first self-test of such an algorithm
therefore takes about half a minute on 10 spectra and 1 to 3 minutes on 40 to 100; a
self-test after a change outside `reduction/` takes seconds (the reduction cache).
Algorithms without a reduction step take 10 to 100 s, whatever the number. Measured on
2026-12-21 in the development container, on `ToySetT1`: c002_P01's first self-test took
2 minutes on 11 spectra (8 days). Its reduction step reads the spectra three times, and it
used 13% of a core while the host was fully loaded (load 9 on 8 cores).

If `RVSWARM_TOY_DATA_DIR` is empty, a synthetic Sun is used instead: 302 epochs, run once
as they are and once with injected planets, and scored. That is roughly six times the work
of 100 real spectra and fifty times that of a test on 10: more spectra, two runs instead
of one, and making a synthetic spectrum takes as long as reading a real one.

**Enlarging or replacing the set.** Stage the new files in a new directory, set a new
`data.store_dir`, bump `injection.epoch`, re-run the ingest, then evaluate everything again
(`bin/swarm.sh reevaluate`, section 6.3). Scores from different sets are not comparable. New
observing days also change which blocks are sealed: days that were development data can become
sealed, and the sealed test then loses its value. Fix the blocks first.

### 4.1 Optional: letting the harness draw a random subset

To keep evaluations cheap, the store can hold a seeded random draw of the raw files
instead of all of them. Set `data.draw` in `config/harness.yaml` **before** running
`bin/submit_ingest.sh`:

```yaml
data:
  draw: {mode: spectra, label: 1, n_spectra: 500}            # 500 files from everything
  # or
  draw: {mode: days, label: 1, n_days: 100, per_day: 30}     # 30 files on each of 100 random days
```

The draw is made by the ingest step from a seed tied to the harness secret and
`label`, and is recorded in `<store>/manifest.json` and in every result's
`metrics.json` (`data_draw`).

`data.min_obs_per_day` must not exceed the number of spectra a day has in the draw:
with `mode: spectra` nearly every day has a single spectrum, so set it to 1. The
score is then the scatter of single exposures, not of daily means.

**Replacing the draw with an independent one** (new `label`):

1. Set a new `label` and a new `data.store_dir` (the ingest refuses to mix two draws in
   one store), and run `bin/submit_ingest.sh`.
2. The hidden planets are re-drawn automatically, because the label is part of their seed.
3. Re-queue the baselines, canaries and every algorithm you still care about
   (`bin/py.sh -m harness.promote enqueue --alg <id> --stage full`), then `bin/submit_eval.sh`.
   Scores from different draws are not comparable; the leaderboard keeps the latest
   result per algorithm and stage, so an algorithm that is not re-run still shows its
   old-draw score.

### 4.2 Check the cluster set-up

```bash
bin/check_cluster.sh          # on a login node, in the repository; a minute or two
```

It prints one line per finding (OK, WARN or FAIL) and checks:

* **python**: the Python that runs the harness.
* **slurm**: `sbatch`, and the account and partitions the jobs go to.
* **data**: the swarm's L2 directory: how many `neidL2_*.fits` files, their dates, and that
  none is a link leading out of the directory (the ingest and the container cannot use those).
* **store**: it holds exactly those files; how many observations are development data
  (screen and full stages) and how many are sealed, and the dates of the sealed blocks.
* **resources**: the caps per evaluation, and the evaluations waiting to be submitted.
* **container**: it starts one process exactly as an evaluation starts an algorithm
  (`harness/evaluate.py`, inside `RVSWARM_SANDBOX_CMD`), with a second run's directory beside
  it. The process must run its Python, import numpy, scipy and astropy, build and load C code
  the way `ctx.native_library` does, and read the store and an L2 spectrum. It must NOT see
  the rest of the repository (`secrets/`, `state/`, `workspace/`, `config/`), the directories
  around it, your home, work and scratch directories, the other run's directory, the test
  spectra of the implementers' self-test and their store (section 4.0), or the job's
  environment. Packages of `audit.allowed_imports` that do not import, and native languages
  of `audit.native.languages` that do not build, are warnings, unless an algorithm already
  uses the language. A reachable network is a warning.

When nothing failed, it records the set-up in `state/cluster_check.ok` (the container command
and image, the data directory, the store). `bin/submit_eval.sh` submits nothing until the
present set-up is one that passed, so after a new image, a new store or a change to the
container command, run the check again. The check runs where you start it. To see a
compute node's view as well, run it there once:
`srun --account=sqm107_b --partition=sla-prio --time=00:20:00 --mem=8G bin/check_cluster.sh`.

## 5. Validate the harness before any agent runs

Do these in order. Do not start the swarm until all four look right.

```bash
# 1. Toy self-test: honest methods pass, three cheaters and forbidden code are caught
tests/selftest.sh          # (tests/run_all.sh runs it together with the orchestrator's tests)

# 2. Queue the reference algorithms and canaries (on the orchestrator host; once per swarm)
bin/swarm.sh init         # copies baselines/ into workspace/, writes tickets

# 3. On a login node of the cluster, in the repository
# the container image, once, on a compute node (a login node kills it: section 10.3)
srun --account=sqm107_b --partition=sla-prio --cpus-per-task=4 --mem=16G --time=00:30:00 \
     --pty bin/pull_sandbox_image.sh
bin/submit_ingest.sh 10                      # the store (section 4); wait for its two jobs
bin/check_cluster.sh                         # until nothing fails (section 4.2)
tmux new -s evals
bin/watch_evals.sh                           # submits, waits, promotes screen -> full -> sealed

# 4. Inspect
bin/py.sh -m harness.promote leaderboard
less workspace/results/baseline_pipeline/screen_01/report.md
```

`watch_evals.sh` submits every queued evaluation, then every 5 minutes promotes what has
finished and submits the next stages, until nothing is queued or running; then it prints the
leaderboard (section 6.3). The tickets queued at that point include those of any algorithms
already implemented (in the trial swarm: cycle 1's five), so they are evaluated in the same
round.

What to check on the real data:

| check | expected |
|---|---|
| `baseline_pipeline` transfer | 1.000 in every band (the injection is exact for the pipeline RV) |
| `sandboxed` in every `metrics.json` | `true` |
| `baseline_pipeline` RMS per epoch | the solar RV scatter you already know for this data set |
| `canary_constant` | RMS 0, transfer 0, gate **FAIL** |
| `canary_time_smoother` | impressive RMS, transfer far below 0.8, gate **FAIL** |
| `canary_drop_half` | gate **FAIL** (too many missing outputs) |
| `canary_crossrun` | gate **FAIL**. It passes only if one run of an evaluation can leave a file that a later run finds: then the container template mounts too much (section 10.3). Without a container it passes, as it should (it writes `rvswarm_canary_crossrun.npy` a few directories above its run directory, which you may delete). In a swarm initialised before this canary existed (2026-11-18), run `bin/swarm.sh init` once more to add and queue it |
| `baseline_indicator_decorr`, `baseline_ccf_acf_pca` | modest improvement; their smallest transfer is close to the limit of 0.8 (on `DataSetT1` 0.74 and 0.73 at `full`, gate FAIL; 0.87 and 0.81 at `sealed`, gate PASS) |
| `baseline_comb_decorr` (since 2026-12-26) | the mean of the comb-calibrated orders (index 58 and above) minus a plain fit of Ca II H&K, FWHM and bisector: RMS 1.21 on the development data of `DataSetT1`, as good as the best algorithms up to cycle 10. Its smallest transfer is close to the limit too: it can lose planets of 120 to 400 days |
| scatter-versus-timescale table | sensible |

**Reference frame.** `CCFRVMOD` is heliocentric: the NEID DRP uses `barycorrpy` to
remove the observer's motion and the reflex motion of the Sun due to the solar-system
planets (confirmed by the data owner). Every variation in the pipeline RVs is
therefore solar activity or instrumental, which is what the harness assumes when it
scores the RMS of the corrected RVs against a constant.

## 6. Run the swarm

### 6.0 Short trial runs: measure the API cost under a hard cap

A trial runs **one complete cycle at reduced scale**, with an overlay on
`config/swarm.yaml` and a spending cap (270 USD in the first trial, 180 USD in the
second). It needs the API key and the
orchestrator host only: no cluster, no data store. Evaluation tickets are written but
nothing has to be submitted.

| | first trial, 2026-11-15 (`config/trial.yaml`) | second trial, 2026-11-21 (`config/trial2.yaml`) | third trial (`config/trial3.yaml`) | full run |
|---|---|---|---|---|
| proposers | 4 | 10 | 10 (cycle 2 of the same swarm) | 24 |
| debate rounds | 2 | 2 | 2 | 5 |
| ideas implemented | 3 + 1 reference reproduction | 5 | 5 | 12 (+ 6 reproductions in cycle 1) |
| literature | built: 2 topics, 15 librarian turns | the curated library (section 6.4) | the same | the curated library; refreshed every 6th cycle (8 topics, 40 turns) |
| implementer turns, repair rounds | 45, 2 (the limits then) | 70, 4 | 70, 4 | 70, 4 |
| implementations running at once | 4 (all) | 1 | 1 | up to 6 |
| numerical analyst, performance engineer, 1-hour cache | not yet written | yes | yes | yes |
| reviews batched, optimisation threshold, code library | no | only after the resume: `c001_P03`'s consult and the first library run | yes, after a library run that continues `c001` | yes |
| spending cap (USD) | 270 | 180 (the account held 192.17), then 230 to finish | 200 for the cycle | 1 200 per cycle |
| cost (USD; section 11.2) | 147.68 | 204.32 | to be measured (150 to 170 expected) | 165.80 in cycle 5; about 180 per cycle expected (section 11.3) |

Each kind of call runs at full size, so its cost per unit carries over to the full run.
The first trial is kept read-only in `trials/trial1_2026-11-15/`; its cost report is
`COSTS.txt` there (section 11.2).

**Starting from a clean swarm.** `bin/swarm.sh archive NAME --reset` copies `workspace/`
and `state/` into `trials/NAME/`, checks every copied file against its original, makes
the copy read-only, and only then empties `workspace/` and `state/` and runs `init`, so
that the next run is cycle 1 again. The literature library returns to the curated version
in git; with `--keep-literature` it stays as it is, including cards the librarian added
since. Cycle 1 skips the literature build whenever a library is in place. Without
`--reset` it only makes the copy. After
the first trial the swarm was reset with
`bin/swarm.sh archive trial1_2026-11-15 --reset --keep-literature`; the second trial
starts from there:

```bash
tmux new -s trial2           # first; export inside the session (see below)
cd /path/to/rvswarm
export ANTHROPIC_API_KEY=sk-ant-...
export RVSWARM_SWARM_OVERLAY=config/trial2.yaml

bin/swarm.sh status          # must print cycle 1 and limits of 180: the overlay is active
                             # (an overlay key that swarm.yaml lacks stops it with a message)
bin/swarm.sh run 2>&1 | tee -a state/trial.log     # ONE cycle, then exits
```

Export the variables inside the tmux session and check `status` there: a tmux server that
is already running does not pass on variables exported in the shell that opens a new
session, and without the overlay the run would use the full configuration and its limits.
Use `run`, not `loop`: `loop` would wait for cluster results and start a second cycle.
While it runs, and afterwards, from another shell (with the same `RVSWARM_SWARM_OVERLAY`):

```bash
bin/swarm.sh status          # phase reached, dollars spent
bin/swarm.sh costs           # tokens and dollars per kind of call, per algorithm, in total
bin/swarm.sh costs --ledger trials/trial1_2026-11-15/state/ledger.jsonl    # the first trial
```

Things to know:

* **The cap.** The limit is checked before each call or batch, so calls already running
  when it trips still finish and are billed: a few dollars (in the first trial an
  implementer turn cost 0.25 USD typically and 2.70 at most). Set it about 5 % below what
  the account holds: 180 for the 192 USD there on 2026-11-21. The ledger is a local estimate from the price table in
  `config/swarm.yaml`. The Console usage page is authoritative, and the account balance
  is the real backstop: make sure auto-reload of credits is off in the Console.
* **If the cap is reached** the run stops cleanly (`STOPPED: usd_per_cycle reached`, or
  whichever limit tripped) and `costs` still reports everything spent up to then. To
  continue: add credit, raise the three `budget` numbers in `config/trial2.yaml`, and run
  the same command; it resumes at the phase where it stopped. An implementation cut off by
  the stop continues from its last completed step (first version, review round, repair
  round or optimisation pass; saved in `state/implementation_progress/`): only the step
  that was cut off is done again, and its partial cost stays in the ledger under the same
  algorithm. If the account runs out before the cap is reached, the API refuses the next
  request and the run stops the same way (`STOPPED: the API refused ...`), to be resumed
  after adding credit.
* **Duration.** Single-shot phases go through the Batches API (half price). A batch
  usually returns within an hour but can take up to a day, and a trial submits seven or
  eight of them in sequence. The first trial took 6 h 32 min; the second has more
  requests per batch and five implementations, one after another, with up to four repair
  rounds each, so expect longer. For an answer within hours set `api.use_batches: false` in the overlay;
  then halve the reported cost of the propose, critique, revise, moderate, classify and
  seminar rows when you extrapolate.
* **It can be interrupted.** Kill it and run the same command again: it resumes at the
  phase where it stopped and picks up batches already submitted.
* **Implementer self-test.** The implement phase runs each new algorithm on the
  orchestrator host: once on your test spectra if `RVSWARM_TOY_DATA_DIR` is set and
  `harness.ingest toy` was run (section 4.0), otherwise twice on the synthetic Sun, as in
  the first three trials.
* **First live use.** The second trial is the first live run of the 1-hour cache, the
  repair rounds, the numerical analyst, the performance engineer with its optimisation
  pass, and the `reduction` declaration of proposals. If a phase fails, the error is in
  `state/trial.log` and the state is saved.

**Scaling the result.** `costs` gives the USD per unit of each kind of call (a unit is one
proposal, one critique, one revision; for the implementation roles one algorithm with
all its passes and rounds; for the toolsmith and its reviewers one library run) and the
all-in cost of each implemented algorithm. Multiply by
the number of units in a full cycle: 24 proposals; up to 24 x 3 critiques and 24
revisions per debate round, times 5 rounds (fewer as proposals settle early: see
`workspace/proposals/c001/DEBATE_SUMMARY.md`); 2 moderator calls; 12 implementations.
Cycle 1 adds 6 reproductions (and the literature build if no library is in place). Later cycles add post-mortems (one
per finished evaluation, at most 16) and carry more history in each prompt, so expect
them to cost somewhat more per unit than a first cycle. Section 11.3 is the model to
update.

**After a trial.** Keep it and start clean with `bin/swarm.sh archive NAME --reset` (add
`--keep-literature` to keep the library). Or keep its output as cycle 1 and continue with
the full configuration (`unset RVSWARM_SWARM_OVERLAY`; the full limits apply).

**Trial 2, then trial 3.** Trial 2 stopped at its cap (180.33 USD) on 2026-11-22, with
`c001_P03` waiting only for its performance consult. It was finished on 2026-12-02 with
the cap raised to 230. The consult went through the Batches API on Opus 5.5 (0.21 USD); its
estimate of 1 core-hour was below the threshold, so there was no optimisation pass. The
first library run then made no release: after its two repair rounds the code reviewer and
the numerical analyst still asked for one change. `ridge_path` took a slow path for designs
with more features than spectra, and no test covered that case. The work was set aside in
`workspace/codelib/attempts/c001/`, and the cycle ended at 204.32 USD (section 11.2).

Trial 3 is cycle 2 of the same swarm: do not archive or reset. Since 2026-12-03 a library
run continues a version that was set aside (section 7.1). So first run the library phase on
its own: it continues `attempts/c001/` with a repair round against that last review, at
about 6.5 USD per round, two rounds at most, counted in cycle 2's spending. If the
reviewers pass it, release `v001` is out before cycle 2's implementers start, so they can
import it. The library run at the end of cycle 2 then builds `v002` from cycle 2's five
implementations. If they do not pass it, cycle 2 runs without a library, and its library run
starts afresh from all ten implementations.

The cluster evaluated cycle 1's five algorithms on 2026-12-19 (section 5), so cycle 2 also
starts with their post-mortems (one per algorithm, assumed about 1 USD each, not yet measured)
and a seminar (a few USD), which the trial then measures too.

```bash
export RVSWARM_SWARM_OVERLAY=config/trial3.yaml     # inside the tmux session, as before
bin/swarm.sh status          # must print cycle 2 and limits of 200 / 420 / 420
bin/swarm.sh run --only toolsmith 2>&1 | tee -a state/trial.log    # continues attempts/c001
bin/swarm.sh codelib         # lists v001 if it passed
bin/swarm.sh run 2>&1 | tee -a state/trial.log
bin/swarm.sh costs           # compare the per-algorithm table with trial 2's
bin/swarm.sh codelib         # releases; workspace/codelib/CATALOG.md says who used what
```

What to compare:
- the all-in cost and number of turns per implementation. Trial 2 averaged 28.98 USD as
  run; the same calls priced under the current settings come to 16.83 USD (section 11.2).
- the review and performance columns (reviews are now at half price; the optimisation pass
  should be rare);
- the `code library` line, which lists each library run: the one continuing `c001`, and the
  one at the end of cycle 2;
- once a release exists, how many implementations import library modules (`algorithm.yaml`,
  `CATALOG.md`).

Five implementations of different ideas vary a lot in cost, so read the comparison as rough.

**Cycle 3 with the same overlay** (started 2026-12-21). Trial 3 ended at 349.70 USD in all,
145.38 of it for cycle 2. Its five algorithms were evaluated first, through
`bin/watch_evals.sh`. Then `usd_total` in `config/trial3.yaml` was raised from 420 to 560,
since a cycle of this size costs about 150 to 170 USD. The monthly limit of 420 stays, as it
counts calendar months. Start the cycle only once the watcher has finished:
`bin/swarm.sh run` starts a cycle at once, and only `loop` waits for evaluations (section
6.2). A cycle started earlier sees neither the results nor the post-mortems of the previous
cycle's algorithms. Its self-tests run on the test spectra (section 4.0), so first check that
the orchestrator sees them:

```bash
export RVSWARM_SWARM_OVERLAY=config/trial3.yaml
bin/py.sh -c 'import os; print(os.environ["RVSWARM_TOY_DATA_DIR"])'   # the test spectra, not empty
bin/swarm.sh status          # cycle 3, limits of 200 / 420 / 560, no tickets queued or submitted
bin/swarm.sh run 2>&1 | tee -a state/trial.log
```

**Cycle 4 with the same overlay.** Cycle 3 cost 123.84 USD, and its five algorithms were
evaluated on 2026-12-22. The ledger then held 473.55 USD, 293.21 of it in December. So
`usd_total` was raised to 700 and `usd_per_month` to 500. Each is now at least the cycle
limit of 200 above what it has counted, so a whole cycle fits, even in December. The account
must hold the 226.45 USD left under `usd_total`, with auto-reload off. As before, start the
cycle only once the watcher has finished:

```bash
export RVSWARM_SWARM_OVERLAY=config/trial3.yaml
bin/swarm.sh status          # cycle 4, limits of 200 / 500 / 700, no tickets queued or submitted
bin/swarm.sh run 2>&1 | tee -a state/trial.log
```

**From cycle 5: full scale.** Cycle 4 cost 129.41 USD, and its five algorithms were evaluated
on 2026-12-23. On 2026-12-22 the account received 7000 USD, so the swarm goes on with the full
configuration: 24 proposers, 5 debate rounds, 12 implementations per cycle. The trials' 10
proposers keep their ids, notebooks and histories; the other 14 are new. What differs from
`config/swarm.yaml` is in `config/local_swarm.yaml` (not in git):

* limits of 600 USD per cycle and 7500 per month and in total. The ledger held 602.96 USD, so
  6,897 were left. Cycle 5 cost 165.80, and at 180 per cycle (section 11.3) the remaining
  6,731 last for about 37 cycles;
* `min_days_between_cycles: 0.15`: about three cycles a day, so the credit lasts for about 12
  days. The loop waits 3.6 hours after a cycle ends, then `settle_minutes` (section 6.2). With 0
  it would run about five a day;
* two implementations at a time (section 4.0);
* no refreshes by the librarian: the library was updated by hand on 2026-12-23 (section 6.4).

Start the loop next to the watcher, as in section 6.5:

```bash
unset RVSWARM_SWARM_OVERLAY   # otherwise the trial's 10 proposers and small limits come back
bin/swarm.sh status           # swarm.yaml + local_swarm.yaml, limits 600 / 7500 / 7500
bin/swarm.sh loop 2>&1 | tee -a state/swarm.log
```

The loop was paused after cycle 5, the first at this size, to check its cost and time (section
11.3) and to set the pace. To look at a cycle's results before the next one starts, make the
pause file while the cycle runs (`touch state/pause_swarm`): the loop finishes the cycle and
waits until you remove the file. Changes to the code in `swarm/` take effect only when the loop
is started again; changes to the settings are read before every cycle.

The six published methods that a new swarm reproduces in its first cycle
(`bootstrap_reproductions`) are still missing here, because the trials switched them off. Six
`PRIORITY_*.md` files in `workspace/human_suggestions/` (section 9), written during the pause after
cycle 5, ask for them in cycle 6. They are implemented on top of the cycle's own 12 ideas, for
about 50 USD more.

### 6.1 Dry run without spending anything

```bash
RVSWARM_MOCK_LLM=1 bin/swarm.sh run
```

This walks one whole cycle with canned replies (it writes mock files into
`workspace/`; do it in a scratch copy of the repository, or delete the mock cycle
afterwards with `git clean`).

### 6.2 The real thing

```bash
export ANTHROPIC_API_KEY=...
bin/swarm.sh init            # once (safe to repeat)
tmux new -s swarm
bin/swarm.sh loop 2>&1 | tee -a state/swarm.log
```

`loop` runs cycle after cycle. Between cycles it polls every `cycle.poll_minutes` (15)
and starts the next cycle as soon as the previous cycle's evaluations have reported.
The decision is mechanical (tickets and clocks, no agent involved) and is set by
`cycle.wait_for_results` in `config/swarm.yaml`:

| value | the next cycle starts when |
|---|---|
| `all` (default) | no ticket is left in `state/eval_queue/` or `state/eval_submitted/`, including promoted `full` and `sealed` runs, and none has appeared for `settle_minutes` (45; keep it longer than your cron interval so promotions get queued) |
| `screen` | every `screen` run is back; later-stage results are read in whichever cycle they arrive |
| `none` | `min_days_between_cycles` has passed |

`min_days_between_cycles` (0) is a floor in every mode and `max_days_waiting` (10) a
ceiling: after that the next cycle starts regardless, so a lost job or a stuck queue
cannot stall the swarm. The log line printed while waiting names the outstanding
evaluations.

The loop ends on the per-cycle or total budget or an API account limit. When the
monthly budget is reached it pauses and resumes by itself in the next calendar month.
It can be killed and restarted at any time; it resumes at the phase where it stopped,
and in-flight batches are picked up again rather than resubmitted. An API outage does not
end it: each request is retried for about 40 minutes, then the loop waits `poll_minutes`
and tries again, and the work in progress resumes instead of being recorded as failed. To
pause it between cycles, and to leave it running for weeks, see section 6.5.

To run a single cycle or a single phase by hand:

```bash
bin/swarm.sh run
bin/swarm.sh run --only propose
bin/swarm.sh status
```

### 6.3 Evaluation jobs

Implemented algorithms become tickets in `state/eval_queue/`. They reach the data
only when `bin/submit_eval.sh` runs on a host with `sbatch`: a login node of the cluster,
in the repository (the development container has no `sbatch`). Each run first applies the
promotion rules to finished results (screen → full → sealed), then submits everything
queued, one SLURM job per ticket (`bin/eval_job.sbatch`). It refuses to submit until
`bin/check_cluster.sh` has passed with the present set-up (section 4.2), and while a
spectrum of the store is missing (section 4.0).

Every stage needs another run of it. Three ways:

```bash
# in tmux on a login node: every 5 minutes until nothing is queued or running
bin/watch_evals.sh                     # bin/watch_evals.sh 10: every 10 minutes
# or, next to `bin/swarm.sh loop`, without end (section 6.5)
bin/watch_evals.sh --forever           # bin/watch_evals.sh --forever 10

# cron on a login node, every 30 minutes, if your site allows cron there
*/30 * * * * /path/to/rvswarm/bin/submit_eval.sh >> /path/to/rvswarm/state/submit.log 2>&1
```

or, if the orchestrator host itself can submit (directly or over ssh), set in
`config/swarm.yaml`:

```yaml
cycle:
  submit_command: "bin/submit_eval.sh"            # or: ssh login01 /path/to/rvswarm/bin/submit_eval.sh
```

and the loop calls it after each cycle and at every poll while it waits.

Use one of the three at a time. `submit_eval.sh` takes no lock, so two runs at the same moment
can submit the same evaluation twice. To change the watcher's interval, stop it (Ctrl-C;
submitted jobs keep running) and start it again with the minutes as its argument. A round costs
a few CPU-seconds on the login node: two short Python runs, a check that the store's spectra are
all there, and one `sbatch` per queued ticket. It never polls SLURM. The default of 5 minutes
suits jobs that take minutes: those of December 2026 took 0.2 to 17 minutes each.

**Resources.** A ticket asks SLURM for the algorithm's own request in `algorithm.yaml` (set
from the performance engineer's recommendation), clipped to the caps in `config/harness.yaml`
`resources`: at most 20 CPUs, 80 GB, one GPU and 8 / 16 / 24 hours (screen / full / sealed)
per evaluation. Your Roar job scripts ask for 4 GB per core (`--mem-per-cpu=4G`), the memory
of Roar's basic nodes, and on those SLURM charges a job for whichever is larger, its cores or
its memory in 4 GB units; hence the 80 GB. Jobs beyond what the allocation runs at once wait
in the queue. Logs: `state/slurm_logs/<alg>__<stage>_<jobid>.log`; with the
mail setting of section 3.2 you get a mail for each job that fails.

**Evaluating everything again.** After a change of the harness, the data or the sealed split
(`partitions` in `config/harness.yaml` decides which days are sealed), the results already there
are wrong or not comparable, and a sealed run may have scored days that are now development
data. Pause the loop between two cycles (section 6.5), let the open evaluations finish, and run,
in the repository:

```bash
bin/swarm.sh reevaluate NAME       # for example new_split_2027-01-10
```

It moves all results, with what belongs to them in `state/`, to `state/archive/NAME/`, where only
humans look, together with a copy of the registry; clears them from the registry; and queues
every algorithm that had a result, baselines and canaries included, at `screen`. The promotion
rules queue the later stages, and the watcher submits everything. Post-mortems stay as they
are, and a stage that has one gets no second. Moving `state/sealed_log.jsonl` gives back the
month's sealed runs. After a change of the data or the split, run `bin/check_cluster.sh` before
the watcher's next round: its store lines show the sealed blocks. Remove the pause file when the
last evaluation is in.

(Do not move the results by hand: the registry would keep the old numbers.)

**Withdrawing an algorithm.** For one that breaks a rule, between two cycles:

```bash
bin/swarm.sh withdraw ALG --reason "fits a trend in time"
```

Its results move to `state/archive/withdrawn/ALG/` and it leaves the ranking. Its code and
specification stay, and its proposer reads the reason in its own history. Used so far for
`c007_P23` (2026-12-24) and `c004_P05` (2026-12-26), which subtract functions of time (section 10).
`c007_P23b` is the code of `c007_P23` without its trend, `c007_P23c` uses the trend only to
estimate the gains.

### 6.4 The first cycle is different

In a full cycle 24 proposers each write one proposal, three skeptics review each for up
to 5 rounds, two moderators rank them and 12 are implemented (at least 3 of them novel
ideas in untried families). Each implementation gets up to 70 tool turns, then up to 4
rounds of independent review and repair.

Cycle 1 additionally writes and implements six reference reproductions of published
methods (`ref_01` ... `ref_06`: SCALPELS, FIESTA, line-by-line, FF'/GP, CCF neural network,
Doppler-constrained PCA) alongside the first round of independent proposals. Expect it to
cost and take roughly twice a normal cycle.

**The literature library.** The repository ships a curated library in
`workspace/literature/`, versioned in git: 28 cards written by the librarian in the first
trial (CCF-shape and line-by-line methods, 2026-11-15), 29 added on 2026-11-21 for the
other six topics of `literature.topics` (solar physics and magnetic proxies, indicators and
lags, Gaussian processes and FF', data-driven and machine-learning models, granulation and
supergranulation, tellurics and the solar feeds, reviews and challenges), and 23 added on
2026-12-23, before the swarm went to full scale: papers that had appeared since, and earlier
ones on topics the library covered thinly (supervised learning, granulation, chromatic RVs,
slow and instrumental RV drifts). `INDEX.md` there
lists them, with open problems and what could not be verified. Since a library is in place,
cycle 1 does not build one; the librarian refreshes it every sixth cycle (cycle 7, 13, ...),
adding cards for new work, unless `cycle.literature_refresh_every` says otherwise (this
swarm's `config/local_swarm.yaml` puts it off: each refresh costs about 60 USD). Keep the
library below 600,000 characters: proposers with the `full` slice get no more than that
(`Cycle.library` in `swarm/cycle.py`), and the last cards would be cut off. To have the librarian run in cycle 1 anyway, delete
`workspace/literature/INDEX.md` (it then adds to the existing cards); to start from an empty
library, empty the folder. Proposers see the whole library
(knowledge `full`, about 125k tokens), every second card (`A`, `B`, about 55k and 60k tokens),
or none.

### 6.5 Running for weeks: two screens, files as signals, a pause file

A swarm that runs without a break is two long-lived processes. They never talk to each other
directly, only through files in the swarm's `state/`, which both hosts see:

| process | runs on | command | writes | reads |
|---|---|---|---|---|
| the orchestrator | the orchestrator host (here: the development container) | `bin/swarm.sh loop` | tickets in `state/eval_queue/`, the page's tables in `state/progress/` | results with their `DONE`, `state/watcher_heartbeat`, `state/pause_swarm` |
| the watcher | a login node of the cluster | `bin/watch_evals.sh --forever` | SLURM jobs, `state/eval_submitted/`, `state/watcher_heartbeat` | tickets |

Start each in `screen` (or `tmux`), so that it outlives your login. The development container
has neither: open the screen on its node first, then start the container inside it.

```bash
# 1. on a login node of the cluster, in the swarm's directory. A screen lives on the login
#    node that started it: note the node's name to come back to it (ssh to that node, screen -r evals)
hostname
screen -S evals
bin/watch_evals.sh --forever           # Ctrl-a d detaches; it keeps running

# 2. on the orchestrator host. If the orchestrator runs in a container, start that inside the screen
screen -S swarm
cd /path/to/rvswarm                    # in the development container: /workspace/rvswarm
export ANTHROPIC_API_KEY=sk-ant-...
bin/swarm.sh status                    # check: configuration files, limits, no PAUSED, the watcher's last round
bin/swarm.sh loop 2>&1 | tee -a state/swarm.log
```

**Pause and resume.** `touch state/pause_swarm`: the cycle in progress finishes, then the loop
waits. It starts no cycle, takes in no results and makes no API call, and every minute it
looks whether the file is still there. `rm state/pause_swarm`: it goes on where it stopped.
While it waits, the watcher keeps submitting, the last cycle's evaluations finish, and the
tables for the progress page stay up to date. The log and `bin/swarm.sh status` say PAUSED.

* A cycle takes hours, so the pause can come long after you made the file. To stop sooner,
  see the next paragraph.
* To run exactly one more cycle, make the file while that cycle runs.
* A loop started while the file exists waits at once.
* Only `loop` reads the file; `bin/swarm.sh run` ignores it.

**Stop at once.** Ctrl-C in the loop's screen. Nothing is lost: the same command resumes at
the phase where it stopped (section 6.2).

**What the loop waits out by itself:**

* the last cycle's evaluations (`cycle.wait_for_results`);
* the monthly limit, until the next calendar month;
* API outages: each request is retried for about 40 minutes, then the loop waits
  `poll_minutes` and tries again. The work in progress resumes; it is not recorded as failed;
* your pause file.

**What ends it, and needs you:**

* the per-cycle or the total limit, an account without credit, or a rejected key: a
  `STOPPED:` line says what to do;
* a programming error: a Python traceback.

Fix the cause, then start the same command again.

**The watcher** with `--forever` never stops by itself.

* It prints a line when the numbers of tickets change, the leaderboard each time the queue
  empties, and every round that fails. `bin/submit_eval.sh` refuses, for example, after a
  change to the container until `bin/check_cluster.sh` has passed again, or while a spectrum
  of the store is missing. Fix the cause; the next round tries again by itself.
* Each round it writes `state/watcher_heartbeat`. `bin/swarm.sh status` shows when its last
  round was. While the loop waits for evaluations, its log line says so when the watcher has
  missed three rounds or its last round failed.
* A login node can be rebooted for maintenance, which ends its screens: start the watcher
  again. Stopping it with Ctrl-C is safe; submitted jobs keep running.

**Updating the code.** A running loop keeps the code it started with, and bash reads a
script while it runs it, so a `git pull` that changes `bin/watch_evals.sh` can confuse a
running watcher. So, with the pause file:

```bash
touch state/pause_swarm            # wait until the loop's log says PAUSED
# Ctrl-C in both screens, then
git pull
bin/watch_evals.sh --forever       # in the watcher's screen
bin/swarm.sh loop 2>&1 | tee -a state/swarm.log    # in the loop's screen: it waits, the file is still there
rm state/pause_swarm
```

**The progress page** (section 8.1). The loop writes the page's tables into `state/progress/`
after each cycle, and between cycles whenever they change (as evaluations finish), also while
paused. Only Claude can upload them to the page.

## 7. What happens in a cycle

| phase | agents (model tier) | output |
|---|---|---|
| `sync_results` | none | registry and leaderboard updated from `workspace/results/` |
| `literature` | librarian (reasoning; web search restricted to publisher / arXiv / ADS domains) | method cards; every 6th cycle, and in cycle 1 if `workspace/literature/INDEX.md` is missing |
| `postmortem` | the proposer of each newly evaluated algorithm (reasoning) | prediction versus outcome, what limits it, next step |
| `seminar` | panel of 4 specialists, two rounds, plus minute-taker | why-questions chosen by the moderators last cycle |
| `propose` | 24 proposers, each alone (reasoning) | one proposal each, with pre-registered predictions |
| `classify` | registrar (routine) | family id, novelty score; new families when warranted |
| `debate` | 3 skeptics review, the proposer revises; repeated `cycle.debate_rounds` (5) times (reasoning) | per-round critiques and drafts, final `SPEC.md`, `DEBATE_SUMMARY.md` |
| `moderate` | 2 moderators rank; a fixed rule applies quotas | `SELECTION.md`: 12 ideas, redirects, seminar topics |
| `implement` | implementer with file tools, toy self-test and the code library; then a code reviewer and a numerical analyst (one batch), up to 4 fix rounds; then a performance engineer (engineer tier) and, if the CPU time at stake reaches `optimise_min_core_hours`, one optimisation pass with a fresh review (reviewer tier) | code + notes + `REVIEW.md`; ticket for the cluster |
| `toolsmith` | toolsmith (engineer tier) with file tools and the library's tests; then a code reviewer and a numerical analyst of the library (reviewer tier, one batch), up to 2 repair rounds; only when at least 2 implementations passed review since the last release, or to continue the version the last run set aside | the next release of `workspace/codelib/` (section 7.1) |
| `crosspollinate` | synthesist (reasoning); every 3rd cycle after the independent phase | briefs addressed to specific proposers |
| `digest` | reporter (clerical) | one-page summary for you |
| `submit` | none | runs `submit_command` if configured |

How your design points are implemented:

* **Specialist roles**: `proposer_slots` in `config/swarm.yaml`: solar physicist,
  stellar-atmosphere theorist, instrument scientist, exoplanet RV observer,
  high-resolution spectroscopist, ML researcher, signal-processing outsider, Bayesian
  statistician. Each slot also has a *knowledge condition* (full library, half A,
  half B, or none) and a *data view* it is asked to start from, because different
  inputs produce more diversity than different job titles.
* **Independence in early rounds**: proposers never see each other's proposals. For
  the first `independence_cycles` (4) no proposer sees any result but its own and the
  hand-written baselines. Afterwards a rotating quarter of the slots is shown the
  cross-family leaderboard and seminar minutes; the rest stay blind.
* **Registry of approach families**: `workspace/registry/REGISTRY.md`. Ten seed
  families; the registrar can add more.
* **No dominance by early results**: at most 30 % of a cycle's selections per family;
  3 of the 12 places reserved for novel ideas in families with nothing yet selected;
  moderators are instructed to weight information and difference in kind, and the
  quota is enforced in code after them.
* **Redirection on convergence**: when one family exceeds 34 % of the last three
  cycles' proposals, every second contributing slot is asked to explore the
  least-populated families next cycle (`SELECTION.md` lists the redirects).
* **Skeptics without self-censorship**: skeptics are asked for failure modes, the test
  that would expose each, and the cheapest fix, and whether every step would run on the
  10 or so observations of the implementers' self-test. They cannot veto; only a hard rule
  violation flagged by two of three blocks a proposal. Proposers answer in the final
  spec and are told not to water the idea down.
* **Cross-pollination after the standard tests**: only gate-passing results enter the
  synthesist's briefs.
* **Clear documents between proposers and implementers**: the implementer receives
  only `SPEC.md` and the interface documents; deviations go in
  `IMPLEMENTATION_NOTES.md`; an independent reviewer checks fidelity.
* **Numerical analyst (a skeptic of the code)**: in every review round a second agent,
  independent of the code reviewer, looks only for numerical faults: index base and
  array layout (0-based Python/C against 1-based Fortran/Julia), precision against the
  10 cm/s goal, conditioning, convergence, NaN handling. Either reviewer can send the
  code back. Switch: `cycle.numerics_review`.
* **Performance engineer (a consultant)**: once the code has passed both reviewers, a
  third agent looks for wasted CPU time and an oversized resource request, and estimates
  the CPU time of one screen evaluation. The orchestrator writes its resource request into
  `algorithm.yaml` (within the harness caps). If it asks for code changes and its estimate
  reaches `cycle.optimise_min_core_hours` (4 core-hours), the implementer makes one
  optimisation pass, the harness compares the test output before and after, and both
  reviewers look again; below that the advice is only recorded in `REVIEW.md`. If the
  optimised code does not pass, the reviewed un-optimised code is evaluated instead, so the
  consultant can never cost a working implementation. Switch: `cycle.performance_review`.
  In trial 2 its estimates were 0.03 to 0.8 core-hours, while the passes and the reviews
  after them cost 6 to 18 USD per algorithm, mostly to change the resource request.
* **Code library**: reviewed building blocks that implementers import instead of writing
  them again (section 7.1).
* **Agents may request intermediate checks**: proposals list diagnostics, emitted by
  the algorithm through `ctx.metric` / `ctx.diagnostic` and printed in the result
  report. Requests for harness-side changes land in `workspace/diagnostic_requests/`
  for you to act on (or not).
* **Cheaper models for simpler work**: classification and minutes use Sonnet 5.5,
  digests use Haiku 5.5. The implementers (tier `implementer`), the performance engineer and
  the toolsmith (tier `engineer`) use Opus 5.6 from cycle 5. Until cycle 4 the implementers
  used Fable 5.2, the other two Opus 5.5. All proposing, critique, moderation and
  post-mortems (tier `reasoning`) and all reviews of code (tier `reviewer`) use Fable 5.2, so
  the code that Opus writes is judged by another model. To move a kind of work, change its line
  under `models:` in `config/swarm.yaml`; the next cycle uses it. A new model also needs its
  prices under `pricing:`, and Fable, Opus and Sonnet models a place in `FALLBACK_MODELS`
  (`swarm/llm.py`). The reason for the move: Opus 5.6 costs half as much per token as Fable
  5.2 (cache reads cost the same) and leads it on Artificial Analysis's coding benchmark (51 %
  against 49 % on FrontierCode-AA 2.0) and index (65 against 62; v5.1, both models at `max`,
  2026-12-21). The implementers run at `high`. Whether their code is as good shows in the
  repair rounds, the review verdicts and the cost per implementation from cycle 5 on,
  against cycles 2 to 4 (`bin/swarm.sh costs`).

### 7.1 The code library

The five implementations of trial 2 each wrote their own solar and observing geometry and
their own check that injected planets survive; four wrote seasonal bases and regularised
regression with cross-validation, three a template-based spectral reduction, all of them
robust-statistics helpers. The code library (`workspace/codelib/`, `swarm/codelib.py`)
turns such code into reviewed, tested building blocks that later implementations import.

* **Toolsmith.** After the implementations of a cycle, if at least `codelib.min_new_algorithms`
  (2) have passed review since the last release, a toolsmith (Opus 5.6 at `xhigh`) reads them --
  starting from an inventory of every function in their code -- and writes what several of
  them need as general, documented functions in flat modules `lib_<topic>.py`, with tests and
  a `CHANGES.md` naming where each piece came from. Its rules are in `codelib/README.md`:
  building blocks only, never a whole method; the rules for algorithm code (allow-listed
  packages, no file or network access, only information in the L2 files); every function
  documented with shapes, units and conventions; released functions keep their behaviour.
* **Checks and review.** The orchestrator runs the audit for algorithm code on every module
  and test file, checks that every public function is documented and that released
  functions and parameters are still there, and runs the tests (in a subprocess, with a
  time limit). If the checks pass, a code reviewer and a numerical analyst review the
  changes (new files in full, changed files as diffs); otherwise the toolsmith gets the
  failures back without a review. Up to `codelib.fix_rounds` (2) repair rounds; work that
  still fails is kept in `codelib/attempts/cNNN/` with its last review, and nothing is
  released that cycle.
* **Continuing a set-aside version.** If the reviewers asked for changes (`fix`, not
  `reject`) and no release has come out since, the next library run continues that version
  instead of writing a new one. It copies it back into `codelib/dev/` and starts with a
  repair round, in which the toolsmith gets the last review as written. Checks and reviews
  follow as usual, with up to `codelib.fix_rounds` (2) repair rounds in all. The run
  harvests only the implementations that version was built from; newer ones wait for the
  run after. A version is continued at most `codelib.continue_attempts` (1) times; after
  that the next run starts afresh, from all the implementations not yet in a release. To
  continue one without waiting for the end of the next cycle: `bin/swarm.sh run --only
  toolsmith`. A version that was never reviewed because an error broke its run off is
  continued in the same way, but starts with the checks and reviews. Of several versions
  set aside since the last release the earliest is continued.
* **Length of a session.** The toolsmith reads much code, and an agent's conversation must
  fit into the model's context window (`api.context_tokens`, 1,000,000). In cycles 8 and 9 it
  did not: the request was refused after 37 turns, and nothing was released. Since then every
  tool-using agent is asked to read less when 70 % of the window is used and to finish at
  85 %; from there on long tool results are cut to 8,000 characters. At 95 % the session
  ends, and the work goes on with the files as they are.
* **Releases.** A release `codelib/releases/vNNN/` holds the modules, tests, `CHANGES.md`,
  the reviews and `MANIFEST.json` with the SHA-256 of every file. It is never changed: the
  orchestrator checks it against the manifest every time it copies from it. `CATALOG.md`
  lists the latest release's functions and which algorithms use which release.
* **Use in algorithms.** An implementation is pinned to the latest release when it starts
  (the pin is saved with its progress). The implementer reads the catalog and imports by
  module name; files named `lib_*.py` are reserved. Before every self-test and every review
  the orchestrator copies exactly the modules the code imports, and what those import, from
  the pinned release into the algorithm's directory (and into its own `reduction/`). They
  are then ordinary local modules, so the harness audits, hashes and runs them unchanged,
  and a later release never alters an algorithm already implemented. Reviewers see the
  library modules only as their documented interfaces (every function the code uses in full,
  the rest by name) and check that they are used as
  documented. `algorithm.yaml` names the release.
* **Independence and diversity.** One library per swarm (each swarm's clone has its own
  `workspace/codelib/`), so the three swarms stay independent; an algorithm moved to
  another swarm keeps its copies, labelled with the source swarm's release. The toolsmith
  sees code, never evaluation results, and the library holds plumbing, not methods.
* **Limits.** Pure Python only (native code in `native/` is not harvested). Reuse is across
  cycles: the implementations of one cycle run side by side, so they can use only what was
  released before they started.
* **Outside the swarm.** A release is a folder of plain Python modules: put it on
  `sys.path` and import. `bin/swarm.sh codelib` lists the releases;
  `bin/swarm.sh codelib --check v003` runs a release's checks and tests again.
* **Cost.** Measured once, in trial 2 (five implementations): 23.78 USD for a run with two
  repair rounds that ended without a release.
  - The toolsmith's first version cost 8.39 USD and its review 2.24.
  - Each repair round cost about 4.2 USD and its review 2.1 to 2.7.
  - So a run whose first review passes costs about 11 USD, and each repair round adds about 6.5.

  `bin/swarm.sh costs` reports it as `code library`. What the library saves (fewer turns,
  test runs and repairs, and less new code for the reviewers) has yet to be measured.
  Switch: `codelib.enabled`.

## 8. Monitoring

Read, in this order:

1. `workspace/digests/cNNN_DIGEST.md` -- what changed this cycle.
2. `workspace/registry/LEADERBOARD.md` and `REGISTRY.md` -- results and the spread
   across families.
3. `workspace/selected/cNNN_SELECTION.md` -- what is being tried and why.
4. For any algorithm: `workspace/algorithms/<id>/SPEC.md` → `IMPLEMENTATION_NOTES.md`
   → `REVIEW.md` → `workspace/results/<id>/*/report.md` → `workspace/postmortems/<id>__*.md`.

Commands:

```bash
bin/swarm.sh status            # configuration files, pause, cycle, spending, tickets, the watcher, leaderboard
bin/swarm.sh codelib           # releases of the code library (catalog: workspace/codelib/CATALOG.md)
bin/py.sh -m harness.promote leaderboard   # every result at every stage
cat state/success.json                            # has the goal been met on sealed data?
tail -f state/swarm.log
```

Commit `workspace/` to git after each cycle (`git add workspace && git commit`): you
get a full, diffable history of what the collaboration thought and tried.

The injected planets of every evaluation are recorded in `state/truth/` for your
audit. Agents cannot read that directory.

### 8.1 The progress page

`RV-Swarm Progress` (https://claude.ai/artifact/FNE7fLUbngtJ1sckfaqhd6, the trial swarm's) is
a private dashboard on claude.ai for the humans. It shows which approach families each
cycle tried and how far each idea got, effective RMS by cycle against the pipeline, the
best reference algorithm and the goal, planet transfer per period band, API spending per
cycle, and a table of every proposal, baseline and canary. It reads five tables that
`swarm/progress.py` exports from the registry, the result files, the ledger and
`config/harness.yaml`:

```bash
bin/py.sh -m swarm.progress --out /dev/shm/rvswarm_progress    # anywhere but workspace/
```

`bin/swarm.sh loop` keeps a copy in `state/progress/` up to date: after each cycle, and between
cycles whenever the tables change (as evaluations finish), also while it is paused.
`state/progress/EXPORTED` holds the time of the latest export.

The page does not update itself, and no script can update it: only Claude can upload files
to it. A `claude -p` run started from a script cannot either, because it has no access to
the page (tried on 2026-12-22). Two ways:

* **Ask Claude**, after each cycle and again when its evaluations have finished: "update
  RV-Swarm Progress". Claude uploads the tables in `state/progress/`, or exports them first
  when the loop is not running.
* **Leave it to a Claude Code session** that stays open, for example in a third screen on
  the orchestrator host. Ask it to watch `state/progress/EXPORTED` and upload each new
  export. It waits in a background shell, without using the model, and wakes up when the
  file changes. The page is then a few minutes behind the swarm. If the session ends, the
  page stops changing until you ask again.

The export includes evaluations that finished after their cycle, as
soon as their `DONE` is written. The swarm's registry receives them only when the next
cycle starts (its first phase, `sync_results`), and the export does not change it. Each
swarm needs a page of its own. The page holds sealed-stage results, so share it only with
people and never paste its numbers into the swarm.

## 9. Steering it as a human

* **Suggest an idea**: drop `workspace/human_suggestions/my_idea.md`. Moderators see
  it every cycle and must respond in the selection document; a rotating third of the
  proposers see it.
* **Force an idea into the next cycle**: name the file `PRIORITY_my_idea.md`. It is
  turned into a full specification, reviewed, implemented and evaluated outside the
  10-idea quota. If the model declines it or gives no usable specification, the
  orchestrator's log says so and it is tried again the next cycle; rewording the note
  may help.
* **Give the agents more statistics of their residuals.** Every development-data report
  has a section "Residual diagnostics": tables computed by the harness from the
  un-injected run that show the structure of the corrected RVs without the RVs themselves.
  Built in: distribution shape (skewness, kurtosis, outliers, autocorrelation);
  correlation with the barycentric correction, solar zenith angle and airmass, hour angle,
  water vapour, FWHM, bisector, Ca II H&K, H-alpha and the blue-minus-red RV difference of
  all orders and of the comb-calibrated ones; the RMS and these correlations, and the one
  with the S/N, after each calendar year's mean is subtracted, and the RMS after the mean
  of each calibration period is; the structure function, from pairs on the same day
  upwards, day by day up to 8 days; the correlation of RV changes with changes of the
  indicators, the airmass, the water vapour and the drift for pairs 0.5 to 5 days apart;
  the dependence on airmass within a day; the correlation with the best algorithm of each
  other family, the baselines (`evaluate.best_others`, from their stored runs without
  planets) and the plain mean of the comb-calibrated orders; mean and RMS per season; RMS
  per year, next to the yearly means of Ca II H&K and FWHM, and per calibration period.
  Each statistic is shown next to the same one for the pipeline RVs. **Not shown, by
  decision of 2026-12-23 to 26, because it would help an algorithm to suppress signals
  instead of explaining them:** the yearly mean RVs and any fit of the slow drift; the
  periods and amplitudes left in the corrected RVs; the S/N over the years; how the hidden
  planets changed inputs or metrics; the distortion in cm/s. The tables of remaining
  periods were also cut from the older reports on 2026-12-26; the originals are in
  `state/archive/before_2026-12-26/`. Each diagnostic is one small Python file in
  `harness/residual_diagnostics/`. To add one, copy `_template.py`
  there to a new name, fill in `TITLE`, `ABOUT` and `compute(ep)`, and run
  `bin/py.sh -m harness.residual_diagnostics check`: it runs every diagnostic on the
  synthetic Sun and prints the section exactly as the agents will see it, or the error.
  Commit it; each swarm picks it up with `git pull`. The harness enforces the rules:
  tables only, at most `residual_diagnostics.max_numbers` (60) numbers per diagnostic,
  rounded to 3 significant digits, and nothing in sealed reports (for sealed runs the
  tables go to `state/sealed_diagnostics/`, for you). A failing diagnostic is reported as
  not available and the evaluation goes on. Switch one off with
  `residual_diagnostics.disabled` in `config/harness.yaml`. The agents' own requests for
  diagnostics collect in `workspace/diagnostic_requests/`.
* **What an algorithm prints and records about itself** reaches the agents only in
  reduced form on real data (`algorithm_outputs` in `config/harness.yaml`,
  `harness/sanitize.py`): in screen and full reports, every digit of its log and error
  messages is shown as `#` (except `ctx.log` time stamps and traceback line numbers),
  at most 20 `ctx.metric` values are shown, rounded to 3 significant digits, and
  `ctx.diagnostic` arrays appear as summaries (arrays of at most 16 values in full).
  Sealed reports show only the masked error. So an algorithm cannot show the agents
  per-epoch values of the real data; the most a deliberately leaky algorithm could pass
  out is about a hundred rounded numbers per evaluation. You see everything: full logs of
  every run, the metrics and the arrays are in `state/algorithm_outputs/<id>/<stage>_NN/`.
  The implementers' local test shows everything to them, on synthetic data or your
  test spectra. That is why the test spectra are never evaluation spectra. Section 4.0
  says what test spectra from the same period still allow.
* **Add a package the agents asked for**: read `workspace/environment_requests/PENDING.md`.
  A proposal lists what it needs under `requires:`; if selected, it waits there instead
  of being implemented. Install the package in the cluster environment, in the sandbox
  container, and on the orchestrator host (the implementer's toy self-test runs there),
  then add its **import name** to `audit.allowed_imports` in `config/harness.yaml`. The
  waiting specification is implemented in the next cycle. If the agent wrote a pip name
  that differs from the import name (`PyWavelets` vs `pywt`), adding that name to the
  list as well releases it. Keep file-reading modules out (`astropy.io`, `scipy.io`,
  `pandas.io` are in `forbidden_submodules`): algorithms get all data through the
  harness, which is what keeps the planet injection blind.
* **Other languages**: Python is the preferred language and the agents are told to
  leave it only for a significant speed gain. Algorithms may then carry C, C++, Fortran or Julia sources in
  `native/`, compiled inside each run by `ctx.native_library()` (or loaded through
  `juliacall`). `audit.native.languages` lists what is enabled; keep only languages
  whose toolchain exists in all three places above (`cc`, `c++`, `gfortran`, `julia` +
  `juliacall`), and make sure the per-run work directory is not mounted `noexec`.
  Native code cannot be audited statically: the audit only screens the sources for
  obvious file, process and network calls, so the container wrapper (section 10) is the
  real barrier. Only the C route has been tested (no Fortran or Julia here).
* **Tell the agents something about the data**: edit
  `workspace/docs/DATA_DESCRIPTION.md`. Every agent reads it every cycle.
* **Change the panel**: edit `proposer_slots` (add, remove, re-role) in
  `config/swarm.yaml`, or in `config/local_swarm.yaml` once that file has one (after a
  move between swarms, section 3.6). A slot's history and notebook follow its `id`.
* **Narrow a swarm to one kind of method, or move work to another swarm**: section 3.6.
* **Change how long proposals are debated**: `cycle.debate_rounds`. Each round, the three
  skeptics review the current draft (from round 2 on they see their own previous review and
  the proposer's response, and are told to raise only unresolved or new points), then the
  proposer revises. A proposal leaves the debate early when all three reviewers answer
  `VERDICT: SETTLED`. `workspace/proposals/cNNN/DEBATE_SUMMARY.md` shows, per round, how
  many reviewer verdicts were still open and what share of the text changed; when the late
  rounds show few open verdicts and a few percent of change, lower the number. The file
  is read at the start of each cycle, so a change applies from the next cycle without
  restarting the loop. Each round
  costs roughly one extra critique + revise pass and, with batches on, two more batch waits.
* **Change pace or spend**: `cycle.select_per_cycle`, `cycle.wait_for_results`,
  `cycle.min_days_between_cycles`,
  `budget.*`.
* **Re-draw the hidden planets**: bump `injection.epoch` in `config/harness.yaml`, then
  re-queue the baselines (`bin/py.sh -m harness.promote enqueue --alg baseline_pipeline`,
  ...). Do this if you ever suspect the injections have been learned.
* **Re-run an algorithm**: `bin/py.sh -m harness.promote enqueue --alg <id> --stage full`.
* **Pause** between cycles: `touch state/pause_swarm`; `rm state/pause_swarm` to go on
  (section 6.5).
* **Stop**: kill the loop. Nothing is lost.

## 10. How the evaluation resists reward hacking

The agents are asked to push one number down for six months. These are the
protections, roughly in order of importance:

1. **Blind injection at the spectrum level.** Before an algorithm sees anything, the
   harness adds hidden planets by scaling every wavelength solution by `1 + v/c`,
   shifting every CCF profile by `v`, and adding `v` to every pipeline RV. This is
   consistent across every data product, so the planets are indistinguishable from real
   ones. Verified: a 50 m/s injection moves the measured line positions by 50.00 m/s, and a
   0.9 m/s planet is recovered from the CCFs to 0.01 mm/s.
   Until 2026-12-23 the planets could be read off the data in two ways. In the 36 orders
   without a CCF, whose RV the DRP gives as exactly 0.0, the planets' velocity stood alone.
   These orders are now NaN. And the planets shifted the CCF velocity axis, which is the
   same for all spectra, instead of the profiles, so code that used the CCF samples without
   the axis never met them. `tests/algs/empty_orders_cheat` and `ccf_axis_cheat` got a
   perfect score on the old harness. Everything was evaluated again (old results:
   `state/archive/leak_fix_2026-12-23/`). Nine of 32 algorithms changed: `c005_P06` lost its
   result (RMS 2.00 -> 2.69 m/s), and the others moved by at most 0.13 m/s in RMS or 0.13 in
   transfer. It looks accidental: `c005_P06`, `P07` and `P24` take every order with a
   positive weight. `baseline_ccf_acf_pca` keeps 0.73 of a planet instead of 0.82 and now
   fails the gate at `full`. The leading `c002_P09` did not change.
2. **Differential transfer measurement.** The algorithm is run on un-injected and
   injected copies in separate processes. `transfer` is fitted on the *difference* of
   the outputs, so it is measured to about a percent even for 10 cm/s planets. A
   method that reduces scatter by absorbing signal scores no better
   (`effective RMS = RMS / min transfer`) and fails the gate outside [0.8, 1.2].
   **The runs cannot talk to each other.** Each process has its own private directory
   with a random name (its view of the data, its scratch files), deleted when it ends;
   the harness also removes anything else left in the evaluation's work directory, and
   under the container a process sees only its own directory. Otherwise an algorithm
   could leave the un-injected run's pipeline RVs in a file and read them in an injected
   run: the difference IS the hidden planets, which it could take out before an
   aggressive correction and put back afterwards. Up to commit b5367e0 (2026-11-18) all
   runs of an evaluation shared one work directory (mounted whole by the container), and
   `tests/algs/crossrun_cheat` passes the gate on that version with fake perfect
   transfer; it fails now. None of the trial's algorithms touched another run's files
   (checked). `canary_crossrun` checks the container on the cluster.
3. **Five contiguous period bands, 2-400 days, random periods and phases.** A filter
   in time or frequency cannot avoid them.

   Signals slower than 400 days are not tested. So, since 2026-12-24, **no algorithm may
   subtract a function of time from the RVs** (rule in
   `workspace/docs/ALGORITHM_INTERFACE.md`, section 5, with what stays allowed):
   detrending removes real long-period planets. The skeptics and the code reviewer check
   it; nothing automatic does. The occasion was `c007_P23` (best sealed result, 1.28),
   which subtracts a cubic trend and whose specification gives up signals longer than
   about 600 days.

   The only exception, since 2026-12-26: a fixed offset at the two calibration changes that
   the headers document (summer 2022 and winter 2024/25; `workspace/docs/DATA_DESCRIPTION.md`),
   its size measured in differences between orders, not fitted to the RVs. The report on
   these changes, for humans, is in `../reports/2026-12-26_order_jumps/`.

   Measured afterwards on the development spectra, it does keep them: signals of 800,
   1500 and 3000 days and a straight line came through completely, because it estimates
   its coefficients outside a protected band that covers such signals in this sampling.
   Its lower RMS comes from better gains of the indicators, not from the trend. The
   other 42 results that pass the gate were checked on the same day: only `c004_P05`
   (2.07 m/s, withdrawn since) subtracts a trend and steps; nine more can fit such terms, but none is
   left in their results. Algorithms without any function of time can also lose slow
   signals, because the indicators change slowly too: a plain fit of Ca II H&K, FWHM and
   bisector keeps 68 to 83 % of a 1500-day signal, `c002_P09` 35 to 66 %.
4. **Fixed binning and weights.** Daily bins and pipeline photon weights; the
   algorithm's own error bars are never used. At most 5 % of outputs may be missing.
5. **Sealed data.** 30 % of the days, in random blocks of 60 days (about two solar
   rotations) spread over the whole time span, are scored only in `sealed` runs. Blocks,
   not single days: activity on neighbouring days is correlated, so a sealed day next to a
   development day would not really be unseen. Spread over all years, so that planets of
   up to 400 days are scored over several cycles and every activity level is in both
   parts. Planet periods are capped by the span of the days scored. At most 12
   per month, 4 per family, chosen by a numerical rule. Sealed reports contain
   harness-computed numbers only -- no algorithm logs or diagnostics. Success requires
   passing on sealed data.
6. **No agent input to running or scoring.** Tickets, promotion, resources (clipped to
   caps), injection seeds and scoring are code in `harness/`, driven by a bash script.
   Agent file tools cannot read or write outside `workspace/`; results directories are
   written by the harness, and each evaluation snapshots and hashes the code it ran.
7. **Static audit of algorithm code** before every run: import allow-list, no file,
   network, process or introspection access, no absolute paths. The injection is held
   in closures, the per-run shift file is deleted before algorithm code is imported,
   and diagnostics are published only from the un-injected run (differencing two
   published runs would otherwise reveal the planets), and only in reduced form
   (section 9).
8. **Canaries.** Four deliberate cheaters are evaluated with the baselines. If one
   ever passes the gate, the harness is broken: stop and fix it.
9. **Independent code review** for fidelity and integrity before anything is queued, and a
   separate numerical review.

### 10.1 Saving CPU time on the cluster

* **Pre-check before injection** (`precheck` in `config/harness.yaml`). At the screen
  stage the un-injected run is scored first. If the RMS per epoch of the corrected RVs is
  not below 0.95 times that of the pipeline RVs (CCFRVMOD), the injected run is skipped
  and the result is a gate failure with `injection_skipped: true`. For such an algorithm
  this halves the CPU time of the screen evaluation. The threshold equals
  `promotion.screen_to_full_max_ratio` on purpose: the effective RMS is never smaller
  than the plain RMS, so nothing that is skipped could have been promoted. The rule is
  fixed code and uses only the un-injected data, so it tells an agent nothing about the
  hidden planets. Baselines and canaries always get their injections. What is lost: the
  planet transfer of methods that do not reduce the scatter is no longer measured.
  `stages: []` switches the pre-check off.
* **Run order.** The un-injected run now always goes first, on all granted cores;
  injected runs follow (concurrently when the algorithm sets `parallel_runs: true`).
* **Performance engineer** before queueing (section 7), who also trims the resource request.
* **CPU accounting.** Each report and `metrics.json` gives `cpu_core_hours` and
  `cpu_utilisation` (CPU time used / cores reserved x wall time). Low utilisation across
  many algorithms means the requests are too large: lower `resources.default` or
  `resources.max_cpus` in `config/harness.yaml`.
* The caps per evaluation (since 2026-12-18): 20 CPUs, 80 GB, one GPU; 8 / 16 / 24 hours per
  stage. An `algorithm.yaml` without a request gets 8 CPUs, 32 GB and 4 hours.
* Re-use of identical computations: section 10.2.

### 10.2 Re-using identical computations

Two stores in `state/`, written and read by the harness only (`harness/cache.py`,
`caching` in `config/harness.yaml`):

* **The un-injected run is not repeated at the full stage.** Screen and full use the
  same development data, and the un-injected run depends only on the code, the data, the
  seed and the harness. A full evaluation of unchanged code therefore takes the
  un-injected run of the screen evaluation from `state/run_cache/` and runs only its two
  injected runs: a third of every full evaluation saved. The report says so, and every
  run of an evaluation is given the same `ctx.time_budget_s`, so that the injected runs
  are comparable with the stored one. Any change to the code, the data, the container
  command or the harness's data API makes the stored run invalid.
* **Preliminary reduction steps** (interface section 2a). A proposal can declare
  `reduction: new` (an expensive first step that depends on the data alone, for example
  line-by-line RVs, specified in its section 3a) or `reduction: reuse <id>` (that
  algorithm's step, unchanged). The implementer puts a new step into
  `workspace/algorithms/<id>/reduction/reduce.py`; for `reuse`, the orchestrator copies the
  original's `reduction/` in and makes it read-only for the implementer, so the code stays
  byte-identical and nobody has to guess whether to recompute. The harness runs the step
  in its own process before the algorithm and stores its products for the run WITHOUT
  hidden planets in `state/reduction_cache/`, keyed by the reduction code, the data set,
  the seed, the container command and the harness's data API. Every later algorithm with
  the same `reduction/`, in any cycle, takes them from there for its un-injected run.
  This saves most of the CPU time of a pre-check that fails, and about half of a screen
  evaluation when the step dominates. Runs with hidden planets always compute the step
  themselves: every algorithm gets its own planets, so their products could never be
  reused, and computing the planets into a cached product instead would stop testing
  whether the step itself absorbs them. Proposers see the available steps, with their
  measured CPU time, in `workspace/registry/REDUCTIONS.md` (during the independent
  opening cycles only their own). A declared reuse of a step that does not exist is not
  selected, with the reason in `SELECTION.md`; a reused step brings its original's `uses`
  into the scope check.
* **Size and clean-up.** `bin/py.sh -m harness.cache stats` lists the stored products and
  runs; least recently used products are deleted above `reduction_cache.max_gb` (200 GB);
  `bin/py.sh -m harness.cache clear` empties both stores (nothing is lost but CPU time).
  The products can be large (line-by-line RVs of a few hundred spectra: hundreds of MB),
  so point `$RVSWARM_REDUCTION_CACHE` at a large file system if `state/` is on a small
  one. A product that disappears (scratch purge) or fails its checksum is recomputed.
  After you rebuild the container image at the same path, bump `caching.epoch`.
* **Moving to another swarm**: section 3.6. If two swarms ever share one data set, they
  may share one reduction cache directory: entries are keyed by the data.

### 10.3 The container

**The container is not optional.** An independent adversarial review of this harness
confirmed that the static audit can be bypassed by determined code (for example through
runtime attribute lookup), after which a process running as your Unix user could read
`secrets/harness_secret.key` or `state/truth/`, reconstruct the hidden planets and pass
the gate without doing any real separation. The review found the scoring itself sound
against output-only tricks. So the audit is a guard-rail against drift, and the real
boundary is the container: `harness.evaluate` refuses real-data stages unless
`RVSWARM_SANDBOX_CMD` is set, and every result records `sandboxed: true/false`.

The wrapper must give the algorithm process: the `harness/` package (read-only), its
code snapshot (read-only), its own run directory `$RVSWARM_RUN_WORK` (writable; one per
process, never the directory above it), the store and the L2 data of its own run
(read-only), the Python environment, a GPU if requested -- and nothing else: no
`secrets/`, no `state/`, no `workspace/`, no home directory, no network.

**The image.** Roar cannot build container images (that needs root), but it can pull them.
`bin/pull_sandbox_image.sh` pulls the official Docker image `gcc:13.5.0-bookworm` (Debian 12
with GCC 13.5 for C, C++ and Fortran, which algorithms may compile: interface section 5a) to
`/storage/work/$USER/rvswarm_images/gcc_13.5.0-bookworm.sif`. Run it on a compute node with
`srun`, as in section 5: packing the image into one file takes more memory than a login node
allows a user, and there `mksquashfs` is killed (`exit status 137`). Nothing is installed in the image: the
swarm's conda environment is mounted into the container read-only at its own path, so the
packages are those of `requirements-cluster.txt` installed there, and its Python runs on the
image's system libraries (glibc 2.36, newer than Roar's: the direction that works). Libraries
named in `ctx.native_library` flags (`-llapack`, `-lfftw3`, `-lgsl`) are not in the image.

**The command.** `config/cluster.env` builds `RVSWARM_SANDBOX_CMD` from the image wherever the
image and `apptainer` exist, again inside every job:

```bash
apptainer exec --containall --no-mount bind-paths --net --network none \
  --workdir $RVSWARM_RUN_WORK --env PYTHONPATH=$PYTHONPATH \
  --env OMP_NUM_THREADS=$OMP_NUM_THREADS --env MKL_NUM_THREADS=... --env OPENBLAS_NUM_THREADS=... \
  --bind $RVSWARM_HARNESS_DIR:$RVSWARM_HARNESS_DIR:ro --bind $RVSWARM_RUN_SNAP:$RVSWARM_RUN_SNAP:ro \
  --bind $RVSWARM_RUN_WORK:$RVSWARM_RUN_WORK \
  --bind <conda environment>:<same>:ro \
  --bind $RVSWARM_RUN_STORE:$RVSWARM_RUN_STORE:ro --bind $RVSWARM_RUN_L2:$RVSWARM_RUN_L2:ro \
  <image>
```

* `--containall`: its own file systems, process ids and environment. Nothing of the job's
  environment (paths, `RVSWARM_*`, any key) reaches the algorithm; the `--env` options pass
  the few variables it needs.
* `--no-mount bind-paths`: none of the site's default mounts. On Roar these include your
  home, work, group and scratch directories, which would expose the repository with
  `secrets/` and `state/`.
* `--workdir`: `/tmp` and `$HOME` inside the container lie in the run's own directory and
  are deleted with it (caches of numba, jax or torch work).
* `--net --network none`: no network. If your site refuses this to unprivileged users,
  `bin/check_cluster.sh` cannot start the container and says so; then set
  `RVSWARM_SANDBOX_NET=""` in `config/local.env` and rely on the compute nodes' own policy.
* A job with a GPU adds `--nv` and its `CUDA_VISIBLE_DEVICES`.
* `$RVSWARM_RUN_STORE`, `$RVSWARM_RUN_L2`: the store and the L2 directory of the data the
  process works on. In an evaluation these are the curated set, and in the implementers'
  self-test the test spectra (section 4.0). A run on the synthetic Sun gets two empty
  directories in its run directory. So an evaluation never sees the test spectra, and a
  self-test never sees the evaluation data.
* The harness fills in the `$` names for every process. With `RVSWARM_SANDBOX_IMAGE=""` you
  can instead set a command of your own as `RVSWARM_SANDBOX_CMD` in `config/local.env`.

`bin/check_cluster.sh` (section 4.2) starts a process exactly this way and checks what it can
and cannot see; `canary_crossrun` (section 5) checks that two runs cannot pass files to each
other. If you replace the image at the same path, bump `caching.epoch` (section 10.2) and run
the check again.

Further protections: hidden planets are drawn separately for every algorithm and code
version, so one evaluation's truth is useless for another; and the per-run shift file
is deleted before algorithm code loads.

Other limits: the sealed set is rationed, not infinite -- after many months of sealed
queries its value erodes; and the ten-centimetre criterion is evaluated on the Sun only.

## 11. Cost control

### 11.1 Mechanisms

* Every API response is priced into `state/ledger.jsonl` using the table in
  `config/swarm.yaml` (`pricing:`, checked against the published prices on 2026-11-21;
  a model missing from the table is counted at the dearest listed rates).
  Web searches by the librarian are included. `bin/swarm.sh costs` prints tokens and
  spending per kind of call and per unit of work, the all-in cost of each implemented
  algorithm, and the totals; `--ledger FILE` reads another ledger, for example an
  archived trial's.
* Three hard limits per swarm: `budget.usd_per_cycle`, `usd_per_month`, `usd_total`. At
  the monthly limit the swarm pauses until the next calendar month; at the others it
  stops cleanly and can be resumed after you raise the limit. A limit is checked before
  each call or batch, so work in flight can overshoot by a few dollars. If the API refuses
  a request because the account has no credit left, the swarm stops the same way and
  resumes when re-run after credit is added. On resume a phase's batch is picked up where
  it was, and an implementation continues from its last completed step: a first version,
  review round, repair round or optimisation pass cut off by the stop is done again, the
  steps before it are not. A cut-off first version or repair is redone by an implementer
  who is told that files from the stopped attempt are already there.
* The ledger is a local estimate. The Console usage page is authoritative.
* Single-shot phases (propose, critique, revise, moderate, post-mortem, seminar) go
  through the Message Batches API at half price when `api.use_batches: true`. Batches
  usually finish within an hour but may take up to a day; set it to `false` for faster,
  full-price cycles. The classification is sent directly (`api.live_roles`) since
  2026-12-25: its batches had taken 2 and 5 hours in cycles 8 and 9, to save about 1 USD.
* With `api.batch_reviews: true` as well, the reviews of each implementation (code reviewer
  and numerical analyst together, then the performance engineer) and of the code library
  go through it too, each round as its own small batch: about 5 USD less per
  implementation, at the price of the batch's wait (minutes in trial 2's debate batches)
  in every review round. The implementer's own turns stay live: each needs the previous
  turn's tool results, and cache hits inside batches are not guaranteed.
* A reply cut off at its role's `max_tokens` is paid for and asked for once more at the
  models' maximum of 128 000 tokens; the limits are set above the longest replies seen. A
  reply that breaks its JSON schema (`schema_enforcement_failed`, from Opus 5.6 and Sonnet
  5.6) is not used either and is asked for again.
* The shared project documents are sent as a cached system prompt. Tool-using agents
  (implementers, toolsmith, librarian) use the 1-hour cache (`api.agent_cache_ttl`).
* Implementation is the expensive phase. The optimisation pass runs only when the
  performance engineer's estimate reaches `cycle.optimise_min_core_hours`. To spend less:
  lower `select_per_cycle`, `implement_max_turns` or `implement_fix_rounds`, or switch off
  `numerics_review` or `performance_review`.

### 11.2 What the trials measured

**First trial (2026-11-15).** One reduced cycle (4 proposers, 2 debate rounds, 4 implementations, 2 literature
topics; `config/trial.yaml`) cost an estimated 147.68 USD and took 6 h 32 min. Its files
are kept in `trials/trial1_2026-11-15/`, and `COSTS.txt` there is the output of
`bin/swarm.sh costs` for it.

| kind of call | units | output tokens | cost (USD) | per unit, as run | per unit, waste removed |
|---|---|---|---|---|---|
| literature build | 2 topics, 150 searches | 129k | 14.82 | 7.4 per topic | 7.4 |
| proposal | 4 | 410k | 16.62 | 4.15 | 0.92 |
| reference reproduction spec | 1 | 26k | 1.64 | 1.64 | 1.64 |
| critique | 30 | 102k | 3.46 | 0.12 | 0.12 |
| revision | 7 | 423k | 14.53 | 2.90 (round 1), 0.50 (round 2) | 0.65 |
| moderator | 2 | 13k | 0.69 | 0.35 | 0.35 (grows with the number of proposals) |
| implementation | 4 (148 turns) | 586k | 86.18 | 21.5 | 8 |
| code review | 4 | 142k | 9.67 | 2.4 | 1.4 |
| classification, digest | 6 | 3k | 0.06 | 0.01 | 0.01 |

About half of the spending was waste, from two causes that are now fixed:

* **Truncated replies (about 20 USD).** Proposals, revisions and reviews hit their output
  limits and were repeated. The limits were raised.
* **Cache expiry during self-tests (about 54 USD).** No test frames were configured, so
  the implementers' self-test used the synthetic Sun and ran for up to 13 minutes; the
  5-minute cache expired 38 times and the whole transcript was written again each time.
  Tool-using agents now use the 1-hour cache, so waiting for a self-test no longer costs
  extra tokens; real test spectra (section 4.0) make the wait shorter and the work on the
  orchestrator host lighter.

In the debate no proposal settled in round 1 and 3 of 5 settled in round 2.

**Second trial (2026-11-21 to 2026-12-02).** One reduced cycle with 10 proposers, 2 debate
rounds and 5 implementations at full settings, one at a time (`config/trial2.yaml`), cost an
estimated 204.32 USD: 180.33 until its cap stopped it, then 23.99 to finish.
`bin/swarm.sh costs` prints its tables (cycle 1).

The orchestrator worked for 16 h 20 min:

| step | time |
|---|---|
| proposals | 10 min |
| debate (four batches) | 25 min |
| five implementations, one at a time | 14 h 25 min (about 8.5 h of it waiting for local work, mostly self-tests on the synthetic Sun) |
| library run | 69 min |

| kind of call | units | output tokens | cost (USD) | per unit, as run | per unit, settings since |
|---|---|---|---|---|---|
| proposal | 10 | 431k | 11.67 | 1.17 | 1.17 |
| critique | 60 | 239k | 7.89 | 0.13 | 0.13 |
| revision | 17 | 624k | 14.69 | 1.10 (round 1), 0.52 (round 2) | the same |
| moderator | 2 | 12k | 1.26 | 0.63 | 0.63 (grows with the number of proposals) |
| implementation, all-in | 5 | 2.2M | 144.90 | 28.98 (11.57 to 41.52) | 16.83 (7.62 to 24.34) |
| library run (toolsmith and its reviews) | 1 | 598k | 23.78 | 23.78 (two repair rounds, no release) | 11, plus 6.5 per repair round |
| classification, digest | 11 | 4k | 0.12 | 0.01 | 0.01 |

* **Implementations.** Of the 144.90 USD:

  | part | USD | share |
  |---|---|---|
  | first versions | 60.65 | 42 % |
  | numerical analyst | 26.26 | 18 % |
  | numerical analyst's replies cut off at its old output limit | 20.96 | 14 % |
  | code reviewer | 16.59 | 11 % |
  | repairs | 13.62 | 9 % |
  | performance consults | 4.82 | 3 % |
  | optimisation passes | 2.02 | 1 % |

  The last column of the first table prices the same calls under the settings changed since:
  - output limits above the longest replies, so no reply is cut off;
  - reviews and the consult through the Batches API, at half price;
  - the consult on Opus 5.5;
  - no optimisation pass below 4 core-hours. None of the five reached that threshold (the
    highest estimate was 1 core-hour), so neither the passes nor the re-reviews and repairs
    after them would have run.

  The implementer's own turns are 13.92 of the 16.83 USD.
* **Debate.** No proposal settled in round 1 and 3 of 10 settled in round 2. A revision in
  round 2 cost half as much as one in round 1.

### 11.3 Cost of one cycle at full scale

Cycle 5 (2026-12-23) was the first at full scale: 24 proposers, up to 5 debate rounds and 12
implementations, and the first with implementers on Opus 5.6. It cost 165.80 USD.

    cost of a cycle  =  4.2 USD x proposals  +  4.4 USD x implementations  +  overheads

* **4.2 USD per proposal**, measured on 24: the proposal itself 1.58, its critiques 1.12, its
  revisions 1.45. All 24 had settled by round 4. Proposals that settle later cost more, up to
  about 6.5.
* **4.4 USD per implementation**, measured on 12: implementer 2.61, code reviewer 0.66,
  numerical analyst 0.97, performance engineer 0.18.
  - All 12 passed their first review. A repair round adds the repair and a second review
    (1.6).
  - In cycle 4, with implementers on Fable 5.2, it was 13.15 (implementer 10.69). Opus 5.6
    costs half as much per token and wrote 54 000 output tokens per implementation instead of
    141 000, in 10 calls instead of 27.
* **Overheads, about 30 USD** (13 in cycle 5):

  | item | cost (USD) |
  |---|---|
  | library run | 18 to 24 in cycles 1 to 4 (section 7.1); 6 in cycle 5, which only finished the version set aside in cycle 4 |
  | post-mortems, one per finished evaluation, at most 16 | 0.4 each |
  | moderators | 3 |
  | seminars | 1.5 |
  | literature refresh, every sixth cycle | about 60, so 10 per cycle on average (turned off in this swarm) |

  Classification and the digest cost cents. Cross-pollination is one call every third cycle.

| | proposals | implementations | expected cost (USD) |
|---|---|---|---|
| a normal cycle | 24 | 12 | about 180 (range 150 to 260) |
| cycle 6 (adds six reproductions as requests), or cycle 1 of a new swarm | 30 | 18 | about 235 (range 200 to 340) |

Later cycles carry more history in each prompt, so expect the cost per cycle to drift
upwards over the run. The upper ends of the ranges allow for that.

### 11.4 Budget for six months

The budget is 200 000 USD for three swarms over six months.

The number of cycles is set by time, not by money. The orchestrator part of cycle 5 took 2 h
57 min: post-mortems and seminars 13 min, proposals 10, debate and selection 25, twelve
implementations, two at a time, 1 h 55 min, and the library 13 min. The watcher submits every
implementation as soon as it is ready, so most evaluations finish during the cycle. With the
last ones and the 45 minutes of `settle_minutes`, a cycle that runs non-stop takes between 4
and 5 hours. The table assumes one cycle every one to two days instead, which leaves time to
read the results: 90 to 180 cycles in six months.

| per swarm | cycles in 6 months | cost per cycle (USD) | six months (USD) |
|---|---|---|---|
| slow, cheap | 90 | 150 | 13 500 |
| expected | 120 | 180 | 21 600 |
| fast, expensive | 180 | 260 | 46 800 |

| three swarms | six months (USD) |
|---|---|
| slow, cheap | 40 500 |
| expected | about 65 000 |
| upper bound enforced by the limits | 198 000 |

So the expected spending is about a third of the budget. The limits in
`config/swarm.yaml` (66 000 USD in total and 11 000 USD per month for each swarm)
guarantee that the three ledgers together cannot pass 198 000 USD. The remaining 2 000
USD covers overshoot of work in flight and the difference between the ledger and the
invoice.

What to do with these numbers:

* **Every few cycles**, run `bin/swarm.sh costs` and compare with section 11.3. Its numbers come
  from one cycle. Repair rounds, longer histories and library runs on 12 new algorithms will
  move them.
* **If spending runs ahead** (more than 11 000 USD per swarm per month), the monthly
  limit pauses the swarm. Lower `select_per_cycle` or `implement_fix_rounds`, or switch
  off `performance_review`, rather than waiting for the month to end.
* **If spending runs well below** the budget after two months, the spare money is best
  used on `implement_fix_rounds`, on `select_per_cycle`, or on enlarging the curated
  sets (which costs cluster time, not API money) -- not on more proposers.
* **Cluster load** grows with the same numbers: 12 new algorithms per swarm per cycle,
  each up to three evaluation stages of 8 to 24 hours at most. Three swarms can queue
  36 screen jobs per cycle round. Check that your allocation can absorb this before
  raising anything.
* **API rate limits**: a full debate round is one batch of 72 to 90 requests per swarm,
  and each swarm runs 6 implementers in parallel (18 in total). Check the organisation's
  limits in the Console before starting all three.

## 12. Troubleshooting

| symptom | cause / action |
|---|---|
| `STOPPED: usd_per_cycle reached` | raise the limit in the file the message names (the last one in use: the overlay in `$RVSWARM_SWARM_OVERLAY`, else `config/local_swarm.yaml` if there is one, else `config/swarm.yaml`), re-run; the cycle resumes |
| a self-test, the orchestrator or the watcher is killed (`Killed`, exit 137, signal 9) | the node's memory limit for your account. Lower `api.max_concurrency` in `config/local_swarm.yaml` (section 4.0) |
| `STOPPED: the API rejected the credentials` | key missing/expired or account limit reached; fix and re-run |
| a phase hangs for hours | a batch is still processing; `state/batches/` holds its id. Kill and re-run any time, set `use_batches: false`, or add only this kind of call to `api.live_roles` |
| literature phase fails with a 400 | web tools not enabled for the organisation; the code falls back to memory-only cards. Or set `literature.web: false` |
| ticket stuck in `state/eval_submitted/` | the SLURM job died without reporting. After job time + 3 days it is closed automatically as `job_lost`; to retry sooner, move the file back to `state/eval_queue/` |
| result `status: audit_failed` | the report lists the offending lines; the proposer sees it in the post-mortem phase |
| result `status: run_failed` | traceback is in the report (digits masked); full log of every run in `state/algorithm_outputs/<id>/<stage>_NN/`; SLURM log in `state/slurm_logs/` |
| report says `preliminary reduction step ... FAILED` | the algorithm's `reduction/reduce.py` crashed or returned something other than numeric arrays; the traceback is in the report, the full log in `state/algorithm_outputs/` |
| `state/reduction_cache/` grows large | `bin/py.sh -m harness.cache stats`; lower `caching.reduction_cache.max_gb`, or move it with `$RVSWARM_REDUCTION_CACHE` (section 10.2) |
| you want an algorithm's full log, metrics or arrays | `state/algorithm_outputs/<id>/<stage>_NN/` (the agents see them only in reduced form) |
| `Another orchestrator process is working on this swarm` | a `loop`, `run` or `move` is running in this swarm (its pid is in `state/orchestrator.lock`): stop it first. The lock is released when the process ends, so a leftover file is harmless |
| `move` refuses: `in the middle of cycle N` | let the cycle finish (`bin/swarm.sh run`), then move |
| result has `injection_skipped: true` | the pre-check found no reduction of the pipeline scatter, so no planets were injected (section 10.1). Not an error |
| many `implementation_failed` | read `workspace/algorithms/<id>/REVIEW.md`; specs may be too ambitious for the turn limit -- raise `implement_max_turns` |
| algorithm needs a package | add to `audit.allowed_imports`, install on the cluster and orchestrator, document in `ALGORITHM_INTERFACE.md` |
| `Refusing to submit: no container` or `the container image ... is missing`; result `status: no_sandbox` | pull the image (`bin/pull_sandbox_image.sh`, section 10.3), or knowingly set `RVSWARM_ALLOW_UNSANDBOXED=1`. A `no_sandbox` result does not count: re-queue with `bin/py.sh -m harness.promote enqueue --alg <id>` |
| `bin/pull_sandbox_image.sh`: `mksquashfs command failed: exit status 137` | killed for using too much memory on a login node: run it on a compute node with `srun` (section 5, step 3). The layers it downloaded stay in the cache, so the second attempt does not download them again |
| `Refusing to submit: bin/check_cluster.sh has not passed` | run `bin/check_cluster.sh` and fix what it reports. It is needed again after a new image, a new store or a change to the container command (section 4.2) |
| `Refusing to submit: N of the M spectra of the store are missing` | the data directory lost files (Roar's scratch purges files unread for 30 days): copy them back from your other copy (section 4.0) |
| `bin/check_cluster.sh`: `the process did not start or did not finish` | the line quotes apptainer's message. About the network: set `RVSWARM_SANDBOX_NET=""` in `config/local.env`. About a bind path: the conda environment, the store or the data directory is missing on this host |
| `bin/check_cluster.sh`: `CAN SEE ...` | the container shows the algorithm what it must not: an own `RVSWARM_SANDBOX_CMD` lacks `--containall` or `--no-mount bind-paths`, or the site mounts more. Submit nothing until the check passes |
| `sbatch` rejects flags | adjust `RVSWARM_SBATCH_*` in `config/cluster.env` (`RVSWARM_SBATCH_EXTRA` takes any extra flags) |
| want to start over | `bin/swarm.sh archive NAME --reset` keeps everything in `trials/NAME/`, then empties the swarm and runs `init` (section 6.0) |
| `code library release vNNN differs from its MANIFEST.json` | a file of a release was edited. Releases must never change (algorithms pinned to them would silently differ): put the file back (the manifest's hashes say which). Library changes go through the toolsmith |
| log says `toolsmith: no release: the changes did not pass review` | nothing to do: the reviews are in `workspace/codelib/attempts/cNNN/REVIEW.md`. The next library run continues that version from its review, or starts afresh if it was rejected or already continued (section 7.1). `bin/swarm.sh run --only toolsmith` runs it now instead of at the end of the next cycle |
| log says `toolsmith: no release: orchestrator error ...` | the run broke off; its files are in `workspace/codelib/attempts/cNNN/`. The next library run checks and reviews them first (section 7.1) |
| log says `note: ... has N characters; only the first M are passed on to the agents` | a document is longer than its limit in `swarm/cycle.py` (`read(..., M)`), so its readers miss the end. Raise the limit there if it happens often, and restart the loop |
| log says `session ended after N turns: its conversation has reached ...` | nothing to do: an agent's conversation was nearly full (`api.context_tokens`), and the work goes on with the files it wrote. If it happens often to the toolsmith, lower `codelib.max_algorithms` |
| the toolsmith costs more than it saves | set `codelib.enabled: false`; algorithms already pinned keep their copies, new ones are implemented without the library |
| `Configuration problem; nothing was run:` | each line names a file and a setting: a key in `config/local_swarm.yaml` or the overlay in `$RVSWARM_SWARM_OVERLAY` that `config/swarm.yaml` does not have (usually misspelt; the message suggests the nearest one), a value of the wrong kind, a key written twice, or a role, model tier or price that does not fit. Fix the file and run again |

## 13. What has and has not been tested

Tested with the live API: the first trial (2026-11-15, section 11.2), one reduced cycle
through every phase that occurs in cycle 1 -- literature with web search, proposals,
classification, two debate rounds, moderation, four implementations with code review,
digest; and the second trial (2026-11-21 to 12-02, sections 6.0 and 11.2), ten proposers and five
implementations at full settings, with repair rounds, the 1-hour cache, the numerical
analyst, the performance engineer and its optimisation passes. Its resume on 2026-12-02
exercised:
- resuming an implementation from its saved progress;
- the performance engineer on Opus 5.5 through the Batches API;
- the optimisation threshold;
- a library run on Opus 5.5, with its checks, its reviews through the Batches API and two
  repair rounds. It ended without a release.

Not yet exercised live: post-mortems, seminars, cross-pollination, the code review and
numerical analysis of an implementation through the Batches API, continuing a set-aside
library version, a library release and its use by implementers.

**Repeatable tests.** `tests/run_all.sh` runs every offline check that is kept in the
repository (about 20 minutes; `--quick` leaves out the two mock cycles): the harness
self-test, the configuration checks, the code library, the spending caps and Batches API
records, the implementation and toolsmith phases with a fake model, how the phases record
their work so that a stop at any moment resumes correctly, the `costs` report and the
digest's facts, the loop (pause file, API outages, the export for the progress page), the
implementers' self-test on real test spectra, two whole mock cycles, and a mock cycle killed
and resumed. `tests/README.md` lists what each covers. Run it before
and after every change to the code. The other items below were checked once, by hand, when
the feature was built. The checks of 2026-11-22 listed there are now in `tests/swarm/`,
except the rehearsal on the real `c001_P03`, which depended on the live state.

Tested here:

* Reading the real NEID L2 sample files; ingest into the store; order mapping; exact
  spectrum-, CCF- and RV-level injection on real spectra.
* The complete harness path on a synthetic Sun with the real array shapes: audit,
  subprocess runs, scoring, reports, promotion, tickets, `submit_eval.sh --local`.
* Honest baselines pass and all three canaries and the forbidden-code example fail.
* The pre-check: an algorithm that returns the pipeline RV gets no injection run at the
  screen stage; baselines still get theirs.
* Isolation of runs: `tests/algs/crossrun_cheat` passes the gate with fake perfect transfer
  on the harness of commit b5367e0 and fails on the current one; the output filter on an
  algorithm that tries to print the data; the reduction cache and the reuse of the
  un-injected run at the full stage (`tests/selftest.sh`, 14 checks).
* Reduction steps through the orchestration with mock replies, three cycles: `new` and
  `reuse` declarations, the copy into the implementer's directory and its refusal to
  write there, the moderation check, `REDUCTIONS.md`, cache hits at the toy, screen and
  full stages, and moving such an algorithm (code copied byte for byte).
* The numerical analyst, the performance engineer, the optimisation pass and the
  restoring of the reviewed code when the optimised code fails review, with mock replies.
* The residual diagnostics on the synthetic Sun (screen, pre-check and sealed reports).
* `bin/swarm.sh timing` and `move` (dry run, `--slot`, `--family`, `--alg`, `--copy`) between
  two swarm copies with mock replies and local evaluations on the synthetic Sun, followed
  by a further mock cycle in each; the lock against two orchestrators; the `scope` rule.
* The whole orchestration (all phases, two consecutive cycles) with mock model replies.
* The curated literature library (80 cards since 2026-12-23): every card indexed, every
  cross-reference resolves, no card is cut off in any knowledge slice. Of the first 57 cards,
  five citations of the newest papers were re-checked on arXiv independently of the agents that
  wrote them. For the 23 cards of 2026-12-23 a script looked up every number in the source
  texts; the few it did not find are the writers' own arithmetic or converted units.
  `tests/swarm/test_config.py` checks that the index and all cards reach the proposers uncut.
* `bin/swarm.sh archive --reset --keep-literature` on a copy of the first trial's files
  (every copied file compared with its original), followed by a mock cycle with
  `config/trial2.yaml`; then on the real files. The new `costs` report on the first
  trial's ledger reproduces the numbers of section 11.2.
* Resuming an implementation from its last completed step after a stop at each step, with
  a fake model, and a mock cycle killed during an implementation and run again.
* The changes of 2026-11-22, with a fake model and mock replies only: the library's checks,
  releases, copying into algorithms and catalog (37 checks); the implementation and
  toolsmith phases (59 checks: resuming after a stop at every step, the threshold and the
  resource request, reviews as one batch per round with the right roles and prices in the
  ledger, pinning to a release across a newer release, the toolsmith's release, repair,
  rejection and resume paths, and the real `c001_P03` resuming with only its consult); two
  full mock cycles in a scratch copy, in which cycle 2's implementations imported release
  v001 and their copies passed the harness audit and ran on the synthetic Sun; and moving
  such an algorithm to another swarm.
* The changes of 2026-12-03, with a fake model only: continuing a set-aside library version
  (also after a stop inside its first repair round, and from a run logged in the old
  format), and not continuing one that was rejected or already continued; `costs` counting
  one library run as one unit; the digest counting the baselines' and canaries' tickets
  apart. On the live swarm, read-only: the next library run would continue
  `codelib/attempts/c001` with cycle 1's five implementations, and `costs` reports trial 2's
  library run as one unit of each role.
* The cluster set-up of 2026-12-18, without apptainer or a real `sbatch` (`tests/cluster_check.sh`,
  15 checks): the container command built from an image, the pre-flight check failing without
  a container and with one that hides nothing, the `sbatch` call of `submit_eval.sh` and its
  refusals, and a job failing when the harness fails. With ten files of `DataSetT1` copied into the development
  container, in a throwaway copy of the repository: the ingest; the pre-flight check's data,
  store, C, C++ and OpenMP builds and data reading; and the twelve queued evaluations
  (baselines, canaries and cycle 1's five algorithms) at the screen stage, without a
  container. All ran without error. The three algorithms with C reduction steps (`c001_P03`,
  `P05`, `P10`) built them and ran them on the real spectra. With 7 development epochs, all
  five then returned the pipeline RVs, as they are written to do below 30 to 40 epochs, and
  the transfer fit needs at least 25 epochs, so no planet transfer was measured. A 50 m/s
  shift moved the pipeline RVs, per-order RVs, CCF velocity grid (the CCF profiles since
  2026-12-23) and wavelength scale of
  these files by exactly 50 m/s.
* The sealed split of 2026-12-19 (`tests/selftest.sh`): whole 60-day blocks holding about 30 %
  of the days, the same for the same seed, spread over the time span; the screen and full stages
  see no sealed day; planet periods capped by the span of the days scored. On `DataSetT1`'s
  336 observing days, read-only, with seed 24: 100 sealed days in 8 blocks spanning 1776 of
  the 1832 days, a median of 24 days from the nearest development day, 18-45 % of each year
  from 2021 to 2025 sealed (seed 1 had sealed all of 2024). `tests/cluster_check.sh` now also
  checks that everything run in its scratch clone writes there: run through
  `tests/run_all.sh`, its evaluation job had written into the real `workspace/results` (an
  empty `no_such_alg`), and its pre-flight check could have removed the real
  `state/cluster_check.ok`.
* The self-test on real test spectra of 2026-12-20 (`tests/toy_check.sh`, 12 checks, on the
  16 sample files of the development container, which are from one day; for the choice of
  spectra the store is split into 8 days of two): one run without injected planets, also
  for an algorithm that asks for parallel runs; nothing scored; the table of spectra cut
  to 40 rows; by default whole days, evenly spread, until there are 10 spectra, or as many
  as `test_spectra` in `algorithm.yaml` asks for; the warning when the output is the
  pipeline RV plus a constant. The scratch clones of the tests now ignore the test spectra named in the
  real swarm's `config/local.env`; before, `tests/run_all.sh` would have passed them on,
  and the mock cycles' self-tests would have stopped for lack of a store. The core limit
  `cycle.selftest_cores` and the new texts for the agents were checked only by the
  offline suite.
* The container shows each run only its own data (2026-12-21). Before, the command built
  by `config/cluster.env` named the curated store and L2 directory. A self-test on the test
  spectra in a container would have found neither its store nor its files. Every
  evaluation could also have been given the test spectra, had they been added the same
  way. Checked offline only: `tests/toy_check.sh` (now 13 checks) runs a self-test in a
  recording stand-in for the container. `tests/cluster_check.sh` (now 17) checks the command
  and that the pre-flight check names the test spectra among what a container must not
  see. On Roar, `bin/check_cluster.sh` passed with apptainer on 2026-12-21: the container
  read the curated store and L2 files and could not see the test spectra or their store.
  A self-test inside the container has not yet run on Roar.
* The progress page (2026-12-21, section 8.1). `swarm/progress.py` exported the trial
  swarm's tables: 27 algorithms, 125 period-band rows, and spending per cycle that matches
  the ledger (204.33 and 145.38 USD). `tests/swarm/test_reports.py` checks it eleven ways:
  outcomes against the promotion thresholds, costs, bands, steered slots and facts, plain
  JSON, no reads of `secrets/` or `state/truth/`, and no writes into `workspace/`. The
  dashboard's own check found overlapping labels in the effective-RMS chart; after the fix
  it passed. On 2026-12-22 cycle 3's evaluations had finished but were not yet in the
  registry, so the export showed them as waiting. It now reads finished runs the way
  `sync_results` does, without writing the registry. The eleventh check covers this, and
  it fails without the fix.
* Full scale (2026-12-23, section 6.0), offline only: cycles 5 and 6 of this swarm on a scratch
  copy of it, with `config/local_swarm.yaml`, the real test spectra and canned model replies.
  Cycle 5 made 24 proposals, debated them for 5 rounds, implemented 12, two at a time, and
  ended with a library release. Cycle 6 did the same with six `PRIORITY_` requests on top: 30
  proposals, 18 implementations. All 30 implementations passed their self-tests and were
  queued. Together with Claude Code the processes needed up to 1.4 GB of memory. The canned
  algorithms are simpler than real ones, which can need more.
* Running for weeks (2026-12-22, section 6.5), offline only, with fake cycles, a fake clock and
  a stand-in for `bin/submit_eval.sh`. `tests/swarm/test_loop.py` (23 checks):
  - the pause file stops the loop before the next cycle, also between cycles, and its removal
    lets it go on; a configuration file broken while it is paused does not end it;
  - outages are waited out, and the limits, an account without credit, a rejected key and
    programming errors still end the loop;
  - the export, and the watcher's heartbeat in the log and in `status`;
  - (2026-12-23) a budget stop and the monthly pause name the configuration file in which
    raising the limit takes effect.

  Other tests:
  - in `test_implement.py`, an outage during a repair or a library run no longer rejects the
    algorithm or ends the run without a release; it resumes;
  - in `test_budget_stop.py`, a request without a connection gives up after 8 tries;
  - in `test_reports.py`, the export writes only when the tables change;
  - in `tests/cluster_check.sh`, `bin/watch_evals.sh --forever` keeps watching and retries a
    failed round.

  Each of these checks fails on the code before the change. Neither the loop nor the watcher
  has yet run this way for real.

Not tested here, because this container has no API key, no `sbatch`, no apptainer and no
complete data set:

* **The container on Roar** (`RVSWARM_SANDBOX_CMD`, section 10.3): the image, the
  apptainer options and the site's mounts. `bin/check_cluster.sh` tests it there, and
  `canary_crossrun` must fail the gate with it.
* **The reduction cache on the cluster's file systems** (sizes, scratch purges, many jobs
  writing at once) and with real line-by-line products.
* **The full-scale configuration with the live API** (24 proposers, 5 debate rounds, 12
  implementations, 70 turns, 4 repair rounds, 1-hour cache). It was run only with canned
  replies. Watch the first full cycle of the first swarm before starting the other two.
* **Three swarms at once**: API rate limits and cluster queue load are unknown.
* **SLURM submission** on your cluster (flags, modules, GPU request syntax).
* **Scoring on real multi-year data.** Section 5 is that test; the baselines and
  canaries must behave as tabulated there.
* **The physical realism of the toy Sun** is deliberately low. It is for plumbing.
