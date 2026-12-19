# sntx_sem contract (1c-architect)

## Config

- Env: `SNTX_SEM_API_URL` (default `http://127.0.0.1:8051`)
- Agent MCP `timeout_ms`: fail-fast (see `agent-config.yaml`)

## Use

Optional. At most 1–2 successful lookups to confirm syntax of the **already chosen** pattern (query text, directive, wait handler). Do not use sntx_sem to shop for an alternate API after standards already decided.

## Circuit-breaker

After **two** timeouts / hard fails:

1. Stop calling `search_*` / `get_topic`
2. Continue from `standards.md` + CF samples
3. Note degradation briefly in architecture if it affected certainty

Do not retry the same timed-out query.
