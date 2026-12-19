#!/bin/bash
# Fix "Error loading component backbas" for 1C Apache publication.
# Run: sudo bash fix-ut11-web-ldpath.sh
set -euo pipefail

P="${P:-/opt/1cv8/x86_64/8.3.27.2342}"
WSDIR="${WSDIR:-ut11}"
WWW="/var/www/$WSDIR"
IB="${IB:-/home/aidev/1c-bases/ut11}"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Run as root: sudo bash $0" >&2
  exit 1
fi

echo "==== ldd backbas ===="
ldd "$P/backbas.so" | head -40
ldd "$P/backbas.so" | grep 'not found' || echo "backbas deps OK"

echo "==== ldconfig 1C path ===="
echo "$P" > /etc/ld.so.conf.d/1c-enterprise-8.3.conf
ldconfig
ldconfig -p | grep -E 'backbas|core83|wsap' | head || true

echo "==== apache systemd Environment ===="
mkdir -p /etc/systemd/system/apache2.service.d
cat > /etc/systemd/system/apache2.service.d/1c-ldpath.conf <<EOF
[Service]
Environment=LD_LIBRARY_PATH=$P
Environment=PATH=$P:/usr/sbin:/usr/bin:/sbin:/bin
EOF
systemctl daemon-reload

echo "==== vrd/www perms ===="
chown -R www-data:www-data "$WWW"
chmod 755 "$WWW"
chmod 640 "$WWW/default.vrd" 2>/dev/null || true
# ensure www-data can use file IB
chmod o+x /home/aidev /home/aidev/1c-bases || true
setfacl -R -m u:www-data:rwx "$IB" || true
setfacl -R -d -m u:www-data:rwx "$IB" || true

echo "==== restart apache ===="
systemctl restart apache2
sleep 1
systemctl --no-pager --full status apache2 | head -15

echo "==== curl ===="
code=$(curl -sS -m 20 -o /tmp/ut11-fix.body -w '%{http_code}' "http://127.0.0.1/$WSDIR/" || echo err)
echo "HTTP $code"
head -c 500 /tmp/ut11-fix.body; echo
if grep -qi 'backbas' /tmp/ut11-fix.body; then
  echo "STILL_BROKEN: backbas error remains"
  journalctl -u apache2 -n 40 --no-pager || true
  exit 1
fi
echo "OK: open http://$(hostname -I | awk '{print $1}')/$WSDIR/"
