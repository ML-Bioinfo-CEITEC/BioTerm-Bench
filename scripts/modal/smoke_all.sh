#!/usr/bin/env bash
# Smoke-test older-model endpoints in parallel. Logs go to $LOGDIR (default /tmp).
# usage: MY_TOKEN=<token> ./smoke_all.sh [key ...]   (default: all 8)
cd "$(dirname "${BASH_SOURCE[0]}")"
LOGDIR=${LOGDIR:-/tmp}
MODAL_ENVIRONMENT=${MODAL_ENVIRONMENT:-main}
MODAL_PY=$(head -1 "$(command -v modal)" | sed "s/^#!//")  # Python that has the modal package
USER_SLUG=$(echo "${USER:-user}" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-|-$//g')
declare -A REPO=(
  [qwen3-8b]=Qwen/Qwen3-8B
  [qwen3-4b-instruct-2507]=Qwen/Qwen3-4B-Instruct-2507
  [qwen3-30b-a3b-thinking-2507]=Qwen/Qwen3-30B-A3B-Thinking-2507-FP8
  [nemotron-nano-9b-v2]=nvidia/NVIDIA-Nemotron-Nano-9B-v2
  [devstral-small-2507]=mistralai/Devstral-Small-2507
  [magistral-small-2509]=mistralai/Magistral-Small-2509
  [devstral-small-2-2512]=mistralai/Devstral-Small-2-24B-Instruct-2512
  [north-mini-code]=CohereLabs/North-Mini-Code-1.0
)
KEYS=${*:-${!REPO[@]}}
for k in $KEYS; do
  url=$("$MODAL_PY" -c "import modal; print(modal.Function.from_name('${USER_SLUG}-$k','serve',environment_name='${MODAL_ENVIRONMENT}').get_web_url())" 2>/dev/null)
  ( python3 smoke.py "$url" "${REPO[$k]}" > "$LOGDIR/smoke-$k.log" 2>&1; echo "EXIT $?" >> "$LOGDIR/smoke-$k.log" ) &
done
wait
for k in $KEYS; do echo "=== $k"; cat "$LOGDIR/smoke-$k.log"; done
