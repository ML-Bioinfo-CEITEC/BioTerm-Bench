#!/usr/bin/env bash
# Re-run the 13 tasks local Inkling 2 Mini (4-bit, Ollama) failed under the standard limit, with the agent limit
# raised to 60 min (multiplier 3 / 4 / 6 for tasks with 1200 / 900 / 600 s). Separates "can it" from "can it fast".
#   nohup bash scripts/local/inkling_t60.sh > tmp/local-llm/inkling_t60.log 2>&1 &
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
L=tmp/local-llm
for spec in 1200:3 900:4 600:6; do
  t=${spec%%:*}; mult=${spec##*:}; job=local-inkling-2-mini-t60-$t
  echo "[$(date +%H:%M:%S)] start $job (agent timeout x$mult = 3600 s)"
  if [ -d $L/jobs/$job ]; then   # resume after a pause (laptop closed / memory needed)
    OPENAI_API_KEY=ollama caffeinate -dimsu uvx --quiet --from 'harbor==0.25.0' harbor job resume -p $L/jobs/$job
  else
    OPENAI_API_KEY=ollama caffeinate -dimsu uvx --quiet --from 'harbor==0.25.0' harbor run \
      --path $L/tasks_t60-$t --agent terminus-2 -m openai/bt-inkling-2-mini \
      --ak api_base=http://localhost:11434/v1 --ak 'llm_call_kwargs={"max_tokens": 32768}' \
      --agent-timeout-multiplier $mult -n 1 -k 1 --job-name $job -o $L/jobs
  fi
  echo "[$(date +%H:%M:%S)] exit $? $job"
done
echo "[$(date +%H:%M:%S)] INKLING T60 DONE"
