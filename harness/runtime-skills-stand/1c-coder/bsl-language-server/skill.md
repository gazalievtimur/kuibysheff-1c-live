# MCP: bsl-language-server

## Kuibysheff

This skill has no companion script. Use the MCP tools listed in `skills.dsl`. Do not invent VS Code or Cursor tool names. Do not run Bash or `powershell.exe`.

The bridge keeps one `java -jar … lsp` process for the stage. `analyze` stays a batch check of a directory.

## Навигация

1. Сначала найти файл через `code-index`.
2. `document_symbols` с абсолютным `path`.
3. `hover` / `definition` / `find_references`: `line` и `character` с 1.
4. Не повторять тот же вызов по той же позиции.

## Lint

1. `analyze` с абсолютным `srcDir` = этот home `out/src` (без `\\?\`).
2. `in/bsl-lint.json` — только если путь внутри этого home и заканчивается на `out/src`.
3. Исправить diagnostics; при необходимости повторить.
