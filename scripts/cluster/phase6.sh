#!/usr/bin/env bash
# Phase 6 (2026-12-14 night, Petr: "use the remaining ~$246 HF credits"), executed INSIDE the controller pod.
# More attempts on all 55 tasks for models served from HF credits (job "<base>-aN", one attempt each):
#   * TOKEN (HF router, $5.29 cap per job): attempt 2 for the 8 weak k=1 models, then attempts 3 and 4 for
#     the 11 stronger models that already have ~2 attempts (-> k~4, like Anna's and Kuba's series);
#   * HF lane (own endpoints, one at a time, wall-clock cap = budget / GPU $/h): attempt 2 for the endpoint
#     models, Flint attempts 3 and 4, Mistral Small 3.1 (H200) last;
#   * EINFRA (free): Mistral Medium 3.5 on the 3 new tasks at k=4 (eInfra was down on 2026-12-12).
# Worst case if every job hit its cap: token 30 x $5.29 + endpoints $70 = ~$229 (< $246).
# Machinery copied from phase3.sh (claims, budget_guard, missing_tasks).
#
#   nohup bash /work/cluster/phase6.sh > /work/phase6.log 2>&1 < /dev/null &
#   DRY_RUN=1 bash /work/cluster/phase6.sh
set -uo pipefail
export PYTHONPATH=/work/cluster
PY=/work/home/.local/share/uv/tools/harbor/bin/python
ROOT=/work/tasks55
NEW=statgen-prs-b,statgen-gwas-c,statgen-qc-pca-c
QUEUE=/work/cluster/phase6_queue.tsv
POD_READY=900
N_HF=${N_HF:-3}; N_EI=${N_EI:-2}; N_TOK=${N_TOK:-3}
# endpoint jobs: model:budget:job (run in this order, one endpoint at a time)
HF_JOBS=${HF_JOBS:-"gemma-4-12b-it:5:hf-gemma-4-12b-it-k1-20261213-a2 gemma-4-e4b-it:5:hf-gemma-4-e4b-it-k1-20261213-a2 devstral-small-2-2512:5:hf-devstral-small-2-2512-k1-20261211-a2 flint-v1.1:10:hf-flint-v1.1-k1-20261212-a3 qwen3-30b-a3b-thinking-2507:5:hf-qwen3-30b-a3b-thinking-2507-k1-20261211-a2 devstral-small-2507:5:hf-devstral-small-2507-k1-20261211-a2 magistral-small-2509:5:hf-magistral-small-2509-k1-20261211-a2 flint-v1.1:10:hf-flint-v1.1-k1-20261212-a4 mistral-small-3.1-24b-2503:20:hf-mistral-small-3.1-24b-2503-k1-20261211-a2"}
ENV_ARGS=(--env harbor_k8s_env:CeritKubernetesEnvironment --ek image_registry=ghcr.io/simecek --ek pod_ready_timeout_sec=$POD_READY)
[ -f /work/home/.einfra_token ] && EINFRA_AI_TOKEN=$(cat /work/home/.einfra_token)
cd /work && mkdir -p jobs logs subsets
CLAIMS=/work/claims-p6-$$; mkdir -p "$CLAIMS"

log() { echo "[$(date +%H:%M:%S)] $*"; }
finished() { [ -f "jobs/$1/result.json" ] && grep -q '"finished_at": "' "jobs/$1/result.json"; }

# subset <job> <mode> <base_job> <price_key>  -> prints "<n_tasks> <base_spend>"
subset() {
  local job=$1 mode=$2 base=$3 key=$4 extra=()
  [ "$mode" = new ] && extra+=(--only-always)
  if [ "$base" != - ]; then local b; for b in ${base//,/ }; do extra+=(--base-job "jobs/$b"); done; fi
  [ "$key" != - ] && extra+=(--price-key "$key")
  $PY /work/cluster/missing_tasks.py --tasks-root $ROOT --out "subsets/$job" --always $NEW "${extra[@]}"
}

run_token() {  # one queue line: lane mode model api base job k maxtok key ; $1 = lane label, $2 = n
  local label=$1 n=$2 lane mode model api base job k maxtok key
  read -r lane mode model api base job k maxtok key <<< "$3"
  if finished "$job" || [ -f "jobs/$job/BUDGET_EXCEEDED" ]; then log "$label $job: done/capped, skip"; return; fi
  [ -n "$base" ] && [ "$base" != - ] && [ -f "jobs/${base%%,*}/BUDGET_EXCEEDED" ] && { log "$label $job: base capped, skip"; return; }
  read -r ntask spent < <(subset "$job" "$mode" "$base" "$key")
  local budget
  budget=$(python3 -c "print(round(5.0 if '$mode'=='new' else max(0.5, 5.29-$spent), 2))")
  log "$label $job: start ($ntask tasks x k=$k, budget \$$budget, model $model)"
  [ -n "${DRY_RUN:-}" ] && { log "$label $job: exit 0 (dry run)"; return; }
  local args=(--path "subsets/$job" --agent terminus-2 -m "$model" -n "$n" -k "$k" --job-name "$job" -o jobs "${ENV_ARGS[@]}")
  [ "$api" != - ] && args+=(--ak "api_base=$api")
  [ "$maxtok" != 0 ] && args+=(--ak "llm_call_kwargs={\"max_tokens\": $maxtok}")
  local apikey=""
  case "$model" in openai/*) apikey=$HF_TOKEN ;; esac
  [ "$lane" = EINFRA ] && apikey=${EINFRA_AI_TOKEN:-}
  if [ -d "jobs/$job" ]; then
    OPENAI_API_KEY=$apikey harbor job resume -p "jobs/$job" > "logs/$job.log" 2>&1 &
  else
    OPENAI_API_KEY=$apikey harbor run "${args[@]}" > "logs/$job.log" 2>&1 &
  fi
  local hp=$! gp=""
  if [ "$key" != - ]; then
    sleep 5; $PY /work/cluster/budget_guard.py "jobs/$job" "$key" "$budget" "$hp" >> "logs/$job.budget.log" 2>&1 & gp=$!
  fi
  wait $hp; local rc=$?
  [ -n "$gp" ] && { kill $gp 2>/dev/null; wait $gp 2>/dev/null; }
  log "$label $job: exit $rc$( [ -f "jobs/$job/BUDGET_EXCEEDED" ] && echo ' BUDGET_EXCEEDED')"
}

worker() {  # worker <label> <lane-kind TOKEN|EINFRA> <n>
  local label=$1 kind=$2 n=$3 line job
  grep -v '^#' "$QUEUE" | awk -F'\t' -v k="$kind" '$1==k' | while IFS= read -r line; do
    job=$(echo "$line" | cut -f6)
    mkdir "$CLAIMS/$job" 2>/dev/null || continue
    run_token "$label" "$n" "$(echo "$line" | tr '\t' ' ')"
  done
  log "$label: $kind queue empty"
}

hf_lane() {
  local item m budget job rest
  for item in $HF_JOBS; do
    m=${item%%:*}; rest=${item#*:}; budget=${rest%%:*}; job=${rest#*:}
    if finished "$job" || [ -f "jobs/$job/BUDGET_EXCEEDED" ]; then log "HF $job: done/capped, skip"; continue; fi
    log "HF $job: start (55 tasks, GPU budget \$$budget)"
    [ -n "${DRY_RUN:-}" ] && { log "HF $job: exit 0 (dry run)"; continue; }
    $PY /work/cluster/run_hf_model.py "$m" $ROOT "$job" -n "$N_HF" -k 1 --budget-usd "$budget" --max-tokens 32768 --pod-ready $POD_READY > "logs/$job.log" 2>&1
    log "HF $job: exit $?"
  done
  log "HF lane done"
}

log "phase6 start: tasks=$(ls $ROOT | wc -l) new=$NEW pods HF=$N_HF EINFRA=$N_EI TOKEN=$N_TOK einfra_token=$([ -n "${EINFRA_AI_TOKEN:-}" ] && echo set || echo MISSING)"
( hf_lane; worker HFlane TOKEN "$N_HF" ) & P1=$!
( worker EIlane EINFRA "$N_EI"; worker EIlane TOKEN "$N_EI" ) & P2=$!
worker TOKlane TOKEN "$N_TOK" & P3=$!
wait $P1 $P2 $P3
log "PHASE6 DONE"
