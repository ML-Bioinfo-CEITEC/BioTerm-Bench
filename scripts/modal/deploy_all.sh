#!/usr/bin/env bash
# Create the auth secret, download weights (CPU only; skipped when cached) and deploy.
# usage: MY_TOKEN=<token> ./deploy_all.sh [key ...]   (default: all 8)
set -euo pipefail
export MODAL_ENVIRONMENT=${MODAL_ENVIRONMENT:-main}
cd "$(dirname "${BASH_SOURCE[0]}")"
: "${MY_TOKEN:?set MY_TOKEN to the bearer token clients will use}"
USER_SLUG=$(echo "${USER:-user}" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-|-$//g')
modal secret create --force -e "$MODAL_ENVIRONMENT" "${USER_SLUG}-serving-token" SERVING_API_KEY="$MY_TOKEN" >/dev/null
KEYS=${*:-"qwen3-8b qwen3-4b-instruct-2507 qwen3-30b-a3b-thinking-2507 nemotron-nano-9b-v2 devstral-small-2507 magistral-small-2509 devstral-small-2-2512 north-mini-code"}
for k in $KEYS; do
  echo "=== $k"
  MODEL_KEY=$k modal run -e "$MODAL_ENVIRONMENT" serve.py::download_model
  MODEL_KEY=$k modal deploy -e "$MODAL_ENVIRONMENT" serve.py
done
