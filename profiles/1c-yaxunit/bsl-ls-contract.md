# bsl-language-server MCP contract (1c-yaxunit)

Server in `agent-config.yaml`: `bsl-language-server`.

## Required

After writing BSL under `out/`, call `bsl-language-server.analyze` before `done=true`.

## `srcDir`

- Absolute path of **this task home’s** tree from `in/bsl-lint.json`.
- No `\\?\` prefix.
- Ignore a stale `srcDir` from another task.

## Tools

| Tool | Use |
|---|---|
| `analyze` | Lint; fix diagnostics; re-analyze if needed |
| `version` | Optional sanity check |
| `document_symbols` | Procedures of an already found module |
| `hover` | Signature at a 1-based line/character |
| `definition` | Definition at a 1-based line/character |
| `find_references` | References at a 1-based line/character |

Use LSP after the file is already known. Do not skip analyze.
