# Overnight status log, 2026-12-11 → 12

## 23:25 hourly check
- Cluster: controller Running; smoke run still going (HF lane: magistral-2509 at 23:18; OR lane: ministral-3b at 23:10); the chain script is alive, and the overnight run has not started yet.
- Infra errors in the smoke run are all known: early rnaseq image pulls (fixed: image made public), LFM2.5 rate-limited (removed from the list), Mistral Small 3.1 OR HTTP 500 (moved to an HF H200 endpoint). Nothing new.
- HF endpoints: only `bt-magistral-small-2509` (initializing), which matches the HF lane. No leak.
- Laptop: both GGUFs SHA-verified (Qwen3.8 23:06, Inkling 23:15). Both imported to Ollama (`bt-qwen3.8-27b`, `bt-inkling-2-mini`, arch `inkling2_loop`). Qwen3.8-27B speed: 5.6 tok/s generation, 33 tok/s prefill. The local Qwen smoke run (`local-qwen38-27b-q4km-smoke2`) is running, 0/3 trials done after 13 min (first task has a 20 min limit).
- Fixed: the local Docker address pool was full (17 old BioTerm task networks removed; `poe*` networks untouched).
- 23:30 smoke: devstral-small-2-2512 endpoint failed on A100 (FP8 checkpoint); switched to H200 for the overnight run (worked on Modal H200; cap auto 1 h = $5).

## 23:45 overnight run started (manually)
- Smoke run finished 23:42 (`ALL DONE`). The chain script never fired: the finished smoke
  process stayed a zombie (the controller's PID 1 is `sleep infinity`, which does not reap
  children), so `kill -0 <pid>` kept succeeding. I stopped the chain and started
  `overnight.sh` directly at 23:45:25 (52 tasks, k=1, $5/model, pods 4/3/2).
- Lesson for next time: wait on a marker file or a log line (`ALL DONE`), not on a PID.

## 00:20 check
- Overnight run healthy. gpt-oss-20b (HFR) finished 11/51 = 0.22 (August k=1: 0.16). Gemma 4 26B
  is at 39/46 = 0.85. Qwen3-4B (HF endpoint) is at 1/15, Mistral Nemo (OR) at 0/3.
- **Systematic infra error:** `flagstat-report` requests 4 CPU / 8 GB. With 9 task pods + the
  controller, the quota is at 19/20 CPU and 38/40 GiB, so its pod is rejected
  (403 Forbidden, quota) for most models. **Morning cleanup:** when the run is done, rerun
  only `flagstat-report` (k=1) for every job where it has a RuntimeError. For future runs, keep the
  total ≤8 task pods or give the controller fewer requests.
- One transient `kmer-genome-profile` upload failure (API error 0) on gpt-oss-20b.
- Laptop: the local Qwen3.8-27B Q4_K_M smoke run finished in 40 min: **2/3** (fastq 1.0 despite the
  timeout, insert-size 1.0, tpm-normalize 0 after a timeout). Next: Inkling 2 Mini local smoke run.
- 00:30 Inkling 2 Mini local: at 64k context it needed 34 GB (44% CPU offload, swapping) → recreated with
  num_ctx 32768: **15.8 tok/s generation, 65 tok/s prefill** (≈3× Qwen3.8-27B); still 25% CPU offload.
  Local Inkling smoke run (`local-inkling-2-mini-q4km-32k-smoke`) started.

## 00:24 hourly check
- Cluster: controller Running; 9 task pods Running, none Pending/ImagePullBackOff. Lanes active
  (HFR: Gemma 4 31B since 00:17; HF: Qwen3-4B since 23:45; OR: Mistral Nemo since 23:45). No BUDGET_EXCEEDED.
- Progress: gpt-oss-20b 11/51 (0.22), Gemma 4 26B 43/51 (0.84), Gemma 4 31B 7/9 so far, Qwen3-4B 1/20
  (mostly agent timeouts; its 2 h GPU cap ends ~01:45), Mistral Nemo 0/5 (timeouts). Only infra errors:
  1 RuntimeError per model (the flagstat-report quota 403, see 00:20).
- HF endpoints: only `bt-qwen3-4b-instruct-2507` (running), which matches the HF lane. No leak.
- Laptop: the local Inkling 2 Mini smoke run is progressing (fastq task: parser written, 855 rows produced,
  self-checking values).

## 01:20 local laptop smoke runs finished (Apple M4, 32 GB, Ollama 0.40.21, local Docker)
- Qwen3.8-27B UD-Q4_K_M, 64k ctx: fastq-expected-errors-nohint=1.0 (timeout) 20min; insert-size-stats=1.0 10min; tpm-normalize=0.0 (timeout) 10min
- Inkling 2 Mini UD-Q4_K_M, 32k ctx: fastq-expected-errors-nohint=1.0 8min; insert-size-stats=1.0 4min; tpm-normalize=1.0 5min
- Speeds: Qwen3.8-27B 5.6 tok/s gen / 33 tok/s prefill (20 GB, 100% GPU); Inkling 2 Mini 15.8 tok/s gen / 65 tok/s prefill (25% CPU offload at 32k; 64k did not fit).

## 01:35 hourly check: quota failures found and fixed
- **Problem:** since ~01:00, pods were refused with 403 "exceeded quota" (19/20 CPU, 38/40 GiB). A new
  trial's pod was created before the previous one terminated, and the trial failed instantly
  (RuntimeError). Errored so far: Qwen3.5-9B 31/52, Qwen3.6-35B 23/52, Mistral Nemo 10, and 1 each
  elsewhere (flagstat). These errors cost no tokens.
- **Fix 1:** `harbor_k8s_env.py` now waits and retries on "exceeded quota" (up to 30 min), not failing.
  Deployed to /work/cluster; every job started after 01:35 uses it (the 3 running jobs keep the old code).
- **Fix 2:** `cleanup_errors.sh` is armed. It waits for "ALL DONE" in /work/overnight.log, then re-runs
  only RuntimeError trials of every job (`harbor job resume -f RuntimeError`, under budget_guard; HF
  endpoint jobs get a fresh endpoint via `run_hf_model.py --resume-errors`). Log: /work/cleanup.log.
- Validated on the smoke job hfr-gemma-4-26b: the plugin logged "quota full" 10×, then ran; the errored
  tpm-normalize trial re-ran and scored 1.0.
- HF endpoints: only `bt-qwen3-4b-instruct-2507` (HF lane; GPU cap ends ~01:45).

## 02:25 hourly check
- Healthy: 10 pods Running, the quota-wait patch is active (41 "quota full" waits, no new 403 failures).
  Qwen3-4B (HF) stopped at its 2 h GPU cap (BUDGET_EXCEEDED, 1/49, mostly timeouts) → Qwen3-8B endpoint
  running (only endpoint, matches the lane). HFR: Gemma 3 27B at 2/18 (weak, $0.69 so far).
- New infra type `EnvironmentStartTimeoutError` (1× each Qwen3-8B, Gemma 3 27B): a quota wait longer than
  Harbor's env-start limit. Added to the cleanup re-run filter (cleanup_errors.sh, run_hf_model.py
  --resume-errors) and restarted the armed cleanup.
- 03:20 interim: no new lane line since 01:47, but not stuck: newest trial results at 03:18–03:19.
  Mistral Nemo 41/52 started (0 pass), Gemma 3 27B 49/52 ($4.05, 33M input tokens from looping, close to
  its $5 cap), Qwen3-8B 41/52 (7 EnvironmentStartTimeoutError from quota waits → cleanup). Weak models
  using full 10–20 min timeouts make the lanes slow.

## 03:23 hourly check
- 10 pods Running, cleanup armed, only endpoint `bt-qwen3-8b` (matches the HF lane; its 2 h cap ends ~03:48).
- Lanes slow but progressing (newest results within minutes). Running: Qwen3-8B (HF) 33 scored, Gemma 3 27B (HFR)
  44 scored at $4.05 (likely to hit the $5 cap), Mistral Nemo (OR) 32 scored, 0 pass.
- 6 of 30 models done or in progress after ~3.6 h. At this pace the full run will go well into the day (weak models
  use full timeouts); stronger models later in the queues finish much faster (~20–25 min each).

## 04:23 hourly check
- Healthy: 9 pods Running, cleanup armed, only endpoint `bt-qwen3-30b-a3b-thinking-2507` (matches the HF lane).
- Done since 03:23: Gemma 3 27B (HFR) 3/49 = 0.06, $4.79 (just under cap); Qwen3-8B (HF) hit its 2 h GPU cap
  (BUDGET_EXCEEDED, 2/43). Note: cleanup skips BUDGET_EXCEEDED jobs, so Qwen3-8B's 8 env-start errors and
  unstarted trials stay missing; rerun by hand if needed.
- Running: Qwen3-30B-Thinking (HF) 2/21; Qwen3-30B-A3B-2507 (HFR) 8/19, $1.43; Mistral Nemo (OR) 0/41.

## 05:23 hourly check
- Healthy: 10 pods Running, cleanup armed, only endpoint `bt-devstral-small-2507` (matches the HF lane).
- Done since 04:23: Mistral Nemo (OR) 0/42 (Jul 2024 model, mostly timeouts); Qwen3-30B-Thinking (HF) 7/47 = 0.15.
- Running: Devstral-Small-2507 (HF) 2/14, Qwen3-30B-A3B-2507 (HFR) 15/45, $3.15; Qwen3-14B (OR) 1/11.
- EnvironmentStartTimeoutError keeps appearing (quota waits longer than Harbor's env-start limit, ~4–5 per
  model); these are infra errors and will be re-run by the cleanup pass.

## 06:23 hourly check
- Healthy: 8 pods Running, cleanup armed, only endpoint `bt-magistral-small-2509` (initializing; HF lane just
  started it). 15 of 30 jobs started.
- Done since 05:23: Devstral-Small-2507 (HF) 9/47 = 0.19; Qwen3-30B-A3B-2507 (HFR) 15/50 = 0.30, $3.29;
  Qwen3.5-35B-A3B (HFR) 41/46 = 0.89, $0.52 (6 env-start errors → cleanup).
- Running: Magistral-2509 (HF), Nemotron 3.5 Lightning (HFR), Qwen3-14B (OR) 1/27.

## 07:23 hourly check
- Healthy: 10 pods Running, cleanup armed, only endpoint `bt-magistral-small-2509` (matches the HF lane). 17/30 jobs started.
- Done: Nemotron 3.5 Lightning (HFR) 26/52 = 0.50, $0.48.
- Running: Qwen3.6-27B (HFR) 20/20 so far (!), $0.51; Magistral-2509 (HF) 6/26 = 0.23 (smoke run was 3/3; full set
  much harder); Qwen3-14B (OR) 3/46.

## 08:23 hourly check
- Healthy: 10 pods Running, cleanup armed, only endpoint `bt-devstral-small-2-2512` (matches the HF lane). 20/30 jobs started.
- **The Devstral-Small-2 H200 fix works:** the endpoint came up in 109 s, and it is at 16/24 = 0.67 so far.
- Done since 07:23: Qwen3.6-27B (HFR) 42/43 = 0.98, $1.51 (9 env-start errors → cleanup); Magistral-2509 (HF)
  9/49 = 0.18; Qwen3-14B (OR) 3/51 = 0.06, $1.62.
- Running: Qwen3.5-27B (HFR) 4/5 so far.
- 08:40 fix: Mistral Small 3.1 (HF) failed instantly: endpoint name `bt-mistral-small-3.1-24b-2503` has a '.',
  which HF rejects (no endpoint was created). Names are now sanitized to [a-z0-9-] in run_hf_model.py. Started the job
  separately (`hf-mistral-small-3.1-24b-2503-k1-20261211`, -n 2, H200, $5 = 1 h cap); log in /work/logs/.
  Devstral-Small-2 (HF, H200) finished 08:38; the HF lane then switched to helping with token jobs.

## 09:25 hourly check
- 10 pods Running, cleanup armed. 22/30 jobs started. No HF endpoints running right now (see below).
- Done since 08:23: Devstral-Small-2 (HF, H200) 33/48 = 0.69; Qwen3-14B (OR) 3/51 = 0.06.
- Running: Qwen3.5-27B (HFR) 32/39 = 0.82; GLM-4.7-Flash (HFR, via HF lane worker) 22/44 = 0.50;
  Qwen3-30B-A3B original (OR) 0/20.
- **Stopped Mistral Small 3.1 (HF, H200):** after 40 min its endpoint had served 0 trials, all 6 got
  EnvironmentStartTimeoutError, because the other lanes held the whole pod quota, so it was paying $5/h for nothing.
  I killed its harbor run; the endpoint was deleted at 09:24 (no BUDGET marker). `cleanup_errors.sh` will rerun it
  on a fresh endpoint after ALL DONE, when the quota is free. Lesson: start an HF endpoint only when pods are free.

## 10:23 hourly check
- Healthy: 10 pods Running, cleanup armed, no HF endpoints (HF lane done; its worker helps HFR). 24 jobs started.
- Running: Granite 4.2 8B (HFR) 5/8; Nemotron 3 Nano (HFR) 14/35 = 0.40; Qwen3-30B-A3B original (OR) 3/47.
- Queued: DaisyRose-27B (HFR); Qwen3-32B, Mistral Small 3.2, Ministral 3B/8B/14B (OR); then cleanup pass.

## 11:24 hourly check
- 10 pods Running, no HF endpoints, 26 jobs started.
- Done since 10:23: Nemotron 3 Nano (HFR) 17/49 = 0.35; Qwen3-30B-A3B original (OR) 3/49 = 0.06.
- Running: **Granite 4.2 8B (HFR) 33/43 = 0.77**, **DaisyRose-27B (HFR) 39/40 = 0.97**, Qwen3-32B (OR) 2/6 so far.
- Qwen3-32B (OR) gets RateLimitError (4×). Added RateLimitError to the cleanup re-run filter (cleanup_errors.sh,
  run_hf_model.py --resume-errors); restarted the armed cleanup by PID (6008 → 11308).
- Queued: Mistral Small 3.2, Ministral 3B/8B/14B (OR), then cleanup.

## 12:28 hourly check
- Healthy: 10 pods Running, cleanup armed (pid 11308), no HF endpoints (none should exist; no leak).
- Ministral 3B (OR) stopped by budget_guard at 12:10 (BUDGET_EXCEEDED): 0/9 passed, 73M input tokens from
  runaway long contexts. Working as designed; treat it as ~0.00 (not re-run by cleanup).
- Running: Mistral Small 3.2 (OR) 4/24 = 0.17; Ministral 8B (OR) 1/1; Qwen3-32B (OR) 2/12 with 9 RateLimitErrors
  (cleanup re-runs them). Queued: Ministral 14B, then the cleanup pass (Qwen3.5-9B 44 and Qwen3.6-35B 23 RuntimeErrors).
- Local: v1.1 statgen candidates validated (oracle 10/10 in Docker); screening with Qwen3.6-27B + GLM-4.7-Flash running.

## 13:3x note (provider change)
- HF router: `Qwen/Qwen3.6-27B` is **no longer served by deepinfra** (model_not_supported since ~13:00); the only
  live provider is `reka` (`Qwen/Qwen3.6-27B:reka`, vLLM 0.34). The overnight k=1 job had already finished (0.98).
  Before any k=3 extra attempts or v1.1 scoring, switch hfr_models.txt/prices.tsv to the reka route and check its price.

## 13:23 hourly check
- Healthy: 10 pods Running, cleanup armed, no HF endpoints. Running (OR): Mistral Small 3.2 37 scored = 0.16,
  Ministral 8B 20 = 0.15, Qwen3-32B 16 = 0.12; Ministral 14B still queued.
- Flag: Qwen3-32B is mostly infra errors (18 RateLimitError, upstream OpenRouter limit); cleanup will retry them, but if
  the limit persists it needs a different provider (e.g. HF router) later. EnvironmentStartTimeoutError keeps growing
  (Mistral Small 3.2: 12) from quota contention; also retried by cleanup.
- Local: statgen screening: Qwen3.6-27B 17/20, GLM-4.7-Flash 0/5 so far (3 timeouts), Granite 4.2 8B started.

## 14:25 Qwen3-32B fallback (user-approved)
- OR Qwen3-32B finished 14:07 with 24/52 trials lost to upstream RateLimitError. Per the user's OK, started a full
  re-run via the HF router: job `hfr-qwen-qwen3-32b-deepinfra-k1-20261211` (scripts/cluster/qwen32_fallback.sh,
  log /work/qwen32_fallback.log), $5 budget guard, n=3. **max_tokens = 16384** for this job only, because DeepInfra
  serves Qwen3-32B with a 40,960-token context (32768 would reject any prompt > 8k tokens). Use this job, not the
  OR one, for Qwen3-32B in the paper (the cleanup pass may still retry the OR job's rate-limited trials; ignore those).
- Ministral 8B (OR) also stopped by the budget guard at 13:50 (30/52 scored, 0.17) → excluded per user decision.

## 15:55 status (ALL DONE 14:59, cleanup running)
- Ministral 14B (OR) stopped by the budget guard at 14:59 (17/52 scored, 0.12) → excluded per user rule. Excluded now:
  Qwen3-4B, Qwen3-8B, Ministral 3B, 8B, 14B.
- Qwen3-32B fallback (HF router) 39 scored, 0.08 so far (OR run was 0.09): weak either way.
- **Bug: HF-endpoint cleanup (`run_hf_model.py --resume-errors`) does not work.** Rewriting api_base in config.json makes
  `harbor job resume` fail with "Existing trial config does not match planned job config" (Harbor 0.25.0), but the
  errored trial dirs were already removed. Net effect: Devstral-Small-2 48/52, Devstral-2507 47/52, Magistral 49/52 trials
  kept (missing tasks unscored); Mistral Small 3.1 has only 2 trials. Each attempt also spun up an endpoint for ~3-5 min.
  Fix: run the missing tasks as a separate fill job (new job name, task subset) and merge in the analysis.

## 15:52 hourly check
- Healthy: 10 pods Running, no HF endpoints (no leak). Cleanup at Gemma 4 31B; Qwen3.5-9B / Qwen3.6-35B retries still ahead.
- Qwen3-32B HF-router fallback still running: 39 scored, 0.08. Gemma 3 27B keeps 3 EnvironmentStartTimeoutErrors (quota).
- Open: HF-endpoint cleanup bug (see 15:55 entry); waiting for the user's OK to fill missing HF trials + rerun Mistral Small 3.1.

## 16:36 hourly check (phase 2 running; details in notes/phase2-status-2026-12-12.md)
- Controller Running; 9 task pods, all created after phase 2 started (no orphans left after the 16:34 cleanup).
- Endpoints: bt-mistral-small-3-1-24b-2503 (running, HF lane) + bt-flint-v1-1 (initializing, Flint smoke): both
  expected, no leak.
- First phase-2 results: eInfra Qwen3.8-27B 3/3, Mistral Small 3.1 fill 1/1; OR Qwen4-35B waiting for pods.
- Laptop: Inkling 2 Mini on the 3 new tasks since 16:32. (The GGUF/smoke step of this check was finished earlier.)

## 17:23 hourly check (phase 2)
- Healthy: controller Running, all task pods < 20 min old (no orphans). One endpoint (Mistral Small 3.1, HF lane): expected.
- Done: eInfra Qwen3.8-27B 11/12 and OR Qwen4-35B 11/12 on the new tasks; running: eInfra Gemma 4 2/11, OR Inkling 2 Mini 2/3.
- **Flag:** the Mistral Small 3.1 refill (55 tasks, n=3) is slow (13 scored in ~50 min, many 20-min timeouts). Its $10 = 2 h
  cap will stop it at ~30/55 tasks (~18:35) with BUDGET_EXCEEDED. Petr to decide: accept partial / exclude, or allow more.
- Laptop: Inkling 2 Mini still on the 3 new tasks.

## 20:23 hourly check (phase 2)
- Healthy: controller Running, task pods ≤43 min old (no orphans). One endpoint, bt-flint-v1-1 (initializing since 20:17,
  hf_tail Flint run): expected. The HF-lane refills are all done.
- eInfra: 6/9 done (Mistral Medium 3.5 skipped while down); DeepSeek V4.1 Flash 9/9 so far; Ergo, GLM 5.3, Kimi next.
- Token refills: Qwen3.5-9B done (27/47), Qwen3.6-35B 20/25, Qwen3.6-27B 4/4; ~17 refills queued.
- Laptop: local Ollama lane kept paused at Petr's request (memory).

## 21:23 hourly check (phase 2)
- Controller Running; deleted 1 orphan task pod (statgen-qc-pca-c-v2qqj6a-env, 103 min old). Endpoint bt-flint-v1-1 is
  running (hf_tail): expected.
- **Flint v1.1 (self-hosted) is going well:** 26/30 scored so far (0.87). eInfra: DeepSeek V4.1 Flash 12/12, Ergo 11/12,
  GLM 5.3 7/7 so far; Kimi last.
- Flag: pod contention (3 lanes + Flint, n=3 each, ~9-pod quota) causes EnvironmentStartTimeoutError (Harbor's 600 s
  env start). Nemotron 3.5 Lightning's fill lost all 3 trials this way. Needs a final sweep re-running every model's
  still-missing tasks (missing_tasks.py over all base + fill jobs) once phase 2 finishes.

## 22:23 hourly check (phase 2)
- Healthy: controller Running, task pods ≤16 min old. One endpoint, bt-mistral-small-3-1-24b-2503 (hf_tail Mistral
  extension, 24 missing tasks): expected.
- **Flint v1.1 done 21:53: 54/55 scored, 46 pass (0.85)**, within the $10 / 2 h cap; endpoint deleted.
- eInfra: GLM 5.3 done 21:29; Kimi K3.1 Pro (last) running. Token refills keep finishing (Granite, gpt-oss-20b, GLM-4.7,
  Qwen3-30B-2507 since the last check).

## 23:23 hourly check
- Healthy: controller Running, task pods ≤15 min old, one endpoint (Mistral Small 3.1 extension, hf_tail): expected.
- Phase 2 almost done (Mistral Small 3.2 fill finished 23:22; Gemma 3 and Mistral Nemo fills still running). Phase 3 chain armed and
  waiting for PHASE2 DONE + MISTRAL EXT DONE.
- Laptop idle (local Ollama lane paused at Petr's request).

## 00:23 hourly check
- **PHASE2 DONE 00:17.** The Mistral Small 3.1 extension hit its 2 h cap at 23:55 (exit 130); 6 tasks are still missing and
  are being swept now (fill-v11c, ~30 min of H200 ≈ $2.5, so the model's total is ~$22 vs the ~$20 Petr approved).
- **Phase 3 started 00:18:** sweeps first, then attempt 2 for 11 strong models + Flint. Controller Running, pods ≤5 min old,
  one endpoint (Mistral sweep): expected.

## 01:23 hourly check (phase 3)
- Healthy: controller Running, pods ≤13 min old, one endpoint (bt-devstral-small-2507, phase-3 HF sweep): expected.
- **Mistral Small 3.1 sweep done 00:55** (its 55-task run should now be complete; verify in the morning). Sweeps done for
  Qwen3.5-9B/27B/35B, Qwen3.6-27B/35B, DaisyRose, Gemma 4 26B/31B, Granite, Devstral-Small-2; running: Nemotron Lightning,
  GLM-4.7-Flash, Devstral-2507. Attempt-2 jobs follow.
- Laptop: Inkling 2 Mini resumed 00:39 (6 trial dirs in local-inkling-2-mini-52), no sleep since then.

## 08:56 check (phase 3 nearly done)
- Controller Running; deleted 2 orphan task pods (flagstat-report 369 min, statgen-prs-b 409 min). No HF endpoints (HF lane done; no leak).
- Attempt 2 done for Flint (0.83), DaisyRose (0.98), Qwen3.6-27B (0.96), Qwen3.5-27B (0.88), Qwen3.6-35B (0.88), Gemma 4 26B (0.84),
  Granite (0.80), Qwen3.5-35B (0.79), Gemma 4 31B (0.77), Nemotron Lightning (0.77), Qwen3.5-9B (0.47). GLM-4.7-Flash a2 running (36 scored, 0.50).
- Each a2 job lost 2-10 trials to EnvironmentStartTimeoutError (pod contention). Fine for k≈2; could be swept later.
- Laptop: Inkling 2 Mini 52-task run at 42 trials, 33 pass; still running.

## 09:23 hourly check (phase 3 tail + phase 4)
- Controller Running; deleted 1 orphan pod (statgen-qc-pca-c, 389 min). Endpoint bt-gemma-4-12b-it initializing (phase 4 HF lane): expected.
- Phase 3: only GLM-4.7-Flash attempt 2 still running. Phase 4 started 09:18: Llama 3.3 70B and Qwen2.5-72B running; Scout and
  DeepSeek-V3 follow; Gemma 4 12B on its endpoint.
- Laptop: Inkling 2 Mini 52-task run still going.

## 10:23 hourly check
- **PHASE3 DONE 09:31** (GLM-4.7-Flash attempt 2: 52 scored, 0.48). Controller Running, pods ≤12 min, one endpoint (Gemma 4 12B): expected.
- Phase 4: Gemma 4 12B 23/41 (0.56); Llama 3.3 70B 1/29 (0.03); Qwen2.5-72B 3/18 (0.17).
- Note: Qwen2.5-72B hit DeepInfra's 32k input limit once (BadRequestError, fastq-expected-errors-nohint). It is a context-window
  limit of this route/model; decide in the analysis whether to count it as a fail or as missing.
- Laptop: Inkling 2 Mini at 51/52 trial dirs.

## 11:23 hourly check (phase 4)
- Healthy: controller Running, pods ≤10 min, no endpoints (Gemma 4 12B finished 10:51; endpoint deleted, no leak).
- Done: Gemma 4 12B 30/55 (0.55); Llama 3.3 70B 1/55 (0.02). Running: Qwen2.5-72B 4/32 (0.12, $2.07), Llama 4 Scout 0/24,
  DeepSeek-V3 4/16 (0.25). All within their $5.29 caps.
- Laptop: local Inkling 60-min re-run of 13 failed tasks running since 11:04 (Qwen3.8-27B local run stopped at Petr's request).

## 12:23 hourly check (phase 4)
- Controller Running; deleted 1 stale pod (insert-size-stats, 64 min, beyond any trial's limit). No endpoints.
- Done: DeepSeek-V3 11/52 (0.21). **Llama 4 Scout stopped by the budget guard at 12:16 (BUDGET_EXCEEDED):** 47/55 scored, 0 passed,
  58M input tokens (runaway contexts with its 327k window) → excluded under the budget rule, like the Ministrals. Running: Qwen2.5-72B 5/44.
- Laptop: Inkling 60-min re-run: assembly-vs-reference-sv still fails (timeout at 60 min), cigar-consumption-ledger-c now passes.

## 13:23 hourly check (phase 5, experimental small models)
- Healthy: controller Running, pods ≤19 min, 2 endpoints (bt-gemma-4-e4b-it, bt-qwen3-5-4b), both with running jobs: expected
  (phase 5 runs the 3 models in parallel on purpose).
- Gemma 4 E4B smoke OK 12:52 (endpoint was slow to start, ~6 min). Nemotron 3 Nano 4B done 13:23: 5/55 (0.09). Running:
  Gemma 4 E4B 3/25 (0.12), Qwen3.5-4B 7/16 (0.44).

## 14:23 hourly check (phase 5)
- Healthy: controller Running, pods ≤4 min, one endpoint (bt-qwen3-5-4b, still running its job): expected.
- Phase 5: Gemma 4 E4B done 13:55, 7/55 (0.13); Nemotron 3 Nano 4B done, 5/55 (0.09); Qwen3.5-4B running, 16/41 (0.39).
- PR ML-Bioinfo-CEITEC/BioTerm-Bench#3 merged 13:07 (v1.1 tasks, run scripts, analysis, notes).

## 15:23 hourly check
- PHASE5 DONE 14:56. Cluster idle (only the controller pod), no HF endpoints: nothing left running, no leaks.
- **Flag:** Qwen3.5-4B hit its $5 / 2 h wall-clock cap (BUDGET_EXCEEDED) at 52/55 scored, 21 passed (0.40). Under the
  budget rule it would be excluded; it is an experimental phase-5 model anyway, so Petr decides (3 tasks missing).
- Phase-5 summary: Gemma 4 E4B 0.13, Nemotron 3 Nano 4B 0.09, Qwen3.5-4B 0.40 (capped). Not yet synced to results_per_model.

## 16:23 hourly check
- Idle: only the controller pod, no harbor processes, no HF endpoints. Nothing running; nothing to fix.

## 17:23 hourly check
- Still idle: controller pod only, no HF endpoints.

## 18:23 hourly check
- Still idle: controller pod only, no HF endpoints.

## 19:23 hourly check
- Still idle: controller pod only, no HF endpoints.

## 20:23 hourly check
- Still idle: controller pod only, no HF endpoints.

## 21:23 hourly check
- Still idle: controller pod only (endpoints checked 21:08: none).

## 22:23 hourly check
- Idle: controller pod only, no HF endpoints. All runs finished; final model set merged (PR #4).
