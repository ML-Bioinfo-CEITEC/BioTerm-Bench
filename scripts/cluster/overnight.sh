#!/usr/bin/env bash
# Overnight BioTerm run, executed INSIDE the controller pod (nohup). Three lanes in parallel;
# when a lane runs out of its own models it helps with the remaining token-priced jobs:
#   HF  lane: one temporary HF Inference Endpoint at a time (created -> tasks -> deleted)
#   HFR lane: pay-per-token models via the HF router  (/work/cluster/hfr_models.txt)
#   OR  lane: OpenRouter-only models                  (/work/cluster/or_models.txt)
# Pods per lane: N_HF=4, N_HFR=3, N_OR=2 (namespace quota ~9 task pods besides the controller).
#
# Budget caps (per model): BUDGET_PER_ATTEMPT (default $5) x K attempts.
#   - token lanes: budget_guard.py prices finished trials (prices.tsv) and kills the job;
#   - HF endpoint lane: wall-clock cap = budget / GPU price per hour (A100 $2.50, H200 $5);
#   - every LLM call: max_tokens=$MAX_TOKENS (default 32768).
# A killed job gets a BUDGET_EXCEEDED file and is never resumed automatically.
#
#   nohup bash /work/cluster/overnight.sh > /work/overnight.log 2>&1 &
#   tail -f /work/overnight.log
# Stop: pkill -f overnight.sh; pkill -f run_hf_model.py (endpoint is deleted on exit);
#       check https://ui.endpoints.huggingface.co that no bt-* endpoint is left.
set -uo pipefail
export PYTHONPATH=/work/cluster
PY=/work/home/.local/share/uv/tools/harbor/bin/python
TASKS=${TASKS:-/work/tasks52}
K=${K:-1}
TAG=${TAG:-$(date +%Y%m%d)}
BUDGET_PER_ATTEMPT=${BUDGET_PER_ATTEMPT:-5}
MAX_TOKENS=${MAX_TOKENS:-32768}
POD_READY=${POD_READY:-900}   # seconds to wait for a task pod (image pull)
N_HF=${N_HF:-4}; N_HFR=${N_HFR:-3}; N_OR=${N_OR:-2}
HF_MODELS=${HF_MODELS:-"qwen3-4b-instruct-2507 qwen3-8b qwen3-30b-a3b-thinking-2507 devstral-small-2507 magistral-small-2509 devstral-small-2-2512 mistral-small-3.1-24b-2503"}
BUDGET=$(python3 -c "print($BUDGET_PER_ATTEMPT*$K)")
HF_MAX_HOURS=$(python3 -c "print(round($BUDGET/2.5, 2))")
ENV_ARGS=(--env harbor_k8s_env:CeritKubernetesEnvironment --ek image_registry=ghcr.io/simecek --ek pod_ready_timeout_sec=$POD_READY)
cd /work && mkdir -p jobs logs

log() { echo "[$(date +%H:%M:%S)] $*"; }
finished() { [ -f "jobs/$1/result.json" ] && grep -q '"finished_at": "' "jobs/$1/result.json"; }

hf_lane() {
  for m in $HF_MODELS; do
    job="hf-$m-k$K-$TAG"
    if finished "$job" || [ -f "jobs/$job/BUDGET_EXCEEDED" ]; then log "HF $m: done/capped, skip"; continue; fi
    log "HF $m: start (GPU budget \$$BUDGET)"
    if [ -n "${DRY_RUN:-}" ]; then sleep 6; log "HF $m: exit 0 (dry run)"; continue; fi
    $PY /work/cluster/run_hf_model.py "$m" "$TASKS" "$job" -n "$N_HF" -k "$K" \
      --budget-usd "$BUDGET" --max-tokens "$MAX_TOKENS" --pod-ready "$POD_READY" > "logs/$job.log" 2>&1
    log "HF $m: exit $?"
  done
  log "HF lane done"
}

# run_guarded <lane> <price-key> <job> <model-arg> <api-key> <n> [extra harbor args...]
run_guarded() {
  local lane=$1 key=$2 job=$3 model=$4 apikey=$5 n=$6; shift 6
  if finished "$job" || [ -f "jobs/$job/BUDGET_EXCEEDED" ]; then log "$lane $key: done/capped, skip"; return; fi
  log "$lane $key: start (budget \$$BUDGET)"
  if [ -n "${DRY_RUN:-}" ]; then sleep $((RANDOM % 3 + 1)); log "$lane $key: exit 0 (dry run)"; return; fi
  if [ -d "jobs/$job" ]; then
    OPENAI_API_KEY=$apikey harbor job resume -p "jobs/$job" > "logs/$job.log" 2>&1 &
  else
    OPENAI_API_KEY=$apikey harbor run --path "$TASKS" --agent terminus-2 -m "$model" "$@" \
      --ak "llm_call_kwargs={\"max_tokens\": $MAX_TOKENS}" "${ENV_ARGS[@]}" \
      -n "$n" -k "$K" --job-name "$job" -o jobs > "logs/$job.log" 2>&1 &
  fi
  local hp=$!
  sleep 5
  $PY /work/cluster/budget_guard.py "jobs/$job" "$key" "$BUDGET" "$hp" >> "logs/$job.budget.log" 2>&1 &
  local gp=$!
  wait $hp; local rc=$?
  kill $gp 2>/dev/null; wait $gp 2>/dev/null
  log "$lane $key: exit $rc$( [ -f "jobs/$job/BUDGET_EXCEEDED" ] && echo ' BUDGET_EXCEEDED')"
}

# Shared queue of token-priced jobs. Every lane works through its own kind first and then
# helps with the other kind, so no pods sit idle. A job is claimed atomically with
# `mkdir` (CLAIMS is per run of this script), so it never runs twice in one run.
CLAIMS=/work/claims-$$
mkdir -p "$CLAIMS"

token_queue() {  # token_queue <first-kind>  -> lines "<kind> <model>"
  local hfr or
  hfr=$(grep -vE '^\s*(#|$)' /work/cluster/hfr_models.txt | sed 's/^/HFR /')
  or=$(grep -vE '^\s*(#|$)' /work/cluster/or_models.txt | sed 's/^/OR /')
  if [ "$1" = OR ]; then printf '%s\n%s\n' "$or" "$hfr"; else printf '%s\n%s\n' "$hfr" "$or"; fi
}

token_worker() {  # token_worker <lane-label> <first-kind> <n-pods>
  local label=$1 first=$2 n=$3 kind m job
  token_queue "$first" | while read -r kind m; do
    [ -z "$m" ] && continue
    if [ "$kind" = HFR ]; then
      job="hfr-$(echo "$m" | tr '/:.' '---' | tr '[:upper:]' '[:lower:]')-k$K-$TAG"
    else
      job="or-$(echo "$m" | tr '/:.' '---')-k$K-$TAG"
    fi
    mkdir "$CLAIMS/$job" 2>/dev/null || continue
    if [ "$kind" = HFR ]; then
      run_guarded "$label/HFR" "$m" "$job" "openai/$m" "$HF_TOKEN" "$n" --ak api_base=https://router.huggingface.co/v1
    else
      run_guarded "$label/OR" "$m" "$job" "openrouter/$m" "" "$n"
    fi
  done
  log "$label worker: queue empty"
}

log "overnight start: K=$K tasks=$(ls "$TASKS" | wc -l) budget/model=\$$BUDGET (HF endpoints: same \$ as GPU time) max_tokens=$MAX_TOKENS pods HF=$N_HF HFR=$N_HFR OR=$N_OR"
( hf_lane; token_worker HFlane HFR "$N_HF" ) & HFP=$!
token_worker HFRlane HFR "$N_HFR" & HFRP=$!
token_worker ORlane OR "$N_OR" & ORP=$!
wait $HFP $HFRP $ORP
log "ALL DONE"
