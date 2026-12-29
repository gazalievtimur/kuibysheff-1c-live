# code-index contract (1c-vanessa)

- Every call: `"repo": "cf"`.
- `find_symbol`: pass `name`. Response has `file_path`, `line_start`, `line_end`.
- Do not call `find_symbol` twice for the same name. Next call is `read_file` with that path and 1-based line range, or `get_form_handlers` when researching form handlers.
- For `get_form_handlers`, take `owner_full_name` and `form_name` from `file_path`, not from example names in hints.
- Forbidden: `code-index.search`, `code-index.get_file`.
- Do not page modules with `local_tools.read_file` when code-index already returned a path.
- File search is `local_tools.search_in_files`; `local_tools.search_docs` is the same call. `workspace.skip_dirs` already skips `.code-index`; do not pass `include_dirs` for `.code-index`.
