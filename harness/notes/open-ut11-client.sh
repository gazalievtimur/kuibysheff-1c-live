#!/bin/bash
# Open UT11 for manual test.
# Modes:
#   bash open-ut11-client.sh web          — print URL (default)
#   bash open-ut11-client.sh desktop      — thick client on local DISPLAY
#   bash open-ut11-client.sh thin         — thin client on local DISPLAY
#   bash open-ut11-client.sh desktop :0   — explicit DISPLAY for user session
set -euo pipefail

P="${P:-/opt/1cv8/x86_64/8.3.27.2342}"
IB="${IB:-/home/aidev/1c-bases/ut11}"
USER_NAME="${IB_USER:-Администратор}"
WSDIR="${WSDIR:-ut11}"
MODE="${1:-web}"
DISP="${2:-${DISPLAY:-:0}}"

HOST_IP="$(hostname -I | awk '{print $1}')"
URL="http://${HOST_IP}/${WSDIR}/"

case "$MODE" in
  web)
    echo "Web client: $URL"
    echo "Login: $USER_NAME (empty password)"
    if command -v xdg-open >/dev/null 2>&1 && [[ -n "${DISPLAY:-}" ]]; then
      xdg-open "$URL" >/dev/null 2>&1 || true
    fi
    ;;
  desktop|thick)
    export DISPLAY="$DISP"
    echo "Starting thick client on DISPLAY=$DISPLAY ..."
    nohup "$P/1cv8" ENTERPRISE "/F$IB" /N"$USER_NAME" \
      >/tmp/ut11-desktop-client.log 2>&1 &
    echo "pid=$!  log=/tmp/ut11-desktop-client.log"
    echo "URL (also available): $URL"
    ;;
  thin)
    export DISPLAY="$DISP"
    echo "Starting thin client on DISPLAY=$DISPLAY ..."
    nohup "$P/1cv8c" ENTERPRISE "/F$IB" /N"$USER_NAME" \
      >/tmp/ut11-thin-client.log 2>&1 &
    echo "pid=$!  log=/tmp/ut11-thin-client.log"
    echo "URL (also available): $URL"
    ;;
  *)
    echo "Usage: $0 [web|desktop|thin] [DISPLAY]" >&2
    exit 2
    ;;
esac
