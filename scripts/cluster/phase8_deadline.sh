#!/usr/bin/env bash
# Petr, 2026-12-15 16:30: "phase 8 must be done by 21:00". Cut phase 8:
#  now:   skip every attempt-4 job (token lanes) and the endpoint jobs not yet started (Magistral a3/a4, Mistral Small 3.1 a3,
#         Devstral 2507 a4, Qwen3-30B-Thinking a4); the HF lane then joins the token queue after Qwen3-30B-Thinking a3;
#  19:50: stop new starts, SIGINT running harbor jobs and the endpoint runner (finished trials are kept; the runner deletes its
#         endpoint on SIGINT), delete any leftover bt-* endpoint, then log PHASE8 DONE.
set -u
PY=/work/home/.local/share/uv/tools/harbor/bin/python
CL=$(ls -d /work/claims-p8-* | sort -t- -k3 -n | tail -1)
log() { echo "[$(date +%H:%M:%S)] $*" >> /work/phase8.log; }
for j in $(grep -v '^#' /work/cluster/phase8_queue.tsv | awk -F'\t' '$6 ~ /-a4$/ {print $6}'); do mkdir -p "$CL/$j"; done
for j in hf-magistral-small-2509-k1-20261211-a3 hf-mistral-small-3.1-24b-2503-k1-20261211-a3 hf-devstral-small-2507-k1-20261211-a4 \
         hf-qwen3-30b-a3b-thinking-2507-k1-20261211-a4 hf-magistral-small-2509-k1-20261211-a4; do
  mkdir -p "/work/jobs/$j"; echo "skipped: phase-8 deadline (Petr, 2026-12-15)" > "/work/jobs/$j/BUDGET_EXCEEDED"
done
log "DEADLINE: attempt-4 jobs and unstarted endpoint jobs skipped (Petr: results needed by 21:00); hard stop at ${STOP_HHMM:-1950}"
while [ "$(date +%H%M)" -lt "${STOP_HHMM:-1950}" ]; do sleep 60; done
for j in $(grep -v '^#' /work/cluster/phase8_queue.tsv | awk -F'\t' '{print $6}'); do mkdir -p "$CL/$j" 2>/dev/null; done
pkill -TERM -f "bash /work/cluster/phase8.sh"
pkill -INT -f "run_hf_model.py"
pkill -INT -f "harbor run"
sleep 90
pkill -TERM -f "harbor run"; pkill -TERM -f "budget_guard.py"
sleep 30
HF_TOKEN=$(cat /work/home/.hf_token 2>/dev/null || echo "${HF_TOKEN:-}") $PY - <<'PY' >> /work/phase8.log 2>&1
from huggingface_hub import list_inference_endpoints, delete_inference_endpoint
for e in list_inference_endpoints():
    if e.name.startswith("bt-"):
        print("deleting leftover endpoint", e.name); delete_inference_endpoint(e.name)
PY
log "DEADLINE ${STOP_HHMM:-1950}: running jobs interrupted (finished trials kept)"
log "PHASE8 DONE"
