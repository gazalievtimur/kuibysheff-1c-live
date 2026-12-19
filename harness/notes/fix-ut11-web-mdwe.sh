#!/bin/bash
# Fix backbas on 1C 8.3.25+ / Apache: MemoryDenyWriteExecute + mpm + perms.
# Run: sudo bash fix-ut11-web-mdwe.sh
set -euo pipefail

P="${P:-/opt/1cv8/x86_64/8.3.27.2342}"
WSDIR="${WSDIR:-ut11}"
WWW="/var/www/$WSDIR"
IB="${IB:-/home/aidev/1c-bases/ut11}"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Run as root: sudo bash $0" >&2
  exit 1
fi

echo "==== current MPM ===="
apache2ctl -V 2>/dev/null | grep -i MPM || true
apache2ctl -M 2>/dev/null | grep mpm || true

echo "==== systemd drop-in (MDWE + LD_LIBRARY_PATH) ===="
mkdir -p /etc/systemd/system/apache2.service.d
cat > /etc/systemd/system/apache2.service.d/1c-ldpath.conf <<EOF
[Service]
Environment=LD_LIBRARY_PATH=$P
Environment=PATH=$P:/usr/sbin:/usr/bin:/sbin:/bin
MemoryDenyWriteExecute=no
EOF
systemctl daemon-reload
systemctl show --property=MemoryDenyWriteExecute apache2 || true

echo "==== switch to mpm_prefork (1C-friendly) ===="
# Disable event/worker if present; enable prefork.
a2dismod mpm_event 2>/dev/null || true
a2dismod mpm_worker 2>/dev/null || true
a2enmod mpm_prefork 2>/dev/null || true

echo "==== AppArmor apache (complain/disable if present) ===="
if command -v aa-complain >/dev/null 2>&1; then
  aa-complain /usr/sbin/apache2 2>/dev/null || true
  aa-complain system_r:httpd_t 2>/dev/null || true
fi
if [[ -f /etc/apparmor.d/usr.sbin.apache2 ]]; then
  # soft approach: complain mode already attempted
  systemctl reload apparmor 2>/dev/null || true
fi

echo "==== perms: www-data + platform libs ===="
usermod -aG grp1cv8 www-data 2>/dev/null || true
chmod 755 "$P" "$P/wsap24.so" "$P/backbas.so" || true
# ensure world can read/execute platform dir for apache workers
find "$P" -maxdepth 1 -name '*.so' -exec chmod a+rX {} \; 2>/dev/null || true
chown -R www-data:www-data "$WWW"
chmod 755 "$WWW"
chmod 640 "$WWW"/default.vrd 2>/dev/null || true
chmod o+x /home/aidev /home/aidev/1c-bases || true
setfacl -R -m u:www-data:rwx "$IB" || true
setfacl -R -d -m u:www-data:rwx "$IB" || true

echo "$P" > /etc/ld.so.conf.d/1c-enterprise-8.3.conf
ldconfig || true

echo "==== restart apache ===="
systemctl restart apache2
sleep 1
systemctl show --property=MemoryDenyWriteExecute apache2
apache2ctl -V 2>/dev/null | grep -i MPM || true
systemctl --no-pager --full status apache2 | head -18

echo "==== curl ===="
code=$(curl -sS -m 25 -o /tmp/ut11-mdwe.body -w '%{http_code}' "http://127.0.0.1/$WSDIR/" || echo err)
echo "HTTP $code"
head -c 700 /tmp/ut11-mdwe.body; echo
if grep -qi 'backbas\|application error' /tmp/ut11-mdwe.body; then
  echo "STILL_BROKEN"
  echo "---- error.log ----"
  tail -50 /var/log/apache2/error.log || true
  exit 1
fi
echo "OK: http://$(hostname -I | awk '{print $1}')/$WSDIR/"
