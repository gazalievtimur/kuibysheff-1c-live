---
name: bsl-language-server
description: MCP bsl-language-server — lint BSL после записи out/src. Обязателен перед done=true.
---

# MCP: bsl-language-server

Сервер подключён в профиле (`agent-config.yaml` → `bsl-language-server`). Контракт: `bsl-ls-contract.md` рядом с профилем.

## Минимум

1. `analyze` с абсолютным `srcDir` = этот home `out/src` (без `\\?\`).
2. `in/bsl-lint.json` — только если путь внутри этого home и заканчивается на `out/src`.
3. Исправить diagnostics; при необходимости повторить.

## Запуск из профиля

Скрипта нет — только MCP `bsl-language-server.analyze` / `version`.
