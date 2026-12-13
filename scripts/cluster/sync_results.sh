#!/usr/bin/env bash
# Copy FINISHED Harbor jobs from the cluster controller into results_per_model/ (same layout
# as the December runs) and add the reconstructed `timing` block (add_timing.py).
# Test/smoke jobs (names containing test, smoke, guardtest) are skipped unless INCLUDE_TEST=1.
#
# usage (on the laptop, repo root):  bash scripts/cluster/sync_results.sh [name-substring]
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
export KUBECONFIG=${KUBECONFIG:-$HOME/.kube/cerit.yaml}
PAT=${1:-}
K="kubectl exec -n simecek-ns job/harbor-controller --"
jobs=$($K bash -c 'cd /work/jobs && for j in */; do j=${j%/}; [ -f "$j/result.json" ] && grep -q "\"finished_at\": \"" "$j/result.json" && echo "$j"; done' 2>/dev/null)
mkdir -p results_per_model
for j in $jobs; do
  [[ -n "$PAT" && "$j" != *"$PAT"* ]] && continue
  [[ -z "${INCLUDE_TEST:-}" && "$j" =~ (test|smoke|guardtest|oracle) ]] && continue
  if [ -d "results_per_model/$j" ]; then echo "skip (exists): $j"; continue; fi
  echo "sync: $j"
  $K tar -C /work/jobs -cf - "$j" 2>/dev/null | tar -xf - -C results_per_model/
  python3 scripts/cluster/add_timing.py "results_per_model/$j"
done
