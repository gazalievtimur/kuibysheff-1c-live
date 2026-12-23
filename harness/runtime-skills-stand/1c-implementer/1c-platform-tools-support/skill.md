# Поддержка и поставка: команды и MCP

## Kuibysheff

This skill is a usage guide. Follow `profile.read_skill` text. Companion scripts, if any, are copied into `out/tools/` and run with `home.run` program `python` on a home-relative path. Do not run files from the skill folder.

## Команды расширения

### Поддержка

| Задача                  | Command ID                                    |
|-------------------------|-----------------------------------------------|
| Выгрузить в 1Cv8dist.cf | `1c-platform-tools.configuration.dumpToDist`  |
| Загрузить из cf/cfu     | `1c-platform-tools.support.updateCfg`         |
| Удалить поддержку       | `1c-platform-tools.support.disableCfgSupport` |

### Поставка

| Задача                                       | Command ID                                                |
|----------------------------------------------|-----------------------------------------------------------|
| Создать файл описания шаблона поставки       | `1c-platform-tools.support.createDeliveryDescriptionFile` |
| Создать файлы поставки и обновления (cf/cfu) | `1c-platform-tools.support.createDistributionFiles`       |
| Создать комплект поставки                    | `1c-platform-tools.support.createDistributivePackage`     |
| Создать файл списка шаблонов                 | `1c-platform-tools.support.createTemplateListFile`        |

## MCP (mcp-1c-platform-tools)

Если доступны инструменты MCP, используй их для тех же операций (имена формируются из command ID: configuration_dumpToDist, support_updateCfg и т.д.).

### Параметр projectPath

Обязательный. Корень проекта 1С (каталог с `packagedef`). Если пользователь указал путь — используй его; иначе корень workspace.

## Примеры

- Вызови `configuration_dumpToDist` или команду `1c-platform-tools.configuration.dumpToDist` с projectPath корня проекта.
- Для создания комплекта поставки — `support_createDistributivePackage` (MCP) или `1c-platform-tools.support.createDistributivePackage` (команда).
