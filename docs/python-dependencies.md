# Python-зависимости (native / Ubuntu stand)

Сводка по факту прогона `cfe-podbor-ostatki-ut-01` (2026-12-13): что реально нужно Python’у на хосте, без Docker.

## Интерпретатор

| Назначение | Рекомендуемый путь / env | Зачем |
| --- | --- | --- |
| MCP `sntx_sem` + skill-скрипты `home.run` | `SNTX_SEM_PYTHON` → `…/sntx-venv/bin/python` | один venv с `lxml` и MCP |
| Явный override для sandbox | `KBSHFF_HOME_RUN_PYTHON` (тот же venv) | харнес пишет `programs.python` / `python3` в `agent-config` |
| Запасной | `CODE_INDEX_PYTHON` | fallback в `КонвейерКонфиг.os` |

**Важно:** системный `/usr/bin/python3` без `lxml` ломает `cfe-validate` / `form-validate` / `cfe-borrow` / `form-edit` в песочнице. Корень venv должен попасть в `runtime_read_roots` (иначе sandbox не читает site-packages).

Минимум: **Python ≥ 3.11** (требование `sntx-sem`). На стенде: 3.14.x в `sntx-venv`.

Установка venv: `harness/notes/_install_sntx_venv.sh`, pin MCP: `harness/notes/_pin_sntx_mcp.sh`, доустановка lxml: `harness/notes/_install_lxml_for_coder.sh`.

Инструмент установки пакетов на стенде: **`uv`** (`uv venv`, `uv pip install`).

## A. Skill-скрипты (`home.run`, `runtime-skills-stand`)

Единственная **внешняя** зависимость скриптов:

| Пакет | Где используется |
| --- | --- |
| **`lxml`** (≥5.0) | `cfe-validate`, `form-validate`, `cfe-borrow`, `form-edit`, `form-info`, `cf-validate`, `cf-edit`, `cf-info`, `cfe-diff`, `meta-info` (analyst/architect/coder/implementer) |

Остальное в скриллах — stdlib: `argparse`, `json`, `os`, `re`, `sys`, `uuid`, `subprocess`, `xml.etree`, `collections`, `html`, `shutil`, `tempfile`, `glob`, `io`, `random`.

Без `lxml` в интерпретаторе `home.run` кодер уходит в спираль «pip not available / module not found».

## B. MCP `1c-sntx-sem` (`pip install -e` из `pyproject.toml`)

Источник: clone `1c-sntx-sem`, editable install в `sntx-venv`.

| Пакет | Роль |
| --- | --- |
| `pyyaml` | конфиг |
| `click` | CLI |
| `lancedb`, `pylance`, `pyarrow`, `numpy` | индекс / векторы |
| `rank-bm25` | поиск |
| `beautifulsoup4`, **`lxml`** | разбор справки |
| `fastapi`, `uvicorn` | HTTP API |
| `httpx` | HTTP-клиент |
| `mcp` | MCP SDK |
| `fastmcp` | FastMCP server |

**Стендовый pin (обязателен):** `mcp>=1.0,<2` — `mcp` 2.x ломает stdio MCP (`EOF` / несовместимый FastMCP). Скрипт: `_pin_sntx_mcp.sh`.

Опционально (embeddings): `sentence-transformers`. Dev: `mypy`, `pytest`, `ruff`, … — для live-конвейера не нужны.

## C. Портал (`web/`)

Из `web/requirements.txt`:

| Пакет | Зачем |
| --- | --- |
| `fastapi`, `uvicorn` | HTTP портала |
| `jinja2` | страницы |
| `python-multipart` | загрузка zip конфигурации |
| `httpx` | проверки провайдера и эмбеддингов |
| `mcp` `>=1.8,<2` | MCP управления, Streamable HTTP `/mcp` |

Тот же запрет, что у `sntx-sem`: **`mcp` 2.x не ставить**. Портал импортирует `mcp.server.fastmcp` в своём venv (`/opt/web-venv` в образе) и не берёт пакеты из `sntx-venv`. `SNTX_SEM_PYTHON` для агентов по-прежнему должен указывать на venv с `lxml` и `mcp<2`.

## D. Переменные окружения (кратко)

```text
SNTX_SEM_PYTHON=…/sntx-venv/bin/python
KBSHFF_HOME_RUN_PYTHON=…/sntx-venv/bin/python   # предпочтительно = SNTX_SEM_PYTHON
SNTX_SEM_CONFIG=…/1c-sntx-sem/config.yaml
CODE_INDEX_PYTHON=…                             # опционально
```

Проверка:

```bash
"$SNTX_SEM_PYTHON" -c "from mcp.server.fastmcp import FastMCP; import sntx_sem.mcp_server; import lxml; print('ok', lxml.__version__)"
```

## E. Что не является Python-зависимостью конвейера

- `kbshff` / `bsl-indexer` — бинарники
- OneScript / `oscript` — оркестратор
- Node + JAR `bsl-language-server` — отдельный MCP (не pip)
- Vanessa Automation / vrunner — OneScript/платформа, не Python
