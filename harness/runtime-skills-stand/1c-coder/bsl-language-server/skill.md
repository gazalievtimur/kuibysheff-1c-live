# MCP: bsl-language-server

## Kuibysheff

This skill has no companion script. Use the MCP tools listed in `skills.dsl`. Do not invent VS Code or Cursor tool names. Do not run Bash or `powershell.exe`.

## Минимум

1. `analyze` с абсолютным `srcDir` = этот home `out/src` (без `\\?\`).
2. `in/bsl-lint.json` — только если путь внутри этого home и заканчивается на `out/src`.
3. Исправить diagnostics; при необходимости повторить.
