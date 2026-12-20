# Информационные базы: команды расширения

## Kuibysheff

This skill is a usage guide. Follow `profile.read_skill` text. Companion scripts, if any, are copied into `out/tools/` and run with `home.run` program `python` on a home-relative path. Do not run files from the skill folder.

## Когда вызывать

| Запрос пользователя (примеры)              | Действие                         |
|--------------------------------------------|----------------------------------|
| Создать пустую базу, новую ИБ              | `1c-platform-tools.infobase.createEmpty` |
| Обновить ИБ, обновить конфигурацию в базе  | `1c-platform-tools.infobase.updateInfobase` |
| Выгрузить в dt, загрузить из dt            | `1c-platform-tools.infobase.dumpToDt` / `1c-platform-tools.infobase.loadFromDt` |
| Запретить внешние ресурсы                  | `1c-platform-tools.infobase.blockExternalResources` |

## Команды

| Задача                                | Command ID                                          |
|---------------------------------------|-----------------------------------------------------|
| Создать пустую ИБ                     | `1c-platform-tools.infobase.createEmpty`            |
| Обновить ИБ                           | `1c-platform-tools.infobase.updateInfobase`         |
| Постобработка обновления              | `1c-platform-tools.infobase.updateDatabase`         |
| Запретить работу с внешними ресурсами | `1c-platform-tools.infobase.blockExternalResources` |
| Инициализировать данные               | `1c-platform-tools.infobase.initialize`             |
| Выгрузить в dt                        | `1c-platform-tools.infobase.dumpToDt`               |
| Загрузить из dt                       | `1c-platform-tools.infobase.loadFromDt`             |

## Примеры

- Выполни `1c-platform-tools.infobase.createEmpty` — создание пустой ИБ (параметры из env.json).
- Выполни `1c-platform-tools.infobase.updateInfobase` для обновления конфигурации в базе текущего проекта.
