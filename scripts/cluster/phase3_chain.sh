#!/usr/bin/env bash
# Start phase 3 when phase 2 and the HF tail (Flint + Mistral extension) are both done.
#   setsid nohup bash /work/cluster/phase3_chain.sh > /work/logs/phase3-chain.log 2>&1 < /dev/null &
echo "[$(date +%H:%M:%S)] waiting for PHASE2 DONE and MISTRAL EXT DONE"
until grep -q "PHASE2 DONE" /work/phase2.log && grep -q "MISTRAL EXT DONE" /work/logs/hf-tail.log; do sleep 60; done
echo "[$(date +%H:%M:%S)] starting phase3"
bash /work/cluster/phase3.sh > /work/phase3.log 2>&1
echo "[$(date +%H:%M:%S)] phase3 finished"
