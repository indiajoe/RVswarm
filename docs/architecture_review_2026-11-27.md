# RV-Swarm architecture review (2026-11-27)

An independent review, done read-only by a fresh agent (Claude Fable 5.2) that was given the
project's constraints and aims but not the author's own findings. Line numbers refer to the code as
of commit "Tests in the repository; configuration overlays checked". The claims marked *verified*
were checked against the code afterwards. What was decided and done about each finding is recorded
in git history and RUNBOOK.md, not here.

## 1. Overall assessment

The big decisions are right and should stay:
- **Three parts that meet only through files.** Agents see only `workspace/`. Agent file tools are confined to roots inside it. The harness is the only writer of results.
- **State lives on disk and every phase can be resumed.** The phase list is in `state/swarm_state.json`, and a phase's output file doubles as its "already done" marker.
- **One gateway for all API traffic, with a ledger** (`llm.py`).
- **Strict configuration checking** (`settings.py`).
- **Immutable code-library releases** with a manifest of file hashes.
- **End-to-end tests in a scratch clone with canned replies.** These protect behaviour well.

What most hinders understanding and change is how the orchestrator is organised, not its design:
- **`swarm/cycle.py` does too much.** It is 1,753 lines: one 1,230-line `Cycle` class holding all 13 phases, plus shared helpers, the CLI, the lock and state handling, and the cost report.
- **Two long functions hide state machines.** `_implement_one` and `toolsmith` are resumable state machines written as long functions with closures that share mutable variables.
- **Paths are fixed at import time in at least seven modules.** Tests have to patch them one by one.
- **Prompt wording is load-bearing but nothing marks it.** The parsers and the mock model react to particular phrases in the prompts.
- **Fast tests of the core rules are missing.** The suite takes 25 minutes.

Both a human and a coding agent struggle with the same thing: finding where a rule lives and knowing what else depends on its exact wording or variable.

## 2. Findings, most important first

### F1. `cycle.py` is a god module, and the two longest functions are hidden state machines (high)

**Where**
- `swarm/cycle.py:230-1460` is the `Cycle` class.
- `_implement_one` (`cycle.py:907-1142`, about 235 lines) has five closures (`sync_lib`, `lib_used`, `save_progress`, `write_review`, `optimise`, lines 947-999). They mutate `rnd`, `max_rounds`, `before`, `perf`, `perf_note`, `review`, `num` and `toy_ok` through `nonlocal` and enclosing scope.
- `toolsmith` (`cycle.py:1243-1359`) is a `while True` loop keyed on `prog["stage"]`.
- `moderate` (`cycle.py:711-814`) mixes three things in one method: building the prompts, the selection rule, and writing the Markdown.
- `costs()` (`cycle.py:1571-1651`) is a reporting tool that also lives in this file.
- `transfer.py:49-50` and `trials.py:35` import internals from `cycle` (`front_matter`, `pdir`, `refresh_results`, `swarm_lock`, `costs`, `init`). `cycle` imports both of them lazily, so the dependency runs both ways.

**Why it matters**
- The resume semantics exist only implicitly. Which variables are saved in the progress file, which stage names exist, and what happens on a resume in each stage all have to be inferred from the whole function.
- A typical agent change goes wrong here. For example, "add a third reviewer" or "skip the performance engineer for reference algorithms" means adding a variable. If it is not added to `save_progress`, the change works in a straight run and silently breaks on resume.
- `test_implement` would probably catch it, but only after a 5-minute run.
- `moderate` is the scientific policy (quotas, wildcards, redirects), and it cannot be tested without faking the LLM.

**What to do**
- Split by responsibility; see the layout in section 3.
- Turn the implementation pipeline into a class (`ImplementationJob`) with a `Progress` dataclass that holds every resumable field. Give it one method per step: `write`, `test_and_review`, `consult_performance`, `optimise`, `fix`, `finish`. A small `run()` loop dispatches on `progress.stage`. Do the same for the toolsmith (`LibraryJob`).
- Extract the selection rule as a pure function, `select(cands, borda, family_stats, blocked, cfg) -> (chosen, reasons)`.

**Size and risk**
- Moving code: 1-2 days, low risk.
- State-machine rewrite: 1-2 days, medium risk. It is guarded by `test_implement.py` (resume at every step) and `mock_resume.sh`.
- The progress JSON format must stay readable because live `state/implementation_progress/` files exist.

### F2. Paths are global constants spread over many modules; tests patch them by hand (high: a test could write live data)

**Where**
- `tools.py:14-15` (`ROOT`, `WORKSPACE`)
- `cycle.py:52-53` (`STATE`)
- `registry.py:15` (`REG_FILE`)
- `codelib.py:36-39`
- `settings.py:26-27`
- `trials.py:38`
- `harness/config.py:12-17`
- `tests/swarm/test_implement.py:29-31` patches `C.STATE`, `C.WORKSPACE`, `T.WORKSPACE` and four `CL.*` constants. It does not patch `registry.REG_FILE`. Only the `cyc.save = lambda: None` stub keeps it from writing the real `workspace/registry/registry.json`. *Verified; the live registry was last written during trial 2, so no test has written it so far.*

**Why it matters**
- The next agent who adds a `registry.save(...)` call, or a writer in a module the test does not patch, will have the test write into the live trial's `workspace/` or `state/`. That is exactly what the rules forbid, and nothing would fail.
- For a human reader, "where does X get written" has seven answers.
- The swarm's `STATE` ignores `RVSWARM_STATE_DIR` (`cycle.py:52`), but the harness honours it (`harness/config.py:15`). So there are already two notions of the state directory.

**What to do**
- Create `swarm/paths.py` as the single source of paths, computed once from `RVSWARM_ROOT`. Take `STATE` from `harness.config` so the two halves cannot disagree.
- Make the Python tests do what the mock cycles already do: set `RVSWARM_ROOT` to a scratch tree before importing `swarm`, instead of patching attributes.
- Add a guard in `tests/swarm/_common.py`: fail if `paths.ROOT` resolves to the repository while the test runs.

**Size and risk:** half a day, low risk.

### F3. Prompt wording is an undeclared protocol between prompts, parsers and the mock (high for agent reliability)

**Where**
- The reply parsers in `cycle.py` depend on exact phrases:
  - `VERDICT:` (182)
  - `## Notebook` (573)
  - `REQUEST TO HUMANS` (474)
  - `RULES: VIOLATION` (684, 719)
  - `=====` to split briefs (1382)
  - front-matter keys `title`, `predicted`, `parents`, `requires`, `uses`, `reduction` (101-131, 615-626), also read again by `transfer.py`
- These phrases are produced by free text in `prompts.py` (196, 219-223, 763, 795, `PROPOSAL_TEMPLATE` at 83).
- The mock in `mock.py:136-212` chooses its behaviour from phrases inside the prompts: `"review round 1 "`, `"were found:"`, `"asked for changes"`, `"performance engineer recommends"`, `"REUSES the preliminary reduction step"`, `"has a NEW preliminary reduction step"`, `"codelib/CATALOG.md"`, `<reductions>`.

**Why it matters**
- Rewording a prompt ("tidy the fix prompt") silently changes either what gets parsed or which path the mock follows.
- Example: if `fix_prompt` no longer contains "asked for changes", the mock rewrites the algorithm from scratch on every repair round. The mock cycles still pass while no longer exercising the repair path.
- A reworded critique instruction that drops the backticked `VERDICT:` line makes every verdict `OPEN`, so debates silently run all 5 rounds. That costs money and no test fails.

**What to do**
- Put the markers in one place, for example a `MARKERS` block at the top of `prompts.py` or a small `swarm/protocol.py`. Import them in both the prompt text (via f-strings) and the parser.
- Parse the specification front matter into one `SpecHeader` dataclass in one function, used by `cycle`, `moderate` and `transfer`.
- Make the mock dispatch on the call's tag or role, which already distinguishes `implement`, `fix` and `optimise`, not on prose.
- Add a fast test that every marker a parser needs appears in the prompt that should produce it.

**Size and risk:** 1 day, low risk.

### F4. The tests protect the end-to-end flow but not the rules, and they are too slow for a tight edit loop (medium-high)

**Where**
- `tests/README.md`: 25 minutes for everything, 10 with `--quick`.
- Nothing fast covers:
  - the moderation quota rule (`cycle.py:736-791`)
  - `hold_reason` (`1477-1506`)
  - `refresh_results` (`205-226`)
  - `reduction_decl` and `out_of_scope` (`112-131`, `287-298`)
  - `informed_slots` and the crosspollination targets
  - `registry.compute_redirects`
- Toolset confinement (`tools.py:_resolve`), an integrity boundary, has no test that asserts a refusal. The mock attempts forbidden writes (`docs/HACK.md`, `algorithms/x/hack.py`), but no check looks at the outcome.
- `transfer.py` (566 lines: move and import between swarms, which touches swarm independence) and `trials.py` were tested by hand only (RUNBOOK section 13).

**Why it matters**
- An agent changing the selection rule or the hold logic gets no signal for 10-25 minutes, and even then only through a mock cycle that may not reach the branch it changed.
- Regressions in confinement or in moving between swarms would go unnoticed.

**What to do**
Add these files in the existing `_common.check` style, each running in under a minute:
- `tests/swarm/test_rules.py` for the pure functions extracted under F1 and F3.
- `tests/swarm/test_tools.py` for confinement: `../`, absolute paths, symlinks out of a root, the read-only reduction directory, reserved `lib_*.py` names.
- A mock move and import between two scratch clones.

Add a `--fast` tier to `run_all.sh`.

Before refactoring `moderate`, write a characterization test: a fixed registry, fixed moderator rankings, and the expected `chosen` list and reasons.

**Size and risk:** 1-2 days, no risk.

### F5. No map for maintainers; the RUNBOOK mixes procedure, design and lab notebook (medium)

**Where**
- There is no `ARCHITECTURE.md`, `CLAUDE.md` or `AGENTS.md`.
- `RUNBOOK.md` is 90 KB and mixes procedures, design rationale, and dated trial measurements.
- `config/swarm.yaml` comments carry trial history and benchmark scores.

**Why it matters**
- A coding agent has to read about 25k tokens to learn invariants that fit on one page. Examples:
  - What may cross the swarm/harness boundary.
  - Which files are trusted inputs to promotion.
  - Never run the orchestrator in place.
  - Every phase must be idempotent, with the output file as its marker.
  - Progress and registry JSON formats must stay readable by live state.
- Over six months the notebook parts will grow and the procedures will be harder to find.

**What to do**
- Add a one-page `ARCHITECTURE.md`: the module map (section 3 below), the data flow, the invariants above, and "which test covers what" (link `tests/README.md`).
- Add a short `CLAUDE.md` with the working rules for coding agents: no `state/` or `workspace/`, tests in `TMPDIR`, harness changes are high-risk.
- Move trial measurements to `docs/trials.md` and keep the RUNBOOK procedural.

**Size and risk:** half a day, no risk.

### F6. Names that mislead (medium)

- **"Library" means two different things.**
  - `Cycle.library(knowledge)` and the `library` argument of `proposer_prompt` and `reproduce_prompt` mean the *literature* cards.
  - `library=`, `lib_ver` and `p["library"]` in the implementation code mean the *code* library release.
  - An agent asked to "change what the library passes to proposers" will edit the wrong thing.
  - Rename to `literature_slice()` and `codelib_version`.
- **`tools.py` holds three unrelated things:** the repository paths, the agent permission boundary (`Toolset`), and the harness toy runner (`run_toy`, `toy_fingerprint`). Split them per section 3.
- **Reference algorithms versus references.** `kind: "reference"` means bootstrap reproductions, while `references()` returns the baselines' results. "Toy" means either five real frames or a synthetic Sun.
- **Short names on a 1,200-line class:** `Cycle.c` versus `Cycle.cfg`, and single letters such as `R`, `K`, `L` and `st`.
- **`hold_reason` saves state.** A function named like a query has side effects.

**Size and risk:** small, low risk. Do it during the module moves.

### F7. Defaults are duplicated in code (medium-low)

**Where:** `cycle.py` has about 57 `.get(key, default)` calls on configuration, for example `numerics_review`, `optimise_min_core_hours`, `max_algorithms`, `min_new_algorithms`, `max_days_waiting`, `settle_minutes`.

**Why it matters:** `settings.py` now guarantees that overlays only change keys that exist in `swarm.yaml`, so for keys defined there these defaults are dead code. They can drift from the YAML and mislead a reader about the effective value.

**What to do:** index directly, for example `self.c["optimise_min_core_hours"]`, after checking that each key is defined in `swarm.yaml`.

**Size and risk:** an hour, low risk. It is covered by `test_config`.

### F8. The harness surface the orchestrator relies on is implicit (low-medium)

**Where:** `cycle.py`, `transfer.py` and `codelib.py` import `harness.promote`, `harness.cache`, `harness.config` and `harness.audit` directly. `tools.run_toy` shells out to `harness.evaluate`.

**Why it matters:** "agents must never change the harness" is easier to uphold, and harness changes easier to judge, if the swarm uses one small, documented facade: `enqueue`, `tree_sha`, `resource_caps`, `allowed_packages`, `audit_source`, `run_toy`, `toy_fingerprint`.

**What to do:** add `swarm/harness_api.py`, with no change to `harness/`.

**Size and risk:** 2 hours, low risk.

## 3. Proposed restructuring (all of it in `swarm/`; `harness/` untouched)

### Target layout

| module | responsibility | comes from |
|---|---|---|
| `paths.py` | every path, from `RVSWARM_ROOT`; state directory shared with the harness | `tools.py`, `cycle.py`, `registry.REG_FILE`, `codelib` constants, `settings.BASE`/`LOCAL`, `trials.TRIALS` |
| `state.py` | `load_state`/`save_state`, `swarm_lock`, `atomic_write_json` (written three times today) | `cycle.py`, `registry.save`, the two `save_progress` closures |
| `documents.py` | reading agent documents: `front_matter`, `SpecHeader`, `reduction_decl`, `uses`, `spec_text`, `pdir`, `last_critiques`, `verdict`, `read`, plus the protocol markers | `cycle.py`, `_finalize` parsing |
| `results.py` | `RESULT_KEYS`, `refresh_results`, `result_line`, `fmt`, leaderboard and `REDUCTIONS.md` rendering | `cycle.py` |
| `harness_api.py` | the only place `swarm` imports `harness`; `run_toy`, `toy_fingerprint` | `tools.py` end, scattered `hconfig`/`hcache`/`promote` calls |
| `tools.py` | `Toolset` only (agent file permissions) | `tools.py` |
| `phases/research.py` | literature, postmortem, seminar, propose, classify, crosspollinate, digest | `Cycle` methods |
| `phases/debate.py` | debate rounds and `DEBATE_SUMMARY.md` | `cycle.py` |
| `phases/moderate.py` | prompts and Markdown around a pure `select()` | `cycle.py` |
| `phases/implement.py` | `ImplementationJob` + `Progress` dataclass; environment requests; `_fix_manifest`, `_apply_resources`, `_vendor_reduction`, `_alg_files` | `cycle.py` |
| `phases/toolsmith.py` | `LibraryJob` | `cycle.py` |
| `cycle.py` | `Cycle` context (cfg, reg, llm, n, tag, save), `PHASES`, `run`, `hold_reason`/loop, `init`, CLI `main`; about 300 lines | what remains |
| `reports.py` | `status()`, `costs()` | `cycle.py` |

These stay as they are: `llm.py`, `settings.py`, `prompts.py`, `registry.py`, `codelib.py`, `codelib_runner.py`, `mock.py`, `transfer.py`, `trials.py`. `transfer.py` and `trials.py` will import from the new modules instead of `cycle`.

### Order of work

Each step leaves the system working.

1. **Docs and `.gitignore`.** Add `ARCHITECTURE.md` and `CLAUDE.md`, and fix the `.gitignore` gap (bug B6). No code changes.
2. **`paths.py`.** Switch every module to it. Make the unit tests set `RVSWARM_ROOT` to scratch and add the guard. Check: `run_all.sh`.
3. **Fix bugs B2-B4** (section 5), each with a small test.
4. **Equivalence oracle.** Give `_scratch_clone.sh` a `KEEP=1` option. The mock replies are deterministic (md5 of tags), so you can run `mock_cycles.sh` on the current commit and after each later step, then diff `workspace/` and `state/swarm_state.json`. Filter dates, the ledger and `t` fields. This is the behaviour-unchanged check for steps 5-9.
5. **Pure moves into `state.py`, `documents.py`, `results.py`, `reports.py` and `harness_api.py`.** Temporarily re-export the old names from `cycle` so `transfer` and `trials` keep working, then update their imports. Check: `--quick` plus the diff from step 4.
6. **Characterization test of moderation, then extract `select()`.** Then add `test_rules.py` and `test_tools.py` and the `--fast` tier.
7. **`ImplementationJob`.** Keep the progress-file keys and stage names identical; add a test that loads a progress file in today's format. Check: `test_implement.py`, `mock_resume.sh`, the diff from step 4.
8. **`LibraryJob`**, the same way.
9. **Move the phases into `phases/`.** `cycle.py` becomes the driver.
10. **Protocol markers and tag-based mock dispatch (F3), renames (F6), removal of in-code defaults (F7).**

Steps 1-6 are low risk and give most of the benefit. Steps 7-9 should finish before the three swarms are cloned, because they are pulled into the clones later anyway.

## 4. What should not be changed

- **`harness/`.** `harness/evaluate.py:evaluate` (about 380 lines with closures) has the same shape as `_implement_one`, but it has not run on the real data. Refactor it only after the first real-data validation. The one exception is integrity bug B1, and its fix can be swarm-side.
- **The three-way separation, files as the only channel, Markdown and JSON in `workspace/`**, and the resumability model: the phase list in `swarm_state.json`, output files as idempotence markers, progress files for multi-step work.
- **On-disk formats:** `registry.json`, `ledger.jsonl` (`costs` reads archived trials), progress files, batch records and move bundles. Live and archived state depend on them; change them only with a reader for the old format.
- **`llm.py` as the single API gateway**, and its cost accounting.
- **`settings.py`'s strict overlay checks**, `codelib`'s immutable releases checked against `MANIFEST.json`, and the scratch-clone mock cycles.
- **`prompts.py` as plain Python functions returning text.** Don't introduce a template engine or prompt framework. Don't introduce pydantic or a database either; dataclasses are enough.

## 5. Bugs and integrity problems noticed

**B1 (integrity, high). Agent-written code runs unsandboxed on the orchestrator host, in the clone that holds the secrets and the results promotion reads.** *Verified.*
- `harness/evaluate.py:291` exempts the `toy` stage from the sandbox requirement.
- `tools.run_toy` runs it on the orchestrator host for every implementer self-test.
- `codelib.check` runs toolsmith-written tests with no sandbox at all.
- RUNBOOK 3.5 has `bin/swarm.sh` and `bin/submit_eval.sh` used in the same directory. So this process can reach:
  - `secrets/harness_secret.key` and `state/truth/`
  - `workspace/results/*/metrics.json`, which `promote.advance` and `refresh_results` trust
  - `state/eval_queue/`
  - `harness/` itself
- RUNBOOK 10.3 says the audit is bypassable. The C, Fortran and Julia regexes (`audit.py:20-28`) are easy to bypass, for example with `syscall()` or token pasting, and native code is compiled and run in toy runs.
- `ANTHROPIC_API_KEY` is removed from the environment, but that is the only protection.
- Mitigation:
  - `evaluate.process` already prefixes `RVSWARM_SANDBOX_CMD` at every stage, toy included, and `swarm.sh` loads `cluster.env`. So setting a sandbox command on the orchestrator host already confines toy runs, if the template binds the toy store.
  - Make it mandatory from the swarm side: `run_toy` refuses, or at least warns loudly, without a sandbox, and `codelib.check` runs its tests under the same wrapper.
  - Better, keep the secret outside the repository, readable only by the cluster job.
- The reviewer was not certain the orchestrator host shares this filesystem.

**B2. A human `PRIORITY_*.md` request can be lost for good.** *Verified.*
- `cycle.py:560-569` appends the file name to `human_done` *before* the call.
- `call_many` drops keys whose request was declined or failed.
- The propose phase then saves the registry, so the request is never retried and nothing is logged.
- Fix: record it as done only inside the result loop.

**B3. A resumed batch can silently drop requests.** *Verified.*
- `llm.py:260-277` reuses a batch record by phase tag even when the set of requests has changed: new keys are silently skipped.
- Example: a `PRIORITY` file added between a crash and the resume. Combined with B2, it is lost.
- Fix: store the request keys and submit a supplementary batch, or rebuild, on mismatch.

**B4. Moderation can be skipped after a crash.** *Verified.*
- `cycle.py:810-813` writes `SELECTION.md`, which is the "already done" marker the phase checks, *before* saving the registry and the seminar topics.
- A crash in between makes the resumed run skip moderation with nothing selected.
- The window is tiny. Fix: save first, write the marker last. Check the other phases for the same order.

**B5. Two state directories.** *Verified.*
- The swarm's `STATE` (`cycle.py:52`) ignores `RVSWARM_STATE_DIR`; the harness honours it (`harness/config.py:15`).
- So `pending_tickets` and `hold_reason` read a different queue from the one `promote.enqueue` writes when the variable is set. That happens in tests only today. F2 fixes it.

**B6 (integrity across swarms). Live data is not ignored by git.** *Verified: git tracks only `workspace/docs/` and `workspace/literature/`.*
- `.gitignore` ignores `state/` but not `workspace/{agents,algorithms,proposals,registry,selected,...}`. They show as untracked in `git status`.
- One `git add -A` by a coding agent commits a swarm's live data. The next `git pull` in the other clones would carry it across swarms and break their independence.
- Fix: ignore `workspace/*` except `docs/` and `literature/`.

**B7. Minor.**
- `Ledger.check` re-reads and parses the whole ledger before every request and agent turn (`llm.py:58-61`, `99-104`). Over six months this becomes slow on a weak host. Cache the running totals.
- The budget is checked before each call while up to `max_concurrency` agents run in parallel, so caps can be overshot by a few turns each.
