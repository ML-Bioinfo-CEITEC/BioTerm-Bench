#!/usr/bin/env bash
# Laptop lane (2026-12-12/13): BioTerm v1.1 (55 tasks) on local 4-bit models via Ollama, k=1, n=1,
# one model loaded at a time. Keeps the Mac awake while the lid is open (caffeinate).
# Order: Inkling 2 Mini (new 3 tasks, then the 52), then Qwen3.8-27B (new 3, then the 52).
#   nohup bash scripts/local/laptop_lane.sh > tmp/local-llm/laptop_lane.log 2>&1 &
# Closing the lid sleeps the Mac and invalidates the running trial: note the time window
# (pmset -g log | grep -E "Sleep|Wake") and re-run those trials as a new job on that task subset.
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
L=tmp/local-llm
run() {  # run <ollama-model> <tasks-dir> <job>: skip a finished job, resume an interrupted one
  local J=$L/jobs/$3
  if [ -f "$J/result.json" ] && grep -q '"finished_at": "' "$J/result.json"; then echo "[$(date +%H:%M:%S)] skip $3 (finished)"; return; fi
  if [ -d "$J" ]; then
    echo "[$(date +%H:%M:%S)] resume $3"
    OPENAI_API_KEY=ollama caffeinate -dimsu uvx --quiet --from 'harbor==0.25.0' harbor job resume -p "$J"
  else
    echo "[$(date +%H:%M:%S)] start $3"
    caffeinate -dimsu bash scripts/local/run_local_ollama.sh "$1" "$2" "$3" 1
  fi
  echo "[$(date +%H:%M:%S)] exit $? $3"
}
for m in inkling-2-mini qwen3.8-27b; do
  run "bt-$m" $L/tasks_new3 "local-$m-v11new"
  run "bt-$m" $L/tasks52 "local-$m-52"
done
echo "[$(date +%H:%M:%S)] LAPTOP LANE DONE"
