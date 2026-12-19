#!/bin/bash
set -euo pipefail
export PATH="/opt/1cv8/x86_64/8.3.27.2342:/usr/bin:/bin:$PATH"
IB=/home/aidev/1c-bases/ut11
EPF=/home/aidev/.local/share/oscript/lib/vanessa-automation-single/vanessa-automation-single.epf
ROOT=/home/aidev/vanessa-ut11

echo "==== A: thin, only DisableStartupMessages (no DisableStartupDialogs) 90s ===="
rm -f /tmp/a-out.log
timeout 90 xvfb-run -a 1cv8c ENTERPRISE "/F$IB" /N"Администратор" \
  /DisableStartupMessages /Out"/tmp/a-out.log" \
  > /tmp/a-stdout.log 2>&1 &
PID=$!
sleep 25
echo "after 25s:"; pgrep -a 1cv8 || echo none
sleep 40
echo "after 65s:"; pgrep -a 1cv8 || echo none
wait $PID 2>/dev/null || echo a_exit=$?
cat /tmp/a-out.log 2>/dev/null || true

echo "==== B: thin + Execute + TESTMANAGER, messages only, 180s ===="
rm -f /tmp/b-out.log "$ROOT/build/va-exit.txt"
timeout 180 xvfb-run -a 1cv8c ENTERPRISE "/F$IB" /N"Администратор" \
  /DisableStartupMessages \
  /TESTMANAGER \
  /Execute"$EPF" \
  /C"StartFeaturePlayer;VAParams=$ROOT/tools/VAParams.json;DisableCheckPossibilityOfSynchronousCalls;DisableLoadConfig" \
  /Out"/tmp/b-out.log" \
  > /tmp/b-stdout.log 2>&1 &
PID=$!
for i in 15 30 60 90 120 150; do
  sleep 15
  echo "t=${i}s:"; pgrep -a '1cv8' || echo none
  if [[ -f "$ROOT/build/va-exit.txt" ]]; then echo GOT_EXIT; cat "$ROOT/build/va-exit.txt"; break; fi
done
wait $PID 2>/dev/null || echo b_exit=$?
cat /tmp/b-out.log 2>/dev/null || true
ls -la "$ROOT/build/va-exit.txt" 2>/dev/null || echo no_exit
ls "$ROOT/build/client-out" 2>/dev/null | head
