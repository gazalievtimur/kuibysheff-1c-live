# MCP: conf_doc

## Kuibysheff

This skill has no companion script. Use the MCP tools listed in `skills.dsl`. Do not invent VS Code or Cursor tool names. Do not run Bash or `powershell.exe`.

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
