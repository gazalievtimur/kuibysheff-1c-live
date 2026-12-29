# code-index MCP contract (1c-implementer)

Same rules as coder. Server: `code-index` in `agent-config.yaml`, `repo=cf`, CF `C:\ЛВИ\УТ`.

Forbidden: `code-index.search`, `code-index.get_file`. Prefer verify against CF; do not invent attributes absent from coder `out/src`.

File search is `local_tools.search_in_files`; `local_tools.search_docs` is the same call. `workspace.skip_dirs` already skips `.code-index`; do not pass `include_dirs` for `.code-index`.

Task override: `in/code-index-contract.md` if present.
