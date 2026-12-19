#!/bin/bash
# Reinstall OneScript (binary was clobbered via symlink), install Vanessa, write project.
set -euo pipefail

ROOT="${ROOT:-/home/aidev/vanessa-ut11}"
OSCRIPT_ROOT="${OSCRIPT_ROOT:-/home/aidev/.local/share/oscript}"
PLATFORM_VER="${PLATFORM_VER:-8.3.27.2342}"
IB_PATH="${IB_PATH:-/home/aidev/1c-bases/ut11}"
IB_USER="${IB_USER:-Администратор}"
IB_PWD="${IB_PWD:-}"

mkdir -p "$HOME/.local/bin" "$ROOT"/{features,tools,build/reports/junit,build/client-out,build/out/allure}

echo "==== reinstall OneScript (binary was overwritten) ===="
cd /tmp
rm -f /tmp/oscript-linux.zip
curl -fsSL -L --retry 3 -o /tmp/oscript-linux.zip \
  "https://github.com/EvilBeaver/OneScript/releases/download/v2.2.0/OneScript-2.2.0-linux-x64.zip"
rm -rf "$OSCRIPT_ROOT"
mkdir -p "$OSCRIPT_ROOT"
unzip -oq /tmp/oscript-linux.zip -d "$OSCRIPT_ROOT"
# Zip may nest one directory
if [[ ! -x "$OSCRIPT_ROOT/bin/oscript" ]]; then
  NEST=$(find "$OSCRIPT_ROOT" -type f -name oscript | head -1)
  NEST_ROOT=$(dirname "$(dirname "$NEST")")
  if [[ "$NEST_ROOT" != "$OSCRIPT_ROOT" ]]; then
    shopt -s dotglob
    mv "$NEST_ROOT"/* "$OSCRIPT_ROOT"/
    shopt -u dotglob
  fi
fi
BIND="$OSCRIPT_ROOT/bin"
chmod +x "$BIND/oscript"
[[ -f "$BIND/opm" ]] && chmod +x "$BIND/opm"
test -x "$BIND/oscript"

# IMPORTANT: remove symlinks first — cat > symlink overwrites the target binary
rm -f "$HOME/.local/bin/oscript" "$HOME/.local/bin/opm" "$HOME/.local/bin/vrunner"
cat > "$HOME/.local/bin/oscript" <<EOF
#!/bin/bash
exec "$BIND/oscript" "\$@"
EOF
cat > "$HOME/.local/bin/opm" <<EOF
#!/bin/bash
exec "$BIND/opm" "\$@"
EOF
chmod +x "$HOME/.local/bin/oscript" "$HOME/.local/bin/opm"

grep -q 'local/share/oscript/bin' "$HOME/.bashrc" 2>/dev/null || \
  echo 'export PATH="$HOME/.local/share/oscript/bin:$HOME/.local/bin:$PATH"' >> "$HOME/.bashrc"
export PATH="$BIND:$HOME/.local/bin:$PATH"

echo "oscript version:"
"$BIND/oscript" -version
echo "opm version:"
"$BIND/opm" -v

echo "==== opm: vanessa-runner ===="
"$BIND/opm" install vanessa-runner || "$BIND/opm" install vanessa-runner@2.6.1

echo "==== opm: vanessa-automation-single ===="
"$BIND/opm" install vanessa-automation-single

hash -r || true
export PATH="$BIND:$HOME/.local/bin:$PATH"

VRUNNER=$(command -v vrunner || true)
if [[ -z "$VRUNNER" ]]; then
  VRUNNER=$(find "$OSCRIPT_ROOT" "$HOME/.local" -name vrunner \( -type f -o -type l \) 2>/dev/null | head -1)
fi
EPF=$(find "$OSCRIPT_ROOT" "$HOME" -name 'vanessa-automation-single.epf' 2>/dev/null | head -1)
echo "VRUNNER=$VRUNNER"
echo "EPF=$EPF"
test -n "${VRUNNER:-}"
test -n "${EPF:-}" -a -s "$EPF"

# Ensure vrunner on PATH without clobbering through symlink
rm -f "$HOME/.local/bin/vrunner"
if [[ -x "$VRUNNER" && "$VRUNNER" != *.os ]]; then
  cat > "$HOME/.local/bin/vrunner" <<EOF
#!/bin/bash
exec "$VRUNNER" "\$@"
EOF
elif [[ -f "$VRUNNER" ]]; then
  cat > "$HOME/.local/bin/vrunner" <<EOF
#!/bin/bash
exec "$BIND/oscript" "$VRUNNER" "\$@"
EOF
else
  # opm usually installs app shim into bin/
  REAL=$(find "$BIND" -name vrunner | head -1)
  test -n "$REAL"
  cat > "$HOME/.local/bin/vrunner" <<EOF
#!/bin/bash
exec "$REAL" "\$@"
EOF
fi
chmod +x "$HOME/.local/bin/vrunner"
vrunner --version 2>/dev/null || vrunner version 2>/dev/null || true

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
export PATH="$HOME/.local/share/oscript/bin:$HOME/.local/bin:$PATH"
export PATH="/opt/1cv8/x86_64/8.3.27.2342:$PATH"
ARGS=(--ibconnection "/F/home/aidev/1c-bases/ut11" --v8version "8.3.27.2342" --db-user "Администратор")
if [[ -z "${DISPLAY:-}" || "${FORCE_XVFB:-1}" == "1" ]]; then
  exec xvfb-run -a vrunner run enterprise "${ARGS[@]}" "$@"
else
  exec vrunner run enterprise "${ARGS[@]}" "$@"
fi
SH
chmod +x "$ROOT/run-vanessa.sh"

mkdir -p /home/aidev/src/kuibysheff-1c-live/harness/vanessa-ut11
ln -sfn "$ROOT" /home/aidev/src/kuibysheff-1c-live/harness/vanessa-ut11/runtime || true

if ! command -v xvfb-run >/dev/null 2>&1; then
  sudo -n apt-get install -y xvfb >/dev/null 2>&1 || echo "WARN: xvfb-run missing (install xvfb)"
fi

echo "==== summary ===="
"$BIND/oscript" -version
command -v vrunner
ls -la "$EPF"
ls -la "$ROOT/features" "$ROOT/tools/VAParams.json" "$ROOT/run-vanessa.sh"
echo "ROOT=$ROOT"
echo VANESSA_INSTALL_OK
