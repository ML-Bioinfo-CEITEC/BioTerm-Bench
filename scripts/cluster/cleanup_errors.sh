#!/usr/bin/env bash
# Re-run trials that failed with infrastructure errors (RuntimeError: e.g. pod creation
# refused by the namespace quota, image pull failure, upload failure) in finished jobs.
# Token-priced jobs (hfr-*, or-*): `harbor job resume -f RuntimeError` under budget_guard.
# HF endpoint jobs (hf-*): a fresh endpoint is created, the job's stored api_base is
# rewritten to it, the errored trials are resumed, and the endpoint is deleted again.
#
#   nohup bash /work/cluster/cleanup_errors.sh <tag> [wait-for-log] > /work/cleanup.log 2>&1 &
# With wait-for-log (e.g. /work/overnight.log) it first waits for "ALL DONE" in that file.
set -uo pipefail
TAG=$1; WAITLOG=${2:-}
export PYTHONPATH=/work/cluster
PY=/work/home/.local/share/uv/tools/harbor/bin/python
BUDGET=${BUDGET:-5}
cd /work
log() { echo "[$(date +%H:%M:%S)] $*"; }
if [ -n "$WAITLOG" ]; then
  log "waiting for ALL DONE in $WAITLOG"
  until grep -q "ALL DONE" "$WAITLOG" 2>/dev/null; do sleep 60; done
fi
# Infra error types that are re-run (model failures such as AgentTimeoutError are final).
n_err() { grep -lE '"exception_type": "(RuntimeError|EnvironmentStartTimeoutError|RateLimitError)"' "$1"/*/result.json 2>/dev/null | wc -l | tr -d ' '; }

for jd in jobs/*-k1-$TAG; do
  job=$(basename "$jd"); n=$(n_err "$jd")
  [ "$n" = 0 ] && continue
  [ -f "$jd/BUDGET_EXCEEDED" ] && { log "$job: $n errors but BUDGET_EXCEEDED, skip"; continue; }
  case "$job" in
    hfr-*|or-*)
      key=$($PY -c "import json;c=json.load(open('$jd/config.json'));m=c['agents'][0]['model_name'];print(m.split('/',1)[1])")
      apikey=""; [[ "$job" == hfr-* ]] && apikey=$HF_TOKEN
      log "$job: re-running $n infra-error trials"
      OPENAI_API_KEY=$apikey harbor job resume -p "$jd" -f RuntimeError -f EnvironmentStartTimeoutError -f RateLimitError > "logs/$job.cleanup.log" 2>&1 &
      hp=$!; sleep 5
      $PY /work/cluster/budget_guard.py "$jd" "$key" "$BUDGET" "$hp" >> "logs/$job.budget.log" 2>&1 & gp=$!
      wait $hp; rc=$?; kill $gp 2>/dev/null; wait $gp 2>/dev/null
      log "$job: exit $rc, errors left: $(n_err "$jd")"
      ;;
    hf-*)
      m=${job#hf-}; m=${m%-k1-$TAG}
      log "$job: re-running $n infra-error trials on a fresh endpoint ($m)"
      $PY /work/cluster/run_hf_model.py "$m" /work/tasks52 "$job" --resume-errors --budget-usd "$BUDGET" > "logs/$job.cleanup.log" 2>&1
      log "$job: exit $?, errors left: $(n_err "$jd")"
      ;;
  esac
done
log "CLEANUP DONE"
