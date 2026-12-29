# code-index MCP contract (1c-coder)

Server in `agent-config.yaml`: `code-index` → `offline_serve.py` with `cf=C:\ЛВИ\УТ`.

## Every call

- Pass `"repo": "cf"`.
- Prefer this MCP over ad-hoc Form.xml / metadata scrapers (`python -c`, `out/scan*`).

## Tools (allowed)

| Tool | Required args | Notes |
|---|---|---|
| `find_symbol` | `name` | Do not repeat the same name; avoid very common names. Next: `read_file` or `get_form_handlers`. |
| `read_file` | `path` | Alias `file_path` ok. Use `line_start`/`line_end` (1-based) when ranging. |
| `get_file_summary` | `path` | Alias `file_path` ok. |
| `get_form_handlers` | `owner_full_name`+`form_name` **or** `path` | Alias `form_path`→`path`. Empty `forms: []` / `error` / `isError` = failure. |
| `get_object_structure` | `full_name` | e.g. `AccumulationRegister.ТоварыНаСкладах`. Null attrs → warning; confirm via grep/read. |
| `list_files` | `path_prefix` or `pattern` | |
| `grep_code` / `grep_body` | named `pattern` or `regex` | Never a positional string. |
| `search_terms` | `query` | When `find_symbol` empty. |

## Forbidden

- `code-index.search`
- `code-index.get_file`
- File search is `local_tools.search_in_files`; `local_tools.search_docs` is the same call. `workspace.skip_dirs` already skips `.code-index`; do not pass `include_dirs` for `.code-index`.

## ConfigPath for skill scripts

Default CF dump for `-ConfigPath`: `C:\ЛВИ\УТ` (same as `cf`). Task home may override via `in/code-index-contract.md` — if present, read once and prefer its values.
