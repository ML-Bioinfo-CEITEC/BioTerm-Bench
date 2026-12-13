# Paper claim ledger

## Verified from existing local Harbor receipts

- The released core contains 25 deterministically graded tasks across six
  categories.
- The frozen harder-task receipt contains 12 completed candidates, 8 retained
  tasks, 65 scored development attempts, 20 scored passes, 45 scored failures,
  and 7 infrastructure/protocol errors.
- The retained tasks are `bam-splice-junction-support`,
  `vcf-diploid-consensus`, `vcf-trio-compound-het`, `vcf-multisample-qc`,
  `rnaseq-featurecounts-matrix`, `rnaseq-deseq2-contrast`,
  `kmer-contamination-mixture`, and `ortholog-rbh-clusters`.
- The retained hard subset contributes 43 scored development attempts, 15
  scored passes, 28 scored failures, and 5 errors, for an observed scored pass
  rate of 0.349.
- The current repeated OpenRouter set has 23 jobs: 8 included, 9 excluded for
  protocol-failure error rate above 20%, and 6 excluded as unfinished.
- Across the eight included jobs, scored-attempt mean reward ranges from 0.131
  to 0.969.
- Gemma 4 26B-A4B has 95/98 successful scored attempts, two operational errors,
  and pass@4 of 25/25 on the core-25 job.
- Qwen3.5 9B has 86/98 successful scored attempts, two operational errors, and
  pass@4 of 25/25 on core-25.
- GPT-OSS 20B has 52/100 successful attempts and pass@4 of 23/25 on core-25.
- The Mistral Small 3.1 job showing zero reward and $99.107 reported cost is a
  protocol failure: all 100 attempts have `AgentTimeoutError`, with 278,873,813
  aggregate input tokens. It is excluded from capability scores and retained in
  failure accounting.

- Failure-mode taxonomy over the 319 scored failures in the eight included
  jobs: 68 missing outputs (21.3%), 112 structurally invalid (35.1%), and 139
  structurally valid but incorrect (43.6%). Computed by
  `scripts/summarize_failure_modes.py` from each trial's
  `verifier/test-stdout.txt`; per-trial receipt in
  `paper/generated/failure_modes_openrouter_k4.csv`. Zero unclassified.
- Of the nine jobs excluded for high error rate, eight have error rate >= 0.97
  and the ninth is 0.60, so the 20% threshold is not load-bearing.

These values must be regenerated from raw jobs by the v2 summarizer before the
final manuscript is frozen.

## Verification log

- 2026-08-12 20:17 UTC: every numerical claim in `main.tex` was rechecked
  against freshly regenerated tables (23 jobs / 8 included / 15 excluded with
  9 protocol + 6 unfinished; Gemma 4 26B-A4B 25/25 and 25/25; Qwen 3.5 9B
  25/25 pass@4; Gemma 4 31B 24/25; GPT-OSS 20B 11/25 -> 23/25; category
  pass@4 0.750/0.688/0.675 rendered as 0.75/0.69/0.68). All matched.
- First hard-8 data point (e-INFRA Gemma 4, 32/32 trials, 0 errors): mean
  reward 0.688, pass@1 5/8, pass@4 7/8. Per-task means 0.00 for
  `bam-splice-junction-support`, 0.25 for `vcf-multisample-qc` and
  `vcf-trio-compound-het`, 1.00 for the other five. Contrast with the same
  family's 25/25 saturation on core-25.

## Hard-8 interim observation (2026-08-13 ~23:20 UTC, 3+3 models)

At pass@4 the retained subset is close to ceiling: all three e-INFRA models
solve 4 of 8 tasks and all three OpenRouter models solve 7 of 8. Only
`bam-splice-junction-support` resists (mean 0.17 e-INFRA, 0.08 OpenRouter;
1/3 models pass@4 in each cohort). Mean reward nonetheless spans 0.08-1.00, so
the subset separates models on *reliability* rather than on eventual
solvability. Read this as the frozen selection transferring only partially --
tasks that are hard single-shot but largely recoverable within four attempts.
Do not write this into the paper until all 9 + 5 models are in; with three
models per cohort "every model passes" is weak evidence of a ceiling.

## OpenRouter hard-8 cohort COMPLETE (2026-08-13 01:03 UTC, n=5, 160 trials, 0 errors)

Verified from `paper/generated/openrouter-addon-hard8/`:

- GPT-5.6 Luna, Inkling Small, Muse Glimmer 30B: all 7/8 pass@1, 7/8 pass@4,
  mean 0.875. Qwen 3.6 35B-A3B 6/8, 7/8, 0.719. Nemotron 3.5 Lightning 5/8,
  8/8, 0.531.
- 7 of 8 tasks are at `task_ceiling` (all five models pass@4). The subset does
  not discriminate among these models at pass@4; three of five tie exactly.
- `bam-splice-junction-support` scored 0 in 19 of 20 attempts. The lone pass is
  one Nemotron attempt, i.e. the model with the *lowest* mean reward, so the
  task's discrimination is negative and rests on a single trial.
- Discrimination survives only in reliability: mean reward 0.531-0.875, pass@1
  5/8-7/8, while pass@4 is nearly flat.
- Cost (legitimately reported for this billed provider): Luna $0.15 is both
  cheapest and top-scoring; Muse Glimmer $1.94 is 13x dearer for the same score.

Conclusion to write up: the frozen selection did **not** transfer to this
panel. Report as a falsification of the selection rule, not as a reason to
reselect tasks after seeing evaluation scores.

## First paired scope comparison (2026-08-13 03:03 UTC)

Nemotron 3.5 Lightning, OpenRouter, both scopes complete:

| scope | pass@1 | pass@4 | mean reward |
|---|---|---|---|
| core-25 | 22/24 = 0.917 | 25/25 = 1.000 | 0.889 |
| hard-8 | 5/8 = 0.625 | 8/8 = 1.000 | 0.531 |

Second paired model (Inkling Small, OpenRouter, both scopes complete):
core-25 pass@1 1.000, pass@4 1.000, mean 1.000 (100/100 trials passed);
hard-8 pass@1 0.875, pass@4 0.875, mean 0.875.

KEY QUANTITATIVE RESULT: the hard subset roughly triples the separation
between these two paired models. Mean-reward gap on core-25 is 0.111
(1.000 vs 0.889); on hard-8 it is 0.344 (0.875 vs 0.531). Provider and model
are held constant, so neither serving stack nor model set confounds it.

Also: Inkling is deterministic on hard-8 (pass@1 = pass@4 = mean = 0.875 --
seven tasks solved on every attempt, one failed on every attempt), while
Nemotron swings 0.625 -> 1.000. Two models with near-identical core-25 pass@4
profiles behave oppositely under repetition.

Interpretation to use in the paper: the hard subset shifted difficulty into
*reliability*, not *solvability*. Mean reward falls 40% relative and pass@1
falls from 0.917 to 0.625, while pass@4 is 1.000 on both scopes. This is a
stronger and more accurate framing than "the selection did not transfer",
which was drafted from the OpenRouter cohort alone. Confirm the pattern on
further paired models before generalizing from n=1.

## Data-provenance note (2026-08-13 08:05 UTC)

CORRECTED 2026-08-13 10:20 UTC: `einfra-core25-k4-mistral-medium-3.5` finished
100/100 with **zero** errors. The resume re-ran the two trials killed by the
deliberate panel restart, so the job carries no contamination at all. The
original note below is retained for provenance.

Superseded note: `einfra-core25-k4-mistral-medium-3.5` carries 2 error trials
caused by the deliberate panel restart, not by the model or the provider. The job was resumed, not restarted, so its 16 completed trials
were kept. Error trials are excluded from scored denominators, so the capability
estimate is computed over the remaining clean attempts and is unbiased; the 2%
error rate is far below the 20% exclusion threshold. Do not describe these as
provider instability in the paper.

## Size vs recency as predictors (2026-08-13, n=8 scored e-INFRA models)

Spearman, computed by scipy (ties handled), from
`configs/model_release_dates.tsv` + `configs/einfra_panel.tsv` + the hard-8
model CSV:

| predictor | rho | p |
|---|---|---|
| weight memory vs mean reward | +0.77 | 0.027 |
| release date vs mean reward | +0.53 | 0.180 |
| weight memory vs release date | +0.76 | 0.029 |

Excluding the single 2025 model (gpt-oss-120b): size +0.65 (p=0.115), date
+0.29 (p=0.531) -- neither significant.

Saturation: models >=130 GB score 0.800-0.875 (mean 0.833, n=4); models <130 GB
score 0.433-0.806 (mean 0.630, n=4).

**Correction of an earlier draft claim.** The paper previously asserted that
"capability does not follow the hardware ladder", which was written from
eyeballed pairs (Gemma 4 beating two larger models) and is contradicted by the
rank correlation. Corrected to: larger is better on average, the relationship
saturates above ~130 GB, and individual inversions are large. Size and recency
are confounded in this panel and cannot be separated at n=8.

Release dates are from vendor/press sources gathered 2026-08-13 and are marked
in the config as requiring verification against vendor model cards before
publication.

## Pending

- All nine e-INFRA model scores.
- Hard-subset confidence intervals and task discrimination estimates.
- Failure taxonomy for the retained hard tasks (tooling exists; needs the
  hard-8 jobs to finish).

## Budget guard exclusions (decided 2026-12-12)
- Each model had a cap of $5 per attempt (budget_guard.py prices finished trials; HF endpoints get a wall-clock cap =
  $5 / GPU $/h). Models stopped by the guard are excluded and must be named in the paper: Qwen3-4B-Instruct-2507
  (49/52 scored, 0.02), Qwen3-8B (43/52, 0.05), Ministral 3B (9/52, 0.00; 73M input tokens from runaway contexts).
- Ministral 8B (30/52 scored, 0.17; 41M input tokens) was also stopped by the guard at 13:50 → excluded.
