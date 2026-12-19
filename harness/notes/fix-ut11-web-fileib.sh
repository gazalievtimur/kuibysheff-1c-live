#!/bin/bash
# Fix "Error loading file-based infobase support components" / component 'help'
# = rights on file IB + temp for Apache www-data.
# Run: sudo bash fix-ut11-web-fileib.sh
set -euo pipefail

P="${P:-/opt/1cv8/x86_64/8.3.27.2342}"
IB="${IB:-/home/aidev/1c-bases/ut11}"
WWW="${WWW:-/var/www/ut11}"
TEMP_DIR="${TEMP_DIR:-/var/tmp/1c-ut11}"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Run as root: sudo bash $0" >&2
  exit 1
fi

echo "==== IB path access for www-data ===="
# traverse home
chmod o+x /home/aidev /home/aidev/1c-bases
# recursive RWX for www-data on IB
setfacl -R -m u:www-data:rwx "$IB"
setfacl -R -d -m u:www-data:rwx "$IB"
# also group write if grp1cv8 exists
usermod -aG aidev www-data 2>/dev/null || true
usermod -aG grp1cv8 www-data 2>/dev/null || true
chmod -R g+rwX "$IB" || true
# ensure no sticky locks blocking
rm -f "$IB"/*.cfl 2>/dev/null || true
mkdir -p "$IB/1Cv8Temp"
chown -R www-data:www-data "$IB/1Cv8Temp" 2>/dev/null || true
chmod -R 0770 "$IB/1Cv8Temp" || true

echo "==== dedicated temp (avoid PrivateTmp traps) ===="
mkdir -p "$TEMP_DIR"
chown www-data:www-data "$TEMP_DIR"
chmod 1770 "$TEMP_DIR"

# Patch default.vrd temp= if present
if [[ -f "$WWW/default.vrd" ]]; then
  cp -a "$WWW/default.vrd" "$WWW/default.vrd.bak.$(date +%s)"
  # ensure readable by www-data
  chown www-data:www-data "$WWW/default.vrd"
  chmod 640 "$WWW/default.vrd"
  python3 - <<PY
from pathlib import Path
p = Path("$WWW/default.vrd")
text = p.read_text(encoding="utf-8")
temp = "$TEMP_DIR"
if "temp=" in text or "temp =" in text:
    import re
    text2 = re.sub(r'temp\s*=\s*"[^"]*"', f'temp="{temp}"', text)
else:
    # insert temp attribute on point/publication root if XML-like
    if "<point" in text and "temp=" not in text:
        text2 = text.replace("<point", f'<point temp="{temp}"', 1)
    elif "<?xml" in text:
        # common vrd: root has attributes
        import re
        text2 = re.sub(r'(<point\b[^>]*?)(/?>)', rf'\1 temp="{temp}"\2', text, count=1)
    else:
        text2 = text
p.write_text(text2, encoding="utf-8")
print(p.read_text(encoding="utf-8"))
PY
fi

echo "==== systemd: PrivateTmp=no + MDWE ===="
mkdir -p /etc/systemd/system/apache2.service.d
cat > /etc/systemd/system/apache2.service.d/1c-ldpath.conf <<EOF
[Service]
Environment=LD_LIBRARY_PATH=$P
Environment=PATH=$P:/usr/sbin:/usr/bin:/sbin:/bin
MemoryDenyWriteExecute=no
PrivateTmp=false
EOF
systemctl daemon-reload

echo "==== restart apache ===="
systemctl restart apache2
sleep 1

echo "==== verify as www-data ===="
sudo -u www-data test -r "$IB/1Cv8.1CD" && echo IB_READ_OK || echo IB_READ_FAIL
sudo -u www-data test -w "$IB" && echo IB_WRITE_OK || echo IB_WRITE_FAIL
sudo -u www-data touch "$TEMP_DIR/probe" && echo TEMP_OK || echo TEMP_FAIL
rm -f "$TEMP_DIR/probe"

echo "==== curl ===="
code=$(curl -sS -m 30 -o /tmp/ut11-fileib.body -w '%{http_code}' "http://127.0.0.1/ut11/" || echo err)
echo "HTTP $code"
# follow to login page-ish: success if no Exception / help error
if grep -qiE "file-based|component 'help'|application error" /tmp/ut11-fileib.body; then
  head -c 900 /tmp/ut11-fileib.body; echo
  echo "STILL_BROKEN — check /var/log/apache2/error.log"
  tail -40 /var/log/apache2/error.log || true
  exit 1
fi
head -c 300 /tmp/ut11-fileib.body; echo
echo "OK: http://$(hostname -I | awk '{print $1}')/ut11/"
