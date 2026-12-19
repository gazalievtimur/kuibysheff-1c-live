#!/bin/bash
# Migrate UT11 Infostart from file IB to PostgresPro-1C + 1C cluster.
# Also keeps a golden .dt for fast re-deploy.
#
# Usage (two steps):
#   1) sudo bash ut11-pg-migrate.sh sudo-prep     # once: role/db privileges
#   2) bash ut11-pg-migrate.sh migrate            # dump .dt, create IB, restore, publish
#   3) bash ut11-pg-migrate.sh restore-from-dt    # quick re-deploy from golden .dt
set -euo pipefail

P="${P:-/opt/1cv8/x86_64/8.3.27.2342}"
FILE_IB="${FILE_IB:-/home/aidev/1c-bases/ut11}"
IB_USER="${IB_USER:-Администратор}"
IB_NAME="${IB_NAME:-ut11pg}"
PG_PORT="${PG_PORT:-5433}"   # PostgresPro-1C; vanilla apt postgres is usually 5432
PG_BIN="${PG_BIN:-/opt/pgpro/1c-18/bin}"
PG_USER="${PG_USER:-usr1cv8}"
PG_PASS="${PG_PASS:-usr1cv8}"
PG_DB="${PG_DB:-ut11pg}"
# Allow override from previous successful create
if [[ -f /home/aidev/bin/.ut11-ib.name ]]; then
  IB_NAME="$(cat /home/aidev/bin/.ut11-ib.name)"
  PG_DB="$IB_NAME"
fi
PG_HOST="${PG_HOST:-localhost}"
DT_DIR="${DT_DIR:-/home/aidev/data}"
DT_GOLDEN="${DT_GOLDEN:-$DT_DIR/ut11-infostart-golden.dt}"
WSDIR="${WSDIR:-ut11}"
WWW="${WWW:-/var/www/$WSDIR}"
APACHE_CONF="${APACHE_CONF:-/etc/apache2/apache2.conf}"
LOG="${LOG:-/tmp/ut11-pg-migrate.log}"
CMD="${1:-}"

RAC="$P/rac"
IBCMD="$P/ibcmd"
export PATH="$P:$PG_BIN:$PATH"

# Prefer port detected by sudo-prep
if [[ -f /home/aidev/bin/.ut11-pg.port ]]; then
  PG_PORT="$(cat /home/aidev/bin/.ut11-pg.port)"
fi

cluster_id() {
  "$RAC" cluster list | awk '/^cluster/{print $3; exit}'
}

log() { echo "==== $* ===="; }

sudo_prep() {
  if [[ "$(id -u)" -ne 0 ]]; then
    echo "Run: sudo bash $0 sudo-prep" >&2
    exit 1
  fi
  log "detect PostgresPro port/socket"
  # On this stand: pgpro listens on 5433 (/tmp socket); vanilla apt on 5432 (/var/run/postgresql).
  if [[ -S /tmp/.s.PGSQL.5433 ]]; then
    PG_PORT=5433
    PG_SOCKET_DIR=/tmp
  elif [[ -S /var/run/postgresql/.s.PGSQL.5433 ]]; then
    PG_PORT=5433
    PG_SOCKET_DIR=/var/run/postgresql
  elif [[ -S /tmp/.s.PGSQL.5432 ]] && pgrep -af '/opt/pgpro/.*/postgres' >/dev/null; then
    PG_PORT=5432
    PG_SOCKET_DIR=/tmp
  else
    PG_SOCKET_DIR=/tmp
  fi
  echo "Using PG_PORT=$PG_PORT PG_BIN=$PG_BIN PG_SOCKET_DIR=$PG_SOCKET_DIR"

  log "create role $PG_USER / db privileges"
  # peer via Unix socket of PostgresPro (NOT vanilla 5432)
  PSQL=(sudo -u postgres env PGHOST="$PG_SOCKET_DIR" "$PG_BIN/psql" -p "$PG_PORT" -d postgres)
  "${PSQL[@]}" -c "SELECT version();" | head -5
  if ! "${PSQL[@]}" -Atc "SELECT 1 FROM pg_roles WHERE rolname='${PG_USER}'" | grep -q 1; then
    "${PSQL[@]}" -c "CREATE ROLE ${PG_USER} LOGIN SUPERUSER PASSWORD '${PG_PASS}';"
  else
    "${PSQL[@]}" -c "ALTER ROLE ${PG_USER} WITH LOGIN SUPERUSER PASSWORD '${PG_PASS}';"
  fi
  # password auth from 1C over TCP
  HBA=/var/lib/pgpro/1c-18/data/pg_hba.conf
  if [[ -f "$HBA" ]] && ! grep -q "usr1cv8" "$HBA" 2>/dev/null; then
    echo "host all ${PG_USER} 127.0.0.1/32 scram-sha-256" >> "$HBA"
    echo "host all ${PG_USER} ::1/128 scram-sha-256" >> "$HBA"
    systemctl reload postgrespro-1c-18 2>/dev/null || true
  fi
  PGPASSWORD="$PG_PASS" "$PG_BIN/psql" -h 127.0.0.1 -p "$PG_PORT" -U "$PG_USER" -d postgres -c "SELECT current_user, inet_server_port();" | head -5
  echo "OK sudo-prep (remember: 1C db-server port=$PG_PORT)"
  # persist for later non-root steps
  echo "$PG_PORT" > /home/aidev/bin/.ut11-pg.port
  chown aidev:aidev /home/aidev/bin/.ut11-pg.port 2>/dev/null || true
}

dump_golden_dt() {
  log "DumpIB file IB -> $DT_GOLDEN"
  mkdir -p "$DT_DIR"
  rm -f "$DT_GOLDEN" "$LOG"
  # Prefer ibcmd: Designer often breaks under platform LD_LIBRARY_PATH vs system libstdc++
  "$IBCMD" infobase dump "$DT_GOLDEN" \
    --db-path="$FILE_IB" --user="$IB_USER" --password= 2>&1 | tee "$LOG"
  ls -lh "$DT_GOLDEN"
  test -s "$DT_GOLDEN"
}

ensure_server_ib() {
  local CLUSTER
  CLUSTER="$(cluster_id)"
  test -n "$CLUSTER"
  log "cluster=$CLUSTER — ensure IB $IB_NAME"

  if "$RAC" infobase summary list --cluster="$CLUSTER" 2>/dev/null | grep -qiE "(^|\\s)${IB_NAME}(\\s|$)"; then
    echo "IB $IB_NAME already registered"
    "$RAC" infobase summary list --cluster="$CLUSTER" | head -80
    return 0
  fi

  log "rac infobase create $IB_NAME on PostgreSQL (port $PG_PORT)"
  # 1C expects "host port=NNNN" when not default 5432
  DB_SERVER="${PG_HOST}"
  if [[ "$PG_PORT" != "5432" ]]; then
    DB_SERVER="${PG_HOST} port=${PG_PORT}"
  fi
  "$RAC" infobase create --cluster="$CLUSTER" \
    --create-database \
    --name="$IB_NAME" \
    --dbms=PostgreSQL \
    --db-server="$DB_SERVER" \
    --db-name="$PG_DB" \
    --db-user="$PG_USER" \
    --db-pwd="$PG_PASS" \
    --locale=ru_RU \
    --date-offset=2000 \
    --security-level=0 \
    --license-distribution=allow
  "$RAC" infobase summary list --cluster="$CLUSTER" | head -80
}

restore_dt_to_server() {
  local SRC_DT="${1:-$DT_GOLDEN}"
  test -s "$SRC_DT"
  log "LoadIB $SRC_DT -> Srvr=$PG_HOST;Ref=$IB_NAME"
  rm -f "$LOG"
  set +e
  # Empty newly-created IB has no users yet — try LoadIB without /N first, then with.
  xvfb-run -a "$P/1cv8" DESIGNER \
    "/S${PG_HOST}\\${IB_NAME}" \
    /DisableStartupDialogs /DisableStartupMessages \
    /LoadIB"$SRC_DT" \
    /Out"$LOG"
  RC=$?
  set -e
  echo "designer_load_exit=$RC"
  cat "$LOG" 2>/dev/null || true
  if [[ $RC -ne 0 ]]; then
    log "retry LoadIB with /N$IB_USER"
    set +e
    xvfb-run -a "$P/1cv8" DESIGNER \
      "/S${PG_HOST}\\${IB_NAME}" /N"$IB_USER" \
      /DisableStartupDialogs /DisableStartupMessages \
      /LoadIB"$SRC_DT" \
      /Out"$LOG"
    RC=$?
    set -e
    echo "designer_load_retry_exit=$RC"
    cat "$LOG" 2>/dev/null || true
  fi
  if [[ $RC -ne 0 ]]; then
    log "fallback ibcmd restore"
    DB_SERVER="${PG_HOST}"
    if [[ "$PG_PORT" != "5432" ]]; then
      DB_SERVER="${PG_HOST} port=${PG_PORT}"
    fi
    "$IBCMD" infobase restore "$SRC_DT" \
      --dbms=PostgreSQL \
      --db-server="$DB_SERVER" \
      --db-name="$PG_DB" \
      --db-user="$PG_USER" \
      --db-pwd="$PG_PASS" 2>&1 | tee -a "$LOG"
  fi
}

republish_web() {
  if [[ "$(id -u)" -ne 0 ]]; then
    echo "Need root to republish: sudo bash $0 publish" >&2
    echo "ConnStr will be: Srvr=\"${PG_HOST}\";Ref=\"${IB_NAME}\";"
    return 0
  fi
  log "webinst publish server IB"
  mkdir -p "$WWW"
  # delete old then publish
  "$P/webinst" -delete -apache24 -wsdir "$WSDIR" -dir "$WWW" -confPath "$APACHE_CONF" 2>/dev/null || true
  CONN="Srvr=\"${PG_HOST}\";Ref=\"${IB_NAME}\";"
  echo "Publishing $WSDIR with $CONN"
  "$P/webinst" -publish -apache24 \
    -wsdir "$WSDIR" \
    -dir "$WWW" \
    -connstr "$CONN" \
    -confPath "$APACHE_CONF"
  chown -R www-data:www-data "$WWW"
  chmod 640 "$WWW/default.vrd" 2>/dev/null || true
  systemctl restart apache2
  sleep 1
  curl -sS -m 20 -o /tmp/ut11-pg.body -w "HTTP %{http_code}\n" "http://127.0.0.1/${WSDIR}/" || true
  head -c 400 /tmp/ut11-pg.body; echo
  echo "URL: http://$(hostname -I | awk '{print $1}')/${WSDIR}/"
}

migrate() {
  dump_golden_dt
  ensure_server_ib
  restore_dt_to_server "$DT_GOLDEN"
  echo
  echo "NEXT: sudo bash $0 publish"
  echo "Golden DT: $DT_GOLDEN"
  echo "Server IB: Srvr=\"localhost\";Ref=\"${IB_NAME}\";  user=$IB_USER"
}

restore_from_dt() {
  test -s "$DT_GOLDEN"
  ensure_server_ib
  restore_dt_to_server "$DT_GOLDEN"
  echo "NEXT: sudo bash $0 publish   (if web still points to File=...)"
}

case "$CMD" in
  sudo-prep) sudo_prep ;;
  migrate) migrate ;;
  dump-dt) dump_golden_dt ;;
  create-ib) ensure_server_ib ;;
  restore-from-dt) restore_from_dt ;;
  publish) republish_web ;;
  *)
    echo "Usage: $0 {sudo-prep|migrate|dump-dt|create-ib|restore-from-dt|publish}" >&2
    exit 2
    ;;
esac
