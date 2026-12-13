#!/usr/bin/env bash
# Stop all older-model apps (weights stay in their *-hf-cache volumes; delete those with `modal volume delete`).
set -uo pipefail
MODAL_ENVIRONMENT=${MODAL_ENVIRONMENT:-main}
USER_SLUG=$(echo "${USER:-user}" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-|-$//g')
for k in qwen3-8b qwen3-4b-instruct-2507 qwen3-30b-a3b-thinking-2507 nemotron-nano-9b-v2 devstral-small-2507 magistral-small-2509 devstral-small-2-2512 north-mini-code; do
  modal app stop --yes -e "$MODAL_ENVIRONMENT" "${USER_SLUG}-$k" 2>/dev/null || true
done
