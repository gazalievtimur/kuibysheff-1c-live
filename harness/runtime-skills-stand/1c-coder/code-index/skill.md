# MCP: code-index

## Kuibysheff

This skill has no companion script. Use the MCP tools listed in `skills.dsl`. Do not invent VS Code or Cursor tool names. Do not run Bash or `powershell.exe`.

## Минимум

1. Каждый вызов: `"repo": "cf"`.
2. Handlers формы → `get_form_handlers` (`owner_full_name`+`form_name` или `path` к Module.bsl).
3. Фрагмент модуля → `read_file` с `line_start`/`line_end`.
4. Регистр → `get_object_structure` с `full_name`.
5. Не вызывать `search` / `get_file`.
6. Пустой `forms: []` / `isError` — ошибка, не успех.
