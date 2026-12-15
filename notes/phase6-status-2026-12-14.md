# Phase 6 status (2026-12-14 night): spend the remaining HF credits (~$246) on more attempts

Petr's request (01:15): "restart new wave of runs on kubernetes, we still have 246 usd in credits on huggingface.
let us use them" + "continue with inkling runs on my laptop".

## What runs (scripts/cluster/phase6.sh, queue scripts/cluster/phase6_queue.tsv)
- TOKEN lanes (HF router, budget guard $5.29 per job): attempt 2 (`<base>-a2`) for the 8 weak k=1 models
  (Gemma 3 27B, Qwen3-32B, Qwen3-30B-Instruct-2507, gpt-oss-20b, Nemotron 3 Nano, Qwen2.5-72B, Llama 3.3 70B,
  DeepSeek-V3), then attempts 3 and 4 (`-a3`, `-a4`) for the 11 stronger HF-router models (k~2 -> ~4).
- HF lane (own endpoints, one at a time): attempt 2 for Gemma 4 12B, Gemma 4 E4B, Devstral Small 2,
  Qwen3-30B-Thinking, Devstral 2507, Magistral ($5 each), Flint a3 + a4 ($10 each), Mistral Small 3.1 a2
  (H200, $20, last).
- EINFRA (free): Mistral Medium 3.5 on the 3 new tasks at k=4 (`einfra-mistral-medium-3-5-k4-v11new`);
  eInfra answered again at 01:20. **models.csv must get this job prefix** at sync (current prefix is only
  `kuba-mistral-medium-3-5-k4`).
- Worst case if every job hits its cap: ~$229 (< $246). Pods: HF 3 + token 3 + 2 = 8.
- OpenRouter models are not re-run (separate credit).
- Started 01:23 (`/work/phase6.log`), ends with `PHASE6 DONE`.

## Laptop
- `scripts/local/inkling_t60.sh` resumed 01:24 (now resume-aware): the 11 remaining tasks Inkling 2 Mini failed under the
  standard limit, re-run with a 60-min agent limit. Log `tmp/local-llm/inkling_t60.log`.

## Hourly log
- 02:44 Cluster healthy (controller + 9 task pods, none older than 38 min, nothing Pending). One endpoint `bt-gemma-4-e4b-it`, matching the HF lane.
  Done: Gemma 4 12B a2 55/55, 23 pass (0.42); Mistral Medium 3.5 new tasks (eInfra) 10/12 pass.
  Gemma 3 27B a2 stopped by the budget guard at 02:38 after 30 scored, 0 pass (attempt 1 stays valid; a2 is partial).
  Running: Gemma 4 E4B a2 (HF EP), Qwen3-32B a2, Qwen3-30B-A3B-Instruct-2507 a2 (HF router).
  Laptop: Inkling 60-min re-run alive (harbor resume of the 1200-s group).
- 03:44 Cluster healthy; deleted 2 orphan pods (98/81 min) left by the budget-stopped Gemma 3 27B a2 job. One endpoint `bt-gemma-4-e4b-it`, matching the HF lane.
  Running: Gemma 4 E4B a2 48/55 scored, 2 pass; Qwen3-32B a2 38 scored, 5 pass; Qwen3-30B-A3B-Instruct-2507 a2 16 scored, 3 pass.
  Errors are mostly AgentTimeout; a few EnvironmentStartTimeout (1-3 per job), not dominant.
  Laptop: Inkling 60-min re-run still alive (1200-s group).
- 04:44 Cluster healthy; deleted 1 orphan pod (100 min) from the finished Gemma 4 E4B a2 job. Endpoint `bt-flint-v1-1` initializing (HF lane started Flint a3 at 04:39), as expected.
  Finished since 03:44: Gemma 4 E4B a2, Devstral Small 2 a2 (HF EP); Qwen3-32B a2, Qwen3-30B-A3B-Instruct-2507 a2, gpt-oss-20b a2 (HF router).
  Running: Nemotron 3 Nano a2 36 scored/18 pass, Qwen2.5-72B a2 just started. No infra-error-dominated jobs.
  Laptop: Inkling 60-min group 1200: 6 done (3 newly pass: cigar-c, hwe-d, pwm-d; 3 timeouts), statgen-gwas-c running.
- 05:44 Cluster healthy (no pod older than 53 min, nothing Pending). One endpoint `bt-flint-v1-1`, running for the HF lane's Flint a3.
  Finished: Nemotron 3 Nano a2 (05:15). Running: Flint a3 34 scored/32 pass; Qwen2.5-72B a2 18 scored/4 pass (6 BadRequest = 32k context overflow, counted as fail); Llama 3.3 70B a2 25 scored/2 pass.
  Laptop: Inkling 60-min re-run: 7 of 13 done (3 newly pass), statgen-prs-b running.
- 06:44 Cluster healthy; deleted 1 orphan pod (113 min) from the finished Flint a3 job. One endpoint `bt-qwen3-30b-a3b-thinking-2507`, matching the HF lane.
  Finished: Flint a3 (06:07), Llama 3.3 70B a2 (06:37). Running: Qwen3-30B-Thinking a2 37 scored/3 pass; DeepSeek-V3 a2 8/2; Qwen2.5-72B a2 31/6 (11 BadRequest = 32k context overflow, counted as fail).
  Laptop: Inkling 60-min re-run: 8 of 13 done (3 newly pass), statgen-qc-pca-c running.
- 07:44 Cluster healthy (no pod older than 16 min). One endpoint `bt-devstral-small-2507`, matching the HF lane.
  Finished: Qwen2.5-72B a2 (07:16), Qwen3-30B-Thinking a2 (07:19). Running: Devstral 2507 a2 17/5; DeepSeek-V3 a2 45/13 (3 BadRequest); Qwen3.6-35B-A3B a3 10/7 (strong-model round 3 started).
  Laptop: Inkling 60-min group 1200 finished (9 tasks: 4 newly pass incl. statgen-qc-pca-c); group 900 running, ortholog-rbh-clusters now passes. So far 5 of 13 earlier failures pass with 60 min.
- 08:05 Laptop Inkling 60-min re-run paused by hand (Petr). Done 10 of 13: 5 newly pass (cigar-c, hwe-d, pwm-d, statgen-qc-pca-c, ortholog-rbh); rnaseq-featurecounts-matrix interrupted (will restart), vcf-diploid-consensus and insert-size-stats not run. Resume: `bash scripts/local/inkling_t60.sh`.
  Phase 6: 11 of 31 queue jobs claimed; HF lane at Devstral 2507 (then Magistral, Flint a4, Mistral Small 3.1 $20). ETA ~16:00-18:00.
- 08:44 Cluster healthy (no pod older than 16 min). One endpoint `bt-devstral-small-2507`, matching the HF lane.
  Finished: DeepSeek-V3 a2 51 scored/13 pass; Qwen3.6-27B a3 54/51. Running: Devstral 2507 a2 48/11; Qwen3.6-35B-A3B a3 46/33; DaisyRose-27B a3 6/5.
  Laptop: Inkling paused by Petr at 08:05; left paused on purpose (not restarted).
- 10:22 Cluster healthy (no pod older than 5 min). One endpoint `bt-magistral-small-2509`, matching the HF lane.
  Finished since 08:44: Devstral 2507 a2 (09:04), DaisyRose a3 (09:28), Qwen3.6-35B-A3B a3, Qwen3.5-35B-A3B a3 (09:48).
  Running: Magistral a2 40/7; Qwen3.5-27B a3 53/49; Gemma 4 26B a3 37/31. Laptop Inkling stays paused (Petr).
- 10:44 Cluster healthy (1 pod just Pending, 0 min, normal). One endpoint `bt-magistral-small-2509`, matching the HF lane.
  Finished: Qwen3.5-27B a3 (10:32). Running: Magistral a2 45/8; Gemma 4 26B a3 44/38; Gemma 4 31B a3 32/26. Laptop Inkling paused (Petr).
- 11:44 Cluster healthy (oldest task pod 57 min, live). One endpoint `bt-flint-v1-1`, matching the HF lane (Flint a4 since 11:12).
  Magistral a2 hit its 2-h GPU-time cap at 11:12, but all 55 trials already had results (mean 0.145); endpoint deleted cleanly. The BUDGET_EXCEEDED marker here does not mean data is missing.
  Finished: Gemma 4 31B a3, Gemma 4 26B a3. Running: Flint a4 22/20; Granite 4.2 8B a3 22/16; Nemotron 3.5 Lightning a3 49/33. Laptop Inkling paused (Petr).
- 12:44 Cluster healthy; deleted 1 orphan pod (117 min) from the finished Gemma 4 31B a3 job. One endpoint `bt-mistral-small-3-1-24b-2503`, matching the HF lane (last HF job, $20 cap, started 12:29).
  Finished: Flint a4 (12:29), Nemotron 3.5 Lightning a3 (11:47). Running: Mistral Small 3.1 a2 2/1; Granite 4.2 8B a3 41/27; GLM-4.7-Flash a3 24/10. Laptop Inkling paused (Petr).
- 13:44 Cluster healthy (oldest task pod 68 min, statgen-gwas-c of the running Mistral job). One endpoint `bt-mistral-small-3-1-24b-2503`, matching the HF lane.
  Finished: Granite 4.2 8B a3 (13:36). Running: Mistral Small 3.1 a2 14/1 (8 AgentTimeout, slow model, as before); GLM-4.7-Flash a3 41/17; Qwen3.5-9B a3 just started. Laptop Inkling paused (Petr).
- 14:44 Cluster healthy; deleted 1 orphan pod (128 min) from the finished Granite a3 job. One endpoint `bt-mistral-small-3-1-24b-2503`, matching the HF lane.
  Finished: GLM-4.7-Flash a3 (14:16). Running: Mistral Small 3.1 a2 26/1 (16 AgentTimeout, 3 EnvStartTimeout); Qwen3.5-9B a3 26/14; Qwen3.6-35B-A3B a4 just started (round 4 begun). Laptop Inkling paused (Petr).
- 15:44 Cluster healthy; deleted 2 leaked pods (112/106 min) whose trials in the running Mistral job already had result.json. One endpoint `bt-mistral-small-3-1-24b-2503`, matching the HF lane.
  Running: Mistral Small 3.1 a2 40/5 (23 AgentTimeout); Qwen3.5-9B a3 45/25; Qwen3.6-35B-A3B a4 20/16 but 7 EnvironmentStartTimeout (pod quota held by leaked pods; should ease now). These trials will be missing cells for a4. Laptop Inkling paused (Petr).
- 16:44 Cluster healthy (no pod older than 15 min). HF lane done at 16:34: Mistral Small 3.1 a2 hit its $20 / 4-h cap with all 55 trials recorded (50 scored, 6 pass, 31 AgentTimeout); endpoint deleted, none left (correct).
  Finished: Qwen3.5-9B a3 53/29; Qwen3.6-35B-A3B a4 48/39 (7 EnvStartTimeout = missing cells). The HF lane now helps the token queue (3 lanes).
  Running a4: Qwen3.6-27B 46/43, DaisyRose 9/9, Qwen3.5-35B-A3B 12/10. Still queued: 7 a4 jobs. ETA ~19:00-19:30. Laptop Inkling paused (Petr).
- 20:54 (no checks 16:44-20:54, laptop likely asleep.) Cluster healthy; deleted 1 orphan pod (120 min) from the finished Granite a4 job. No HF endpoints (correct, HF lane done).
  Token queue empty since 20:39; all a4 jobs finished except Qwen3.5-9B a4 (started 19:35, 28/15 so far). PHASE6 DONE expected within ~1 h.

## Phase 7 (Petr approved 2026-12-14 ~21:00)
- Script `scripts/cluster/phase7.sh`, queue `phase7_queue.tsv` (39 jobs), endpoint order `phase7_hf.txt`, eInfra task lists `p7lists/`.
  `missing_tasks.py` gained `--jobs-root/--prefixes/--target` (tasks with < N attempts over all of a model's jobs) and `--list`.
- Content: fills to 4 attempts for 11 strong HF-router models (-f7a, -f7b; f7b waits for f7a), Qwen3-32B to >= 2;
  eInfra fills (free) for gpt-oss-120b, GLM-5.3, GLM-5.3-Flash, Kimi K3.1 Pro; attempts 3+4 for Nemotron 3 Nano, DeepSeek-V3,
  gpt-oss-20b, Qwen3-30B-A3B-Instruct-2507 (router) and Gemma 4 12B, Devstral Small 2 (endpoints); OpenRouter attempt 2 for
  Mistral Nemo, Qwen3-14B, Qwen3-30B-A3B, Mistral Small 3.2; endpoint fills Flint (to 4), Qwen3-30B-Thinking, Magistral,
  Gemma 4 E4B, Mistral Small 3.1 (to >= 2). Not re-run: Gemma 3 27B (budget-capped twice), Llama 3.3 70B, Mistral Small 3.1 full.
- Worst case if all caps hit: HF ~$116 of $147 left; OpenRouter <= 4 x $5.29 (real cost expected ~$5).
- Chained via `/work/cluster/phase7_chain.sh` (started 21:05): waits for PHASE6 DONE, then `/work/phase7.log`.
- 21:12 Added a final sweep to phase 7 (Petr: repeat unfinished tasks of capped jobs if credits remain): every capped token-priced
  extra-attempt job (Gemma 3 27B a2 from phase 6, plus any capped in phase 7) gets one follow-up "<job>-r" on tasks still below that
  round's attempt count, $3 cap each, never swept twice; endpoint jobs not swept. Dry run: Gemma 3 27B a2-r = 23 tasks.
  Capped jobs never exclude a model; exclusion is only the manual `status` column in analysis/models.csv.
- 21:32 Cluster healthy (3 task pods, all < 10 min). No endpoints (correct). Phase 6 last job Qwen3.5-9B a4 at 42/55 scored, 20 pass, on the 3 statgen tasks now.
  Phase 7 not started yet; chain process alive and waiting for PHASE6 DONE. Laptop Inkling paused (Petr).
- 22:32 PHASE6 DONE at 22:21 (Qwen3.5-9B a4 finished). Phase 7 started 22:21 as chained. Cluster healthy (no pod older than 7 min).
  One endpoint `bt-gemma-4-12b-it`, matching the HF lane (Gemma 4 12B a3). eInfra fills: gpt-oss-120b and GLM-5.3 done, GLM-5.3-Flash running.
  Token lane: Nemotron 3 Nano a3 started (6 scored). Laptop Inkling paused (Petr). Phase-6 sync waits until PHASE7 DONE.
- 23:32 Phase 7 healthy (no pod older than 12 min). One endpoint `bt-gemma-4-12b-it`, matching the HF lane (Gemma 4 12B a3, 42/20).
  eInfra fills all done (22:53). Finished: Nemotron 3 Nano a3 (23:30). Running: DeepSeek-V3 a3 29/7, gpt-oss-20b a3 just started. Laptop Inkling paused.
- 00:08 (Dec 15) Laptop resumed on Petr's request: `scripts/local/laptop_chain_1215.sh` = rest of the Inkling 60-min re-run
  (rnaseq-featurecounts-matrix restarted, then vcf-diploid-consensus, insert-size-stats), then Qwen3.8-27B (4-bit, Ollama) on all 55 tasks
  with a 2-h agent limit per task (`scripts/local/qwen38_t120.sh`, jobs local-qwen3.8-27b-t120-{1200,900,600}, multipliers 6/8/12).
- 00:40 Phase 7 healthy (no pod older than 17 min). One endpoint `bt-devstral-small-2-2512`, matching the HF lane (Devstral Small 2 a3, 42/32).
  Finished: Gemma 4 12B a3 (00:11), DeepSeek-V3 a3 (00:40), gpt-oss-20b a3 (54 scored/8 pass in 12 min: the model answers fast, not an error).
  Running: Qwen3-30B-A3B-Instruct-2507 a3 28/8; Nemotron 3 Nano a4 just started.
  Laptop: Inkling 60-min re-run on rnaseq-featurecounts-matrix (started 00:07); 2 tasks left, then Qwen3.8-27B.
- 01:40 Phase 7 healthy (no pod older than 12 min). One endpoint `bt-gemma-4-12b-it`, matching the HF lane (Gemma 4 12B a4, 41/20). Devstral Small 2 a3 done (00:49).
  Running: Nemotron 3 Nano a4 41/16; Qwen3-30B-A3B-Instruct-2507 a3 51/13 (14 AgentTimeout).
  Laptop: Inkling 60-min group 900 still running (featurecounts + vcf-diploid-consensus), then insert-size-stats, then Qwen3.8-27B.
- 02:40 Phase 7 healthy (no pod older than 13 min). One endpoint `bt-devstral-small-2-2512`, matching the HF lane (Devstral Small 2 a4, 42/27). Gemma 4 12B a4 done (02:13).
  Finished: Qwen3-30B-A3B-Instruct-2507 a3, Nemotron 3 Nano a4. Running a4: DeepSeek-V3 31/5, gpt-oss-20b 32/12.
  Laptop: Inkling 60-min group 900 done; last task insert-size-stats running (group 600), then Qwen3.8-27B starts.
- 03:40 Phase 7 healthy (no pod older than 16 min). Endpoint `bt-magistral-small-2509` initializing, matching the HF lane (Magistral fill).
  Done: Devstral Small 2 a4 (02:49), Flint fill (03:18), Qwen3-30B-Thinking fill (03:35), DeepSeek-V3 a4 (03:14). Running: Qwen3-30B-A3B-Instruct-2507 a4 13/4, OpenRouter Mistral Nemo a2 5/0.
  Laptop: INKLING T60 DONE 03:08. With a 60-min limit 6 of the 13 previously failed tasks pass (cigar-consumption-ledger-c, hwe-exact-test-d,
  pwm-bidirectional-scan-d, statgen-qc-pca-c, ortholog-rbh-clusters, vcf-diploid-consensus) -> local Inkling 48/55 = 0.87 vs 0.76 at the standard limit and 0.90 cloud.
  Qwen3.8-27B 2-h run started 03:08 (first task assembly-vs-reference-sv).
- 04:40 Phase 7 healthy (no pod older than 19 min). HF lane done at 04:24 (Magistral, Gemma 4 E4B, Mistral Small 3.1 fills all exit 0); no endpoints left (correct).
  Running: Qwen3-30B-A3B-Instruct-2507 a4 34/11; OpenRouter Mistral Nemo a2 22/0, Qwen3-14B a2 11/1. Queued: Qwen3-30B-A3B and Mistral Small 3.2 (OR), strong-model fills, then the sweep.
  Laptop: Qwen3.8-27B 2-h run, first task (assembly-vs-reference-sv) running for 93 min.
- 05:40 Phase 7 healthy (no pod older than 19 min), no endpoints (correct, HF lane done). No phase7.log line since 04:24 = three long token jobs still running, not a stall:
  Qwen3-30B-A3B-Instruct-2507 a4 48/14, OpenRouter Mistral Nemo a2 32/0 (20 AgentTimeout), Qwen3-14B a2 37/5.
  Laptop: Qwen3.8-27B 2-h run 1 of 55 done (assembly-vs-reference-sv timed out at 2 h); bam-pair-orientation-stats running.
- 06:40 Phase 7 healthy (no pod older than 18 min), no endpoints. Finished: Qwen3-30B-A3B-Instruct-2507 a4 (06:20), OpenRouter Qwen3-14B a2 (06:34).
  Running (OpenRouter a2): Mistral Nemo 48/0 (31 AgentTimeout), Qwen3-30B-A3B 11/0, Mistral Small 3.2 2/0. Strong-model fills and the sweep still queued.
  Laptop: Qwen3.8-27B 2-h run 1/55 done; bam-pair-orientation-stats running ~1.5 h.
- 07:40 Phase 7 healthy (oldest pod 70 min, under the 75-min rule). No endpoints. Finished: OpenRouter Mistral Nemo a2 (07:12, 0 pass), Qwen3.5-27B fill f7a.
  Running: OR Mistral Small 3.2 a2 40/9; OR Qwen3-30B-A3B a2 31/3 (3 RateLimitError, minor); Qwen3.5-35B-A3B fill f7a 6/4. Remaining fills and sweep queued.
  Laptop: Qwen3.8-27B 2-h run 2/55 done, 1 pass (bam-pair-orientation-stats, passed at the time limit); bam-softclip-breakpoints running.
- 09:14 (no check 07:40-09:14, laptop probably slept.) Deleted 2 orphan pods (164/83 min) from finished OpenRouter Mistral Nemo a2 and Mistral Small 3.2 a2. No endpoints.
  Phase 7 near the end: all OR a2 and most fills done; most second-round fills (f7b) had nothing left to run (fills reached 4). Running: DaisyRose f7a, Qwen3.5-9B f7b (2 tasks), GLM-4.7-Flash f7b (1). Then the sweep.
  Laptop: Qwen3.8-27B 2-h run 2/55 done (1 pass); bam-softclip-breakpoints running.
- 09:20 Laptop Qwen3.8-27B 2-h run paused by Petr: 2/55 done (assembly-vs-reference-sv timeout, bam-pair-orientation-stats pass); bam-softclip-breakpoints was running and will be redone.
  Resume: `nohup bash scripts/local/qwen38_t120.sh >> tmp/local-llm/qwen38_t120.log 2>&1 &`. Hourly check leaves it paused.
- 09:40 Phase 7: all queue jobs finished by 09:30 (DaisyRose, Qwen3.5-9B and GLM-4.7-Flash fills done; the other f7b rounds had nothing left).
  Sweep running: Gemma 3 27B a2-r on 23 tasks ($3 cap), the only capped job found. Cluster healthy, no endpoints. Laptop Qwen3.8-27B paused (Petr).
- 10:16 PHASE7 DONE. Sweep: Gemma 3 27B a2-r hit its $3 cap after 17 of 23 tasks (by design not swept again).

## Sync and re-analysis (2026-12-15 ~11:30)
- Copied 65 finished phase-6/7 jobs plus 4 capped jobs of included models (Magistral a2, Mistral Small 3.1 a2, Gemma 3 27B a2 and a2-r;
  capped jobs have no finished_at, so sync_results.sh skips them) into results_per_model/ with timing. kubectl-exec tar streams were
  truncated on large jobs; copied compressed and verified instead (3 tries; 1 retry needed).
- models.csv: mistral-medium-3.5 now includes einfra-mistral-medium-3-5-k4-v11new (55 tasks, k=4); laptop Inkling 60-min row now has
  all 13 re-run tasks (6 pass).
- build_matrix.py: DeepInfra's overflow wording "should not exceed max_num_tokens" now counts as context overflow = fail (Petr's rule);
  DeepSeek-V3 statgen-qc-pca-c was otherwise missing.
- Result: 45 included models, 8,464 counted trials (was ~5,400). Attempts per task: 24 models >= 4 on every task, 14 >= 2,
  7 with 1-9 tasks at a single attempt (Gemma 3 27B 9 tasks; Qwen3-30B-A3B 3; others 1).
- Headline numbers (analysis/stats_summary.md): model-level OLS date + size: +3.21 logit/year (SE 0.22), +0.57 per doubling (SE 0.21), R^2 0.86
  (before: +3.17, +0.52); date only R^2 0.79; size only R^2 0.00. Trial-level GLMM: +4.42/year (SD 0.08), +0.78 per doubling (SD 0.03).
  IRT: the 3 new tasks are among the 8 hardest (statgen-gwas-c b=0.91, prs-b 0.46, qc-pca-c 0.36); hardest kmer-genome-profile, assembly-vs-reference-sv.
- Timing (analysis/timing_summary.md): LLM 74% of agent time (85% on solved), tool 24% (13%); solved trial median 1.3 min, 6 turns;
  Spearman task-adjusted total time vs pass rate now -0.30 (42 models; was -0.14 on 39). The paper draft in final_paper/ still uses the
  44-configuration numbers from before phases 6-7; not touched.

## Phase 8 (Petr, 2026-12-15 ~14:20: "use $6.8 OpenRouter + $109 HF: fill skipped tasks + more passes for models < 3")
- `scripts/cluster/phase8.sh` (phase-7 machinery, no sweep), queue `phase8_queue.tsv` (25 jobs), endpoints `phase8_hf.txt` (7), lists `p8lists/`.
- Fills to 4: DeepSeek-V3, gpt-oss-20b, Nemotron 3 Nano (kmer-genome-profile x3), Qwen3-30B-A3B-Instruct-2507 (2 rounds), Qwen3.5-9B,
  Granite 4.2 8B (statgen-gwas-c x3, statgen-qc-pca-c x1); gpt-oss-120b on eInfra; Gemma 3 27B to >= 2 (9 tasks).
- Attempts 3 + 4: OpenRouter Mistral Nemo, Mistral Small 3.2, Qwen3-14B, Qwen3-30B-A3B (a4 only while OR credit lasts);
  HF router Qwen3-32B, Llama 3.3 70B, Qwen2.5-72B; HF endpoints Devstral Small 2507, Qwen3-30B-Thinking, Magistral ($6 cap).
  Attempt 3 only: Gemma 3 27B (router, runaway contexts), Mistral Small 3.1 (H200, $20).
- Worst case if every cap is hit: HF ~$103 of $109. OpenRouter: real a2 costs suggest ~$4-6 per round of the 4 models; a4 jobs may
  fail with payment errors once the $6.8 credit is gone (not counted as attempts).
- Started 14:22 on the pod: /work/phase8.log.
- 15:21 Phase 8 healthy (no pod older than 18 min). One endpoint `bt-devstral-small-2507`, matching the HF lane (Devstral 2507 a3, 25/3).
  Done: all small fills (eInfra gpt-oss-120b, DeepSeek-V3, gpt-oss-20b, Nemotron 3 Nano x3, Qwen3-30B-Instruct f8a, Qwen3.5-9B, Granite x2).
  Running: Gemma 3 27B fill to 2 (2/9 so far), OpenRouter Mistral Nemo a3 (5 scored, no credit errors).
- 16:21 Phase 8 healthy (no pod older than 14 min). Endpoint `bt-qwen3-30b-a3b-thinking-2507` initializing, matching the HF lane. Devstral 2507 a3 done (16:17).
  Gemma 3 27B fill to 2 done (15:32). Running OpenRouter a3: Mistral Nemo 23/0, Mistral Small 3.2 23/5 (no credit errors yet).
- 16:38 Phase 8 cut (Petr: results needed by 21:00): `scripts/cluster/phase8_deadline.sh` skipped all attempt-4 token jobs and the
  endpoint jobs not yet started (Magistral a3/a4, Mistral Small 3.1 a3, Devstral 2507 a4, Qwen3-30B-Thinking a4; marked with a
  "skipped" BUDGET_EXCEEDED file, no trials). Qwen3-30B-Thinking a3 continues; then the HF lane helps with the remaining attempt-3
  token jobs (OR Qwen3-14B, Qwen3-30B-A3B; router Qwen3-32B, Llama 3.3 70B, Qwen2.5-72B, Gemma 3 27B; Qwen3-30B-Instruct fill f8b).
  Hard stop 19:50 (SIGINT, finished trials kept, endpoints deleted), PHASE8 DONE; sync + re-analysis by a one-off at 19:57.
- Laptop Qwen3.8-27B local run abandoned (Petr: Inkling is enough); 2/55 tasks were done, not used.
- 19:03 Phase 8 healthy (no pod older than 16 min), no endpoints (Qwen3-30B-Thinking a3 done 17:57; HF lane now on token jobs). Deadline script alive.
  Finished a3: Mistral Small 3.2 (18:31), Mistral Nemo (18:48). Running a3 until 19:50: OR Qwen3-14B 28/1, OR Qwen3-30B-A3B 10/0, router Qwen3-32B 9/0.
  Will not start before the stop: Llama 3.3 70B, Qwen2.5-72B, Gemma 3 27B a3, Qwen3-30B-Instruct f8b. No OpenRouter credit errors so far.
- 19:16 Hard stop moved to 20:25 (Petr: OK to run until 20:30); final sync + re-analysis at 20:31.
- 19:47 Phase 8 healthy (no pod older than 14 min), no endpoints, deadline script alive (stop 20:25). a3 progress: Qwen3-14B 42/55, Qwen3-30B-A3B 29/55, Qwen3-32B 25/55 (results incl. errors).
- 20:27 PHASE8 DONE (hard stop). No endpoints left. 16 phase-8 jobs with trials copied (verified), incl. interrupted OR Qwen3-30B-A3B a3 (41/55)
  and Qwen3-32B a3 (45/55). Not run: Llama 3.3 70B, Qwen2.5-72B, Gemma 3 27B a3, Magistral and Mistral Small 3.1 a3, all attempt-4 jobs.

## Re-analysis after phase 8 (2026-12-15 20:45)
- 45 included models, 8,833 counted trials (11:30: 8,464). 44 paper models: 27 with >= 4 attempts on every task, 37 with mean >= 3;
  at ~2: Qwen2.5-72B, Llama 3.3 70B, Gemma 3 27B (2.00, no task below 2 any more), Mistral Small 3.1 (2.02), Magistral (2.05); Qwen3-32B 2.80, Qwen3-30B-A3B 2.71.
- OLS date + size: +3.31 logit/year (SE 0.23), +0.60 per doubling (SE 0.21), R^2 0.86 (11:30: +3.21, +0.57); date only R^2 0.78; size only 0.00.
  Date + active size: +3.27/year, +0.30 per doubling of active params. GLMM: +4.51/year (SD 0.08), +0.81 per doubling (SD 0.03) (11:30: +4.42, +0.78).
- IRT: hardest kmer-genome-profile (b 3.82), assembly-vs-reference-sv (2.46); new tasks statgen-gwas-c b 1.30, prs-b 0.79, qc-pca-c 0.68 (pass 0.35-0.45).
- Timing: LLM 74% / tool 24% of agent time (solved 85% / 13%); solved median 1.3 min, 6 turns; Spearman time vs pass rate -0.33 (11:30: -0.30).
