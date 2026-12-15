#!/usr/bin/env bash
# Laptop lane 2026-12-15 (Petr): finish the Inkling 60-min re-run, then Qwen3.8-27B with a 2-h limit per task.
#   nohup bash scripts/local/laptop_chain_1215.sh > /dev/null 2>&1 &
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
echo "[$(date +%H:%M:%S)] resuming after pause (Petr, 2026-12-15)" >> tmp/local-llm/inkling_t60.log
bash scripts/local/inkling_t60.sh >> tmp/local-llm/inkling_t60.log 2>&1
bash scripts/local/qwen38_t120.sh >> tmp/local-llm/qwen38_t120.log 2>&1
