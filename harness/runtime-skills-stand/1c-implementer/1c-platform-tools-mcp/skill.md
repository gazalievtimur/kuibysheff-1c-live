# MCP в профиле 1c-implementer (Kuibysheff)

## Kuibysheff

This skill has no companion script. Use the MCP tools listed in `skills.dsl`. Do not invent VS Code or Cursor tool names. Do not run Bash or `powershell.exe`.

## Что реально подключено (`agent-config.yaml`)

| Server | Зачем |
|---|---|
| `code-index` | Проверка имён/фрагментов CF (`repo=cf`) |
| `sntx_sem` | Справка платформы при неясной упаковке |
| `bsl-language-server` | Lint после упаковки BSL |

Контракты рядом с профилем: `code-index-contract.md`, `bsl-ls-contract.md`. Для sntx — правила в `skills.dsl` / coder `sntx-sem-contract.md` (circuit-break после 2 timeout).

## Чего нет

Сервер **`mcp-1c-platform-tools`** (VS Code / Cursor Platform Tools) **не** объявлен в `agent-config.yaml` этого агента. Не вызывай `configuration_loadFromSrc`, `run_designer`, `deps_install`, `extensions_dumpToCfe` и т.п. как MCP — инструментов не будет.

## Как делать load/dump/build/run в этом харнессе

Используй **profile skills со скриптами** через `home.run` program `python` (абсолютный путь из skill.md):

| Задача | Skill / скрипт |
|---|---|
| Создать/обновить ИБ, dt, enterprise | `db-create`, `db-update`, `db-run`, `db-dump-*`, `db-load-*` |
| Собрать/проверить CFE дерево | `cfe-validate`, `cfe-diff`, `form-validate` |
| EPF/ERF | `epf-build`, `epf-validate`, `erf-build`, `erf-validate` |

`projectPath` / env.json из IDE-скиллов здесь не применяются, пока не подключён отдельный MCP.
