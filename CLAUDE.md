# Working on this repository

These rules are for coding agents. Read [`ARCHITECTURE.md`](ARCHITECTURE.md) first: it has the map of
the code and the rules the code relies on. [`RUNBOOK.md`](RUNBOOK.md) is the operators' manual; keep it
true when behaviour changes. The swarm's own agents never see this file: they work in `workspace/` only.

## Leave the live swarm alone

This directory may hold a swarm that is running or paused (a trial).

- Do not change these:
  - `state/`, `trials/`, `secrets/`, `data_store/`;
  - anything in `workspace/` except `workspace/docs/` and the curated `workspace/literature/`, and those only when asked.
- Read them only when a question about the swarm needs it, for example the ledger for costs. Never read `secrets/` or `state/truth/`.
- Do not run these here: `bin/swarm.sh run|loop|move|import|archive|init`, `bin/submit_eval.sh`, `bin/submit_ingest.sh`. They act on the live swarm, spend money or submit cluster jobs.
- Never commit a swarm's data. Check `git status` before committing; never use `git add -A` blindly. Every swarm pulls from this repository.
- Commit only when the user asks.

## Testing

- Nothing may reach the API: no key in the environment, `RVSWARM_MOCK_LLM=1` or a fake client.
- Run `tests/run_all.sh --quick` (about 7 minutes) before and after a change. Before committing a change to `swarm/`, run `tests/run_all.sh` (about 20 minutes).
- Tests work in scratch directories under `$TMPDIR`; `/tmp` can be tiny, so `run_all.sh` uses `/dev/shm`.
- A new Python test should set `RVSWARM_ROOT` to a scratch copy before importing `swarm`, and check that the paths point there (as `tests/swarm/test_phases.py` does), instead of patching path constants.
- Every bug fixed gets a check that fails without the fix. Put it in the test that covers that part (`tests/README.md`), and add any new test file to `run_all.sh` and to the table in `tests/README.md`.

## Changing the code

- **Harness.** `harness/`, `bin/submit_*.sh` and `config/harness.yaml` decide how algorithms are run and scored.
  - Change them only when asked, and keep them simple.
  - Run `tests/selftest.sh` afterwards.
  - Nothing the swarm's agents write may influence how an algorithm is run or scored.
- **Resumable phases.** Follow rule 2 of ARCHITECTURE.md:
  - write the marker of a finished step last;
  - record replies before the next request;
  - put every new variable of a multi-step job in its progress file.
- **Files on disk.** Keep them readable in their current format: live and archived swarms depend on them.
- **Prompts.** Before rewording one, search `swarm/cycle.py` and `swarm/mock.py` for the phrase (ARCHITECTURE.md rule 8).
- **Settings.** A new setting goes into `config/swarm.yaml`, with a comment saying what it does. Overlays cannot add settings. Do not repeat its default in the code.
- **Models.** Take model ids, prices and limits from Anthropic's documentation; never guess them. They live in `config/swarm.yaml`.

## The scientists' rules

- Algorithms may use only the information in the NEID L2 solar spectra files.
- The harness does no data selection of its own: no S/N, airmass or quality cuts, no random draws. The scientists curate and stage the data sets themselves. The one draw they approved (2026-12-19) is the seeded choice of the sealed 60-day blocks (`partitions` in `config/harness.yaml`), which splits the data and drops nothing.
- The swarm's agents have no say in how algorithms are run or scored.
- Use and cite only published, ethically obtained sources; acknowledge them.
- Python is the preferred language unless it is significantly slower.
