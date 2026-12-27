# MCP: bsl-language-server

## Kuibysheff

This skill has no companion script. Use the MCP tools listed in `skills.dsl`. Do not invent VS Code or Cursor tool names. Do not run Bash or `powershell.exe`.

## Навигация

`document_symbols`, `hover`, `definition`, `find_references` — по уже найденному файлу. `line` и `character` с 1.

## Lint

1. После записи тестов вызвать `analyze` с абсолютным `srcDir` из `in/bsl-lint.json`.
2. Исправить diagnostics; при необходимости повторить.
