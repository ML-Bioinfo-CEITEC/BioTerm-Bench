#!/usr/bin/env bash
# Start phase 4 after the Gemma 4 12B endpoint smoke test (same endpoint name, so they must not overlap).
# Smoke OK -> full phase 4; smoke failed -> phase 4 without the HF endpoint (router models only).
#   setsid nohup bash /work/cluster/phase4_chain.sh > /work/logs/phase4-chain.log 2>&1 < /dev/null &
L=/work/logs/gemma12-smoke.log
echo "[$(date +%H:%M:%S)] waiting for the Gemma 4 12B smoke result"
until grep -qE "deleted|could not delete" "$L"; do sleep 30; done
if grep -q "SMOKE ok" "$L"; then echo "[$(date +%H:%M:%S)] smoke OK -> full phase 4"; HF=gemma-4-12b-it:5
else echo "[$(date +%H:%M:%S)] smoke FAILED -> phase 4 without Gemma 4 12B"; tail -5 "$L"; HF=""; fi
cd /work && HF_A2="$HF" bash /work/cluster/phase4.sh > /work/phase4.log 2>&1
echo "[$(date +%H:%M:%S)] phase4 finished"
