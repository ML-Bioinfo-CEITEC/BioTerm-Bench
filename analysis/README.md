# BioTerm-Bench v1.1: analysis package (state 2026-12-13 ~21:45, final model set)

Everything needed to reproduce the draft figures and numbers from raw Harbor trial folders.

## Rebuild

```bash
python3 scripts/analysis/build_matrix.py                    # results_per_model/* + models.csv -> tables
uv run --with numpy,scipy,pandas,matplotlib,statsmodels,tabulate python scripts/analysis/analyze.py
#   (--include-experimental is kept for future experimental rows; none are marked experimental now)
```

New cluster jobs are first copied with `bash scripts/cluster/sync_results.sh`; it copies finished jobs and adds the
timing block. Jobs stopped by a cap have no `finished_at`; copy those by name with `tar`, as done on 2026-12-13.

## Files

| File | Content |
|---|---|
| `models.csv` | **Model registry** (hand-maintained). Columns: id, display name, vendor, release date + source, total/active params, size class, route, origin, status, job-folder prefixes, notes. **Edit this to fix dates/sizes or change inclusion.** |
| `trials.csv` | One row per trial (6,174 rows): model, job, task, reward, exception, `counted`, `passed`, reason, agent minutes, tokens, cost |
| `counts_long.csv` | model × task: attempts, passes (counted trials only); input to IRT/GLMM |
| `matrix_passrate.csv` | model × task pass rate (wide) |
| `model_summary.csv` | Per model: coverage, attempts per task, pass rate + Wilson 95% CI, old-52 vs new-3, timeouts, context overflows, uncounted infra errors, median agent minutes |
| `irt_items.csv`, `irt_models.csv` | 2PL item parameters (a, b, SEs) and model abilities (EAP θ, SD) |
| `stats_summary.md` | Auto-generated regression and IRT summary |
| `figures/fig1_passrate_vs_date.{png,pdf}` | Pass rate vs release date, by size class |
| `figures/fig2_irt_ability_vs_date.{png,pdf}` | IRT ability vs release date |
| `figures/fig3_irt_items.{png,pdf}` | Item difficulty vs discrimination; the 3 new tasks highlighted |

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

## Headline numbers (included models, 2026-12-13)

45 models, 5,415 counted trials. Breakdown:
- Kuba's 10 eInfra models and Anna's 4 OpenRouter models: k = 4.
- 11 stronger overnight models + Flint: k ≈ 2.
- The rest: k = 1.

Mistral Medium 3.5 has 52 tasks only: eInfra was down when the new tasks ran.

Among the 38 models with a known size, release date and log2(size) are almost uncorrelated (Spearman −0.07). That is the reason the older large models (Qwen2.5-72B, Llama 3.3 70B, DeepSeek-V3) and Gemma 4 12B were added.

| Analysis | Release date (per year) | Size (per doubling of total params) |
|---|---|---|
| Model-level OLS on empirical logit (n = 38, HC3) | +3.17 logit, SE 0.23 | +0.52, SE 0.15 (R² 0.87) |
| Trial-level Bayesian binomial GLMM, random task + model | +4.5 logit, posterior SD 0.11 | +0.77, SD 0.05 |

- Size alone explains nothing (R² 0.00), because the old models are large and the new ones mid-size.
- **Conclusion:** release date dominates; at a fixed date, larger is better.

**2PL IRT:** the 3 new stat-genetics tasks are among the harder items.

| Task | Difficulty b | Discrimination a |
|---|---|---|
| statgen-gwas-c | 0.90 | 1.9 |
| statgen-prs-b | 0.55 | 1.5 |
| statgen-qc-pca-c | 0.20 | 1.6 |

Only `kmer-genome-profile` (b 3.5) and `assembly-vs-reference-sv` (b 2.1) are harder; these are David's 2 tasks.

## Laptop vs cloud (Inkling 2 Mini)

- **Laptop:** Ollama, Unsloth UD-Q4_K_M, 32k context, Apple M4 32 GB.
  - 0.76 on 55 tasks, k = 1, standard limits.
  - Median 12.1 agent minutes per trial; 20/55 trials timed out.
  - Of 13 fails, 11 were timeouts.
- **Cloud:** OpenRouter, k = 4: 0.90; median 0.8 min.
- **Agreement:** laptop = cloud-majority outcome on 43/55 tasks.
- **60-min re-run** of the laptop fails: stopped after 2 of 13 tasks (battery). cigar-consumption-ledger-c passed; assembly-vs-reference-sv still failed. Resume with `scripts/local/inkling_t60.sh`.
- A Qwen3.8-27B laptop run (~6 tok/s) was started and stopped. Its partial results are not used.

## Known caveats / TODO

- **Release dates are proxies** (first OpenRouter listing / HF repo creation). Check against vendor announcements: Devstral Small 2, Qwen3.8-Flash-Next, Gemma 4 (eInfra variant assumed 31B), Mistral Medium 3.5 (no date).
- **Sizes are missing** for the large eInfra models (GLM-5.3, GLM-5.3-Flash, Qwen3.8-Flash-Next, DeepSeek V4.1 Flash, Kimi K3.1 Pro, Ergo, Mistral Medium 3.5). They are left out of the size regressions.
- **Few tasks missing for some models:** Qwen3-14B, Nemotron 3 Nano and Granite 4.2 8B miss 1 task; DeepSeek-V3 misses 3 (infra errors). See `model_summary.csv` → `missing_tasks`.
- **Different routes / providers and quantisations** (DeepInfra fp8 etc.); details in `notes/model-panel-candidates-2026-12.md`.
- **Agent wrapper:** Anna and Kuba ran `TimedTerminus2`, we ran `terminus-2` plus reconstructed timing (`scripts/cluster/add_timing.py`). The agent logic is the same; tool-time numbers are approximate (±20%).
- **Figure labels** still overlap a little in dense clusters. The final figure needs manual label tuning or an inset.
