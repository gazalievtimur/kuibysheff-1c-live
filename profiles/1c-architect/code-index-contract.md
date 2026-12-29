# code-index MCP contract (1c-architect)

Server in `agent-config.yaml`: `code-index` → `offline_serve.py` with `cf=C:\ЛВИ\УТ`.

## Every call

- Pass `"repo": "cf"`.
- Prefer this MCP over ad-hoc Form.xml / metadata scrapers.

## Tools (allowed)

| Tool | Required args | Notes |
|---|---|---|
| `find_symbol` | `name` | Do not repeat the same name. |
| `read_file` | `path` | Alias `file_path` ok. Use `line_start`/`line_end` when ranging. |
| `get_file_summary` | `path` | |
| `get_form_handlers` | `owner_full_name`+`form_name` **or** `path` | Empty `forms: []` / `isError` = failure. |
| `get_object_structure` | `full_name` | e.g. `AccumulationRegister.ТоварыНаСкладах`. |
| `list_files` | `path_prefix` or `pattern` | |
| `grep_code` / `grep_body` | named `pattern` or `regex` | Sample query patterns in CF. |
| `search_terms` | `query` | When `find_symbol` empty. |

## Forbidden

- `code-index.search`
- `code-index.get_file`
- File search is `local_tools.search_in_files`; `local_tools.search_docs` is the same call. `workspace.skip_dirs` already skips `.code-index`; do not pass `include_dirs` for `.code-index`.

## ConfigPath

Default CF dump: `C:\ЛВИ\УТ`. Task home may override via `in/code-index-contract.md`.
