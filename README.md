# kuibysheff-1c-live

Четырёхстадийный live-eval для [Agent Kuibysheff](https://github.com/gazalievtimur/Agent-Kuibysheff) (`kbshff`) на учебной конфигурации склада 1С:

`analyst → yaxunit → coder → implementer`

Отдельный example-репозиторий: можно изучать оркестрацию CLI с MCP-инструментами 1С или использовать как opt-in gate при разработке агента.

**Как провести задачу по цепочке** (установка, CLI-конфиг, стадии, свой JSON в банке): [docs/howto-pipeline.md](docs/howto-pipeline.md). Предустановка инструментов: [docs/prerequisites.md](docs/prerequisites.md). Python-пакеты (skills / sntx / portal): [docs/python-dependencies.md](docs/python-dependencies.md).

## Сервис артефактов

Контейнер принимает заказ `.cfe`, `.epf` или `.erf` и отдельно открывает консоль оператора. Клиент ходит с bearer-токеном на `/api/v1`. Оператор настраивает провайдеров и конфигурации в `/admin` и через `/api/admin/v1`. Сборка, порты и проверка: [docs/docker.md](docs/docker.md), команды для агента: [docs/docker-agent.md](docs/docker-agent.md).

Тот же портал отдаёт управление по MCP, Streamable HTTP, путь `/mcp` (на Ubuntu с `docker-compose.ubuntu.yml` хост-порт `18080`). Заголовок `Authorization: Bearer`, cookie браузера не принимается.

- Токен оператора (`/data/auth/operator.token`) читает и меняет провайдеров, модели, привязки агентов, эмбеддинги, конфигурации, сервисы и заявки, выпускает и отзывает клиентские токены. В ответах есть `api_key_set`, самого ключа нет.
- Токен заявки вызывает только `job_get`, `job_log`, `services_list` и `job_reindex` для своей заявки.
- Клиентский токен к `/mcp` не подходит: заказ остаётся `POST /api/v1/requests`.
- Zip выгрузки по MCP не передаётся. Загрузка — форма оператора или `POST /api/admin/v1/configs/upload`.

Агенты конвейера этот MCP не подключают: у заявки по-прежнему узкий REST через `harness/tools/service_admin.py`.

## Требования

Краткие инструкции и ссылки по установке инструментов: **[docs/prerequisites.md](docs/prerequisites.md)**.

**Обязательно**

- [OneScript](https://oscript.io/) 2.x (`oscript` в `PATH`) — или install поставит через [OVM](https://github.com/oscript-library/ovm) (`stable` по умолчанию)
- Git, Python ≥3.11 (MCP `sntx_sem` + **`lxml`** для skill-скриптов `home.run`), curl; на Linux ещё `unzip` для zip `kbshff` — см. [python-dependencies.md](docs/python-dependencies.md)
- `kbshff` в `PATH`, либо `KBSHFF_BIN`, либо install скачает release в `tools/` (Windows/Linux x86_64). `cargo` — только fallback, если release недоступен
- API-ключ провайдера в env (имя по умолчанию — плейсхолдер `OPENAI_API_KEY`). Параметры модели — через CLI `kbshff config … provider set`, не правкой protected YAML. Справка: `kbshff help config`
- `SNTX_SEM_CONFIG` — путь к `config.yaml` из [`1c-sntx-sem`](https://github.com/gybson63/1c-sntx-sem)
- `BSL_INDEXER` или `CODE_INDEX_BIN` — путь к `bsl-indexer` из [`code-index-mcp`](https://github.com/Regsorm/code-index-mcp)

**Опционально**

- Node.js + Java 17+ — для **штатного** MCP [BSL Language Server](https://github.com/1c-syntax/bsl-language-server) (`BSL_LS_MCP` + `BSL_LS_JAR` + `JAVA_HOME`). Каталог `bin` платформы 1С — для ingest. Если нет — install предупредит и спросит, продолжать ли ([prerequisites.md](docs/prerequisites.md)).
- Платформа 1С / `ibcmd` (`--require-platform`). Для разбора сбоя на базе — расширение `harness/cfe/КБ_ДиагностикаЖурнала`, загруженное в стендовую ИБ ([prerequisites.md](docs/prerequisites.md))

Python для harness не используется: только процесс MCP `sntx_sem` (`SNTX_SEM_PYTHON`, venv `1c-sntx-sem`, или `sntx-sem` в `PATH`).

Лаунчер выставляет `KUIBYSHEFF_ALLOW_UNSANDBOXED_MCP=1` (stdio MCP + venv).

## Быстрый старт

Install — машинный bootstrap: хост-проверки, MCP в `tools/`, секреты в `.env`, профили `kbshff`. Пути `SNTX_SEM_*` / `BSL_*` из раздела «Требования» руками заполнять не нужно: скрипт скачает или переиспользует соседние clone. Подробности и флаги: [docs/howto-pipeline.md](docs/howto-pipeline.md).

### Что подготовить

Сначала поставьте Git / Python / curl по **[docs/prerequisites.md](docs/prerequisites.md)** (Node/Java — по желанию). **OneScript** при отсутствии install поставит через [OVM](https://github.com/oscript-library/ovm). На Linux нужен ещё `unzip` (и Mono, если качается `ovm.exe`).

CLI агента: install сам найдёт `kbshff` в `PATH` / `KBSHFF_BIN` / соседнем checkout или **скачает** готовый бинарь из [GitHub Releases](https://github.com/gazalievtimur/Agent-Kuibysheff/releases) в `tools/` (Windows и Linux x86_64; без системных прав). `cargo` нужен только если release недоступен.

Провайдер модели — любой OpenAI-compatible API. Эндпоинт и ключ общие; **модель спрашивается для каждого** агента конвейера. Скрипт объяснит поля (**ключ в argv не попадает**):

| Вопрос | Зачем | Плейсхолдер формата |
| --- | --- | --- |
| `base_url` | общий эндпоинт `/v1` | `https://api.openai.com/v1` |
| `Имя` переменной ключа | `provider set --api-key-env` (не сам ключ) | `OPENAI_API_KEY` |
| значение ключа | только в `.env` / окружение | вводится скрыто, либо уже задано в env |
| `model` × N | id модели для `1c-analyst` / `architect` / `yaxunit` / `coder` / `vanessa` / `implementer` | `gpt-4o` |

Нужен доступ в сеть (GitHub: `kbshff`, `bsl-indexer`, JAR BSL LS, при необходимости clone `1c-sntx-sem`).

Опционально — каталог `bin` лицензионной платформы 1С. Install ищет установленные `8.3.*\bin` и предлагает выбрать / ввести путь / пропустить ingest. Без ingest семантический поиск справки на live-прогоне не работает; HBK в репозиторий не кладётся. Пропустить целиком: `-SkipIngest` / `--skip-ingest`.

Windows: не меняйте ExecutionPolicy машины. Запускайте `.\scripts\install.cmd` (внутри `Bypass` только для этого файла). То же вручную: `powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\install.ps1`.

### Что делает скрипт

1. Проверяет хост-инструменты; при отсутствии `oscript` предлагает установить OneScript через OVM (`tools/ovm/ovm.exe`).
2. Спрашивает провайдера (общий `base_url`/ключ + модель на каждого агента) и пишет `.env` (ключ и абсолютные пути к MCP; Windows-пути в кавычках для dotenvy).
3. Ставит или находит `kbshff` (release → `tools/`), `bsl-indexer`, Python-venv `1c-sntx-sem`; при наличии Node/Java — JAR `bsl-language-server` и Node-мост `tools/bsl-ls-mcp` (иначе пропускает с предупреждением). Долгие загрузки — с progress bar (`curl`).
4. Для профилей (`1c-analyst`, `1c-architect`, `1c-reviewer`, `1c-yaxunit`, `1c-coder`, `1c-vanessa`, `1c-implementer`): `kbshff init`, `config import` (`master_prompt.md` + `skills.dsl` + `rules.md`), `provider set` (своя модель), `skill list`, `check`. Профили — в `.kuibysheff/` корня репозитория.
5. Гоняет `oscript … harness/run.os --dry-run` (офлайн: банк, фикстура CF, без LLM).

Скрипт **не** стартует daemon `bsl-indexer` и **не** поднимает SearXNG / `ibcmd`. Для live-eval демон должен быть запущен в том же `CODE_INDEX_HOME`, что в `.env` (каталог `bsl-indexer`): `bsl-indexer daemon run`. Если в окружении уже задан чужой `CODE_INDEX_HOME`, harness его не перебьёт из `.env`.

### Запуск

```powershell
.\scripts\install.cmd
# флаги: -SkipIngest -NonInteractive -Fresh -ToolsDir D:\tools -PlatformPath "C:\Program Files\1cv8\8.3.xx\bin" -OscriptVersion stable
.\harness\run.cmd -DryRun
.\harness\run.cmd
```

```bash
chmod +x scripts/install.sh
./scripts/install.sh
# --skip-ingest --non-interactive --fresh --tools-dir /opt/kbshff-tools --platform-path /opt/1cv8/bin --oscript-version stable
oscript -encoding=utf-8 harness/run.os --dry-run
# канон оркестратора без обёртки; install.sh уже гоняет это в конце
./harness/run.sh
```

Повторный запуск install продолжит с checkpoint (`.install-state.json`); `-Fresh` / `--fresh` — с нуля.

Тот же стек одним Linux-контейнером с веб-порталом (выбор конфигурации, текст задачи, SearXNG, conf-doc, sntx-sem): [docs/docker.md](docs/docker.md). Пошаговая установка для агента: [docs/docker-agent.md](docs/docker-agent.md).

`run.cmd` / `run.sh` — live-eval gate `cfe-qty-check-01` (нужен ключ из `.env`). Весь банк: `-All` / `--all`. Канон без обёртки: `oscript -encoding=utf-8 harness/run.os`.

Без install: скопируйте `.env.example` → `.env`, задайте ключ и пути, затем:

```text
kbshff config --project-root <DIR> --agent 1c-analyst provider set \
  --base-url "$KBSHFF_PROVIDER_BASE_URL" \
  --model "$KBSHFF_PROVIDER_MODEL_1C_ANALYST" \
  --api-key-env "$KBSHFF_PROVIDER_API_KEY_ENV"
```

## Структура

```text
profiles/1c-analyst|architect|yaxunit|coder|vanessa|implementer|1c-shared
harness/          OneScript eval, bank, CF-фикстура, docs YAxUnit
web/              портал: клиент, оператор, MCP /mcp
scripts/          install, resolve-kbshff, регрессия
tools/bsl-ls-mcp  Node-мост analyze(srcDir) → JAR
docs/howto-pipeline.md
docs/docker.md
docs/docker-agent.md
docs/prerequisites.md
docs/python-dependencies.md
docs/searxng/     опциональные заметки по SearXNG
```

## Контракт агента

CLI `init` / `config import` / `config provider set` / `run` на каждой стадии — см. [CONTRACT.md](https://github.com/gazalievtimur/Agent-Kuibysheff/blob/main/CONTRACT.md) и `kbshff help config`.

Продуктовый конвейер / VS Code (`1c-dev`) остаётся в репозитории агента. Здесь live-eval и сервис артефактов с MCP управления.

## Связанные проекты

Примерные оркестраторы:

- [kuibysheff-aoc](https://github.com/gazalievtimur/kuibysheff-aoc)
- [kuibysheff-swebench](https://github.com/gazalievtimur/kuibysheff-swebench)

MCP-инструменты этого gate:

- [1c-sntx-sem](https://github.com/gybson63/1c-sntx-sem) — справка платформы (`sntx_sem`)
- [code-index-mcp](https://github.com/Regsorm/code-index-mcp) — `bsl-indexer` / `code-index` по CF
- [bsl-language-server](https://github.com/1c-syntax/bsl-language-server) — BSL `analyze` (JAR; Node-мост `tools/bsl-ls-mcp`)
- [1c-conf-doc](https://github.com/gybson63/1c-conf-doc) — опциональный MCP по документации конфигурации
