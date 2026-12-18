# BioTerm-Bench v1.1: analysis package (state 2026-12-13 ~21:45, final model set)

Everything needed to reproduce the draft figures and numbers from raw Harbor trial folders.

## Rebuild

```bash
python3 scripts/analysis/build_matrix.py                    # results_per_model/* + models.csv -> tables
uv run --with numpy,scipy,pandas,matplotlib,statsmodels,tabulate python scripts/analysis/analyze.py
#   (--include-experimental is kept for future experimental rows; none are marked experimental now)
uv run --with numpy,pandas,matplotlib python scripts/analysis/timing.py   # time analysis (fig4, fig5)
python3 scripts/analysis/outcome_table.py                                  # task x model table (after the two above)
#   reads results_per_model/ if present, otherwise the committed analysis/timing_trials.csv
```

New cluster jobs are first copied with `bash scripts/cluster/sync_results.sh`; it copies finished jobs and adds the
timing block. Jobs stopped by a cap have no `finished_at`; copy those by name with `tar`, as done on 2026-12-13.

## Files

| File | Content |
|---|---|
| `models.csv` | **Model registry** (hand-maintained). Columns: id, display name, vendor, release date + source, total/active params, size class, route, origin, status, job-folder prefixes, notes. **Edit this to fix dates/sizes or change inclusion.** |
| `trials.csv` | One row per trial (9,862 rows, all registered models): model, job, task, reward, exception, `counted`, `passed`, reason, agent minutes, tokens, cost |
| `counts_long.csv` | model × task: attempts, passes (counted trials only); input to IRT/GLMM |
| `matrix_passrate.csv` | model × task pass rate (wide) |
| `model_summary.csv` | Per model: coverage, attempts per task, pass rate + Wilson 95% CI, old-52 vs new-3, timeouts, context overflows, uncounted infra errors, median agent minutes |
| `irt_items.csv`, `irt_models.csv` | 2PL item parameters (a, b, SEs) and model abilities (EAP θ, SD) |
| `stats_summary.md` | Auto-generated regression and IRT summary |
| `figures/fig1_passrate_vs_date.{png,pdf}` | Pass rate vs release date, by size class |
| `figures/fig2_irt_ability_vs_date.{png,pdf}` | IRT ability vs release date |
| `figures/fig3_irt_items.{png,pdf}` | Item difficulty vs discrimination; the 3 new tasks highlighted |
| `timing_trials.csv` | One row per counted trial of an included model: agent wall time split into LLM / tool / other seconds, LLM turns, command batches, requested wait, output tokens |
| `timing_models.csv` | Per model: LLM and tool share, seconds per LLM call, output tokens per LLM second, tool seconds per command batch, mean time per solved trial by component, task-adjusted relative times with 95% CI |
| `timing_summary.md` | Auto-generated time analysis summary |
| `task_model_outcomes.csv` | **One row per model x task** (numbers behind paper Figures 3 and 4): attempts, passes, failures split into wrong output / timeout / context overflow, passes at the time limit, uncounted infrastructure errors by type, mean agent minutes (all attempts and passed ones, split LLM / tool / other), LLM requests, tokens. `status` marks included vs excluded/laptop rows |
| `figures/fig4_timing_breakdown.{png,pdf}` | Mean agent time per solved trial, split LLM / tool / other, 42 models with ≥5 solved trials |
| `figures/fig5_speed_strong_models.{png,pdf}` | Task-adjusted relative time per solved task (total, LLM, tool) for the 16 models with pass rate ≥0.85 |

## Counting rules (decisions by Petr)

- **Attempt:** the verifier produced a reward. This includes agent-timeout trials, whose output is still graded. An agent timeout without a reward counts as a fail.
- **Context-window overflow counts as a FAIL** (2026-12-13; e.g. Qwen2.5-72B on DeepInfra's 32k window).
- **Infrastructure errors are not attempts:** environment start timeout, pod/runtime errors, rate limits, cancellations, provider 5xx/4xx. They were re-run as separate "fill" jobs until every model covered (almost) all 55 tasks.
- **Several job folders per model are merged:** base, `-fill-v11`, `-fill-v11b`, `-fill-v11c`, `-a2` (attempt 2), `-v11new` (the 3 new tasks for Anna/Kuba models).
- **Excluded from the statistics:**
  - **Budget-guard stops** (`status=excluded-budget`): Qwen3-4B-Instruct-2507, Qwen3-8B, Qwen3.5-4B, Ministral 3B/8B/14B, Llama 4 Scout. The paper must name them.
  - **Serving artefact** (`excluded-serving`): Nemotron 3 Nano 4B (43/55 trials with agent parse errors; no vLLM reasoning parser).
  - **Replaced routes** (`excluded-route`): Flint v1.1 OpenRouter free tier (rate limits), replaced by self-hosted Flint; Qwen3-32B OpenRouter (rate limits), replaced by the HF-router run.
  - **Laptop runs** (`laptop`), compared separately (see below).
  - **Phase-5 small models** (`experimental`), until Petr decides.

## Headline numbers (included models, final data 2026-12-15)

45 models, 8,833 counted trials; every model covers all 55 tasks. Attempts per task: 4 for 27 of the 44 hosted paper
configurations plus most 2026 models; at least 3 on average for 37; about 2 for Qwen2.5-72B, Llama 3.3 70B, Gemma 3 27B,
Mistral Small 3.1 and Magistral. Repeat attempts come from phases 6-8 (`notes/phase6-status-2026-12-14.md`).

All 45 included models now have a size and a date (2026-12-18: sizes of the seven e-INFRA CZ models taken from the public Hugging Face checkpoints of the same name, Mistral Medium 3.5 dated by its first OpenRouter listing). Release date and log2(size) are weakly correlated (Spearman 0.25). Before that update (38 models) they were almost uncorrelated (−0.07), which is the reason the older large models (Qwen2.5-72B, Llama 3.3 70B, DeepSeek-V3) and Gemma 4 12B were added.

| Analysis | Release date (per year) | Size (per doubling of total params) |
|---|---|---|
| Model-level OLS on empirical logit (n = 45, HC3) | +3.10 logit, SE 0.21 | +0.33, SE 0.07 (R² 0.88) |
| Trial-level Bayesian binomial GLMM, random task + model | +4.26 logit, posterior SD 0.07 | +0.60, SD 0.02 |

- Date alone R² 0.82; size alone R² 0.21. Size alone is weaker than date because the old models are large and many new ones mid-size.
- **Conclusion:** release date dominates; at a fixed date, larger is better.

**2PL IRT:** the 3 new stat-genetics tasks are among the harder items.

| Task | Difficulty b | Discrimination a |
|---|---|---|
| statgen-gwas-c | 1.26 | 2.2 |
| statgen-prs-b | 0.78 | 1.5 |
| statgen-qc-pca-c | 0.68 | 1.9 |

`kmer-genome-profile` (b 3.76) and `assembly-vs-reference-sv` (b 2.41), David's 2 tasks, are the hardest.
The paper's own IRT fit (`final_paper/v1.1-timing/irt.py`, values above) differs slightly from `analyze.py`'s quadrature fit.

## Laptop vs cloud (Inkling 2 Mini)

- **Laptop:** Ollama, Unsloth UD-Q4_K_M, 32k context, Apple M4 32 GB.
  - 0.76 on 55 tasks, k = 1, standard limits.
  - Median 12.1 agent minutes per trial; 20/55 trials timed out.
  - Of 13 fails, 11 were timeouts.
- **Cloud:** OpenRouter, k = 4: 0.90; median 0.8 min.
- **Agreement:** laptop = cloud-majority outcome on 43/55 tasks.
- **60-min re-run** of the laptop fails: stopped after 2 of 13 tasks (battery). cigar-consumption-ledger-c passed; assembly-vs-reference-sv still failed. Resume with `scripts/local/inkling_t60.sh`.
- A Qwen3.8-27B laptop run (~6 tok/s) was started and stopped. Its partial results are not used.

## Agent time: LLM inference vs tool execution (`timing.py`)

Definitions (per trial, from the API request times and the trajectory timestamps, `scripts/cluster/add_timing.py`,
applied the same way to every trial):
- **LLM time:** the sum of the API request times, i.e. waiting for the inference endpoint (including queueing).
- **Tool time:** from the model's answer to the next request: the commands running in the task container, including
  the wait the agent itself asked for (the `duration` on each command).
- **Other:** wall time minus both (agent overhead, retried requests, a request cut off at the time limit).

Checked against the timing Anna's and Kuba's TimedTerminus2 agent recorded itself (345 trials): LLM and wall time
identical, tool time 11% higher in the reconstruction because agent-side work between steps lands in tool time.
All commands ran on the same CERIT cluster, so tool time is comparable between models; LLM time is model *plus*
serving route (provider, GPU, load) and is "as deployed", not a property of the weights.

Results (8,833 counted trials of the 45 included models):
- **The LLM dominates:** 74% of all agent time (85% on solved trials); tool execution 24% (13%); other 3%.
  Per model the LLM share ranges 31–97%.
- **Tool time is mostly requested waiting:** the agents' own `duration` settings make up 79% of tool time.
  Older models ask to wait much longer: Mistral Small 3.1 spends 33 s of tool time per command batch, Gemma 3 24 s,
  Mistral Nemo 19 s, against 1.6–8 s for the 2026 models.
- **A solved task takes a median 1.3 min** (IQR 0.7–2.6) and 6 LLM turns.
- **Speed is only weakly related to accuracy:** task-adjusted time per solved task vs pass rate, Spearman −0.33 (42 models);
  stronger models tend to be somewhat faster.
- **Among the strongest models (pass ≥0.85, Fig. S2 of the paper)**, the fastest need about 0.55–0.75× the panel's typical
  time (Inkling 2 Mini 0.55, Ergo 0.58, Qwen3.8-27B 0.68–0.72); the slowest are large eInfra models with slow LLM calls
  (Kimi K3.1 Pro 3.8×, ~100 s per call; GLM-5.3 1.55×; DeepSeek V4.1 Flash 1.2×). Their tool time is among the lowest (0.3–0.45×).
- **Same model, two routes:** Qwen3.8-27B via OpenRouter 0.68× and via eInfra 0.72×.

## Known caveats / TODO

- **Release dates are proxies** (first OpenRouter listing / HF repo creation). Check against vendor announcements: Devstral Small 2, Qwen3.8-Flash-Next, Gemma 4 (eInfra variant assumed 31B), Mistral Medium 3.5 (no date).
- **Sizes are missing** for the large eInfra models (GLM-5.3, GLM-5.3-Flash, Qwen3.8-Flash-Next, DeepSeek V4.1 Flash, Kimi K3.1 Pro, Ergo, Mistral Medium 3.5). They are left out of the size regressions.
- **No missing tasks** after phase 8; attempts per task still vary between models (1–5 per cell, see `counts_long.csv`).
- **Different routes / providers and quantisations** (DeepInfra fp8 etc.); details in `notes/model-panel-candidates-2026-12.md`.
- **Agent wrapper:** Anna and Kuba ran `TimedTerminus2`, we ran `terminus-2`. The agent logic is the same. The time
  analysis recomputes timing the same way for all trials (see above), so it does not mix the two definitions.
- **Figure labels** still overlap a little in dense clusters. The final figure needs manual label tuning or an inset.
