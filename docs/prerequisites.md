# Предустановка

Перед `scripts/install` поставьте **Git**, **Python 3**, **curl** (`unzip` на Linux). **OneScript** install может поставить сам через [OVM](https://github.com/oscript-library/ovm) (`ovm install/use stable`), если `oscript` ещё нет в PATH.

**Node.js** и **Java 17+** нужны для штатного MCP [bsl-language-server](https://github.com/1c-syntax/bsl-language-server); каталог `bin` платформы 1С — для ingest `sntx_sem`. Если их нет, install покажет предупреждение и спросит, продолжать ли (`[y/N]`). В `-NonInteractive` — только лог.

После установки: [howto-pipeline.md](howto-pipeline.md) §1 или [README](../README.md) «Быстрый старт».

## Обязательно (вручную)

| Инструмент | Зачем | Куда смотреть |
| --- | --- | --- |
| **Git** | clone зависимостей при необходимости | [git-scm.com](https://git-scm.com/downloads) |
| **Python 3** (≥3.11) | MCP `1c-sntx-sem` + skill-скрипты `home.run` (нужен **`lxml`**) | [python.org](https://www.python.org/downloads/) — на Windows удобен `py -3` |

Полный список найденных pip-пакетов (skills / sntx / portal) и env (`SNTX_SEM_PYTHON`, `KBSHFF_HOME_RUN_PYTHON`): **[python-dependencies.md](python-dependencies.md)**.

Install клонирует [`1c-sntx-sem`](https://github.com/gybson63/1c-sntx-sem) с ветки `main` (override: `-SntxSemGitRef` / `SNTX_SEM_GIT_REF`). Если локальный clone в `tools/1c-sntx-sem` сломан (нет `sntx_sem.config`), install сделает checkout и `pip install -e .` заново. На native Ubuntu держите отдельный `sntx-venv`, pin `mcp>=1.0,<2`, и тот же интерпретатор для `home.run`.
| **curl** | загрузки GitHub Releases | входит в ОС или [curl.se](https://curl.se/download.html) |
| **unzip** (Linux) | распаковка zip `kbshff` | напр. `sudo apt install unzip` |
| **.NET Framework 4.8+** (Windows) или **Mono 6+** (Linux/macOS) | только если install качает OVM (`ovm.exe`) | обычно уже есть на Win10+; Linux: пакеты Mono |

API-ключ OpenAI-compatible провайдера задаётся при install (или в `.env`).

## OneScript (ставит install через OVM)

| | |
| --- | --- |
| Зачем | оркестратор `harness/run.os` |
| Авто | если нет `oscript`, install скачает `ovm.exe` в `tools/ovm/`, выполнит `ovm install <ver>` и `ovm use <ver>` (по умолчанию `stable`). Флаг: `-OscriptVersion` / `--oscript-version` |
| Вручную | [OVM](https://github.com/oscript-library/ovm/releases) → `ovm install stable` → `ovm use stable`; либо дистрибутив с [oscript.io](https://oscript.io/learn/install) |
| PATH | после `ovm use` добавьте `…/ovm/current/bin` в PATH для новых оболочек (текущий install уже дописывает PATH процесса) |
| `OVM_INSTALL_PATH` | опционально — каталог версий OneScript |

## Опционально (штатный BSL lint MCP)

| Инструмент | Зачем | Куда смотреть |
| --- | --- | --- |
| **Node.js** (LTS) + `npm` | мост `tools/bsl-ls-mcp` → JAR | [nodejs.org](https://nodejs.org/) |
| **JDK 17+** | запуск `bsl-language-server-*-exec.jar` | [Adoptium Temurin](https://adoptium.net/) |

## Опционально (live / ingest)

| Что | Зачем |
| --- | --- |
| Платформа 1С, каталог `bin` (`1cv8` / `ibcmd`) | ingest справки `sntx_sem`; `--require-platform` у harness; сводка журнала регистрации |
| `cargo` + Rust | только если нет готового `kbshff` в Releases |

## Диагностика журнала регистрации

После сбоя на информационной базе (Vanessa, загрузка конфигурации, фоновое задание) агент читает не сырой журнал, а сводку ошибок. Для этого в стендовой базе должно быть загружено расширение [`harness/cfe/КБ_ДиагностикаЖурнала`](../harness/cfe/КБ_ДиагностикаЖурнала). Контракт параметра `/C` и JSON — в [README расширения](../harness/cfe/КБ_ДиагностикаЖурнала/README.md).

| Что | Зачем |
| --- | --- |
| `1cv8` той же платформы, что и база | запуск с `/C "КБ_Журнал;…"` |
| Пользователь с правом на журнал регистрации | выгрузка уровня «Ошибка» |
| Расширение `КБ_ДиагностикаЖурнала` в базе | группировка ошибок в JSON |

`scripts/install` проверяет, что исходники расширения есть в дереве, и напоминает загрузить их в базу. Саму загрузку install не выполняет: путь к информационной базе в bootstrap не входит.

```text
1cv8 DESIGNER /F "<база>" /N"<пользователь>" /P"<пароль>" /DisableStartupDialogs ^
  /LoadConfigFromFiles "<репо>\harness\cfe\КБ_ДиагностикаЖурнала" -Extension КБ_ДиагностикаЖурнала ^
  /UpdateDBCfg -Extension КБ_ДиагностикаЖурнала
```

## Быстрая проверка

`programs.python.executable` и `runtime_read_roots` указывают на каталог интерпретатора (предпочтительно venv из `SNTX_SEM_PYTHON` / `KBSHFF_HOME_RUN_PYTHON`). Каталог должен принадлежать текущему пользователю: песочница выдаёт на него ACE и не может изменить каталог, владельцем которого являются Администраторы. В `runtime_read_roots` обязан быть корень этого venv — иначе `import lxml` в sandbox падает. Путь копии вроде локального `kbshff-python` в репозиторий не записывается.

```text
oscript -version
git --version
python --version   # или: py -3 --version / python3 --version
# native stand: тот же интерпретатор, что SNTX_SEM_PYTHON
"$SNTX_SEM_PYTHON" -c "import lxml; from mcp.server.fastmcp import FastMCP; print(lxml.__version__)"
curl --version
node -v            # опционально
java -version      # опционально, 17+
```

Затем: `.\scripts\install.cmd` или `./scripts/install.sh`. Повторный запуск продолжит с checkpoint (`.install-state.json`); с нуля — `-Fresh` / `--fresh`.
