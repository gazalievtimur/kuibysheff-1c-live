#!/bin/bash
set -euo pipefail
export PATH="$HOME/.local/share/oscript/bin:$HOME/.local/bin:/usr/bin:/bin:/opt/1cv8/x86_64/8.3.27.2342:$PATH"
ROOT=/home/aidev/vanessa-ut11
EPF=$HOME/.local/share/oscript/lib/vanessa-automation-single/vanessa-automation-single.epf
cd "$ROOT"
rm -f "$ROOT/build/va-exit.txt" /tmp/1cv8c-va-out.log

echo "==== licenses present? ===="
ls -la "$HOME/.1cv8/1C/1cv8/"*/licenses 2>/dev/null || true
find /var/1C /opt/1C "$HOME/.1cv8" -iname '*lic*' 2>/dev/null | head -30 || true

echo "==== thin 1cv8c Execute 120s ===="
timeout 120 xvfb-run -a 1cv8c ENTERPRISE \
  "/F/home/aidev/1c-bases/ut11" \
  /N"Администратор" \
  /DisableStartupDialogs \
  /DisableStartupMessages \
  /TESTMANAGER \
  /Execute"$EPF" \
  /C"StartFeaturePlayer;VAParams=$ROOT/tools/VAParams.json;DisableCheckPossibilityOfSynchronousCalls;DisableLoadConfig" \
  /Out"/tmp/1cv8c-va-out.log" \
  > /tmp/1cv8c-va-stdout.log 2>&1 || echo thin_exit=$?
echo "--- Out ---"
cat /tmp/1cv8c-va-out.log 2>/dev/null || true
echo "--- stdout ---"
tail -50 /tmp/1cv8c-va-stdout.log 2>/dev/null || true
ls -la "$ROOT/build/va-exit.txt" 2>/dev/null || echo no_exit
ls -la "$ROOT/build/client-out" | head

echo "==== vrunner thin (ordinaryapp 0) ===="
rm -f "$ROOT/build/va-exit.txt"
# patch run script temporarily uses ordinaryapp 0
timeout 360 xvfb-run -a vrunner run \
  --ibconnection "/F/home/aidev/1c-bases/ut11" \
  --v8version "8.3.27.2342" \
  --db-user "Администратор" \
  --ordinaryapp 0 \
  --additional "/TESTMANAGER /DisableStartupDialogs /DisableStartupMessages" \
  --execute "$EPF" \
  --command "StartFeaturePlayer;VAParams=$ROOT/tools/VAParams.json;DisableCheckPossibilityOfSynchronousCalls;DisableLoadConfig" \
  --exitCodePath "$ROOT/build/va-exit.txt" \
  --root "$ROOT" \
  2>&1 | tee /tmp/vrunner-thin.log || echo vrunner_exit=$?

echo "==== results ===="
cat "$ROOT/build/va-exit.txt" 2>/dev/null || echo NO_EXIT_FILE
ls -la "$ROOT/build/reports/junit" "$ROOT/build/client-out" | head -30
