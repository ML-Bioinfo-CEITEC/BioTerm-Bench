#!/usr/bin/env bash
# Run BioTerm tasks on this laptop: task containers in local Docker, LLM via the HF router
# (pay per token, billed to the HF account of $HF_TOKEN). Harbor 0.25.0 via uvx.
#
# usage: bash scripts/local/run_local_hfr.sh <hf-router-model> <tasks-dir> <job-name> [n-concurrent] [k]
# example:
#   bash scripts/local/run_local_hfr.sh Qwen/Qwen3.6-27B:deepinfra tmp/statgen/tasks statgen-qwen36 3 2
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
MODEL=$1; TASKS=$2; JOB=$3; N=${4:-3}; K=${5:-1}
: "${HF_TOKEN:=$(zsh -f -c 'source ~/.zshenv >/dev/null 2>&1; printf %s "$HF_TOKEN"')}"
[ -n "$HF_TOKEN" ] || HF_TOKEN=$(tr -d '[:space:]' < ~/.cache/huggingface/token)
[ -n "$HF_TOKEN" ] || { echo "no HF token" >&2; exit 1; }
OPENAI_API_KEY=$HF_TOKEN uvx --quiet --from 'harbor==0.25.0' harbor run \
  --path "$TASKS" --agent terminus-2 -m "openai/$MODEL" \
  --ak api_base=https://router.huggingface.co/v1 \
  --ak 'llm_call_kwargs={"max_tokens": 32768}' \
  -n "$N" -k "$K" --job-name "$JOB" -o tmp/statgen/jobs
