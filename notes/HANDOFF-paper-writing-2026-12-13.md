# Handoff to the paper-writing agent (2026-12-13)

> **Update 2026-12-15 (read first): section 7 describes the current state.** The draft now exists and is built from the
> FINAL data (45 configurations, 8,833 counted attempts, no further runs). Numbers in sections 3-4 below are from 13 Dec
> and are superseded; take every number from `analysis/` or from the draft in `final_paper/v1.1-timing/`.

You will write the first rough draft of the BioTerm-Bench paper. This file is your entry point. Everything
numeric comes from `analysis/` (see `analysis/README.md`). **Do not copy numbers from the August draft
(`paper/main.tex`) or from `notes/paper-claims.md`.** Those describe the obsolete v1.0 / summer runs.

## 1. Target and story (from Petr)

- **Journal:** Frontiers in Genetics, section Computational Genomics. Article type: Brief Research Report.
  - Limits: ≤ 4,000 words and ≤ 4 figures/tables; the supplement is unlimited.
  - Submitted to the Research Topic on omics-based dissection of complex traits. Hence v1.1 adds 3
    statistical-genetics tasks (genotype QC/PCA projection, covariate-adjusted GWAS, polygenic score).
- **Story:**
  - Routine bioinformatics terminal work used to need a specialist.
  - Today a small open-weight model (≤ 40B, runnable on a laptop or one consumer GPU) does it.
  - We document the change over ~2.5 years of model releases (Jul 2024 → Dec 2026) and separate **release date**
    from **model size**.

## 2. What the benchmark is (v1.1, 55 tasks)

- **Tasks:**
  - 50 frozen v1.0 tasks, in `tasks/`; `dataset.json` lists the frozen set.
  - 2 harder tasks by David Kouřil (`assembly-vs-reference-sv`, `kmer-genome-profile`; branch `origin/dvdkouril/new-tasks`).
  - **3 new v1.1 tasks:** `statgen-prs-b`, `statgen-gwas-c`, `statgen-qc-pca-c`.
- **New-task design:** `notes/statgen-v1.1-design.md`, covering synthetic data, licence, inputs and outputs, reference
  solution, grading, the planted wrong solutions, screening, selection and risks.
  - Generator: `scripts/statgen/generate.py`; reference library: `scripts/statgen/reflib.py`.
  - The 7 unselected candidates are in `tasks_candidates/`.
- **Harness:** Harbor 0.25.0 with the Terminus-2 agent.
  - Each trial runs in a container: `bioterm-base:v1`, or `bioterm-rnaseq:v1` for 4 tasks.
  - The agent has a per-task time limit of 10–20 min.
  - Grading is deterministic: a binary reward, from an answer key embedded in `tests/check.py`.

## 3. Model panel and how it was run

The full list is in `analysis/models.csv`: 45 included models, plus excluded and laptop rows, each with status and notes.

| Origin | Models | Route | Attempts per task | When |
|---|---|---|---|---|
| Kuba (e-INFRA CZ LLM service) | 10 large/reference models (Kimi K3.1 Pro, Ergo, DeepSeek V4.1 Flash, GLM-5.3, GLM-5.3-Flash, Qwen3.8-27B, Qwen3.8-Flash-Next, Mistral Medium 3.5, Gemma 4, gpt-oss-120b) | eInfra API | 4 | Dec 6–10; 3 new tasks Dec 12 |
| Anna (OpenRouter) | Qwen4-35B-A3B, Qwen3.8-27B, Inkling 2 Mini, Muse Glimmer 30B | OpenRouter | 4 | Dec 6–10; 3 new tasks Dec 12 |
| Overnight panel (Petr) | 26 ≤ 40B models released Jul 2024 – Nov 2026 | HF router (pay per token), OpenRouter, or our own HF Inference Endpoints (vLLM) | 1, or ≈ 2 for the 11 stronger ones | Dec 11–13 |
| Flint v1.1 | 40B / 2.5B active MoE | Self-hosted with the vendor's SGLang kit on an HF H200 endpoint | ≈ 2 | Dec 12–13 |
| Phase 4 (age vs size) | Gemma 4 12B (recent small); Qwen2.5-72B, Llama 3.3 70B, DeepSeek-V3 (older large) | HF endpoint / HF router | 1 | Dec 13 |
| Phase 5 (recent small) | Gemma 4 E4B (included); Qwen3.5-4B and Nemotron 3 Nano 4B (excluded, see §6) | HF endpoints | 1 | Dec 13 |

All task containers ran on the CERIT-SC Kubernetes cluster (namespace `simecek-ns`, about 9 concurrent task pods).
Operational logs:
- `notes/overnight-status-2026-12-11.md` (hourly log)
- `notes/phase2-status-2026-12-12.md`
- `notes/phase2-status-2026-12-13.md`
- `notes/HANDOFF-cluster-pilot-2026-12-11.md`

Scripts are in `scripts/cluster/`: `overnight.sh`, `phase2.sh` … `phase5.sh`, `run_hf_model.py`, `budget_guard.py`,
`missing_tasks.py`.

### Facts the Methods section must state

1. **Budget guard.** Each model had a cap of $5 per attempt over the 52/55 tasks:
   - token-priced routes: priced from tokens, killed when exceeded;
   - self-hosted endpoints: a wall-clock cap = budget / GPU $/h.

   Models stopped by the guard are **excluded and named**:
   - Qwen3-4B-Instruct-2507, Qwen3-8B and Qwen3.5-4B (wall-clock; Qwen3.5-4B at 52/55 tasks);
   - Ministral 3B, 8B and 14B (runaway contexts; Ministral 3B used 73M input tokens);
   - Llama 4 Scout (58M input tokens, 0/47 passed).
2. **Exception, approved by Petr:** Mistral Small 3.1 got ~$22 in total to complete all 55 tasks.
3. **What counts as an attempt.**
   - A graded trial counts.
   - Agent timeout = fail.
   - Context-window overflow = fail.
   - Infrastructure errors are not attempts and were re-run: environment start timeouts from pod-quota contention,
     provider rate limits and 5xx, pod errors.
4. **Provider changes during the run** (same weights):
   - Qwen3-32B moved from OpenRouter (rate-limited) to the HF router (DeepInfra, 40,960-token window, `max_tokens` 16,384);
   - Nemotron 3.5 Lightning moved from DeepInfra to CoreWeave for its refills;
   - Qwen2.5-72B: DeepInfra 32k window, `max_tokens` 8,192.
5. **Flint:** Anna's OpenRouter free-tier run (109/208 rate-limited) was replaced by self-hosting.
6. **Mistral Medium 3.5** has 52 tasks only. The eInfra endpoint was down when the 3 new tasks ran; that job was invalidated.
7. **Agent wrapper.** Anna and Kuba used `TimedTerminus2`; our runs used `terminus-2`, with the timing block reconstructed afterwards (agent logic identical).
8. **Release dates** are proxies (first OpenRouter listing or HF repo creation). A few need checking; see `analysis/README.md`.
9. **Max output tokens per call** was 32,768 in our runs; Anna and Kuba set no cap.

## 4. Results to report (from `analysis/stats_summary.md`, `model_summary.csv`, figures)

- **Fig. 1:** pass rate vs release date, coloured by size class: `analysis/figures/fig1_passrate_vs_date.pdf`.
  - Models released before mid-2025 score 0.00–0.28.
  - Late-2025 / early-2026 models score 0.32–0.62 (Nemotron 3 Nano 0.32, GLM-4.7-Flash 0.45, Devstral Small 2 0.62).
  - The best 2026 ≤ 40B models reach 0.90–0.96 (Qwen3.6-27B, Qwen3.8-27B, Qwen4-35B-A3B, DaisyRose, Muse Glimmer,
    Inkling 2 Mini), matching the large reference models (0.95–0.99). Within 2026 the spread is wide (0.50–0.96);
    the small ones are lowest.
  - gpt-oss-120b (Aug 2025) is 0.56.
- **Date vs size:**
  - Release date and log2(size) are nearly uncorrelated in the panel (Spearman −0.07), because older large models
    were added deliberately.
  - Model-level OLS on empirical logit (n = 38): release date +3.17 logit per year (SE 0.23); size +0.52 per doubling
    (SE 0.15); R² 0.87. Size alone: R² 0.00.
  - Trial-level Bayesian GLMM with random task + model: +4.5 logit per year; +0.77 per doubling.
  - **Conclusion:** the improvement is driven by newer models, not bigger ones. At a fixed date, larger still helps
    moderately.
- **Small recent models:**
  - Granite 4.2 8B (Aug 2026) 0.77.
  - Gemma 4 12B (May 2026) 0.55.
  - Qwen3.5-9B (Mar 2026) 0.50.
  - Old small models are 0.00–0.05.
  - Gemma 4 E4B (Mar 2026, 8B total / ~4B effective) 0.13.
- **IRT (2PL, binomial MML):** Fig. 2 shows ability vs date; Fig. 3 shows item parameters.
  - The 3 new stat-genetics tasks sit among the harder, discriminating items (b 0.2–0.9, a 1.5–1.9).
  - Only David's 2 tasks are harder.
- **New tasks by model:** in `model_summary.csv`, column `pass_rate_new3`.
  - Pre-2026 models: 0 (two exceptions at 1/6).
  - 2026 frontier models: 0.8–1.0.
- **Laptop (Inkling 2 Mini, 4-bit, Ollama, M4 32 GB):**
  - 0.76 vs 0.90 in the cloud.
  - The gap is mainly speed: median 12 vs 0.8 agent-minutes per trial; 11/13 fails are timeouts; laptop and cloud
    agree on 43/55 tasks.
  - This supports "runs on a laptop", with the time limit as the binding constraint.
- **Agent time (new, 2026-12-14; details in `analysis/README.md` → "Agent time", numbers in
  `analysis/timing_summary.md`):**
  - LLM inference is 75% of agent time (86% on solved tasks); tool execution 23% (12%).
  - Tool time is mostly waiting the agent asked for (81%); older models ask to wait far longer per command.
  - A solved task takes a median 1.3 min and 6 LLM turns. Speed barely tracks accuracy (Spearman −0.14).
  - Among models with pass rate ≥0.85, Inkling 2 Mini, Ergo and Qwen3.8-27B are fastest (0.6–0.75× the panel);
    Kimi K3.1 Pro is slowest (4.2×) because of slow LLM calls on eInfra, while its tool time is the lowest.
  - Figures: `analysis/figures/fig4_timing_breakdown.pdf` (all models, supplement) and
    `analysis/figures/fig5_speed_strong_models.pdf` (strong models; could replace Fig. 3 in the main text or go to
    the supplement — the article type allows 4 figures/tables).
  - **Must say in Methods:** LLM time includes the serving route (provider, GPU, load), so it describes the model
    as deployed; tool time is comparable because all commands ran on one cluster.
- **Variability:** k = 2 attempts for the 11 stronger overnight models agree closely with attempt 1
  (e.g. Qwen3.6-27B 0.96, DaisyRose 0.98, Gemma 4 26B 0.84).

## 5. Open items for Petr (ask, don't guess)

- Confirm release dates and sizes for the large eInfra models and the Gemma 4 eInfra variant.
- Re-run Mistral Medium 3.5's new tasks when eInfra is back.
- The laptop 60-min re-run is incomplete (2/13).
- Authors and affiliations: the August TODO lists Petr Šimeček and Vojtěch Bystrý (CEITEC MU); add Anna Molíková,
  Jakub (Kuba), David Kouřil? Ask.
- Data and code availability: repo URL and archive DOI.

## 6. Final inclusion decision for the last-added models (Petr, 2026-12-13 ~21:45, no new runs)

The models added on Dec 13 (phases 4 and 5) were run to separate release date from size. Final status
(also in `analysis/models.csv`, column `status`):

| Model | Released | Size | Tasks | Pass rate | Status | Why |
|---|---|---|---|---|---|---|
| Gemma 4 12B | May 2026 | 12B | 55/55 | 0.55 | **included** | recent ~12B point |
| Gemma 4 E4B | Mar 2026 | 8B (~4B effective) | 55/55 | 0.13 | **included** | recent small; complete within budget |
| Qwen2.5-72B | Sep 2024 | 72B | 55/55 | 0.09 | **included** | older large; 1 context overflow counted as fail |
| Llama 3.3 70B | Dec 2024 | 70B | 55/55 | 0.02 | **included** | older large |
| DeepSeek-V3 | Dec 2024 | 671B / 37B | 52/55 | 0.21 | **included** | older large; 3 cells missing (infra errors), fine for the statistics |
| Qwen3.5-4B | Feb 2026 | 4.7B | 52/55 | 0.40 | **excluded (budget)** | hit the $5 GPU wall-clock cap; same rule as Qwen3-4B/8B. Mention its partial 0.40 in the supplement only. |
| Nemotron 3 Nano 4B | Mar 2026 | 4B | 55/55 | 0.09 | **excluded (serving artefact)** | 43/55 trials had agent parse errors (reasoning leaked into the answer: no vLLM reasoning parser was configured) vs 28/55 for the other 4B models. Mention in the supplement. |
| Llama 4 Scout | Apr 2025 | 109B / 17B | 47/55 | 0.00 | **excluded (budget)** | runaway contexts (58M input tokens) |

Write it this way in Methods: models stopped by the budget guard are excluded and listed (6 models), plus one
excluded for a serving configuration problem. The Qwen3.5 family in the main analysis is therefore 9B (0.50),
27B (0.85) and 35B-A3B (0.79): a within-family size ladder from one release window (Feb–Mar 2026).

## 7. State on 2026-12-15 evening: final data, draft updated (no new runs planned)

### Data
- Runs ended with phase 8 (hard stop 2026-12-15 20:25). Phases 6-8 added repeat attempts and fills; logs and decisions are in
  `notes/phase6-status-2026-12-14.md`. All jobs are synced into `results_per_model/` (not in git; data deposition pending, Petr will decide).
- **Panel = 45 configurations** (every `included` row of `analysis/models.csv`, now including Gemma 4 E4B). Every configuration
  covers all 55 tasks. 8,833 counted attempts. Attempts per task: 4 for 27 configurations; at least 3 on average for 37 of 45;
  about 2 for Qwen2.5-72B, Llama 3.3 70B, Gemma 3 27B, Mistral Small 3.1 and Magistral (see Table S1, column $k$).
- **Counting rules** (Petr): context-window overflow = fail, including DeepInfra's wording "should not exceed max_num_tokens"
  (added to `scripts/analysis/build_matrix.py` on 15 Dec; affects DeepSeek-V3). Infrastructure errors are not attempts.
  A budget or time cap on a *later* sweep never excludes a model; its finished trials are kept.
- **Exclusions:** budget stops on the only/first run: Qwen3-4B-Instruct-2507, Qwen3-8B, Qwen3.5-4B (runtime), Ministral 3B/8B/14B,
  Llama 4 Scout (tokens); serving problem: Nemotron 3 Nano 4B (Table S1 group S); replaced routes: Qwen3-32B on OpenRouter, Flint free tier.
- **Laptop:** Inkling 2 Mini 4-bit (Ollama, M4 32 GB): 42/55 at standard limits; rerunning the 13 failures with 60 min each passed 6
  (cigar-consumption-ledger-c, hwe-exact-test-d, pwm-bidirectional-scan-d, statgen-qc-pca-c, ortholog-rbh-clusters,
  vcf-diploid-consensus) -> 48/55. The local Qwen3.8-27B run was abandoned (2 tasks done; Petr: "Inkling will be enough").

### Draft (`final_paper/v1.1-timing/`; Overleaf bundles `final_paper/BioTerm-Bench-overleaf-{main,supplement}.zip`)
- `prepare.py` now reads the repo `analysis/` directly (it searches parent folders) and regenerates figures 1-3, S1, S3 and tables
  panel/runs/sensitivity/tasks; `timing_figures.py` regenerates Figure 4, Figure S2 and `timing_numbers.txt`.
  Rebuild PDFs with `tectonic -X compile main.tex` / `supplement.tex`. Backup of the pre-update draft: `final_paper/v1.1-timing.before-final-data/`.
- On 15 Dec all numbers in main text, results and supplement were updated with minimal wording changes (Petr asked to keep edits
  minimal). Headline values: date +3.31 log-odds/year (HC3 SE 0.23), size +0.60 per doubling (0.21), R^2 0.86 (date alone 0.78,
  size alone <0.01), 38 configurations with both predictors; GLMM +4.51/year, +0.81/doubling; <=40B median pass rate 14.5% (2025)
  vs 81.9% (2026); 8 configurations above 95%, of whose 62 failures genome profiling + SV detection account for 61%;
  agent time 74% LLM / 24% commands (passed attempts 85% / 13%), passed attempt median 1.3 min; speed vs pass rate rho = -0.33 (42 configurations).
- **Wording changes you should know about:**
  - Results "Which tasks could the same agent repeat reliably?": the exactly-4-attempts subset grew from 9 to 16 configurations and now
    includes weaker ones (Gemma 4 12B, gpt-oss-120b), so only 4 tasks are unanimous (was 21) and 2 configurations never pass GWAS.
    Numbers are updated; the argument may deserve a reread (Petr has not reviewed it yet).
  - Speed sentence now says speed was "only weakly related to accuracy" (rho -0.33), no longer "largely unrelated".
  - Laptop placeholders in abstract and Results replaced with the final Inkling numbers above.
  - Supplement: missing-data paragraph simplified (no missing cells); two Table S3 rows removed because they became identical to
    the primary fit (DeepSeek-V3 reclassification, complete coverage); Table S1 note "X pending experiments" replaced by "S serving problem".
- **Still open:** supplement "Reproduce the paper" has the placeholder `[to be added at deposition]` for the repository revision; data
  deposition (results_per_model, ~1.5 GB + phase 6-8 jobs) is Petr's next instruction; nothing from 14-15 Dec is committed yet
  (analysis outputs, scripts/cluster/phase6-8*, missing_tasks.py, build_matrix.py change, notes, final_paper/).
- Discussion was not changed in this update. Main text = 3,965 words (limit 4,000; Methods is the place to cut if needed).

## 8. Update 2026-12-18: all sizes filled in (supersedes the regression numbers above)

- Sizes of the seven e-INFRA CZ models were taken from their public Hugging Face checkpoints (safetensors totals;
  active counts from the model cards where stated): GLM-5.3 753/--, GLM-5.3-Flash 321/18, Qwen3.8-Flash-Next 180/6,
  DeepSeek V4.1 Flash 763/-- (card says "8B / 16B" active, left blank), Kimi K3.1 Pro 2780/104, Ergo 1106/55,
  Mistral Medium 3.5 128/128. Mistral Medium 3.5 is dated 2026-04-30 (first OpenRouter listing).
- Gemma 4 on e-INFRA CZ: the service does not reveal the checkpoint and the model does not know its variant.
  Greedy outputs on 10 prompts: 3 identical to Gemma 4 31B, none to 26B-A4B or 12B (12B checked on a temporary HF endpoint). Petr decided to treat it
  as Gemma 4 31B: it is now plotted as >15-40B, included in the <=40B comparison, and the "unverified" wording
  is gone from the paper (the supplement states how it was identified).
- New headline values (45 configurations): Spearman date vs log size 0.25; date alone R^2 0.82, size alone 0.21,
  both 0.88; date +3.10/year (HC3 SE 0.21), size +0.33/doubling (0.07); GLMM +4.26/year, +0.60/doubling.
  The <=40B medians are now 14.5% (2025, 13 configs) -> 81.3% (2026, 20 configs; was 81.9% without Gemma eInfra).
  The <=40B sensitivity fit has N 34 (3.30/year). Paper text in final_paper/overleaf-main and overleaf-supplement
  was updated by hand.

**Correction 2026-12-18:** there is no person called "Kuba". The `kuba-*` job names (Anna's runs against the e-INFRA CZ
LLM service, images from `hub.cerit.io/anna_molikova`) were misread earlier as a person's name; read "Kuba" in these
notes as "Anna's e-INFRA CZ runs". Anna Molíková ran both the `kuba-*` (e-INFRA CZ) and `or-*` (OpenRouter) series.

