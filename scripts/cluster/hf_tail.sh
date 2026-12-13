#!/usr/bin/env bash
# Phase 2 add-on (2026-12-12), replaces flint_after_hf.sh. After the phase-2 HF lane is done, one endpoint at a time:
#  1. Flint v1.1 self-hosted (SGLang kit, H200): all 55 tasks, k=1, n=3, $10 (2 h cap). Smoke OK at 16:37.
#  2. Mistral Small 3.1: the tasks still missing after the overnight job + the capped first fill (Petr approved
#     ~$20 in total for this model; the first fill had $10 and stops at its 2 h cap), $10 more.
#   setsid nohup bash /work/cluster/hf_tail.sh > /work/logs/hf-tail.log 2>&1 < /dev/null &
cd /work && export PYTHONPATH=/work/cluster
PY=/work/home/.local/share/uv/tools/harbor/bin/python
log() { echo "[$(date +%H:%M:%S)] $*"; }
log "waiting for 'HF lane done' in /work/phase2.log"
until grep -q "HF lane done" /work/phase2.log; do sleep 60; done
JOB=hf-flint-v1.1-k1-20261212
log "starting $JOB (55 tasks, n=3, GPU budget \$10)"
$PY /work/cluster/run_hf_model.py flint-v1.1 /work/tasks55 "$JOB" -n 3 -k 1 --budget-usd 10 --max-tokens 32768 --pod-ready 900 > "logs/$JOB.log" 2>&1
log "$JOB exit $? FLINT DONE"
B=hf-mistral-small-3.1-24b-2503-k1-20261211
JOB=$B-fill-v11b
read -r n _ < <($PY /work/cluster/missing_tasks.py --tasks-root /work/tasks55 --out "subsets/$JOB" --base-job "jobs/$B" --base-job "jobs/$B-fill-v11")
log "starting $JOB ($n missing tasks, n=3, GPU budget \$10)"
[ "$n" -gt 0 ] && $PY /work/cluster/run_hf_model.py mistral-small-3.1-24b-2503 "subsets/$JOB" "$JOB" -n 3 -k 1 --budget-usd 10 --max-tokens 32768 --pod-ready 900 > "logs/$JOB.log" 2>&1
log "$JOB exit $? MISTRAL EXT DONE"
