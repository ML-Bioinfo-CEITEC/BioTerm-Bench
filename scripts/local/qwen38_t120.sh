#!/usr/bin/env bash
# Local Qwen3.8-27B (4-bit, Ollama, ~6 tok/s) on all 55 tasks, k=1, n=1, with the agent limit raised to 2 h per task
# (multiplier 6 / 8 / 12 for tasks with 1200 / 900 / 600 s). Petr, 2026-12-15: "continue with qwen3.8 27b but with
# 2 hour timeout cutoff". Resume-aware: an interrupted job is resumed (Harbor redoes the trial that was running).
#   nohup bash scripts/local/qwen38_t120.sh >> tmp/local-llm/qwen38_t120.log 2>&1 &
# Worst case 55 x 2 h; expect well over a day. Stop: kill this script, then the harbor process (SIGINT).
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
L=tmp/local-llm
ollama stop bt-inkling-2-mini >/dev/null 2>&1   # only one model in memory at a time
for spec in 1200:6 900:8 600:12; do
  t=${spec%%:*}; mult=${spec##*:}; job=local-qwen3.8-27b-t120-$t
  if [ -f "$L/jobs/$job/result.json" ] && grep -q '"finished_at": "' "$L/jobs/$job/result.json"; then
    echo "[$(date +%H:%M:%S)] skip $job (finished)"; continue
  fi
  echo "[$(date +%H:%M:%S)] start $job (agent timeout x$mult = 7200 s)"
  if [ -d $L/jobs/$job ]; then
    OPENAI_API_KEY=ollama caffeinate -dimsu uvx --quiet --from 'harbor==0.25.0' harbor job resume -p $L/jobs/$job
  else
    OPENAI_API_KEY=ollama caffeinate -dimsu uvx --quiet --from 'harbor==0.25.0' harbor run \
      --path $L/tasks_q120-$t --agent terminus-2 -m openai/bt-qwen3.8-27b \
      --ak api_base=http://localhost:11434/v1 --ak 'llm_call_kwargs={"max_tokens": 32768}' \
      --agent-timeout-multiplier $mult -n 1 -k 1 --job-name $job -o $L/jobs
  fi
  echo "[$(date +%H:%M:%S)] exit $? $job"
done
echo "[$(date +%H:%M:%S)] QWEN38 T120 DONE"
