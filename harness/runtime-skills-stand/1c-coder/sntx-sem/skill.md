---
name: sntx-sem
description: MCP sntx_sem — семантическая справка языка/платформы 1С. Обязателен перед написанием BSL и директив расширения.
---

# MCP: sntx_sem

Сервер подключён в профиле (`agent-config.yaml` → `sntx_sem`). Контракт: `sntx-sem-contract.md` рядом с профилем.

## Минимум

1. Перед BSL / `&Вместо` / `&ИзменениеИКонтроль`: один успешный `search_bsl_syntax` **или** `search_help`.
2. При необходимости `get_topic` с `topic_id` из hit.
3. После **двух** timeout/hard fail в run → `sntx_sem_degraded` в memory, дальше без `sntx_sem`; lint всё равно обязателен.
4. Не ретраить тот же запрос после timeout.

## Запуск из профиля

Скрипта нет — только MCP-инструменты `sntx_sem.*`.
