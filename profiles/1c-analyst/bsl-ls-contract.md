# bsl-language-server MCP contract (1c-analyst)

Server in `agent-config.yaml`: `bsl-language-server`. Shared rules: `in/bsl-ls-contract.md`.

After `form-info` (and `meta-info` when the task reads register data), open the form or object module and call `document_symbols`. Then `hover` or `definition` on each handler or procedure that goes into `agreements.md`. Copy names and signatures from the tool result. Do not invent a handler, export flag, or parameter list.

`path` is the absolute module path under `cf_root` from `in/product.json`. `line` and `character` are 1-based.

Do not call `sntx_sem`. Do not write BSL. Do not repeat the same `definition` / `hover` on the same position. Search across the CF stays with `code-index` / `conf_doc`.
