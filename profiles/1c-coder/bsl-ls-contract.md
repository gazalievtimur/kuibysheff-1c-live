# bsl-language-server MCP contract (1c-coder)

Server in `agent-config.yaml`: `bsl-language-server`.

## Required

After writing BSL under `out/src`, call `bsl-language-server.analyze` before `done=true`.

## `srcDir`

- Absolute path of **this task home’s** `out/src`.
- No `\\?\` prefix.
- If `in/bsl-lint.json` exists, use its `srcDir` **only when** it is under this same home and ends with `out/src` or `out\src`. Otherwise ignore (stale copy from another task).

## Tools

| Tool | Use |
|---|---|
| `analyze` | Lint; fix diagnostics; re-analyze if needed |
| `version` | Optional sanity check |

Extension false-positives on base-config metadata (register not in CFE) may be documented in `code-report`; do not skip analyze.
