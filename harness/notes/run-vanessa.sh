#!/bin/bash
# Vanessa Automation via vanessa-runner 2.6.1 (CLI: vrunner run, not "run enterprise").
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
export PATH="$HOME/.local/share/oscript/bin:$HOME/.local/bin:/usr/bin:/bin:$PATH"
export PATH="/opt/1cv8/x86_64/8.3.27.2342:$PATH"

EPF="${EPF:-$HOME/.local/share/oscript/lib/vanessa-automation-single/vanessa-automation-single.epf}"
VAPARAMS="${VAPARAMS:-$ROOT/tools/VAParams.json}"
EXITCODE="${EXITCODE:-$ROOT/build/va-exit.txt}"

# Server IB on local cluster (Postgres ut11pg). Override with IBCONNECTION if needed.
IBCONNECTION="${IBCONNECTION:-/Slocalhost\\ut11pg}"
ARGS=(
  --ibconnection "$IBCONNECTION"
  --v8version "8.3.27.2342"
  --db-user "Администратор"
  --ordinaryapp 0
  --additional "/TESTMANAGER /DisableStartupMessages"
  --execute "$EPF"
  --command "StartFeaturePlayer;VAParams=${VAPARAMS};DisableCheckPossibilityOfSynchronousCalls;DisableLoadConfig"
  --exitCodePath "$EXITCODE"
  --root "$ROOT"
)

rm -f "$EXITCODE"
if [[ -z "${DISPLAY:-}" || "${FORCE_XVFB:-1}" == "1" ]]; then
  exec xvfb-run -a vrunner run "${ARGS[@]}" "$@"
else
  exec vrunner run "${ARGS[@]}" "$@"
fi
