#!/bin/bash
# Create vrunner shim + project files after packages already installed.
set -euo pipefail

ROOT="${ROOT:-/home/aidev/vanessa-ut11}"
OSCRIPT_ROOT="${OSCRIPT_ROOT:-/home/aidev/.local/share/oscript}"
BIND="$OSCRIPT_ROOT/bin"
PLATFORM_VER="${PLATFORM_VER:-8.3.27.2342}"
IB_PATH="${IB_PATH:-/home/aidev/1c-bases/ut11}"
IB_USER="${IB_USER:-Администратор}"
IB_PWD="${IB_PWD:-}"
MAIN="$OSCRIPT_ROOT/lib/vanessa-runner/src/main.os"
EPF="$OSCRIPT_ROOT/lib/vanessa-automation-single/vanessa-automation-single.epf"

test -f "$MAIN"
test -s "$EPF"
mkdir -p "$HOME/.local/bin" "$ROOT"/{features,tools,build/reports/junit,build/client-out,build/out/allure}
export PATH="$BIND:$HOME/.local/bin:/usr/bin:/bin:$PATH"

echo "==== vrunner shim ===="
rm -f "$HOME/.local/bin/vrunner" "$HOME/.local/bin/runner" "$HOME/.local/bin/vanessa-runner"
for name in vrunner runner vanessa-runner; do
  cat > "$HOME/.local/bin/$name" <<EOF
#!/bin/bash
THISDIR=\$(cd -- "\$(dirname -- "\${BASH_SOURCE[0]}")" &>/dev/null && pwd)
# Prefer real oscript binary next to package layout
export PATH="$BIND:\$HOME/.local/bin:/usr/bin:/bin:\$PATH"
exec "$BIND/oscript" "$MAIN" "\$@"
EOF
  chmod +x "$HOME/.local/bin/$name"
done

vrunner version || vrunner --version || true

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
export PATH="$HOME/.local/share/oscript/bin:$HOME/.local/bin:/usr/bin:/bin:$PATH"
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
  sudo -n apt-get install -y xvfb >/dev/null 2>&1 || echo "WARN: xvfb-run missing"
fi

echo "==== summary ===="
oscript -version
command -v vrunner
ls -la "$EPF"
ls -la "$ROOT/features" "$ROOT/tools/VAParams.json" "$ROOT/autumn-properties.json" "$ROOT/run-vanessa.sh"
command -v xvfb-run || true
echo "ROOT=$ROOT"
echo VANESSA_INSTALL_OK
