#!/bin/bash
set -euo pipefail
ROOT=/home/aidev/src/kuibysheff-1c-live
export KUIBYSHEFF_HOST=/home/aidev/kuibysheff-host
# shellcheck disable=SC1091
. "$ROOT/harness/notes/_export_portal_provider_env.sh"
echo "VANESSA=$KBSHFF_PROVIDER_MODEL_1C_VANESSA"
echo "CODER=$KBSHFF_PROVIDER_MODEL_1C_CODER"
echo "ANALYST=$KBSHFF_PROVIDER_MODEL_1C_ANALYST"
echo "GLOBAL=$KBSHFF_PROVIDER_MODEL"
echo "VANESSA_KEY_ENV=$KBSHFF_PROVIDER_API_KEY_ENV_1C_VANESSA"
if [[ -n "${LLM_KEY_DEFAULT:-}" ]]; then
  echo "HAS_LLM_KEY_DEFAULT=yes"
else
  echo "HAS_LLM_KEY_DEFAULT=no"
fi
grep -n export_portal "$ROOT/harness/run.sh" || echo "run.sh missing portal overlay"
