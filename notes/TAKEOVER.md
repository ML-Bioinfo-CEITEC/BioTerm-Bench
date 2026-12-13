# BioTerm-Bench v2 takeover report

Last updated: 2026-08-13 12:10 UTC (14:10 Europe/Prague)

## COMPLETE 2026-08-14 05:57 UTC -- all experiments finished

Every planned job is done and no background process is running.

| cohort | models | status |
|---|---|---|
| e-INFRA hard-8 | 9/9 | all scored |
| e-INFRA core-25 | 9/9 | all scored |
| OpenRouter hard-8 | 5/5 | all scored |
| OpenRouter core-25 | 5/5 | all scored |

14 paired models (both scopes, same provider). `kimi-k3` was scored from a
re-run after its first attempt lost 24/32 trials to a provider outage; the
failed receipt is preserved as `jobs/einfra-k4-kimi-k3.provider-outage-*` and
the Docker-ruined `qwen3.5-122b` core-25 receipt as
`jobs/einfra-core25-k4-qwen3.5-122b.docker-failed-*`.

**The summarizer now skips archived receipts** (`ARCHIVED_JOB_MARKERS`).
Without that filter the outage and repair receipts entered the cohort tables as
extra rows -- the same model appeared twice, once excluded and once scored.

Remaining work is editorial, not computational: author contributions, funding,
contact, a release tag, and verifying `configs/model_release_dates.tsv` against
vendor model cards.

## Superseded: PAUSED 2026-08-13 12:10 UTC -- resume with `scripts/resume_experiments.sh`

All background work is stopped so the laptop could be closed. Verified: no
panel/harbor/waiter/guard/janitor process alive, 0 running containers, 40 job
receipts readable and none corrupt, nothing deleted.

Done: OpenRouter hard-8 (5/5), OpenRouter core-25 (5/5), e-INFRA hard-8 (9/9
attempted, 8 scored, kimi-k3 excluded as a provider outage), e-INFRA core-25
(4/9).

Left to do, all in the e-INFRA core-25 sweep:

- `deepseek-v4-flash-thinking` partial at 60/100 -- resumes, does not restart
- `qwen3.5-122b` partial at 19/100 -- resumes (its earlier receipt was ruined by
  local Docker network exhaustion and is archived as `.docker-failed-*`)
- `qwen3.5-int4`, `glm-5.2`, `kimi-k3` not started

Expect concurrency to start at 1 (the panel throttled after genuine rate limits)
and step back to 2 once a model completes cleanly.

## Ownership change 2026-08-12 19:36 UTC

The experiment lanes changed owner. Read this section before the older
"Live experiment state at handoff" section below, which it supersedes.

- The Codex heartbeat `monitor-bioterm-bench-experiments` was set to
  `status = "DISABLED"` in `~/.codex/automations/.../automation.toml`
  (backup: `automation.toml.bak-claude-20260812`) so exactly one agent
  launches jobs. Re-enable by restoring the backup if Codex takes the lanes
  back. The ChatGPT app may hold the old value in memory until restart — if a
  heartbeat run still fires, pause it in the app UI too.
- Both e-INFRA continuation waiters from the previous session were **dead**
  (0-byte logs, no processes). They are replaced by a single detached waiter,
  `jobs/einfra_continuation_waiter.sh` (gitignored, logs to
  `jobs/einfra-hard8-continuation.log`). It waits for every
  `harbor.*einfra` / `run_einfra_panel.py` process to exit, re-checks after a
  30 s settle window, then runs the hard-8 panel with `--skip-completed`, and
  only on rc=0 runs the core-25 panel with its own prefix/monitor/status files.
  `--skip-completed` resumes a partial job and skips only completed ones, so
  `--start-from` is deliberately not used.
- Host capacity checked 2026-08-12: 469 GB free disk, job dirs ~26 MB per
  hard-8 job, so storage is not a constraint. The container runtime is
  **OrbStack**, not Docker Desktop, so there is no small fixed VM disk cap.
  Its VM has 15.65 GiB RAM and each task requests 4 GB, so two concurrent
  trials (one per provider lane) is comfortable and four would not be. Do not
  raise trial concurrency beyond the e-INFRA policy maximum of 2.
- The e-INFRA credential now lives in the gitignored `.env` as
  `E_INFRA_API_KEY`; consumers map it to `EINFRA_AI_TOKEN` in-process only.
  `--validate-only` confirmed all nine exact IDs on 2026-08-12 19:34 UTC.
- The OpenRouter orchestrator was swapped onto the patched module, as the old
  handoff prescribed. Its parent (pre-patch, pid 15684) was sent SIGTERM at
  19:42 UTC while the in-flight harbor child was deliberately **left running**
  (it reparented to init and kept writing trials — no trial lost, hard-8
  Nemotron was at 9/32 across the swap). `jobs/openrouter_relaunch_waiter.sh`
  (pid 3228, logs to `jobs/openrouter-addon-relaunch.log`) relaunches
  `run_openrouter_addon_panel.py --phase both` once that orphan exits; the
  patched runner skips complete jobs and resumes partial ones, so it continues
  at Nemotron core-25. Consequence to expect: `openrouter-addon-monitor.jsonl`
  has **no `exit:` record for the hard-8 Nemotron job** because the process
  that would have written it was terminated. `result.json` is authoritative
  for that job.

## Signal-classifier false positives (fixed 2026-08-12 20:35 UTC)

`classify_job_failures` matched HTTP status codes against raw traceback text.
Python tracebacks contain `line 401`, `line 429`, `line 500`, which read as
auth failures, rate limits, and server errors. The first real traceback of the
run (the gpt-oss-120b harmony rejection) produced a spurious `auth` signal.

Consequences if left: an incomplete job with any traceback aborts the whole
panel via `raise RuntimeError("... renew EINFRA_AI_TOKEN")`, and spurious
rate_limit/server signals distort cooldown and concurrency choices on any job.
A *completed* job is safe, because `run_one_job` returns "complete" before it
checks for auth -- that ordering is why the live lane did not crash.

A third and fourth round followed. `forbidden = {'X','Y','MT',...}` -- a
natural variable name for excluded chromosomes -- matched the auth pattern's
bare word and would have aborted the e-INFRA lane on an incomplete core-25 job.
The conclusion is that matching provider-fault words against `job.log` at all is
unsound, because that file interleaves harness output with everything the agent
typed and printed. `classify_job_failures` now scans only lines carrying a
provider/transport marker (`litellm`, `OpenAIException`, `HTTP `, ...) and never
`Sending keys:` echo lines; structured `exception_info` remains the primary,
independent detection path. Second round, for the record: `job.log` contains agent
output, so `"not found"` matched agent-authored Python (`if not found_feature:`)
and reported a live model as offline, and bare `429`/`500`/`503` collide with
ordinary bioinformatics numbers (read counts, coordinates, insert sizes).

Fix: strip `line \d+` references before classifying, match the exception type
and message rather than the traceback, require an HTTP-ish preamble before any
numeric status code, and require the offline phrase to be about a *model*.
Provider-worded errors (`RateLimitError`, `Bad Gateway`, `invalid api key`) are
still matched directly, so genuine faults are unaffected. Both directions are tested
(`test_traceback_line_numbers_do_not_forge_provider_signals` and
`test_genuine_auth_and_rate_limit_signals_still_detected`). This is the same
bug class as the `"tool"` substring matching Harbor's install path.

## Two local-infrastructure incidents (2026-08-13, both resolved)

**1. Docker network address-pool exhaustion.** Harbor runs with `--no-delete`
(mandatory here, or it would wipe the prebuilt `bioterm-*:v1` images), so every
trial's compose network survives. Docker's default pool subnets into ~31
networks; after ~1400 overnight trials `docker compose up` began failing with
"all predefined address pools have been fully subnetted". Harbor logs each as a
RuntimeError trial, which destroyed `einfra-core25-k4-qwen3.5-122b` (95 of 99
trials). This looks nothing like a model or provider failure -- check the
exception message before attributing a mass failure to a provider.
Mitigations now running: `jobs/docker_network_janitor.sh` prunes networks older
than 30 minutes every 15 minutes (the age filter cannot race an in-flight
`compose up`), and `jobs/einfra_repair_guard.sh` re-runs core-25 models whose
jobs were ruined specifically by Docker, leaving genuine provider outages such
as kimi-k3 alone.

**2. `pipefail` inverted a process check, causing a concurrency violation.**
The repair guard's busy-check was `ps -eo command | grep -qE ...`. Under
`set -o pipefail`, `grep -q` exits on first match, `ps` dies of SIGPIPE (141),
and the pipeline reports non-zero -- so the function returned "not busy"
*exactly when a job was running*. The guard fired mid-sweep and started a second
panel, putting two e-INFRA jobs in flight (effective concurrency 4 against an
agreed ceiling of 2). The provider responded with genuine
`litellm.RateLimitError` responses. LiteLLM absorbed them with internal retries,
so **no trial failed and no data was corrupted**, and rate-limit lines stopped
immediately once single-lane operation was restored (0 new in 90 s).
Never use `ps | grep -q` for a liveness check under `pipefail`; use bare
`pgrep -f`, as the other waiters always did.

## Pausing and resuming (added 2026-08-13)

To close the laptop safely:

```bash
bash scripts/pause_experiments.sh            # DRY_RUN=1 to preview
bash scripts/resume_experiments.sh           # later; --status to just report
```

Pause stops supervisors first (so nothing relaunches), then panels, then Harbor
jobs, then running task containers, and deletes nothing. Partial jobs stay on
disk and are RESUMED, not restarted, because the panel runs with
--skip-completed. Only a trial that was mid-flight is lost, and it is re-run.
Both scripts use bare `pgrep`, never `ps | grep -q` -- see the pipefail incident
above.

## Waiter architecture (current)

- e-INFRA: `jobs/einfra_continuation_waiter_v2.sh`. v2 adds an orphan guard --
  it waits for any live e-INFRA harbor child *before every attempt*, so a panel
  that dies leaving a running child cannot cause a duplicate job. v1 was
  stopped mid-run; its panel child was deliberately left running and v2 waits
  for it. Retries 3x per phase, hard-8 then core-25.
- OpenRouter: `jobs/openrouter_relaunch_waiter.sh`, scope-major
  (`--phase hard8` for all five models, then `--phase core25`), 3 retries.
- Both are detached `nohup` processes and survive the agent session ending, so
  the panels complete unattended.

## Known model-deployment incompatibility (found 2026-08-12 20:18 UTC)

`gpt-oss-120b` on e-INFRA intermittently returns HTTP 400 from the vLLM
backend: *"You have passed a message containing `<|channel|>` tags in the
content field ... pass analysis messages in the 'thinking' field"*. Terminus-2
replays the model's own harmony-format reasoning as `content`, and the server
rejects it. Its 3-trial smoke passed 3/3, so the fault appears on longer
trajectories, not on every request.

Treat this as an operational/protocol error, not a capability failure. Harbor
sets `exception_info`, so the existing rules already keep it out of scored
failures, and the 20% error-rate rule will exclude the job if it becomes
frequent. **Do not patch the agent for this one model** -- the panel's whole
comparability rests on holding Terminus-2 fixed. If the job ends with a high
error rate, report the model as deployment-incompatible for this harness and
say so explicitly rather than reporting a low score.

This is the durable handoff for another agent. Read this file, `README.md`,
`docs/status.md`, `notes/experiment-design.md`, and `notes/paper-claims.md` before
changing experiment state. The worktree is intentionally dirty and contains
user-owned historical changes; do not reset, clean, or revert unrelated files.

## Objective and scientific framing

The project is being turned into a 5--8 page Tectonic preprint. The main
question is which multi-stage terminal bioinformatics tasks still distinguish
current agents after the original 25 tasks begin to saturate. Keep these scores
separate:

1. original `core-25` continuity score;
2. frozen `hard-8` v2 discriminative score;
3. provider/run-date cohorts (OpenRouter versus e-INFRA; direct OpenAI only as
   a separately labelled supplementary route).

The intended audience includes individual contributors evaluating models they
can run locally or through institutional infrastructure. A key motivation is
privacy-sensitive analysis (for example, human health/genomics data that
should not leave a controlled environment). Phrase this as motivation and an
evaluation use case, not as a claim that benchmark success proves clinical
safety or compliance.

## Completed implementation

- 12 hard-task candidates exist; all 37 repository tasks passed structural
  validation and their deterministic oracles.
- Development selection used Qwen 3 14B, GPT-OSS 20B, and Gemma 4 26B-A4B at
  two attempts each. It retained exactly 8 tasks; receipt:
  `notes/v2_task_selection.json`.
- Frozen hard-8 list: `configs/v2_retained_tasks.txt`.
- Explicit original list: `configs/core25_tasks.txt` (25 tasks, disjoint from
  hard-8).
- e-INFRA exact panel: `configs/einfra_panel.tsv`; runner:
  `scripts/run_einfra_panel.py`; monitor: `jobs/einfra-panel-monitor.jsonl`.
- OpenRouter add-on exact panel: `configs/openrouter_addon_models.tsv`; runner:
  `scripts/run_openrouter_addon_panel.py`; monitor:
  `jobs/openrouter-addon-monitor.jsonl`.
- Provider/error-aware summarizer: `scripts/summarize_bioterm_v2.py`.
- Paper: `paper/main.tex` and `paper/main.pdf`; the current related-work draft
  builds to 7 pages and every rendered page was visually inspected.
- Literature receipt: `notes/literature-review.md`. The closest work is
  BioAgent Bench; do not claim that BioTerm-Bench is the first bioinformatics
  agent benchmark. The defensible niche is compact fixtures, deterministic
  artifact grading, atomic-to-hard coverage, repeated reliability, and
  individual-contributor use with local or institution-hosted models.
- Last focused verification: all 37 tasks passed structural validation and all
  37 deterministic oracle runs; the full suite passed 39/39; 29 focused runner
  tests passed; Ruff passed on the
  OpenRouter runner/test changes. Repository-wide Ruff still reports 14
  pre-existing findings in legacy generator/utility scripts; do not describe
  global lint as clean unless those unrelated findings are deliberately fixed.

## Model panels

e-INFRA (exact order): `gemma4`, `gpt-oss-120b`,
`mistral-medium-3.5`, `qwen3.5-122b`, `deepseek-v4-flash`,
`deepseek-v4-flash-thinking`, `qwen3.5-int4`, `glm-5.2`, `kimi-k3`.

New OpenRouter add-on: `nvidia/nemotron-3.5-lightning`,
`thinkingmachines/inkling-small`, `meta/muse-glimmer-30b`,
`qwen/qwen3.6-35b-a3b`, `openai/gpt-5.6-luna`.

All five OpenRouter exact IDs were present on 2026-08-12. Both OpenRouter and
direct OpenAI authenticated and listed Luna. Use OpenRouter for the primary
five-model cohort so provider is controlled; use direct OpenAI only as a
separately labelled fallback/supplement. Never merge providers in one
leaderboard.

## Live experiment state at handoff

Always re-check rather than trusting these counts:

```bash
ps aux | rg '[h]arbor (run|job resume).*(einfra|openrouter-addon)|[r]un_.*panel.py'
find jobs -maxdepth 1 -type d -name 'einfra-*' -o -name 'openrouter-addon-*'
tail -20 jobs/einfra-panel-monitor.jsonl
tail -20 jobs/openrouter-addon-monitor.jsonl
```

At the timestamp above:

- all nine e-INFRA smoke jobs completed 3/3 with zero API/protocol errors;
- e-INFRA hard-8 Gemma was resumed in place and had 13/32 completed trials,
  with the fourteenth trial visibly active in `job.log`;
- `jobs/einfra-hard8-continuation.log` is backed by a waiter that starts the
  remaining e-INFRA hard-8 panel at GPT-OSS after the Gemma resume exits;
- a second waiter in `jobs/einfra-core25-continuation.log` starts the full
  e-INFRA core-25 panel only after `einfra-k4-kimi-k3` is complete;
- the OpenRouter add-on runner was active on the first Nemotron smoke trial;
  the trajectory contained real `bash_command` calls but Harbor had not yet
  emitted a result. It runs each model sequentially through smoke, hard-8 k=4,
  then core-25 k=4.

The OpenRouter runner now reuses `smoke_protocol_failures()` from the e-INFRA
runner and records `incompatible` instead of launching full sweeps when a
completed smoke trial lacks parsed `bash_command` evidence. It also reads only
the newly appended log segment when classifying failures and performs bounded
15/30/60-minute cooldown-and-resume recovery for transient signals, while
raising immediately on authentication failure. The orchestrator already
running at this timestamp loaded the pre-patch module; after its current smoke
job exits, stop/relaunch the orchestrator between jobs if either new safeguard
is needed. The live Nemotron trajectory does contain terminal tool calls, so
this specific smoke is not presently a protocol incompatibility.

The “offline” signal recorded earlier for
`deepseek-v4-flash-thinking` was a public-status metadata mismatch: the exact
API ID served and completed all smoke trials. Old Gemma/GPT-OSS “timeout” smoke
signals were false positives caused by `--timeout-multiplier`; the classifier
was tightened afterward.

## Credentials and safety

Never write or print credential values. Required environment variables:

- `EINFRA_AI_TOKEN` for e-INFRA. The runner maps it only into the Harbor child
  process credential.
- `OPENROUTER_API_KEY` for OpenRouter.
- `OPENAI_API_KEY` only for a separately labelled direct OpenAI supplement.

The e-INFRA token appeared in the original conversation and must be rotated
after the experiments. A secret-pattern regression check exists. Do not paste
tokens into this file, logs, commands committed to the repository, or paper.

The OpenRouter key authenticated on 2026-08-12 and showed ample remaining
account limit; earlier protocol failures were not a budget exhaustion event.

## Recovery policy

- Never delete or restart a partial Harbor job. Resume it:

  ```bash
  harbor job resume --job-path jobs/JOB_NAME
  ```

- e-INFRA: one model job at a time; concurrency begins at 1 and must never
  exceed 2. Any 429 means stop submissions and cool down 15, then 30, then 60
  minutes at concurrency 1. Repeated 5xx/timeouts: reduce to 1 and pause if
  already at 1. No progress for 30 minutes: inspect logs and public status,
  then resume rather than restart. A 401/403 is the only credential-renewal
  blocker.
- OpenRouter: the add-on runner is sequential at concurrency 1. Preserve and
  resume partial jobs. Its current code cools down 15/30/60 minutes and resumes
  transient failures; on 401/403 it stops only the OpenRouter lane and requests
  credential renewal.
- Never let a waiter launch a duplicate job. Inspect processes and result files
  before manually starting a continuation.

## Manual continuation commands

These commands assume the corresponding environment variable is set in the
shell. Do not inline its value.

Resume the current e-INFRA hard job if no Harbor process owns it:

```bash
OPENAI_API_KEY="$EINFRA_AI_TOKEN" \
OPENAI_API_BASE='https://llm.ai.e-infra.cz/v1/' \
harbor job resume --job-path jobs/einfra-k4-gemma4
```

Continue remaining e-INFRA hard-8 models after Gemma:

```bash
python3 scripts/run_einfra_panel.py --start-from gpt-oss-120b --skip-completed
```

Run e-INFRA core-25 after hard-8 is fully complete:

```bash
python3 scripts/run_einfra_panel.py \
  --task-list configs/core25_tasks.txt --allow-explicit-task-list \
  --full-job-prefix einfra-core25-k4 --skip-completed \
  --write-status-json jobs/einfra-core25-panel-status.json \
  --monitor-path jobs/einfra-core25-panel-monitor.jsonl
```

Resume/relaunch the OpenRouter add-on orchestrator only if neither it nor a
child add-on Harbor process is active:

```bash
python3 scripts/run_openrouter_addon_panel.py --phase both
```

Useful filters: `--only-models slug1,slug2`, `--start-from SLUG`, and
`--phase smoke|hard8|core25|both`.

## Automation

Recurring Codex heartbeat ID: `monitor-bioterm-bench-experiments`, every 15
minutes, active. Its prompt watches both provider lanes, preserves/resumes
partial jobs, and enforces the recovery policies. Update this automation rather
than creating a duplicate.

## Analysis and paper work remaining

1. Finish e-INFRA hard-8, then e-INFRA core-25.
2. Finish all five OpenRouter add-on smoke/hard-8/core-25 jobs.
3. Confirm smoke trajectories contain actual `bash_command` tool calls; a
   completed Harbor job alone is not sufficient protocol evidence.
4. Generate four separately labelled summaries: e-INFRA hard-8, e-INFRA
   core-25, OpenRouter add-on hard-8, OpenRouter add-on core-25. Do not glob
   scopes/providers together.
5. Extend label overrides and generated tables as needed. Keep API errors out
   of scored failures and exclude high-error jobs under the documented rule.
6. Refresh `notes/literature-review.md` before submission if material new work
   appears. Verified BioAgent Bench, BixBench, ScienceAgentBench, BioCoder,
   RRBench, and NIH controlled-access references are already in
   `paper/references.bib`, and the paper now contains the conservative
   individual-contributor/local-model positioning. Avoid claiming clinical
   readiness or privacy compliance.
7. Replace all “planned e-INFRA” prose with verified results only after jobs
   finish. Record unavailable/incompatible models explicitly.
8. Finalize author affiliations/contact details, add repository/archive URLs
   and a versioned release identifier, and recheck every numerical claim
   against generated tables. Decide whether the hard-8 selection table belongs
   in the main text or an appendix.
9. Run full validation:

   ```bash
   python3 scripts/validate_task.py
   bash scripts/run_oracle_all.sh
   uv run --extra dev pytest -q
   uv run --extra dev ruff check <changed Python files>
   python3 -m compileall -q scripts tests
   make -C paper clean pdf
   pdfinfo paper/main.pdf
   ```

10. Render every PDF page and inspect tables, figures, references, clipping, and
   main-text length (target 5--8 pages).

## Known risks

- The add-on OpenRouter runner is newly introduced and its smoke/recovery paths
  have focused synthetic tests, but its long-run recovery behavior has not yet
  accumulated the same live evidence as the e-INFRA runner. Inspect its
  monitor/log before assuming a partial run was resumed.
- Shared-service wall time is operational metadata, not intrinsic model speed.
- Model deployments can change; retain the provider snapshots and run dates.
- Hard-task selection used development models, so report selection bias.
- The paper must distinguish deterministic task correctness from clinical
  validity, privacy compliance, and biological interpretation.
