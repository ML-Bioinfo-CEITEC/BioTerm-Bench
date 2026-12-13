#!/usr/bin/env bash
# Phase 2 add-on (2026-12-12): Flint v1.1 self-hosted (SGLang kit on an HF H200 endpoint), all 55 tasks, k=1.
# Starts when the phase-2 HF lane is done, so only one endpoint competes for task pods.
# Smoke test passed 16:37 (endpoint up in 329 s, valid JSON reply).
#   setsid nohup bash /work/cluster/flint_after_hf.sh > /work/logs/flint-chain.log 2>&1 < /dev/null &
cd /work && export PYTHONPATH=/work/cluster
echo "[$(date +%H:%M:%S)] waiting for 'HF lane done' in /work/phase2.log"
until grep -q "HF lane done" /work/phase2.log; do sleep 60; done
JOB=hf-flint-v1.1-k1-20261212
echo "[$(date +%H:%M:%S)] starting $JOB (55 tasks, n=3, GPU budget \$10)"
/work/home/.local/share/uv/tools/harbor/bin/python /work/cluster/run_hf_model.py flint-v1.1 /work/tasks55 "$JOB" \
  -n 3 -k 1 --budget-usd 10 --max-tokens 32768 --pod-ready 900 > "logs/$JOB.log" 2>&1
echo "[$(date +%H:%M:%S)] $JOB exit $? FLINT DONE"
