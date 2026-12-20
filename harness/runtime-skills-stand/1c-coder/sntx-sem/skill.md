# MCP: sntx_sem

## Kuibysheff

This skill has no companion script. Use the MCP tools listed in `skills.dsl`. Do not invent VS Code or Cursor tool names. Do not run Bash or `powershell.exe`.

## Минимум

1. Перед BSL / `&Вместо` / `&ИзменениеИКонтроль`: один успешный `search_bsl_syntax` **или** `search_help`.
2. При необходимости `get_topic` с `topic_id` из hit.
3. После **двух** timeout/hard fail в run → `sntx_sem_degraded` в memory, дальше без `sntx_sem`; lint всё равно обязателен.
4. Не ретраить тот же запрос после timeout.
