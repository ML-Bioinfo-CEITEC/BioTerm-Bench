#!/usr/bin/env bash
# Phase 8 (2026-12-15, Petr: "use the remaining $6.8 OpenRouter and $109 HF credits: fill in skipped tasks + more passes for
# models with < 3 attempts"). Same machinery as phase 7 (queue modes new|full|fill<N>|list; endpoint lane in phase8_hf.txt).
#   * fills to 4 attempts: DeepSeek-V3, gpt-oss-20b, Nemotron 3 Nano, Qwen3-30B-A3B-Instruct-2507, Qwen3.5-9B, Granite 4.2 8B
#     (HF router), gpt-oss-120b (eInfra, free); Gemma 3 27B to >= 2;
#   * attempts 3 (and 4 where affordable) for the paper models below 3 attempts per task: OpenRouter Mistral Nemo, Qwen3-14B,
#     Qwen3-30B-A3B, Mistral Small 3.2 (a3, then a4 while credit lasts); HF router Qwen2.5-72B, Llama 3.3 70B, Qwen3-32B (a3+a4),
#     Gemma 3 27B (a3); HF endpoints Devstral Small 2507, Qwen3-30B-Thinking, Magistral (a3+a4), Mistral Small 3.1 (a3 only, H200).
# Worst case if every job hit its cap: HF router ~$51 + endpoints $52 = ~$103 (< $109). No sweep in this phase.
#   nohup bash /work/cluster/phase8.sh > /work/phase8.log 2>&1 < /dev/null &
#   DRY_RUN=1 bash /work/cluster/phase8.sh
set -uo pipefail
export PYTHONPATH=/work/cluster
PY=/work/home/.local/share/uv/tools/harbor/bin/python
ROOT=/work/tasks55
NEW=statgen-prs-b,statgen-gwas-c,statgen-qc-pca-c
QUEUE=/work/cluster/phase8_queue.tsv
POD_READY=900
N_HF=${N_HF:-3}; N_EI=${N_EI:-2}; N_TOK=${N_TOK:-3}
# endpoint jobs: model:budget:job (run in this order, one endpoint at a time)
HF_JOBS=${HF_JOBS:-"$(grep -v '^#' /work/cluster/phase8_hf.txt | tr '\n' ' ')"}
ENV_ARGS=(--env harbor_k8s_env:CeritKubernetesEnvironment --ek image_registry=ghcr.io/simecek --ek pod_ready_timeout_sec=$POD_READY)
[ -f /work/home/.einfra_token ] && EINFRA_AI_TOKEN=$(cat /work/home/.einfra_token)
cd /work && mkdir -p jobs logs subsets
CLAIMS=/work/claims-p8-$$; mkdir -p "$CLAIMS"

log() { echo "[$(date +%H:%M:%S)] $*"; }
finished() { [ -f "jobs/$1/result.json" ] && grep -q '"finished_at": "' "jobs/$1/result.json"; }

# subset <job> <mode> <base_job> <price_key>  -> prints "<n_tasks> <base_spend>"
subset() {
  local job=$1 mode=$2 base=$3 key=$4 extra=()
  case "$mode" in
    fill*) $PY /work/cluster/missing_tasks.py --tasks-root $ROOT --out "subsets/$job" --jobs-root jobs --prefixes "$base" --target "${mode#fill}"; return ;;
    list)  $PY /work/cluster/missing_tasks.py --tasks-root $ROOT --out "subsets/$job" --list "/work/cluster/p8lists/$job.txt"; return ;;
  esac
  [ "$mode" = new ] && extra+=(--only-always)
  if [ "$base" != - ]; then local b; for b in ${base//,/ }; do extra+=(--base-job "jobs/$b"); done; fi
  [ "$key" != - ] && extra+=(--price-key "$key")
  $PY /work/cluster/missing_tasks.py --tasks-root $ROOT --out "subsets/$job" --always $NEW "${extra[@]}"
}

run_token() {  # one queue line: lane mode model api base job k maxtok key ; $1 = lane label, $2 = n
  local label=$1 n=$2 lane mode model api base job k maxtok key
  read -r lane mode model api base job k maxtok key <<< "$3"
  if finished "$job" || [ -f "jobs/$job/BUDGET_EXCEEDED" ]; then log "$label $job: done/capped, skip"; return; fi
  case "$mode" in full|new) [ -n "$base" ] && [ "$base" != - ] && [ -f "jobs/${base%%,*}/BUDGET_EXCEEDED" ] && { log "$label $job: base capped, skip"; return; } ;; esac
  if [[ "$job" == *-f8b ]] && [ -z "${DRY_RUN:-}" ]; then  # round 2 waits for round 1 of the same model
    local first=${job%-f8b}-f8a w=0
    while [ -d "$CLAIMS/$first" ] && ! finished "$first" && [ ! -f "jobs/$first/BUDGET_EXCEEDED" ] && [ $w -lt 7200 ]; do sleep 60; w=$((w+60)); done
  fi
  read -r ntask spent < <(subset "$job" "$mode" "$base" "$key")
  [ "${ntask:-0}" -eq 0 ] && { log "$label $job: nothing to run, skip"; return; }
  local budget
  case "$mode" in fill*|list) budget=${SWEEP_BUDGET:-1.5} ;; *) budget=$(python3 -c "print(round(5.0 if '$mode'=='new' else max(0.5, 5.29-$spent), 2))") ;; esac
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
  local item m budget job mode pre tasks n
  for item in $HF_JOBS; do
    IFS=: read -r m budget job mode pre <<< "$item"
    if finished "$job" || [ -f "jobs/$job/BUDGET_EXCEEDED" ]; then log "HF $job: done/capped, skip"; continue; fi
    tasks=$ROOT; n=55
    if [ "$mode" != full ]; then
      read -r n _ < <($PY /work/cluster/missing_tasks.py --tasks-root $ROOT --out "subsets/$job" --jobs-root jobs --prefixes "$pre" --target "${mode#fill}")
      tasks=/work/subsets/$job
      [ "$n" -eq 0 ] && { log "HF $job: nothing to run, skip"; continue; }
    fi
    log "HF $job: start ($n tasks, GPU budget \$$budget)"
    [ -n "${DRY_RUN:-}" ] && { log "HF $job: exit 0 (dry run)"; continue; }
    $PY /work/cluster/run_hf_model.py "$m" "$tasks" "$job" -n "$N_HF" -k 1 --budget-usd "$budget" --max-tokens 32768 --pod-ready $POD_READY > "logs/$job.log" 2>&1
    log "HF $job: exit $?"
  done
  log "HF lane done"
}

# Sweep (Petr, 2026-12-14: "repeat such unfinished tasks if credits remain"): every token-priced extra-attempt
# job that hit its cap (phase 6 Gemma 3 27B a2, plus any capped job of this phase) gets one follow-up job
# "<job>-r" on the tasks that still have fewer attempts than that job's round (aN -> N; fills -> their target).
# Budget $3 per follow-up; a follow-up is never swept again. Endpoint jobs are not swept.
sweep() {
  local job line base n mode tgt
  for job in hfr-google-gemma-3-27b-it-deepinfra-k1-20261211-a2 $(grep -v '^#' "$QUEUE" | awk -F'\t' '$1=="TOKEN"{print $6}'); do
    [ -f "jobs/$job/BUDGET_EXCEEDED" ] || continue
    line=$(grep -v '^#' "$QUEUE" "/work/cluster/phase6_queue.tsv" -h | awk -F'\t' -v j="$job" '$6==j' | head -1)
    [ -z "$line" ] && continue
    case "$job" in
      *-a[0-9]) tgt=${job##*-a}; base=${job%-a[0-9]} ;;
      *-f7a|*-f7b) mode=$(echo "$line" | cut -f2); tgt=${mode#fill}; base=$(echo "$line" | cut -f5) ;;
      *) continue ;;
    esac
    line=$(echo "$line" | awk -F'\t' -v OFS='\t' -v t="fill$tgt" -v b="$base" -v j="$job-r" '{$2=t; $5=b; $6=j; print}')
    log "SWEEP $job capped -> $job-r (tasks with < $tgt attempts)"
    SWEEP_BUDGET=3 run_token SWEEP 3 "$(echo "$line" | tr '\t' ' ')"
  done
}

log "phase8 start: tasks=$(ls $ROOT | wc -l) new=$NEW pods HF=$N_HF EINFRA=$N_EI TOKEN=$N_TOK einfra_token=$([ -n "${EINFRA_AI_TOKEN:-}" ] && echo set || echo MISSING)"
( hf_lane; worker HFlane TOKEN "$N_HF" ) & P1=$!
( worker EIlane EINFRA "$N_EI"; worker EIlane TOKEN "$N_EI" ) & P2=$!
worker TOKlane TOKEN "$N_TOK" & P3=$!
wait $P1 $P2 $P3
log "PHASE8 DONE"
