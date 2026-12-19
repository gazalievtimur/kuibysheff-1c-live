#!/bin/bash
# Resume cfe-podbor from vanessa using run with finished coder out/src.
set -euo pipefail
ROOT=/home/aidev/src/kuibysheff-1c-live
HOST=/home/aidev/kuibysheff-host
cd "$ROOT"
export PATH="$HOME/.local/bin:$ROOT/tools:$PATH"
set -a
# shellcheck disable=SC1091
. ./.env
set +a
# Portal settings (127.0.0.1:18080) win over bare .env defaults for per-agent models.
# Without this, missing KBSHFF_PROVIDER_MODEL_1C_VANESSA falls back to KBSHFF_PROVIDER_MODEL (often GLM).
# shellcheck disable=SC1091
. "$ROOT/harness/notes/_export_portal_provider_env.sh"
export OPENAI_API_KEY="${OPENAI_API_KEY:-${POLZA_API_KEY:-}}"
export KUIBYSHEFF_ALLOW_UNSANDBOXED_MCP=1
export KBSHFF_BIN="${KBSHFF_BIN:-$ROOT/tools/kbshff}"
export OSCRIPT_BIN="${OSCRIPT_BIN:-$(command -v oscript)}"
export CODE_INDEX_HOME="${CODE_INDEX_HOME:-$HOST/code-index}"
export BSL_INDEXER="${BSL_INDEXER:-$ROOT/tools/bsl-indexer}"
export SNTX_SEM_CONFIG="${SNTX_SEM_CONFIG:-/home/aidev/src/1c-sntx-sem/config.yaml}"
export SNTX_SEM_PYTHON="${SNTX_SEM_PYTHON:-$HOST/sntx-venv/bin/python}"
export KBSHFF_HOME_RUN_PYTHON="${KBSHFF_HOME_RUN_PYTHON:-$HOST/sntx-venv/bin/python}"
export KUIBYSHEFF_SKILLS_ROOT="${KUIBYSHEFF_SKILLS_ROOT:-$ROOT/harness/runtime-skills-stand}"

CF_DIR="${CF_DIR:-$HOST/configs/ut11}"
IB_CACHE="${IB_CACHE:-$HOST/ibs/ut11}"
RUNS="${RUNS:-$HOST/runs}"
TASK=cfe-podbor-ostatki-ut-01
RESUME_FROM="${RESUME_FROM:-$RUNS/20261213-160127}"
mkdir -p "$IB_CACHE" "$RUNS" "$HOST/logs"

echo "SNTX_SEM_PYTHON=$SNTX_SEM_PYTHON"
"$SNTX_SEM_PYTHON" -c "from mcp.server.fastmcp import FastMCP; import sntx_sem.mcp_server; import lxml; print('sntx_ok', lxml.__version__)"
test -d "$RESUME_FROM/$TASK/project/.kuibysheff/homes/$TASK/coder/out/src"
test -f "$RESUME_FROM/$TASK/project/.kuibysheff/homes/$TASK/coder/out/src/Configuration.xml"
test -d "$ROOT/harness/docs/vanessa"
test -f "$ROOT/harness/docs/vanessa/standard-steps.md"

LOG="$HOST/logs/${TASK}-resume-vanessa-$(date +%Y%m%d-%H%M%S).log"
echo "LOG=$LOG"
echo "RESUME_FROM=$RESUME_FROM"
set +e
bash "$ROOT/harness/run.sh" \
  --task-id "$TASK" \
  --cf-dir "$CF_DIR" \
  --ib-cache "$IB_CACHE" \
  --runs-root "$RUNS" \
  --build-artifact \
  --product-id ut \
  --product-name "УправлениеТорговлей" \
  --from-stage vanessa \
  --resume-from "$RESUME_FROM" \
  >"$LOG" 2>&1
EC=$?
set -e
echo "EXIT:$EC"
tail -80 "$LOG"
echo "LOG=$LOG"
