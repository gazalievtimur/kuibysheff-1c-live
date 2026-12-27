# 1c-analyst

Стадия 1 конвейера 1c-live: бриф + исследование CF → зафиксированный `out/agreements.md` + план на утверждение. Опциональный веб-поиск через SearXNG.

Идентификаторы из `in/agreements.json` — литералы (см. [`../1c-shared/agreements-protocol.md`](../1c-shared/agreements-protocol.md)).

## Зависимости

- MCP [`1c-conf-doc`](https://github.com/gybson63/1c-conf-doc) — объекты, формы и регистры прикладной конфигурации
- [`code-index`](https://github.com/Regsorm/code-index-mcp) / `bsl-indexer` на продуктовую CF
- MCP [`bsl-language-server`](https://github.com/1c-syntax/bsl-language-server): живой LSP (`document_symbols`, `hover`, `definition`) по уже найденному модулю
- SearXNG MCP по `mcp.searxngUrl` (по умолчанию `http://127.0.0.1:3000/mcp`)

Справка языка `sntx_sem` этой стадии не подключается. Сигнатуры обработчиков аналитик снимает через BSL LS до архитектора.

Оркестратор предупреждает и продолжает, если SearXNG недоступен, если не указан `-RequireSearx`.
