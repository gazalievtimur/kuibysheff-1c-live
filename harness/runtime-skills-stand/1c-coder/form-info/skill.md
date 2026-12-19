---
name: form-info
description: Анализ структуры управляемой формы 1С (Form.xml) — элементы, реквизиты, команды, события. Используй для понимания формы — при написании модуля формы, анализе обработчиков и элементов
argument-hint: <FormPath>
allowed-tools:
  - Bash
  - Read
  - Glob
---

# /form-info — Компактная сводка формы

Читает Form.xml и выводит дерево элементов, реквизиты с типами, команды, события. Заменяет чтение тысяч строк XML.

**Обязателен** вместо `home.run` `python -c` / самописных парсеров Form.xml. После `form-edit` вызови один раз с `-Expand` на новую таблицу или группу, чтобы подтвердить элементы и Events.

## Команда

```powershell
powershell.exe -NoProfile -File scripts/form-info.ps1 -FormPath "<путь к Form.xml>"
```

## Параметры

| Параметр | Обязательный | Описание |
|----------|:------------:|----------|
| FormPath | да | Путь к файлу Form.xml |
| Expand   | нет | Раскрыть свёрнутую секцию по имени или title, `*` — все |
| Limit    | нет | Макс. строк (по умолчанию 150) |
| Offset   | нет | Пропустить N строк (пагинация) |

Вывод самодокументирован. `[Group:AH]`/`[Group:AV]` = AlwaysHorizontal/AlwaysVertical.

## Запуск из профиля

Скрипт лежит в runtime skills агента. Запускай его через home.run, program python.
Файл: `C:\Agents Kbshff\1C\.kuibysheff\runtime\skills\1c-coder\form-info\scripts\form-info.py`
Аргументы бери из этого скила. Результат пиши только под out/ дома задачи.
