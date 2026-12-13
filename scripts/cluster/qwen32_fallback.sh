#!/usr/bin/env bash
# One-off (2026-12-12, user-approved): if the OpenRouter Qwen3-32B job ends still dominated by upstream
# RateLimitErrors, re-run Qwen3-32B in full via the HF router (DeepInfra, same weights) under the same $5 guard.
# DeepInfra's context is 40,960 tokens, so max_tokens is 16384 here (32768 would reject prompts > 8k tokens).
#   nohup bash /work/cluster/qwen32_fallback.sh > /work/qwen32_fallback.log 2>&1 &
set -uo pipefail
export PYTHONPATH=/work/cluster
PY=/work/home/.local/share/uv/tools/harbor/bin/python
cd /work
OR_JOB=or-qwen-qwen3-32b-k1-20261211
JOB=hfr-qwen-qwen3-32b-deepinfra-k1-20261211
KEY=Qwen/Qwen3-32B:deepinfra
log() { echo "[$(date +%H:%M:%S)] $*"; }
log "waiting for the OR Qwen3-32B job to exit"
until grep -q "OR qwen/qwen3-32b: exit" /work/overnight.log; do sleep 60; done
read -r rl total < <($PY - <<PY
import json, glob
rl = n = 0
for f in glob.glob("jobs/$OR_JOB/*/result.json"):
    n += 1
    e = (json.load(open(f)).get("exception_info") or {}).get("exception_type")
    rl += e == "RateLimitError"
print(rl, n)
PY
)
log "OR job: $rl RateLimitError of $total trials"
if [ "$rl" -lt 10 ]; then log "rate limit did not persist; nothing to do"; exit 0; fi
log "starting $JOB (budget \$5, max_tokens 16384, n=3)"
OPENAI_API_KEY=$HF_TOKEN harbor run --path /work/tasks52 --agent terminus-2 -m "openai/$KEY" \
  --ak api_base=https://router.huggingface.co/v1 --ak 'llm_call_kwargs={"max_tokens": 16384}' \
  --env harbor_k8s_env:CeritKubernetesEnvironment --ek image_registry=ghcr.io/simecek --ek pod_ready_timeout_sec=900 \
  -n 3 -k 1 --job-name "$JOB" -o jobs > "logs/$JOB.log" 2>&1 &
hp=$!
sleep 5
$PY /work/cluster/budget_guard.py "jobs/$JOB" "$KEY" 5 "$hp" >> "logs/$JOB.budget.log" 2>&1 &
gp=$!
wait $hp; rc=$?
kill $gp 2>/dev/null; wait $gp 2>/dev/null
log "$JOB: exit $rc$( [ -f "jobs/$JOB/BUDGET_EXCEEDED" ] && echo ' BUDGET_EXCEEDED') FALLBACK DONE"
