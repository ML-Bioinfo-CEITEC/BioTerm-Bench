#!/usr/bin/env bash
# Wait for phase 6 to end, then run phase 7 (2026-12-14, Petr: "Yes, start phase 7").
while ! grep -q "PHASE6 DONE" /work/phase6.log; do sleep 60; done
echo "[$(date +%H:%M:%S)] starting phase7"
bash /work/cluster/phase7.sh > /work/phase7.log 2>&1
echo "[$(date +%H:%M:%S)] phase7 finished"
