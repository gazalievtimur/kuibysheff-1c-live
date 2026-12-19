# 1c-implementer

**Deprecated.** Стадия не входит в конвейер: dump пишет кодер в `out/src`, бинарь собирает [`СборкаАртефакта.os`](../../harness/oscript/Модули/СборкаАртефакта.os) для `cfe` / `epf` / `erf`. Профиль оставлен для совместимости старых прогонов.

## Зависимости

- [`code-index`](https://github.com/Regsorm/code-index-mcp) / [`sntx_sem`](https://github.com/gybson63/1c-sntx-sem) по необходимости
- MCP [`bsl-language-server`](https://github.com/1c-syntax/bsl-language-server) (`analyze` по упакованному `out/cfe`)
