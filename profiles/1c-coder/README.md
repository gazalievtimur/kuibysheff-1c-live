# 1c-coder

Исходники `out/src`: для CFE это dump расширения (`cfe-init` / borrow / модули). Бинарь `.cfe` собирает оркестратор, не этот агент.

## Зависимости

- MCP справки платформы ([`sntx_sem`](https://github.com/gybson63/1c-sntx-sem))
- [`code-index`](https://github.com/Regsorm/code-index-mcp) по продуктовой CF
- MCP [`bsl-language-server`](https://github.com/1c-syntax/bsl-language-server) (LSP `document_symbols` / `hover` / `definition` и обязательный `analyze` по `out/src`)
