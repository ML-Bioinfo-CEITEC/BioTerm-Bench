#!/usr/bin/env bash
# Phase 5 (2026-12-13, Petr: "as an experiment, decide on inclusion later"): small 2026 models on their own HF A100
# endpoints, in parallel (the cluster was empty): Gemma 4 E4B-it, Qwen3.5-4B, Nemotron 3 Nano 4B.
# Per model: endpoint smoke test, then all 55 tasks, k=1, n=3, GPU budget $5 (2 h cap).
#   setsid nohup bash /work/cluster/phase5.sh > /work/phase5.log 2>&1 < /dev/null &
cd /work && export PYTHONPATH=/work/cluster
PY=/work/home/.local/share/uv/tools/harbor/bin/python
log() { echo "[$(date +%H:%M:%S)] $*"; }
one() {
  local m=$1 job="hf-$1-k1-20261213"
  log "$m: smoke"
  $PY /work/cluster/run_hf_model.py "$m" /work/tasks55 "smoke-$m" --smoke --budget-usd 5 > "logs/smoke-$m.log" 2>&1
  if ! grep -q "SMOKE ok" "logs/smoke-$m.log"; then log "$m: SMOKE FAILED"; tail -3 "logs/smoke-$m.log"; return; fi
  log "$m: smoke ok, start $job (55 tasks, n=3, \$5)"
  $PY /work/cluster/run_hf_model.py "$m" /work/tasks55 "$job" -n 3 -k 1 --budget-usd 5 --max-tokens 32768 --pod-ready 900 > "logs/$job.log" 2>&1
  log "$m: exit $?"
}
log "phase5 start"
one gemma-4-e4b-it & one qwen3.5-4b & one nemotron-3-nano-4b &
wait
log "PHASE5 DONE"
