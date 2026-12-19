#!/bin/bash
# Install OneScript (Linux SCD) + vanessa-runner + vanessa-automation-single.
set -euo pipefail

ROOT="${ROOT:-/home/aidev/vanessa-ut11}"
OSCRIPT_ROOT="${OSCRIPT_ROOT:-/home/aidev/.local/share/oscript}"
PLATFORM_VER="${PLATFORM_VER:-8.3.27.2342}"
IB_PATH="${IB_PATH:-/home/aidev/1c-bases/ut11}"
IB_USER="${IB_USER:-Администратор}"
IB_PWD="${IB_PWD:-}"

mkdir -p "$HOME/.local/bin" "$ROOT"/{features,tools,build/reports/junit,build/client-out,build/out/allure}
export PATH="$HOME/.local/bin:$PATH"

echo "==== deps (icu) ===="
# best-effort; ignore if no passwordless sudo
if ! ldconfig -p 2>/dev/null | grep -q libicu; then
  sudo -n apt-get update -y >/dev/null 2>&1 || true
  sudo -n apt-get install -y libicu74 libicu76 tzdata unzip curl ca-certificates >/dev/null 2>&1 || \
  sudo -n apt-get install -y libicu70 tzdata unzip curl ca-certificates >/dev/null 2>&1 || \
  echo "WARN: could not apt-install libicu (may already be present)"
fi

echo "==== OneScript ===="
if ! command -v oscript >/dev/null 2>&1; then
  cd /tmp
  rm -f /tmp/oscript-linux.tgz /tmp/oscript-linux.zip
  # Prefer SCD linux64 from oscript.io
  if curl -fsSL -L --retry 3 -o /tmp/oscript-linux.zip "https://oscript.io/downloads/latest/linux64"; then
    :
  else
    curl -fsSL -L --retry 3 -o /tmp/oscript-linux.zip \
      "https://github.com/EvilBeaver/OneScript/releases/download/v2.2.0/OneScript-2.2.0-linux-x64.zip"
  fi
  rm -rf "$OSCRIPT_ROOT"
  mkdir -p "$OSCRIPT_ROOT"
  unzip -oq /tmp/oscript-linux.zip -d "$OSCRIPT_ROOT"
  BIN=$(find "$OSCRIPT_ROOT" -type f -name oscript | head -1)
  test -n "$BIN"
  chmod +x "$BIN"
  BIND=$(dirname "$BIN")
  # zip ships without +x
  if [[ -f "$BIND/opm" ]]; then chmod +x "$BIND/opm"; fi
  test -x "$BIN"
  # Wrappers (not symlinks): opm resolves ../lib from THISDIR.
  # MUST rm first — cat > symlink overwrites the target binary.
  rm -f "$HOME/.local/bin/oscript" "$HOME/.local/bin/opm"
  cat > "$HOME/.local/bin/oscript" <<EOF
#!/bin/bash
exec "$BIND/oscript" "\$@"
EOF
  cat > "$HOME/.local/bin/opm" <<EOF
#!/bin/bash
exec "$BIND/opm" "\$@"
EOF
  chmod +x "$HOME/.local/bin/oscript" "$HOME/.local/bin/opm"
  # put whole bin on PATH for shims
  grep -q 'local/share/oscript' "$HOME/.bashrc" 2>/dev/null || \
    echo "export PATH=\"$BIND:\$HOME/.local/bin:\$PATH\"" >> "$HOME/.bashrc"
  export PATH="$BIND:$HOME/.local/bin:$PATH"
fi

oscript -version
command -v opm
opm -v >/dev/null


echo "==== opm: vanessa-runner + vanessa-automation-single ===="
# Latest hub vanessa-runner may require OneScript>2.2.0; pin 2.6.1.
# --skip-create-app: default registers into /usr/local/bin (needs root).
opm install --skip-create-app vanessa-runner@2.6.1
opm install --skip-create-app vanessa-automation-single

MAIN="$OSCRIPT_ROOT/lib/vanessa-runner/src/main.os"
EPF="$OSCRIPT_ROOT/lib/vanessa-automation-single/vanessa-automation-single.epf"
test -f "$MAIN"
test -s "$EPF"
rm -f "$HOME/.local/bin/vrunner" "$HOME/.local/bin/runner" "$HOME/.local/bin/vanessa-runner"
for name in vrunner runner vanessa-runner; do
  cat > "$HOME/.local/bin/$name" <<EOF
#!/bin/bash
export PATH="$OSCRIPT_ROOT/bin:\$HOME/.local/bin:/usr/bin:/bin:\$PATH"
exec "$OSCRIPT_ROOT/bin/oscript" "$MAIN" "\$@"
EOF
  chmod +x "$HOME/.local/bin/$name"
done
export PATH="$OSCRIPT_ROOT/bin:$HOME/.local/bin:$PATH"
vrunner version || vrunner --version || oscript -version
VRUNNER="$HOME/.local/bin/vrunner"
echo "VRUNNER=$VRUNNER"
echo "EPF=$EPF"

echo "==== project files ===="
SRC_FEATURE=/home/aidev/src/kuibysheff-1c-live/harness/bank/stand-import/ТаблицаОстатковПоСкладам.feature
[[ -f "$SRC_FEATURE" ]] && cp -f "$SRC_FEATURE" "$ROOT/features/"

cat > "$ROOT/features/SmokeClient.feature" <<'FEATURE'
# language: ru

Функционал: Smoke клиент тестирования
  Как инженер стенда
  Я хочу убедиться что Vanessa стартует на файловой УТ

  Сценарий: Открытие TestClient
    Дано Я запускаю сценарий открытия TestClient или подключаю уже существующий
FEATURE

DOP="/N\"${IB_USER}\""
if [[ -n "$IB_PWD" ]]; then DOP="$DOP /P\"${IB_PWD}\""; fi

python3 - <<PY
import json
from pathlib import Path
root = Path("$ROOT")
epf = "$EPF"
ib = "$IB_PATH"
dop = """$DOP"""
vap = {
  "КаталогПроекта": str(root),
  "КаталогФич": str(root / "features"),
  "КаталогИнструментов": "",
  "ВыполнитьСценарии": True,
  "ЗавершитьРаботуСистемы": True,
  "ЗакрытьTestClientПослеЗапускаСценариев": True,
  "ИспользоватьКомпонентуVanessaExt": False,
  "ДелатьОтчетВФорматеjUnit": True,
  "КаталогВыгрузкиJUnit": str(root / "build/reports/junit"),
  "ВыгружатьСтатусВыполненияСценариевВФайл": True,
  "ПутьКФайлуДляВыгрузкиСтатусаВыполненияСценариев": str(root / "build/va-exit.txt"),
  "ДиапазонПортовTestclient": "48100-48200",
  "КаталогФайловВыводаСлужебныхСообщений": str(root / "build/client-out"),
  "ТаймаутЗапуска1С": 120,
  "ЗапускатьКлиентТестированияСМаксимизированнымОкном": True,
  "ОтключитьЗапускРеглЗаданийВФайловойБазе": True,
  "ДанныеКлиентовТестирования": [{
      "Имя": "Этот клиент",
      "Синоним": "Этот клиент",
      "ТипКлиента": "Тонкий",
      "ПутьКИнфобазе": ib,
      "ДопПараметры": dop,
      "ИмяКомпьютера": "localhost",
      "ПортЗапускаТестКлиента": "48100",
  }],
}
(root / "tools/VAParams.json").write_text(json.dumps(vap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
autumn = {
  "vrunner": {
    "ibconnection": f'/F"{ib}"',
    "v8version": "$PLATFORM_VER",
    "run": {
      "enterprise": {
        "additional": "/TESTMANAGER",
        "execute": epf,
        "command": f"StartFeaturePlayer;VAParams={root}/tools/VAParams.json;DisableCheckPossibilityOfSynchronousCalls;DisableLoadConfig",
        "exitCodePath": str(root / "build/va-exit.txt"),
      }
    }
  }
}
(root / "autumn-properties.json").write_text(json.dumps(autumn, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("ok configs")
PY

cat > "$ROOT/test-infobase.json" <<JSON
{
  "id": "ut11-infostart",
  "name": "УТ Инфостарт (Vanessa)",
  "type": "file",
  "path": "$IB_PATH",
  "user": "$IB_USER",
  "password": "$IB_PWD",
  "v8path": "/opt/1cv8/x86_64/$PLATFORM_VER"
}
JSON

cat > "$ROOT/run-vanessa.sh" <<'SH'
#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
export PATH="$HOME/.local/bin:$PATH"
# Ensure 1C binaries visible
export PATH="/opt/1cv8/x86_64/8.3.27.2342:$PATH"
ARGS=(--ibconnection "/F/home/aidev/1c-bases/ut11" --v8version "8.3.27.2342" --db-user "Администратор")
if [[ -z "${DISPLAY:-}" || "${FORCE_XVFB:-1}" == "1" ]]; then
  exec xvfb-run -a vrunner run enterprise "${ARGS[@]}" "$@"
else
  exec vrunner run enterprise "${ARGS[@]}" "$@"
fi
SH
chmod +x "$ROOT/run-vanessa.sh"

# also symlink under kuibysheff live harness for discoverability
mkdir -p /home/aidev/src/kuibysheff-1c-live/harness/vanessa-ut11
ln -sfn "$ROOT" /home/aidev/src/kuibysheff-1c-live/harness/vanessa-ut11/runtime || true

echo "==== summary ===="
oscript -version
vrunner --version || true
ls -la "$EPF" "$ROOT/features" "$ROOT/tools/VAParams.json" "$ROOT/run-vanessa.sh"
echo "ROOT=$ROOT"
echo VANESSA_INSTALL_OK
