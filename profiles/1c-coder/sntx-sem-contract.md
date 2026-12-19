# sntx_sem contract (1c-coder)

## Config

- Env: `SNTX_SEM_API_URL` (default `http://127.0.0.1:8051`)
- Health: `GET {SNTX_SEM_API_URL}/health` (expect `ready:true`, ideally <2s)
- Agent MCP `timeout_ms`: fail-fast (see `agent-config.yaml`); do not rely on 60s+ waits

## Required use

Before writing BSL / extension directives:

1. One `search_bsl_syntax` **or** `search_help`
2. Then `get_topic` with `topic_id` when needed

One successful lookup per topic family is enough.

## Circuit-breaker

After **two** timeouts / hard fails on `sntx_sem` in the same run:

1. Stop calling `search_*` / `get_topic`
2. Set `sntx_sem_degraded` in `out/coder_memory.md`
3. Continue implementation; still run `bsl-language-server.analyze`

Do not retry the same timed-out query.

## Ops note (TASK1)

`POST /search` was observed timing out >90s while `/health` stayed ok (~11s). Fix embedding/search backend before raising MCP timeouts again. Details: `homes/TASK1/out/sntx-sem-remediation.md`.
