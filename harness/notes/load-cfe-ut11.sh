#!/bin/bash
# Load a .cfe (or XML dump of extension) into UT11 file IB, then UpdateDBCfg.
# Usage:
#   bash load-cfe-ut11.sh /path/to/Ext.cfe ExtName
#   bash load-cfe-ut11.sh /path/to/ext-src ExtName --xml
set -euo pipefail

P="${P:-/opt/1cv8/x86_64/8.3.27.2342}"
IB="${IB:-/home/aidev/1c-bases/ut11}"
USER_NAME="${IB_USER:-Администратор}"
PASS="${IB_PASSWORD:-}"
LOG="${LOG:-/tmp/load-cfe-ut11.log}"

SRC="${1:-}"
EXT_NAME="${2:-}"
MODE="${3:-}"

if [[ -z "$SRC" || -z "$EXT_NAME" ]]; then
  echo "Usage: $0 <file.cfe|xml-dir> <ExtensionName> [--xml]" >&2
  exit 2
fi
test -e "$SRC"
test -x "$P/1cv8"

AUTH=(/N"$USER_NAME")
if [[ -n "$PASS" ]]; then
  AUTH+=(/P"$PASS")
fi

rm -f "$LOG"
echo "==== load extension $EXT_NAME from $SRC ===="

if [[ "$MODE" == "--xml" || -d "$SRC" ]]; then
  # XML sources of extension
  set +e
  xvfb-run -a "$P/1cv8" DESIGNER "/F$IB" "${AUTH[@]}" \
    /DisableStartupDialogs /DisableStartupMessages \
    /LoadConfigFromFiles"$SRC" -Extension "$EXT_NAME" -updateConfigDumpInfo \
    /UpdateDBCfg \
    /Out"$LOG"
  RC=$?
  set -e
else
  # Binary .cfe
  set +e
  xvfb-run -a "$P/1cv8" DESIGNER "/F$IB" "${AUTH[@]}" \
    /DisableStartupDialogs /DisableStartupMessages \
    /LoadCfg"$SRC" -Extension "$EXT_NAME" \
    /UpdateDBCfg \
    /Out"$LOG"
  RC=$?
  set -e
fi

echo "designer_exit=$RC"
echo "---- Out ----"
cat "$LOG" 2>/dev/null || true

# Activate extension (safe mode off) via ibcmd when possible
set +e
"$P/ibcmd" extension update \
  --db-path="$IB" --user="$USER_NAME" --password="$PASS" \
  --name="$EXT_NAME" \
  --active=yes \
  --safe-mode=no \
  --unsafe-action-protection=no 2>&1 | tee -a "$LOG"
echo "ibcmd_update_exit=$?"
"$P/ibcmd" extension list --db-path="$IB" --user="$USER_NAME" --password="$PASS" 2>&1 | tee -a "$LOG"
set -e

if [[ $RC -ne 0 ]]; then
  exit "$RC"
fi
echo "OK: extension $EXT_NAME loaded into $IB"
