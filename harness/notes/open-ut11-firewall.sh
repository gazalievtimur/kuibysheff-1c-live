#!/bin/bash
# Allow LAN access to Apache :80 for UT11 web client.
# Run: sudo bash open-ut11-firewall.sh
set -euo pipefail

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Run as root: sudo bash $0" >&2
  exit 1
fi

if command -v ufw >/dev/null 2>&1; then
  ufw allow 80/tcp comment '1C UT11 web'
  ufw allow 443/tcp comment '1C UT11 web ssl' || true
  ufw status verbose || true
  # If ufw was inactive, enabling may lock SSH — only enable if already active
  if ufw status | grep -qi 'Status: active'; then
    echo "ufw already active; rule added"
  else
    echo "ufw inactive — rules saved; not forcing enable (SSH safety)."
    echo "If Windows still times out, check router AP isolation / Windows VPN."
  fi
fi

# Also open via iptables if ufw not in path of traffic
iptables -C INPUT -p tcp --dport 80 -j ACCEPT 2>/dev/null || \
  iptables -I INPUT -p tcp --dport 80 -j ACCEPT
iptables -L INPUT -n | head -20

IP="$(hostname -I | awk '{print $1}')"
echo "Test from Windows:  http://$IP/ut11/"
echo "On the laptop itself: http://127.0.0.1/ut11/"
curl -sS -m 5 -o /dev/null -w "local=%{http_code}\n" "http://127.0.0.1/ut11/"
