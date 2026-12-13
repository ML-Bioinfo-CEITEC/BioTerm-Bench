# BioTerm-Bench v1.0 model-panel handoff

Last updated: 2026-08-27, Europe/Prague.

## Objective

Evaluate the frozen BioTerm-Bench v1.0 50-task set with:

1. Every concrete chat/text-generation model currently exposed by e-INFRA,
   including deployments already evaluated historically.
2. Every exact OpenRouter model ID that has an actual historical Harbor receipt
   in this repository, including models that previously failed for technical,
   context, timeout, or routing reasons.
3. Local models added later through Ollama or an equivalent runtime.

Start uniformly at k=1. Increase the target later to k=2 through k=5 as time
allows. Runs do not need to be continuous. Partial receipts must be resumed,
not deleted or restarted. Scored failures are observations; only operational
errors are retried.

## Frozen benchmark: do not change

BioTerm-Bench v1.0.0 is already frozen:

- Task count: 50.
- Task-set digest:
  `f505c2cbd215db7907677e76549ddbac4a50d6980c003c2bcd802db779ded376`
- Manifest: `configs/benchmark_v1.0_manifest.json`
- Public/source mapping: `configs/benchmark_v1.0_tasks.tsv`
- Harbor source list: `configs/benchmark_tasks_50.txt`
- Freeze decision: `notes/v1.0-freeze.md`
- Verification:

  ```bash
  python3 scripts/freeze_benchmark_v1.py --verify
  ```

Do not rerun `scripts/select_final_benchmark.py`, edit a selected task, or
regenerate the v1.0 receipt. Any checksum failure is a versioning decision, not
permission to overwrite the receipt.

## Panel inventory

The append-only executable panel is `configs/v1_model_panel.tsv`.

Current rows: **47 deployments**:

- e-INFRA: **12** concrete chat models, all present in the live `/v1/models`
  response during validation.
- OpenRouter: **35** historically tried exact IDs; **34** were live during
  validation and `nvidia/nemotron-nano-9b-v2` was unavailable. It remains in
  the panel and should be attempted if it returns.
- Local: **0** initially; the user intends to choose local models tomorrow.

The e-INFRA endpoint returned 31 IDs total. Nineteen were deliberately not
scheduled because they are embedding/reranking/audio endpoints or mutable
routing aliases (`auto-llm`, `coder`, `thinker`, etc.). Every live ID and its
reason is retained in `jobs/v1-panel-snapshots/model-discovery-*.json`.

Important correction already applied: `multilingual-e5-large-instruct` is an
embedding model despite lacking `embed` in its name; it was removed from the
panel before any evaluation job ran. The classifier now excludes it explicitly.

OpenRouter evidence was derived from actual `jobs/*/*/result.json` model IDs,
not merely configured overflow entries. The 35-ID inventory includes 22
historically clean models, 3 with current-route/context caveats, and 10 with
earlier incompatibility/high-error/unfinished evidence. All remain scheduled
because the user explicitly requested another attempt.

## Implemented architecture

### Independent attempt waves

Each deployment/attempt pair is a separate 50-trial Harbor job:

```text
v1-<deployment>-a1
v1-<deployment>-a2
...
v1-<deployment>-a5
```

Raising the target from k=1 to k=4 skips completed `a1` and creates only
`a2`--`a4`. A model added later starts at `a1` and catches up to the current
target. Historical receipts are never mixed into v1 results.

### Files added

- `configs/v1_model_panel.tsv` — append-only deployment identities.
- `scripts/v1_panel_common.py` — task identity, panel parsing, discovery,
  receipts, cost, and progress helpers.
- `scripts/sync_v1_model_panel.py` — snapshots live providers and appends new
  provider/local identities without deleting existing rows.
- `scripts/run_v1_panel.py` — one provider lane, smoke gate, independent waves,
  filtered Harbor resume, auth/rate-limit handling, and OpenRouter budget cap.
- `scripts/v1_panel_status.py` — per-deployment and total progress.
- `scripts/run_v1_nightly.sh` — one e-INFRA and one OpenRouter lane in parallel;
  adds one local lane if configured.
- `scripts/v1_panel_control.sh` — status/pause/resume.
- `notes/v1.0-model-panel.md` — user-facing protocol and commands.
- `tests/test_v1_panel.py` — panel, classifier, task, and command invariants.

### Concurrency and recovery policy

- At most one e-INFRA trial and one OpenRouter trial concurrently.
- A local lane may add one more local trial once configured.
- OpenRouter cap defaults to cumulative $150 for `v1-or-*-a*` jobs.
- HTTP 401/403 aborts the affected provider lane and requires credentials.
- HTTP 429 uses 15/30/60-minute cooldowns.
- Partial jobs resume from their existing job directory.
- Operational exception types are passed to Harbor's filtered resume.
- `reward=0` trials are never retried as technical failures.
- Every transition goes to `jobs/v1-panel-monitor.jsonl`; credentials are never
  logged.
- Docker network janitor is started by the nightly supervisor.

## Validation completed

These checks passed before the handoff:

```text
python3 scripts/freeze_benchmark_v1.py --verify
python3 scripts/run_v1_panel.py --provider einfra --target-attempts 1 --validate-only
  -> 12/12 available
python3 scripts/run_v1_panel.py --provider openrouter --target-attempts 1 --validate-only
  -> 34/35 available
pytest targeted panel/freeze/selection tests
  -> 11 passed
```

The full repository suite and Ruff passed immediately before the final panel
files were added. Targeted panel tests passed afterward, but Ruff initially
reported only mechanical issues; those were patched. **The next agent should
rerun full Ruff and full pytest before launching.**

## Current runtime state

An attempted `resume 1` launch was interrupted during this conversation.
At the last inspection:

- No `v1-<deployment>-a1` job directory existed.
- No v1 Harbor task container was visible.
- `jobs/v1-nightly-supervisor.log` contained only the successful freeze
  verification line.
- No provider runner log existed yet.
- `jobs/v1-target-attempts` contained `1`.
- `jobs/.v1-panel-paused` was absent.
- Two `lane_start` records in `jobs/v1-panel-monitor.jsonl` came from
  `--validate-only`; they are not evidence that trials ran.

Do not assume anything is running. Check first:

```bash
pgrep -fl 'run_v1|harbor|docker_network_janitor'
docker ps
bash scripts/v1_panel_control.sh status
```

The launch may simply have been killed by the interrupted Codex turn. If the
supervisor still exists, inspect it rather than starting a duplicate.

## Known issues to review before launch

1. `--validate-only` currently writes `lane_start` and `model_unavailable`
   monitor events before returning. This is cosmetic but should ideally use a
   distinct `lane_validate` event or avoid operational events.
2. Audit why the first supervisor log stopped immediately after freeze
   verification. Run `bash -x scripts/run_v1_nightly.sh 1` only after confirming
   there are no live runners. Likely causes include interruption of the parent
   Codex turn or an early sync failure.
3. `v1_panel_control.sh pause` kills v1 runner/Harbor processes but deliberately
   does not stop all Docker containers, because that would damage unrelated
   work. After pausing, inspect `docker ps`; stop only a confirmed v1 task
   container if Harbor did not clean it up.
4. Confirm shell syntax and run ShellCheck if available. `bash -n` passed before
   the first launch attempt.
5. Validate a single smoke deployment per provider before the 46-model launch:

   ```bash
   python3 scripts/run_v1_panel.py --provider einfra --target-attempts 1 \
     --only ei-gemma4
   python3 scripts/run_v1_panel.py --provider openrouter --target-attempts 1 \
     --only or-openai-gpt-oss-20b
   ```

   These commands will run the complete 50-task `a1` wave after smoke, not only
   smoke. If a smoke-only diagnostic is desired, add a dedicated CLI flag first.
6. Local/Ollama integration is scaffolded but unverified. Harbor/LiteLLM may
   require `OLLAMA_API_BASE` rather than the generic `api_base` agent kwarg.
   Validate one local task before a 50-task wave and record exact weights,
   quantization, context, serving runtime, and hardware.
7. Auto-generated display names are cosmetic title-casing. Replace with
   publication-quality labels later without changing deployment/model IDs.

## Recommended next steps

### 1. Final static checks

```bash
bash -n scripts/run_v1_nightly.sh scripts/v1_panel_control.sh
uv run --extra dev ruff check \
  scripts/v1_panel_common.py scripts/sync_v1_model_panel.py \
  scripts/run_v1_panel.py scripts/v1_panel_status.py tests/test_v1_panel.py
python3 -m compileall -q \
  scripts/v1_panel_common.py scripts/sync_v1_model_panel.py \
  scripts/run_v1_panel.py scripts/v1_panel_status.py
uv run --extra dev pytest -q
python3 scripts/freeze_benchmark_v1.py --verify
```

### 2. Fix/understand supervisor startup

Inspect `jobs/v1-nightly-supervisor.log`, live PIDs, and the two provider token
lookups. If nothing runs, execute the supervisor in the foreground once to see
the first failure:

```bash
bash -x scripts/run_v1_nightly.sh 1
```

Interrupt after confirming that both provider runners start correctly, then
resume persistently with the control script.

### 3. Launch tonight's k=1 campaign

```bash
bash scripts/v1_panel_control.sh resume 1
```

Expected runnable scope today: 12 e-INFRA + 34 OpenRouter = 46 deployments,
2,300 scored cells. The unavailable 35th OpenRouter model remains deferred.

### 4. Monitor and recover

```bash
bash scripts/v1_panel_control.sh status
tail -f jobs/v1-panel-monitor.jsonl
tail -f jobs/v1-einfra-runner.log
tail -f jobs/v1-openrouter-runner.log
```

On pause:

```bash
bash scripts/v1_panel_control.sh pause
```

On a later night, continue or raise the target:

```bash
bash scripts/v1_panel_control.sh resume 1  # finish k=1
bash scripts/v1_panel_control.sh resume 4  # add a2-a4 only
```

### 5. Add local models tomorrow

After choosing exact local model/quantization IDs:

```bash
python3 scripts/sync_v1_model_panel.py \
  --add-local 'ollama/<exact-model-and-quantization>' \
  --local-api-base 'http://localhost:11434'
```

Then validate local routing and resume at the current target. Never use a
floating model alias for a publishable result.

## Analysis contract after runs

- Primary score: single-attempt mean reward from `a1`.
- Later uniform attempts: reliability, confidence intervals, and final IRT.
- Provider deployments remain separate even for the same weights.
- A provider bridge may be reported separately but not silently averaged.
- Operational errors do not enter capability denominators.
- Do not import historical pre-v1 jobs into the confirmatory response matrix.
- The model panel may grow; the benchmark task set may not.
