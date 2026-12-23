# Конфигурации запуска: команды расширения

## Kuibysheff

This skill is a usage guide. Follow `profile.read_skill` text. Companion scripts, if any, are copied into `out/tools/` and run with `home.run` program `python` on a home-relative path. Do not run files from the skill folder.

## Когда вызывать

| Запрос пользователя (примеры)              | Действие                          |
|--------------------------------------------|-----------------------------------|
| Открой env.json, настройки проекта         | `1c-platform-tools.config.env.edit` |
| Открой launch.json, конфигурации запуска   | `1c-platform-tools.launch.editConfigurations` |

## Команды расширения

| Задача              | Command ID                                    |
|---------------------|-----------------------------------------------|
| Открыть env.json    | `1c-platform-tools.config.env.edit`           |
| Открыть launch.json | `1c-platform-tools.launch.editConfigurations` |

## Примеры

- Выполни команду `1c-platform-tools.config.env.edit` — откроется env.json текущего проекта.
- Выполни `1c-platform-tools.launch.editConfigurations` — откроется launch.json или редактор конфигураций запуска.
