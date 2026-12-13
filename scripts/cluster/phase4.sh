#!/usr/bin/env bash
# Phase 4 (2026-12-13) = copy of phase3.sh: models added to separate age from size (Petr, 09:00).
#   * HF endpoint: Gemma 4 12B-it (Google, May 2026, 12B) on all 55 tasks, k=1, $5 (A100, 2 h cap);
#   * HF router: older large models, all 55 tasks, k=1, $5.29 each: Llama 3.3 70B (2024-12), Qwen2.5-72B (2024-09,
#     32k context -> max_tokens 8192), Llama 4 Scout 17B-16E (2025-04), DeepSeek-V3 (2024-12).
# Original phase-3 notes follow.
#
# Phase 3 (2026-12-13 night) = copy of phase2.sh with a different queue; executed INSIDE the controller pod.
#   * sweep: every model's still-missing tasks (EnvironmentStartTimeout etc. in phase 2) as "<base>-fill-v11c",
#     base jobs = overnight job + its phase-2 fills (comma-separated in the queue);
#   * attempt 2: all 55 tasks again (k=1) for the models with mean >= 0.45, job "<base>-a2", budget $5.29;
#   * HF lane: sweeps for the endpoint models, then Flint attempt 2 ($10).
# Started by phase3_chain.sh after PHASE2 DONE and MISTRAL EXT DONE. Original phase-2 notes follow.
#
# Phase 2 (2026-12-12/13), executed INSIDE the controller pod:
#   * fill every model's missing tasks of the k=1 overnight run + the 3 new v1.1 tasks (55 in all),
#     as NEW jobs "<base>-fill-v11" on a task subset (Harbor 0.25 cannot resume a job whose model
#     config changed, so resume-with-new-endpoint is not used any more);
#   * Mistral Small 3.1 (only 2 trials overnight) gets all its missing tasks the same way;
#   * Anna's 4 OpenRouter models and Kuba's 10 eInfra models get the 3 new tasks at k=4.
# Lanes (pods ~9): HF endpoints n=3, eInfra n=3 (Petr: <=5 concurrent eInfra requests), token n=3.
# A lane that runs out of its own work helps with the token queue (mkdir claims, no double runs).
# Budget per model and attempt: $5 for 52 tasks -> $5.29 for 55; a fill job gets what is left
# after the base job (token lanes, budget_guard.py). HF endpoints: wall-clock cap = budget / GPU $/h.
#
#   nohup bash /work/cluster/phase2.sh > /work/phase2.log 2>&1 < /dev/null &
#   DRY_RUN=1 bash /work/cluster/phase2.sh      # print the queue, run nothing
set -uo pipefail
export PYTHONPATH=/work/cluster
PY=/work/home/.local/share/uv/tools/harbor/bin/python
ROOT=/work/tasks55
NEW=statgen-prs-b,statgen-gwas-c,statgen-qc-pca-c
QUEUE=/work/cluster/phase4_queue.tsv
POD_READY=900
N_HF=${N_HF:-3}; N_EI=${N_EI:-2}; N_TOK=${N_TOK:-2}
HF_FILL=${HF_FILL:-""}
HF_A2=${HF_A2-"gemma-4-12b-it:5"}
ENV_ARGS=(--env harbor_k8s_env:CeritKubernetesEnvironment --ek image_registry=ghcr.io/simecek --ek pod_ready_timeout_sec=$POD_READY)
[ -f /work/home/.einfra_token ] && EINFRA_AI_TOKEN=$(cat /work/home/.einfra_token)
cd /work && mkdir -p jobs logs subsets
CLAIMS=/work/claims-p4-$$; mkdir -p "$CLAIMS"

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
  local item m budget base job
  for item in $HF_FILL; do
    m=${item%%:*}; budget=${item##*:}
    base="hf-$m-k1-20261211"; job="$base-fill-v11c"
    if finished "$job" || [ -f "jobs/$job/BUDGET_EXCEEDED" ]; then log "HF $job: done/capped, skip"; continue; fi
    read -r ntask _ < <(subset "$job" fill "$base,$base-fill-v11,$base-fill-v11b" -)
    [ "$ntask" -eq 0 ] && { log "HF $job: nothing missing, skip"; continue; }
    log "HF $job: start ($ntask tasks, GPU budget \$$budget)"
    [ -n "${DRY_RUN:-}" ] && { log "HF $job: exit 0 (dry run)"; continue; }
    $PY /work/cluster/run_hf_model.py "$m" "subsets/$job" "$job" -n "$N_HF" -k 1 \
      --budget-usd "$budget" --max-tokens 32768 --pod-ready $POD_READY > "logs/$job.log" 2>&1
    log "HF $job: exit $?"
  done
  for item in $HF_A2; do
    m=${item%%:*}; budget=${item##*:}; job="hf-$m-k1-20261213"
    if finished "$job" || [ -f "jobs/$job/BUDGET_EXCEEDED" ]; then log "HF $job: done/capped, skip"; continue; fi
    log "HF $job: start (55 tasks, k=1, GPU budget \$$budget)"
    [ -n "${DRY_RUN:-}" ] && { log "HF $job: exit 0 (dry run)"; continue; }
    $PY /work/cluster/run_hf_model.py "$m" $ROOT "$job" -n "$N_HF" -k 1 --budget-usd "$budget" --max-tokens 32768 --pod-ready $POD_READY > "logs/$job.log" 2>&1
    log "HF $job: exit $?"
  done
  log "HF lane done"
}

log "phase4 start: tasks=$(ls $ROOT | wc -l) new=$NEW pods HF=$N_HF EINFRA=$N_EI TOKEN=$N_TOK einfra_token=$([ -n "${EINFRA_AI_TOKEN:-}" ] && echo set || echo MISSING)"
( hf_lane; worker HFlane TOKEN "$N_HF" ) & P1=$!
( worker EIlane EINFRA "$N_EI"; worker EIlane TOKEN "$N_EI" ) & P2=$!
worker TOKlane TOKEN "$N_TOK" & P3=$!
wait $P1 $P2 $P3
log "PHASE4 DONE"
