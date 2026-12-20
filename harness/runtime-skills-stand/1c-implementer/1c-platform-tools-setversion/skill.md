# Установить версию: команды и MCP

## Kuibysheff

This skill is a usage guide. Follow `profile.read_skill` text. Companion scripts, if any, are copied into `out/tools/` and run with `home.run` program `python` on a home-relative path. Do not run files from the skill folder.

## Команды расширения

| Задача                         | Command ID                                   |
|--------------------------------|----------------------------------------------|
| Установить версию конфигурации | `1c-platform-tools.setVersion.configuration` |

## MCP (mcp-1c-platform-tools)

Если доступны инструменты MCP, используй инструмент для setVersion (имя формируется из command ID).

### Параметр projectPath

Обязательный. Корень проекта 1С (каталог с `packagedef`). Если пользователь указал путь — используй его; иначе корень workspace.

## Примеры

- Вызови MCP-инструмент setVersion с `projectPath` = корень проекта 1С.
- Выполни команду `1c-platform-tools.setVersion.configuration` — откроется выбор версии для текущего проекта.
