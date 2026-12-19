#!/bin/bash
# Install 1C 8.3.27.2342 (server+clients) on Ubuntu Desktop and register demo UT.
# Expected: zip already at $ZIP, optional file IB at $UT_SRC.
set -euo pipefail

V="${V:-8.3.27.2342}"
ZIP="${ZIP:-/home/aidev/Downloads/server64_with_clients_8_3_27_2342.zip}"
WORK="${WORK:-/home/aidev/tmp/1c-install-$V}"
UT_SRC="${UT_SRC:-/home/aidev/data/ut11-infostart}"
UT_FILE_IB="${UT_FILE_IB:-/home/aidev/1c-bases/ut11}"
IB_NAME="${IB_NAME:-ut11}"
PG_USER="${PG_USER:-usr1cv8}"
PG_PASS="${PG_PASS:-usr1cv8}"
PG_DB="${PG_DB:-ut11}"
MODE="${MODE:-file}" # file | server

echo "==== host ===="
hostname; date; df -h / /home /opt | sed -n '1,10p'

echo "==== deps ===="
sudo apt-get update -y
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y \
  unzip fontconfig libgsf-1-114 imagemagick unixodbc curl \
  libenchant-2-2 libwebkit2gtk-4.1-0 || \
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y \
  unzip fontconfig libgsf-1-114 imagemagick unixodbc curl \
  libenchant-2-2 libwebkit2gtk-4.0-37 || true

echo "==== postgres flavor ===="
(systemctl list-units --type=service --all | grep -Ei 'postgres|pgpro' || true)
(dpkg -l | grep -Ei 'postgres|pgpro' || true)
(command -v psql; psql --version 2>/dev/null || true)
(sudo -u postgres psql -c 'SELECT version();' 2>&1 | head -3 || true)

if [[ ! -f "$ZIP" ]]; then
  echo "ZIP missing: $ZIP" >&2
  exit 1
fi

mkdir -p "$WORK"
if [[ ! -x "$WORK/setup-full-${V}-x86_64.run" ]]; then
  echo "==== unzip platform ===="
  unzip -o "$ZIP" -d "$WORK"
fi
chmod +x "$WORK"/*.run

echo "==== install platform unattended ===="
# client_full needed for desktop live tests; server+ras for cluster/admin.
sudo "$WORK/setup-full-${V}-x86_64.run" --mode unattended \
  --enable-components server,ws,server_admin,client_full,liberica_jre,ru \
  --disable-components ''

PLATFORM="/opt/1cv8/x86_64/$V"
test -x "$PLATFORM/ibcmd"
test -x "$PLATFORM/1cv8" || test -x "$PLATFORM/1cv8c"

echo "==== systemd 1C server + ras ===="
sudo systemctl link "$PLATFORM/srv1cv8-${V}@.service" || true
sudo systemctl link "$PLATFORM/ras-${V}.service" || true
sudo systemctl enable --now "srv1cv8-${V}@default"
sudo systemctl enable --now "ras-${V}.service" || true
sleep 2
sudo systemctl --no-pager --full status "srv1cv8-${V}@default" | head -20 || true
ls -la "$PLATFORM" | head -40

if [[ "$MODE" == "file" ]]; then
  echo "==== file IB: copy UT ===="
  if [[ ! -f "$UT_SRC/1Cv8.1CD" ]]; then
    echo "UT file IB not found at $UT_SRC/1Cv8.1CD" >&2
    exit 1
  fi
  mkdir -p "$(dirname "$UT_FILE_IB")"
  rsync -a --info=progress2 "$UT_SRC"/ "$UT_FILE_IB"/
  echo "File IB ready: $UT_FILE_IB"
  echo "Connect string: File=\"$UT_FILE_IB\";"
  exit 0
fi

echo "==== server IB on PostgreSQL ===="
# Requires 1C-compatible PostgreSQL (postgrespro-1c / 1C patch). Vanilla apt postgresql will fail.
if ! sudo -u postgres psql -tAc "SELECT 1 FROM pg_roles WHERE rolname='${PG_USER}'" | grep -q 1; then
  sudo -u postgres psql -c "CREATE ROLE ${PG_USER} LOGIN SUPERUSER PASSWORD '${PG_PASS}';"
fi

RAC="$PLATFORM/rac"
CLUSTER_ID="$($RAC cluster list | awk '/cluster/{print $3; exit}')"
if [[ -z "${CLUSTER_ID:-}" ]]; then
  echo "No cluster from rac" >&2
  $RAC cluster list || true
  exit 1
fi
echo "CLUSTER_ID=$CLUSTER_ID"

if $RAC infobase summary --cluster="$CLUSTER_ID" | grep -qi "$IB_NAME"; then
  echo "Infobase $IB_NAME already registered"
else
  $RAC infobase create --cluster="$CLUSTER_ID" \
    --create-database \
    --name="$IB_NAME" \
    --dbms=PostgreSQL \
    --db-server=localhost \
    --db-name="$PG_DB" \
    --db-user="$PG_USER" \
    --db-pwd="$PG_PASS" \
    --locale=ru_RU \
    --date-offset=2000 \
    --security-level=0 \
    --license-distribution=allow
fi

echo "Server IB registered as $IB_NAME (Srvr=\"localhost\";Ref=\"$IB_NAME\";)"
echo "Next: load .dt from Windows demo into this IB (Designer / ibcmd), or keep using file mode for Answer42."
