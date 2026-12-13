# Experiment design — 2026-08-12

## Question

When current models saturate simple bioinformatics terminal tasks, which
multi-stage tasks still distinguish capability and reliability?

## Fixed protocol

- Agent: Harbor `terminus-2`.
- Grading: deterministic binary reward; no LLM judge.
- Attempts: four per retained task in the reporting runs.
- Cohorts: small OpenRouter and scaling e-INFRA results are reported separately.
- Continuity: the original 25 tasks remain the `core-25` score.
- Primary v2 outcome: performance on the retained harder-task subset.

## Candidate selection

Twelve candidate tasks are probed at two attempts with Qwen3 14B, GPT-OSS 20B,
and Gemma 4 26B-A4B. A candidate is eligible when it has at least one scored
pass and failure and a pooled pass rate in `[0.10, 0.80]`. Infrastructure errors
do not count as scored failures. If more than eight candidates qualify, retain
at most eight while prioritizing category balance and then proximity to a 50%
pass rate. Any specification ambiguity disqualifies a task until corrected and
re-probed.

The Qwen3 14B route was selected after the original Qwen3 8B deployment became
available only through an OpenRouter provider disallowed by the account privacy
policy. Provider context-limit exceptions are preserved as operational errors
and excluded from the scored selection denominator.

Candidate fixture regeneration is frozen by
`docs/v2-hard-task-regeneration.md`; changing a seed or literal deterministic
fixture invalidates the selection receipt and requires a fresh probe.

The development models were chosen using existing results and therefore create
selection bias. They must not be presented as an untouched confirmatory cohort.

## Frozen receipt

`notes/v2_task_selection.json` is now the frozen selection receipt. It records
12 completed candidates, 65 scored attempts, 20 scored passes, 45 scored
failures, and 7 infrastructure/protocol errors.

Eight tasks are retained:

- `bam-splice-junction-support` — alignment — 1/4 scored passes, 2 errors
- `vcf-diploid-consensus` — variant — 1/6 scored passes, 0 errors
- `vcf-trio-compound-het` — variant — 1/5 scored passes, 1 error
- `vcf-multisample-qc` — qc — 2/5 scored passes, 1 error
- `rnaseq-featurecounts-matrix` — rnaseq — 2/6 scored passes, 0 errors
- `rnaseq-deseq2-contrast` — rnaseq — 2/5 scored passes, 1 error
- `kmer-contamination-mixture` — qc — 2/6 scored passes, 0 errors
- `ortholog-rbh-clusters` — search — 4/6 scored passes, 0 errors

Observed retained-set totals are 43 scored attempts, 15 passes, 28 failures,
and 5 errors, for a scored pass rate of 0.349.

Rejected tasks and reasons:

- `gtf-reconstruct-translate` — 0/5 scored passes, 1 error — too hard
- `fastq-paired-adapter-qc` — 0/6 scored passes, 0 errors — too hard
- `mini-align-call-filter` — 0/6 scored passes, 0 errors — too hard
- `metagenome-ambiguous-abundance` — 5/5 scored passes, 1 error — too easy

## Exclusion rule

A trial with a Harbor exception or missing verifier reward is an infrastructure
or protocol error, not a benchmark failure. A model job is excluded from score
tables when more than 20% of its attempts are errors or when model identity is
not an exact, recorded API identifier. Exclusions and their raw counts remain in
the failure-accounting table.

## Analysis plan for the v2 result (added 2026-08-12 20:25 UTC)

The headline v2 claim is that the retained hard subset discriminates where the
core-25 saturates. Two comparisons could support it, and only one is valid.

**Invalid:** e-INFRA hard-8 scores against the existing OpenRouter core-25
table. Model set *and* provider both differ, so any gap confounds task
difficulty with cohort and serving stack. Do not put these side by side as
evidence of difficulty.

**Valid:** the same models, on the same provider, across both scopes. The
e-INFRA panel runs a fixed model order for hard-8 and then repeats that order
for core-25, so the first N models of the core-25 sweep pair naturally with
their hard-8 jobs. Report the paired subset explicitly and state N; a model
with only one scope completed is excluded from the paired comparison and may
still appear in its own single-scope table.

**Selection transfer (held-out test).** The hard-8 tasks were retained because
they separated three development models, so their behaviour on the evaluation
panel is a genuine test of the selection rule. The per-task CSV emitted by
`summarize_bioterm_v2.py` already carries `task_floor`, `task_ceiling`, and
`discrimination`; read them directly:

- many tasks at `task_ceiling` -> selection failed, subset is saturating too;
- many at `task_floor` -> selection overshot, subset measures nothing;
- most tasks neither, with positive discrimination -> selection transferred.

Report this outcome whichever way it falls. A frozen selection that does not
transfer is a publishable negative result about the selection procedure, not a
reason to reselect tasks after seeing evaluation scores.

**Errors stay separate.** Deployment-level incompatibilities (see the
`gpt-oss-120b` harmony-tag rejection in `notes/TAKEOVER.md`) are reported as
operational outcomes with their raw counts, never folded into capability
scores, and never silently dropped.

## Concurrency: raised to 4 and reverted -- TWO JOBS DID RUN AT 4 (2026-08-13)

CORRECTION to the note below, which claimed no job ran above 2. Auditing every
`config.json` afterwards showed two jobs with `n_concurrent_trials=4`:
`einfra-core25-k4-deepseek-v4-flash` (scored, retained) and the archived
Docker-ruined `qwen3.5-122b` receipt (not scored). The reason is that the
ceiling lives in a module constant read at process start: the panel already
running had loaded 4 into memory, so reverting the file only affected processes
started afterwards, and the config audit was taken before deepseek began.
Concurrency changes queueing and wall-clock, not task content or grading, so the
scores stand; the paper now records the deviation explicitly.

## Original note: raised to 4 and reverted (2026-08-13)

The ceiling was raised from 2 to 4 at 08:00 UTC by author decision and reverted
to 2 at 08:30 UTC once the schedule turned out not to need it. **No job ever ran
above concurrency 2**: the stored `config.json` of every core-25 job records
`n_concurrent_trials` of 1 or 2, and the only job in flight during the window
was a `harbor job resume`, which carries no concurrency flag and reuses the
value stored with the job. The paper's claim of "at most two concurrent trials"
is therefore accurate for every receipt in the repository.

Kept from that episode, because both are independent improvements:

- `PANEL_INITIAL_CONCURRENCY` (starting point) is now a separate constant from
  `PANEL_START_CONCURRENCY` (the floor the panel throttles *down* to). Conflating
  them meant raising the start would have silently disabled backing off.
- `choose_next_concurrency` tested `current >= MAX_CONCURRENCY` before looking at
  provider signals, so a run already at the ceiling could never throttle down.
  Fixed and tested: a rate-limit or 5xx now drops to the floor from any level.
- The throttle-down floor stays at 1: `PANEL_START_CONCURRENCY` is the safety
  response, `PANEL_INITIAL_CONCURRENCY` is the starting point, and the two are
  now distinct constants.
- Raising the ceiling exposed a latent bug: `choose_next_concurrency` tested
  `current >= MAX_CONCURRENCY` *before* inspecting provider signals, so a run
  already at the ceiling could never throttle down. Fixed and tested; this
  mattered little at a ceiling of 2 and a great deal at 4.
