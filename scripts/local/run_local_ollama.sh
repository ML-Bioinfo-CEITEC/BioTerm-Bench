#!/usr/bin/env bash
# Run BioTerm tasks fully on this laptop: LLM in local Ollama, task containers in local
# Docker (arm64 bioterm-base:v1 / bioterm-rnaseq:v1 images), Harbor 0.25.0 via uvx.
#
# usage: bash scripts/local/run_local_ollama.sh <ollama-model> <tasks-dir> <job-name> [n-concurrent]
# example:
#   bash scripts/local/run_local_ollama.sh bt-qwen3.8-27b tmp/local-llm/tasks_smoke3 local-qwen38-smoke
#
# The Ollama model should be created from scripts/local/Modelfile.* so that num_ctx is
# large enough for agent trajectories (the OpenAI-compatible API cannot set num_ctx).
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
MODEL=$1; TASKS=$2; JOB=$3; N=${4:-1}
OPENAI_API_KEY=ollama uvx --quiet --from 'harbor==0.25.0' harbor run \
  --path "$TASKS" --agent terminus-2 -m "openai/$MODEL" \
  --ak api_base=http://localhost:11434/v1 \
  --ak 'llm_call_kwargs={"max_tokens": 32768}' \
  -n "$N" -k 1 --job-name "$JOB" -o tmp/local-llm/jobs
