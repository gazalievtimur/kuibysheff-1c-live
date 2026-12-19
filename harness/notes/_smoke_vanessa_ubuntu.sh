#!/bin/bash
set -euo pipefail
export PATH="$HOME/.local/share/oscript/bin:$HOME/.local/bin:/usr/bin:/bin:/opt/1cv8/x86_64/8.3.27.2342:$PATH"
ROOT=/home/aidev/vanessa-ut11
EPF=$HOME/.local/share/oscript/lib/vanessa-automation-single/vanessa-automation-single.epf
cd "$ROOT"
rm -f "$ROOT/build/va-exit.txt" /tmp/1cv8-va-out.log /tmp/vrunner-smoke.log

echo "==== direct 1cv8 thick + Execute (60s probe) ===="
timeout 60 xvfb-run -a 1cv8 ENTERPRISE \
  "/F/home/aidev/1c-bases/ut11" \
  /N"Администратор" \
  /DisableStartupDialogs \
  /DisableStartupMessages \
  /TESTMANAGER \
  /Execute"$EPF" \
  /C"StartFeaturePlayer;VAParams=$ROOT/tools/VAParams.json;DisableCheckPossibilityOfSynchronousCalls;DisableLoadConfig" \
  /Out"/tmp/1cv8-va-out.log" \
  > /tmp/1cv8-va-stdout.log 2>&1 || echo direct_exit=$?
echo "--- Out ---"
cat /tmp/1cv8-va-out.log 2>/dev/null || true
echo "--- stdout tail ---"
tail -40 /tmp/1cv8-va-stdout.log 2>/dev/null || true
ls -la "$ROOT/build/va-exit.txt" 2>/dev/null || echo no_va_exit_yet

echo "==== vrunner ordinaryapp=1 ===="
rm -f "$ROOT/build/va-exit.txt"
FORCE_XVFB=1 timeout 300 xvfb-run -a vrunner run \
  --ibconnection "/F/home/aidev/1c-bases/ut11" \
  --v8version "8.3.27.2342" \
  --db-user "Администратор" \
  --ordinaryapp 1 \
  --additional "/TESTMANAGER /DisableStartupDialogs /DisableStartupMessages" \
  --execute "$EPF" \
  --command "StartFeaturePlayer;VAParams=$ROOT/tools/VAParams.json;DisableCheckPossibilityOfSynchronousCalls;DisableLoadConfig" \
  --exitCodePath "$ROOT/build/va-exit.txt" \
  --root "$ROOT" \
  --debuglog \
  2>&1 | tee /tmp/vrunner-smoke.log || echo vrunner_exit=$?

echo "==== results ===="
cat "$ROOT/build/va-exit.txt" 2>/dev/null || echo NO_EXIT_FILE
ls -la "$ROOT/build/client-out" | head
find /tmp "$HOME" -name 'vrunner*.log' 2>/dev/null | head
# event log last lines if readable
tail -c 4000 /home/aidev/1c-bases/ut11/1Cv8Log/20261207000000.lgp 2>/dev/null | strings | tail -40 || true
