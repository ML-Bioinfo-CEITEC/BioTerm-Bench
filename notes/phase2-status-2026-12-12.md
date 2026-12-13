# Phase 2 status (BioTerm v1.1, 55 tasks), 2026-12-12/13

Plan: /Users/petr/.claude/plans/mighty-sprouting-sloth.md. Goal: a models × 55-tasks matrix good enough for the
score-vs-date figure and a first 2PL IRT by Sun 2026-12-13 ~14:00, improved until 20:00.

## Setup (16:00–16:35)
- **3 new tasks finalized:** `statgen-prs-b`, `statgen-gwas-c`, `statgen-qc-pca-c`. Changes: `variant_id` = VCF ID
  column, a header line is tolerated, oracle re-validated. The other 7 candidates moved to `tasks_candidates/`.
  Cluster oracle 3/3 (job `oracle-v11new`).
- **Cluster task dirs:** `/work/tasks55` (tasks52 + 3) and `/work/tasks_v11new`.
- **Old cleanup pass stopped by hand (16:25).** Its HF-endpoint resume was broken (Harbor refuses to resume after the
  api_base rewrite, and errored trials were already deleted). Phase 2 refills every model's missing tasks as new
  jobs `<base>-fill-v11` on a task subset (`scripts/cluster/missing_tasks.py`), merged in the analysis.
- **eInfra key:** `EINFRA_AI_TOKEN` is in `~/.zshenv`, in the `bioterm-keys` secret, and in `/work/home/.einfra_token`
  (mode 600) for the running pod. `GET /models` lists all 10 of Kuba's ids. Petr's limit: ≤5 concurrent requests;
  the lane uses n=3.
- **Phase 2 launched 16:28** (`scripts/cluster/phase2.sh`, queue `scripts/cluster/phase2_queue.tsv`, log
  `/work/phase2.log`).
  - HF lane: Mistral Small 3.1 (55 tasks, $10), then fills for Devstral-Small-2, Devstral-2507, Magistral and
    Qwen3-30B-Thinking.
  - Token lane: fills for 20 overnight models (missing tasks + 3 new, k=1, budget $5.29 minus the base job's
    spend), and Anna's 4 OpenRouter models on the 3 new tasks at k=4 with no max_tokens (mirrors her runs).
  - eInfra lane: Kuba's 10 models on the 3 new tasks at k=4.
  - Route change: Nemotron 3.5 Lightning moved DeepInfra → CoreWeave (DeepInfra dropped it).
- **Orphan pods:** 7 task pods left from killed trials (budget-guard kills, manual stops; the oldest from 23:27 UTC)
  held the quota. Deleted at 16:34. They also explain part of last night's EnvironmentStartTimeoutErrors.
  An automatic reaper was refused by the safety check, so leaked pods are checked and deleted by hand in the
  hourly check (rule: `*-env` pods older than 75 min).
- **Flint v1.1 self-host:** `run_hf_model.py flint-v1.1` uses a generic container
  (`lmsysorg/sglang` v0.5.16-cu130 digest + the repo's `sglang/install.sh` + `serve_h200.sh`, served name `flint`).
  Smoke started 16:31 (`/work/logs/flint-smoke.log`; endpoint `bt-flint-v1-1`, H200).
- **Laptop lane started 16:32** (`scripts/local/laptop_lane.sh`, log `tmp/local-llm/laptop_lane.log`):
  Inkling 2 Mini (new 3, then 52), then Qwen3.8-27B, Ollama 4-bit, n=1, under caffeinate.
  **Lid closed ~18:00–19:00:** re-run the trial(s) that overlapped that window.
- **16:37 Flint smoke OK:** endpoint running after 329 s; one chat call returned `{"ok": true}` (with reasoning);
  endpoint deleted. The full run (`hf-flint-v1.1-k1-20261212`, 55 tasks, k=1, n=3, $10 = 2 h cap) is chained
  to start when the phase-2 HF lane is done (`scripts/cluster/flint_after_hf.sh`, log `/work/logs/flint-chain.log`).
- **17:34 Mistral Small 3.1 budget raised to ~$20 (Petr).** The first fill keeps its $10 / 2 h cap and will stop
  with a BUDGET_EXCEEDED marker that only reflects that first cap; this model is **not** excluded. A second job
  `hf-mistral-small-3.1-24b-2503-k1-20261211-fill-v11b` ($10, HF endpoint, HF credits) runs the still-missing tasks.
  `scripts/cluster/hf_tail.sh` replaces `flint_after_hf.sh`: after the HF lane it runs Flint, then the Mistral
  extension, one endpoint at a time (log `/work/logs/hf-tail.log`). `missing_tasks.py` now accepts repeated
  `--base-job`.
- **19:35 Mistral Medium 3.5 (eInfra) is down** (eInfra status page, confirmed by Petr). Its 3-new-task job (all 12 trials
  AgentTimeoutError) is invalid: renamed to `jobs/invalid-einfra-mistral-medium-3-5-k4-endpoint-down` (with an INVALID
  note). It is not on the HF router, so it is skipped for now. TODO: re-run `einfra-mistral-medium-3-5-k4-v11new` when
  eInfra brings it back; until then Kuba's model has 52 tasks only.
- **21:53 Flint v1.1 done: 54/55 scored, 46 pass (0.85).** Mistral Small 3.1 extension (24 missing tasks) running.
- **23:25 Phase 3 armed** (`scripts/cluster/phase3_chain.sh` → `phase3.sh`, queue `phase3_queue.tsv`, log `/work/phase3.log`).
  It starts when PHASE2 DONE and MISTRAL EXT DONE are both logged:
  1. Sweep: every model's still-missing tasks (mostly EnvironmentStartTimeoutError from pod contention) as `<base>-fill-v11c`.
  2. Attempt 2 on all 55 tasks for the 11 models with mean ≥0.45 (`<base>-a2`, $5.29 each, HF router), plus Flint attempt 2
     ($10 HF endpoint).
  Lanes: HF 3 + token 3 + 2 = 8 pods (lower than phase 2, to cut quota contention).
- 00:30 Petr approved the extra ~$2.50 for the Mistral Small 3.1 sweep (fill-v11c, 6 tasks) to complete its 55-task run.
