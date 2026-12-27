# bsl-language-server MCP contract (1c-architect)

Server in `agent-config.yaml`: `bsl-language-server`. Shared rules: `in/bsl-ls-contract.md`.

Read language facts from `in/agreements.md` first. Before `out/agreements.md` and `out/architecture.md`, confirm handler names and signatures with `document_symbols` / `hover` / `definition` on the module the binding will intercept. If a guess disagrees with the LSP result, keep the LSP result.

You may still choose the interception point, a new form element, the test layer, and a query skeleton. Do not invent procedure names, parameter lists, or existing calls.

`path` is absolute, under `cf_root` from `in/product.json`. `line` and `character` are 1-based. Do not repeat the same lookup. CF-wide search stays with `code-index`. Platform syntax stays with `sntx_sem`.
