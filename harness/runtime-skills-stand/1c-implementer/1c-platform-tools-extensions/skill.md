# Расширения: команды и MCP

## Kuibysheff

This skill is a usage guide. Follow `profile.read_skill` text. Companion scripts, if any, are copied into `out/tools/` and run with `home.run` program `python` on a home-relative path. Do not run files from the skill folder.

## Команды расширения

| Задача                          | Command ID                                         |
|---------------------------------|----------------------------------------------------|
| Загрузить расширение из src/cfe | `1c-platform-tools.extensions.loadFromSrc`         |
| Загрузить из objlist.txt        | `1c-platform-tools.extensions.loadFromFilesByList` |
| Загрузить из *.cfe              | `1c-platform-tools.extensions.loadFromCfe`         |
| Выгрузить расширение в src/cfe  | `1c-platform-tools.extensions.dumpToSrc`           |
| Выгрузить в *.cfe               | `1c-platform-tools.extensions.dumpToCfe`           |
| Собрать *.cfe из src/cfe        | `1c-platform-tools.extensions.build`               |
| Разобрать *.cfe в src/cfe       | `1c-platform-tools.extensions.decompile`           |

## MCP (mcp-1c-platform-tools)

Если доступны инструменты MCP, используй их: `extensions_loadFromSrc`, `extensions_dumpToSrc`, `extensions_loadFromFiles`, `extensions_loadFromCfe`, `extensions_dumpToCfe`, `extensions_build`, `extensions_decompileExt` и т.д.

### Параметр projectPath

Обязательный. Корень проекта 1С (каталог с `packagedef`). Если пользователь указал путь — используй его; иначе корень workspace.

## Примеры

- Загрузить расширение из исходников: MCP `extensions_loadFromSrc` или команда `1c-platform-tools.extensions.loadFromSrc` с projectPath.
- Выгрузить в cfe: `extensions_dumpToCfe` (MCP) или `1c-platform-tools.extensions.dumpToCfe` (команда).
