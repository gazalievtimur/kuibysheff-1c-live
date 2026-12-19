#!/bin/bash
# Publish UT11 file IB as Apache 2.4 web client on ubuntu-laptop.
# Run with: sudo bash publish-ut11-apache.sh
set -euo pipefail

P="${P:-/opt/1cv8/x86_64/8.3.27.2342}"
IB="${IB:-/home/aidev/1c-bases/ut11}"
WSDIR="${WSDIR:-ut11}"
WWW="${WWW:-/var/www/$WSDIR}"
APACHE_CONF="${APACHE_CONF:-/etc/apache2/apache2.conf}"
CONN="File=\"$IB\";"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Run as root: sudo bash $0" >&2
  exit 1
fi

test -x "$P/webinst"
test -f "$IB/1Cv8.1CD"

echo "==== apt apache2 ===="
export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y apache2

echo "==== IB access for www-data ===="
# Apache worker must read/write file IB.
chmod o+x /home/aidev /home/aidev/1c-bases || true
setfacl -R -m u:www-data:rwx "$IB" || chmod -R o+rwX "$IB"
setfacl -R -d -m u:www-data:rwx "$IB" 2>/dev/null || true

echo "==== publish via webinst ===="
mkdir -p "$WWW"
"$P/webinst" -publish -apache24 \
  -wsdir "$WSDIR" \
  -dir "$WWW" \
  -connstr "$CONN" \
  -confPath "$APACHE_CONF"

# Ensure wsap24 module is loadable (webinst usually adds LoadModule).
if ! grep -q 'wsap24' "$APACHE_CONF" 2>/dev/null; then
  echo "LoadModule _1cws_module \"$P/wsap24.so\"" >> "$APACHE_CONF"
fi

a2enmod rewrite headers 2>/dev/null || true
systemctl enable --now apache2
systemctl restart apache2
systemctl --no-pager --full status apache2 | head -20

HOST_IP="$(hostname -I | awk '{print $1}')"
echo
echo "OK: web client URL  http://${HOST_IP}/${WSDIR}/"
echo "    local URL       http://127.0.0.1/${WSDIR}/"
echo "    user            Администратор (empty password)"
echo "    IB              $IB"
ls -la "$WWW" | head -20
