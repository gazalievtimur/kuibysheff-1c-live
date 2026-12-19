---
name: conf-doc
description: MCP conf_doc — карточки объектов конфигурации УТ. Используй для подтверждения имён объектов и форм до agreements.md. Не выдумывай метаданные.
---

# MCP: conf_doc

Сервер подключён в профиле analyst (`agent-config.yaml` → `conf_doc`, API `:8050`, configuration `УправлениеТорговлей`).

Это основной способ подтвердить объект/форму. Skill `1cconfinfo` — справочник по структуре XML, **не** замена conf_doc.

## Инструменты

| Tool | Когда |
|---|---|
| `conf_doc_list_objects` | `q` = подстрока имени из Goal; опционально `object_type` |
| `conf_doc_get_object` | `object_type` + `name` **скопированы** из list |
| `conf_doc_search` | один раз, если list пуст |
| `conf_doc_get_object_chunk` / `conf_doc_query` | при необходимости дочитать карточку |

## Правила

1. Имена в agreements — character-for-character из ответа conf_doc.
2. После `out/agreements.md` не повторять `list_objects` / `search` / `find_symbol`.
3. conf_doc **не** даёт измерения регистра и дерево элементов формы — для полей регистра/формы: `meta-info` / `form-info` (скрипты профиля) или один `code-index.find_symbol` если форма неизвестна.
4. Не вызывать `code-index.search` / `code-index.get_file`.

## Запуск из профиля

Скрипта нет — только MCP `conf_doc.*`.
