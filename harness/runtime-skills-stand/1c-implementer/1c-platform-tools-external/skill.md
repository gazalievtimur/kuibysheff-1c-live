# Внешние обработки и отчёты: команды и MCP

## Kuibysheff

This skill is a usage guide. Follow `profile.read_skill` text. Companion scripts, if any, are copied into `out/tools/` and run with `home.run` program `python` on a home-relative path. Do not run files from the skill folder.

## Команды расширения

| Задача                      | Command ID                                       |
|-----------------------------|--------------------------------------------------|
| Собрать внешнюю обработку   | `1c-platform-tools.externalProcessors.build`     |
| Разобрать внешнюю обработку | `1c-platform-tools.externalProcessors.decompile` |
| Собрать внешний отчёт       | `1c-platform-tools.externalReports.build`        |
| Разобрать внешний отчёт     | `1c-platform-tools.externalReports.decompile`    |
| Удалить кэш                 | `1c-platform-tools.externalFiles.clearCache`     |

## MCP (mcp-1c-platform-tools)

Если доступны инструменты MCP, используй их: `externalProcs_build`, `externalProcs_decompile`, `externalReports_build`, `externalReports_decompile`, `externalFiles_clearCache` и т.д.

### Параметр projectPath

Обязательный. Корень проекта 1С (каталог с `packagedef`). Если пользователь указал путь — используй его; иначе корень workspace.

## Примеры

- Собрать обработку: MCP `externalProcs_build` или команда `1c-platform-tools.externalProcessors.build` с projectPath корня проекта.
- Разобрать отчёт в исходники: `externalReports_decompile` (MCP) или `1c-platform-tools.externalReports.decompile` (команда).
