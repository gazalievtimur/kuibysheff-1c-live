---
name: code-index
description: MCP code-index — поиск по XML-выгрузке CF (УТ). Используй для handlers формы, структуры регистра, чтения фрагментов Module.bsl. Не сканируй Form.xml через python -c.
---

# MCP: code-index

Сервер подключён в профиле агента (`agent-config.yaml` → `code-index`). Это **не** Cursor MCP и не VS Code Platform Tools.

Полный контракт: `code-index-contract.md` рядом с профилем `1c-coder` (и опционально `in/code-index-contract.md` задачи).

## Минимум

1. Каждый вызов: `"repo": "cf"`.
2. Handlers формы → `get_form_handlers` (`owner_full_name`+`form_name` или `path` к Module.bsl).
3. Фрагмент модуля → `read_file` с `line_start`/`line_end`.
4. Регистр → `get_object_structure` с `full_name`.
5. Не вызывать `search` / `get_file`.
6. Пустой `forms: []` / `isError` — ошибка, не успех.

## Запуск из профиля

Скрипта нет — только MCP-инструменты `code-index.*`.
