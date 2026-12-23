# Architecture

This page is for anyone who changes the code, a person or a coding agent. It is the map of the code
and the rules the code relies on. How to set up, run and steer a swarm is in
[`RUNBOOK.md`](RUNBOOK.md); the working rules for coding agents are in [`CLAUDE.md`](CLAUDE.md).

## Three parts that meet only through files

| part | runs on | owns | changed by |
|---|---|---|---|
| `harness/`, `bin/submit_*.sh`, `config/harness.yaml` | cluster (SLURM jobs) | the data, the hidden planets, the code audit, scoring, promotion between stages | humans only |
| `swarm/` | orchestrator host | every Claude API call; the cycle of phases; the registry | humans (and coding agents) |
| `workspace/` | (files) | everything the swarm's agents read and write: Markdown and code | agents, the orchestrator; `results/` by the harness only |
| `state/` | (files) | bookkeeping no agent sees: cycle state, spending ledger, tickets, progress files, caches, injection truth | the orchestrator and the harness |

- **Swarm to harness:** an algorithm directory `workspace/algorithms/<id>/` and a ticket in `state/eval_queue/`. The ticket is written by `harness.promote.enqueue`.
- **Harness to swarm:** a result directory `workspace/results/<id>/<stage>_NN/` (`report.md`, `metrics.json`).
- **Two more crossings, on the orchestrator host:**
  - the implementers' self-test runs `harness.evaluate` in the `toy` stage (`tools.run_toy`);
  - `swarm/` imports `harness.config`, `harness.cache`, `harness.audit` and `harness.promote`.
- **Agents never see `harness/`, `state/`, `config/` or this file.** Their file tools (`tools.Toolset`) are confined to the roots inside `workspace/` that each phase grants. Each agent call is stateless: it gets the documents it needs and writes documents back.

## Module map

| module | what it does | start reading at |
|---|---|---|
| `swarm/cycle.py` | the research cycle: the `Cycle` class with one method per phase, the driver (`run`, `loop` = `_loop` with `hold_reason`), `init`, `status`, `costs`, the command line (`main`) and shared helpers (`front_matter`, `pdir`, `spec_text`, `refresh_results`, `swarm_lock`, `load_state`/`save_state`) | `PHASES`, `Cycle.run` |
| `swarm/llm.py` | the only gateway to the API: `call`, `call_many` and `call_set` (Batches API when enabled), `agent` (tool loop). `Ledger` prices every response into `state/ledger.jsonl` and checks the budget before each request | module docstring |
| `swarm/prompts.py` | every prompt, as plain functions returning text. The system prompt carries `workspace/docs/` | `system_prompt` |
| `swarm/settings.py` | reads `config/swarm.yaml` and its overlays; refuses unknown settings | `load_cfg` |
| `swarm/registry.py` | `workspace/registry/registry.json`: families, proposals and their status, family statistics, redirects | `load`, `render` |
| `swarm/tools.py` | `ROOT`, `WORKSPACE`; `Toolset`, the confined file tools; `run_toy` and `toy_fingerprint` | `Toolset._resolve` |
| `swarm/codelib.py`, `codelib_runner.py` | the code library: checks, immutable releases, copying modules into algorithms | module docstring |
| `swarm/transfer.py` | CPU-time ranking; moving proposers or families between swarms | `move`, `import_bundle` |
| `swarm/progress.py` | the tables of the humans' progress page (RUNBOOK 8.1), exported from the registry, results, ledger and harness config; reads nothing secret and writes nothing in `workspace/` | `build`, `outcome` |
| `swarm/trials.py` | `archive`: keep a trial read-only, optionally start again at cycle 1 | module docstring |
| `swarm/mock.py` | canned replies for `RVSWARM_MOCK_LLM=1` | `respond`, `agent` |
| `harness/evaluate.py` | one algorithm at one stage: audit, runs with and without planets, scoring, report | `evaluate` |
| `harness/promote.py` | tickets and the fixed promotion rules | `enqueue`, `advance` |
| `harness/` (others) | `config` (paths), `audit` (static code audit), `runner` (one step in its own process), `dataset`/`backends`/`l2io`/`ingest` (data), `injection`, `score`, `sanitize`, `cache`, `residual_diagnostics/`, `cluster_check` (the pre-flight check: it starts a process the way `evaluate` starts an algorithm, through `evaluate.run_env` and `evaluate.sandbox_prefix`) | |
| `bin/` | `swarm.sh` and `py.sh` set `RVSWARM_ROOT`, load `config/cluster.env` and `local.env`, then run Python; `submit_eval.sh` (one `eval_job.sbatch` per ticket), `watch_evals.sh`, `submit_ingest.sh` (SLURM); `check_cluster.sh`, `pull_sandbox_image.sh` (the cluster set-up); `new_swarm.sh` (clone a swarm) | |
| `config/cluster.env` | shell settings for every script and job: Python, SLURM, and the container command `RVSWARM_SANDBOX_CMD`, rebuilt from the image `RVSWARM_SANDBOX_IMAGE` on every host and in every job | |

## A cycle, in code

`Cycle.run` calls the phases in the order of `PHASES` and records each in
`state/swarm_state.json` (`done`) when it returns:

`sync_results` → `literature` → `postmortem` → `seminar` → `propose` → `classify` → `debate` →
`moderate` → `implement` → `toolsmith` → `crosspollinate` → `digest` → `submit`

`loop` starts the next cycle when `hold_reason` allows. It waits for the minimum gap between
cycles, for evaluations still pending (`cycle.wait_for_results`, at most `max_days_waiting`) and
for a settling time in which finished stages can still be promoted. Before each cycle it also
waits while the human's pause file `state/pause_swarm` exists. It waits out the monthly limit and
API outages (`llm.transient`). After each cycle, and whenever the tables change between cycles,
it refreshes the progress page's tables in `state/progress/`. All of this is in `_loop`. Its log
line while waiting mentions the watcher (`bin/watch_evals.sh`) when that has stopped or failed,
which it reads from `state/watcher_heartbeat`.

Where to find a rule:

| rule | where |
|---|---|
| which proposals are selected (quota, wildcards, family cap, blocked rule violations, scope) | `Cycle.moderate` |
| the implementation pipeline (write, self-test, reviews, performance consult, optimisation, repairs, ticket) | `Cycle._implement_one` |
| the next code-library release | `Cycle.toolsmith`, `codelib.py` |
| what an agent may read and write | the `Toolset(read_roots=..., write_roots=...)` built in each phase |
| model, effort and output limit of each role; prices; spending caps | `config/swarm.yaml` (`models`, `roles`, `pricing`, `budget`), used in `llm.py` |
| stages, gates, promotion, resource caps, allowed packages | `config/harness.yaml`, `harness/promote.py`, `harness/score.py`, `harness/audit.py` |

## Rules the code relies on

1. **The swarm cannot influence evaluation.** Agents write only inside `workspace/`, never in `results/`. From the swarm, the harness takes only an algorithm directory and a ticket. Changes to `harness/`, `bin/submit_*.sh` or `config/harness.yaml` are integrity changes.
2. **Every phase can be stopped at any moment and resumed.** Stops include a crash, `kill -9`, the spending cap, an account out of credit and an API outage.
   - A catch-all that records work as failed (one implementation, a library run) must first re-raise the budget stops and the outages that `llm.transient` recognises, so that the work resumes instead.
   - On entry, a phase looks at what it has already produced: a file (`SPEC.md`, `SELECTION.md`, a seminar) or a registry entry.
   - Save the registry and the state first, and write the file that marks a step as done last.
   - Each set of replies is recorded before the next request is sent. One exception remains: a seminar keeps its first round in memory until the minutes are written, so a stop in between repeats that topic's discussion.
   - Multi-step work keeps a progress file that is saved after every paid step: `state/implementation_progress/<id>.json` and `state/codelib_progress.json`. A new variable in such a step belongs in its progress file.
   - Batches API jobs are recorded in `state/batches/` and resumed, not submitted again.
3. **All API traffic goes through `llm.py`.** It prices every response and checks the caps before every request.
4. **Formats on disk outlive the code.** Live swarms and archived trials read them:
   - `registry.json`, `swarm_state.json`, `ledger.jsonl`;
   - progress files, batch records, move bundles and code-library manifests.

   Change one only together with a reader for the old format.
5. **Every setting exists in `config/swarm.yaml`.** Overlays (`config/local_swarm.yaml`, `$RVSWARM_SWARM_OVERLAY`) may only change settings that exist there.
6. **Swarms are independent.**
   - Each swarm is a git clone of this repository and gets code changes by `git pull`. So a commit reaches every swarm, including a running one.
   - A swarm's `workspace/` and `state/` never enter git (`.gitignore`).
   - Only `move`/`import`, run by a human, passes work between swarms.
7. **Code-library releases are never changed.** Each one is checked against its `MANIFEST.json` of SHA-256 hashes. An implementation is pinned to the release current when it started.
8. **Some prompt wording is parsed.**
   - `cycle.py` looks for exact phrases in replies:
     - `VERDICT:`, `## Notebook`, `REQUEST TO HUMANS`, `RULES: VIOLATION`;
     - `=====` between cross-pollination briefs;
     - the front-matter keys of `prompts.PROPOSAL_TEMPLATE`.
   - `mock.py` chooses its replies by phrases in the prompts.
   - Before rewording a prompt, search both files for the phrase.

## Tests

`tests/run_all.sh` runs every offline check: no API key, no data, nothing billed. It takes about 20
minutes; `--quick` takes about 7. Each test works in a scratch directory. [`tests/README.md`](tests/README.md)
says what each test covers. By rule above:

| rule | tests |
|---|---|
| 1 | `selftest.sh` (canary cheaters, forbidden code, results passed between runs); `cluster_check.sh` (the container command, the pre-flight check, the refusals of `submit_eval.sh`) |
| 2 | `test_phases.py`, `test_implement.py`, `test_budget_stop.py`, `test_loop.py`, `mock_resume.sh` |
| 5 | `test_config.py` |
| 7 | `test_codelib.py` |
| the whole flow | `mock_cycles.sh` |

## Known weak spots

The independent review of 2026-11-27
([`docs/architecture_review_2026-11-27.md`](docs/architecture_review_2026-11-27.md)) found these
weak spots and proposes a restructuring:

- **Unsandboxed agent code (B1).** Agent-written code runs on the orchestrator host, where the harness secret and the results live. The implementers' self-test runs it without a sandbox unless `RVSWARM_SANDBOX_CMD` is set there; the code-library tests always do.
- **`cycle.py` does too much.** The two longest methods, `_implement_one` and `toolsmith`, are state machines written as long functions.
- **Paths are fixed at import time** in several modules, so tests patch them or set `RVSWARM_ROOT`.
- **The protocol of rule 8 is not declared anywhere.**
