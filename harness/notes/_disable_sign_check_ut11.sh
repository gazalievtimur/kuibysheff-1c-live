#!/bin/bash
# One-shot: open Designer and try to disable IB signature check via IBCMD/batch if possible.
# Fallback: document that Admin must tick "Не выполнять проверку подписи".
set -euo pipefail
export PATH="/opt/1cv8/x86_64/8.3.27.2342:/usr/bin:/bin:$PATH"
IB=/home/aidev/1c-bases/ut11
OUT=/tmp/designer-sign.log

# Probe: can we run DESIGNER at all (thin may not; thick needs lic)
echo "==== designer probe ===="
timeout 45 xvfb-run -a 1cv8 DESIGNER "/F$IB" /N"Администратор" /DisableStartupDialogs /DisableStartupMessages /Out"$OUT" \
  > /tmp/designer-stdout.log 2>&1 || echo designer_exit=$?
cat "$OUT" 2>/dev/null || true
tail -20 /tmp/designer-stdout.log 2>/dev/null || true

# Try ibcmd dump/info
if command -v ibcmd >/dev/null 2>&1; then
  echo "==== ibcmd ===="
  ibcmd --help 2>&1 | head -30 || true
fi
ls /opt/1cv8/x86_64/8.3.27.2342/ibcmd 2>/dev/null || true

# Alternative: launch enterprise WITHOUT /Execute but with /C that might keep session —
# and check if signature alone kills process even without Execute.
echo "==== thin enterprise plain 30s ===="
timeout 30 xvfb-run -a 1cv8c ENTERPRISE "/F$IB" /N"Администратор" \
  /DisableStartupDialogs /DisableStartupMessages /Out"/tmp/plain-out.log" \
  > /tmp/plain-stdout.log 2>&1 || echo plain_exit=$?
cat /tmp/plain-out.log 2>/dev/null || true
pgrep -a 1cv8 || echo no_1cv8_left
