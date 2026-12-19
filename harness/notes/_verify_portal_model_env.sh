#!/bin/bash
set -euo pipefail
ROOT=/home/aidev/src/kuibysheff-1c-live
cd "$ROOT"
set -a
# shellcheck disable=SC1091
. ./.env
set +a
# shellcheck disable=SC1091
. "$ROOT/harness/notes/_export_portal_provider_env.sh"
echo "VANESSA=$KBSHFF_PROVIDER_MODEL_1C_VANESSA"
echo "CODER=$KBSHFF_PROVIDER_MODEL_1C_CODER"
echo "GLOBAL=$KBSHFF_PROVIDER_MODEL"
grep PROVIDER_MODEL_1C_VANESSA .env || true
