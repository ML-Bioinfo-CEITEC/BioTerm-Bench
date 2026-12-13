# Phase 4 status (2026-12-13): models added to separate age from size

Petr (09:00): the panel has small models mostly from 2025 and large ones mostly from 2026 → add recent small and
older large models.
- Recent small: **Gemma 4 12B-it** (Google, 2026-05-23, 12B, Apache-2.0), own HF endpoint (A100, $5 = 2 h cap).
  Smoke OK at 09:18 (endpoint up in 390 s; answers in a ```json fence, which Terminus-2 parses).
- Older large, HF router (DeepInfra), $5.29 each: Llama 3.3 70B (2024-12), Qwen2.5-72B (2024-09; 32k context →
  max_tokens 8192), Llama 4 Scout 17B-16E (2025-04), DeepSeek-V3 (2024-12, 671B/37B).
- All on 55 tasks, k=1. Script `scripts/cluster/phase4.sh` (queue `phase4_queue.tsv`, chain `phase4_chain.sh`),
  log `/work/phase4.log`, started 09:18.
- Other small 2026 candidates not run yet: Gemma 4 E4B, Qwen3.5-4B, Nemotron 3 Nano 4B (each ~$5 on its own endpoint).
- 09:40 sync: 98 finished cluster jobs copied into results_per_model/ with timing (tmp/sync-20261213.log).
- 10:30 Petr: count context-window overflows (BadRequestError 'exceeds maximum input length', e.g. Qwen2.5-72B on DeepInfra 32k) as a FAIL (reward 0), not as missing.
