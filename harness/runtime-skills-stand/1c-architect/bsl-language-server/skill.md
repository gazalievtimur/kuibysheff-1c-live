# MCP: bsl-language-server

## Kuibysheff

This skill has no companion script. Use the MCP tools listed in `skills.dsl`. Do not invent VS Code or Cursor tool names. Do not run Bash or `powershell.exe`.

## Минимум

1. Сначала факты языка из `in/agreements.md`.
2. До `out/architecture.md` сверить модуль binding: `document_symbols`, затем `hover` / `definition` по спорному месту.
3. `path` абсолютный, `line` и `character` с 1.
4. Если догадка расходится с ответом LSP, оставить ответ LSP. Решение (точка перехвата, новый элемент, слой приёмки) можно выбрать самому.
