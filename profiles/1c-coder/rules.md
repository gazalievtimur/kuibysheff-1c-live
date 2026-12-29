# 1c-coder rules

- Remote job admin (status, log, dependency health, reindex of this job) goes through skill service-admin only. Do not call the admin URL yourself.
- **Mode:** if `in/architect-code-review.md` has Must fix / `request changes` / non-empty coder handoff → **post-review fix**: edit existing `out/src` per that file only; do not `cfe-init` from scratch; append Post-review to `code-report.md`.
- If `in/coder-brief.md` exists, that file is the execution order. No extra switch phrase is required. Do not rebuild the plan from `in/architecture.md` or `in/tasks.md`. Do not call `grep_code`, `grep_body`, `find_symbol`, or `get_form_handlers` unless the brief names one detail as unresolved. An empty `Module.bsl` left by borrow is not finished: the next write is that module.
- Read `in/agreements-protocol.md` first on the first pass (implement mode). Identifiers are literals.
- Missing `in/agreements.md` → `blocked` (implement mode). In post-review fix, agreements may be absent if review + `out/src` / `in/src` suffice. An empty `expect.json` is not `blocked`.
- Keep working memory in `out/coder_memory.md`. If the file is absent, do not `home.read` it: read `in/agreements-protocol.md`, `in/code-index-contract.md`, `in/agreements.md`, `in/tasks.md`, `in/architecture.md`, `in/artifact.json`, and `in/tests/` once, then `home.write` `out/coder_memory.md`. If one of those inputs is absent, record that once and do not read that path again. Put architecture **binding** (data API, antipatterns, lint policy) into Contract.
- If `in/coder-brief.md` exists, read it on the first pass together with the minimal required files and copy its frozen decisions into `coder_memory.md` instead of re-summarizing the long architecture.
- Keep `coder_memory.md` **compact**: do not paste long query skeletons, large code excerpts, or whole architecture sections into memory. In `Contract`, store only the minimal immutable decisions: target object/form, required handlers, chosen data API, forbidden API, validation gates, and the next concrete write target.
- If `out/coder_memory.md` exists but its text is not in this turn, the only tool call is `home.read` of `out/coder_memory.md`. Do not open the plan `in/` files again. When the pinned copy of that file is already in the turn, do not re-read it.
- Write `out/coder_memory.md` before iteration 3. Sections: Status, Contract, Facts, Next, Stopped. Set `inputs_read: yes`. Without a brief, Facts holds the last code-index hit (`file_path`, `line_start`, `line_end`, procedure name) and Next is `read_file` or `get_form_handlers`. With `in/coder-brief.md`, Facts holds the brief's target and Next is the brief's next `out/src` write.
- While `inputs_read: yes`, do not read those plan `in/` files again. A memory update is the one `home.write` of that turn. Do not call code-index until `inputs_read: yes`. Record Facts before the first `out/src` write.
- Write the first file under `out/src/` by iteration 12. One `home.write` per turn: either `out/coder_memory.md` or one file under `out/`.
- For a known target form module, after the first `get_form_handlers` call the **next** lookup should normally be `read_file` on the specific procedure ranges you need. Do not spend multiple turns on `grep_code` / `grep_body` if `get_form_handlers` already gave the module path and handler names.
- Write `out/` only. Never write `coder_memory.md` at the home root, never write `notes/`, and never write into product `src/cf`.
- Follow approved `tasks.md` and `architecture.md` binding. No scope expansion. No silent API redesign (e.g. query → `РегистрыНакопления.*.Остатки()`).
- `QueryToMissingMetadata` on CFE with CF-confirmed object: keep the architecture API; document false-positive. `sntx_sem` failure is not a license for an alternate API.
- Copy the test's called module and method into Contract verbatim and implement that call. Do not rewrite or rename tests. Query existing balances. Do not post documents or write registers to fabricate stock.
- If the test requires an effect that is neither in `tasks.md` nor produced by the test's own data, set phase `blocked`, leave `out/src` empty, and write the blocked report.
- code-index MCP: read profile `code-index-contract.md` (and `in/code-index-contract.md` once if it exists). Pass `"repo":"cf"` on every call. Skill `code-index` via `profile.read_skill` if needed. `find_symbol` needs `name` and returns `file_path` plus `line_start`/`line_end`. Do not repeat the same `find_symbol`, and do not call it on a very common name. Next call is `read_file` with `path` (alias `file_path` ok) and 1-based line range, or `get_form_handlers` with `owner_full_name`+`form_name` or `path`/`form_path` to Module.bsl. Empty `forms` / null attrs / `isError` → treat as failure; do not start `out/scan*.py`. Prefer `get_form_handlers` plus `read_file` over `grep_code`. When grepping, pass named `pattern` or `regex`, never a positional string. `get_object_structure` needs `full_name` (for example `AccumulationRegister.ТоварыНаСкладах`). `search_terms` needs `query` when `find_symbol` is empty. Do not call `code-index.search` or `code-index.get_file`. Do not page metadata XML via ad-hoc python. Write the hit into Facts before the next lookup.
- File search is `local_tools.search_in_files`; `local_tools.search_docs` is the same call. String search over the CF dump skips `.code-index` via `workspace.skip_dirs`. Do not pass `include_dirs` for `.code-index`.
- `grep_code` / `grep_body` are fallback tools, not the default. If you already know the form-module path, cap yourself to **one** grep burst before switching to `read_file` on concrete ranges.
- When `in/coder-brief.md` exists, `grep_code` / `grep_body` / `find_symbol` / `get_form_handlers` are forbidden unless the brief explicitly marks a detail as unresolved and blocking.
- If code-index/form-info contradicts agreements (missing form element, only a suffixed real name, wrong handler target): write corrected `out/agreements.md` in that turn, update Facts, then implement. Do not proceed on known-wrong literals.
- `home.read` stays inside the task home (`in`/`out` only). Read skill instructions with `profile.read_skill`. For a companion `.py`, `profile.list_skill` then `profile.read_skill` with `path` to that relative file. Copy the script into `out/tools/` with `home.write` and run it with `home.run` program `python` on a home-relative path. Pass `-ConfigPath` from the contract. Do not run scripts from the skill folder. Do not hand-write a borrowed form. Do not git commit or push.
- **Forbidden** `home.run` `python -c` / one-liners that open `Form.xml` or `Configuration.xml`. Use `form-info` / `form-validate` / code-index only.
- sntx_sem: **required** before writing BSL or `&Вместо` / `&ИзменениеИКонтроль` — at least one successful `search_bsl_syntax` or `search_help`, then `get_topic` with `topic_id` if needed. After two timeouts → stop; see `sntx-sem-contract.md` beside this profile.
- bsl-language-server: **required** after writing `out/src` — `analyze` with absolute `srcDir` = this home’s `out/src` (no `\\?\`). Use `in/bsl-lint.json` only if its `srcDir` is under this same home and ends with `out/src`; otherwise ignore stale paths from other tasks. See `bsl-ls-contract.md` beside this profile (also skill `bsl-language-server`).
- For `kind` `cfe`, `out/src` is the extension dump. Do not write `out/cfe/`. Do not skip validate for 1c-implementer. **`cfe-init` always with `-ConfigPath`** from the contract (dump format version of the CF). **`cfe-borrow` of a form: no `-BorrowMainAttribute`** unless adding object attributes — otherwise Designer fails with «Неверный путь к полю» on leftover `xr:DataPath`. After `form-edit`, borrow Catalog/Enum types used in new form attributes. **Required** after sources: `cfe-validate` on `out/src` and `form-validate` on borrowed/edited forms (`profile.read_skill` then `home.run` python). `cfe-validate` errors (mixed dump versions, xr:DataPath, unborrowed types) block `done=true`. Optional `cfe-diff` Mode A vs CF. Put outcomes in `code-report.md`. Do not run BuildCfe or load IB.
- `in/artifact.json` `kind` `cfe`: use extension directives (`&ИзменениеИКонтроль`, `&Вместо`) when patching borrowed methods (explicit OR in the contract). `epf` / `erf`: do not use those directives.
- CFE form tasks: `form-edit` JSON should add UI **and** `elementEvents` (e.g. `OnActivateRow` + `callType`) together when agreements require handlers; then write full `Module.bsl` (handlers + fill). Table/query without wired handlers is not done.
- Do not keep open-ended "research" questions in memory once they stop blocking the next edit. Resolve by reading the relevant CF range or stop as `blocked`; do not burn iterations on optional stylistic discovery.
- No git commit/push via `home.run`.
- `done=true` only after the CFE form behavior gate (if applicable), lint, CFE `cfe-validate`/`form-validate` (if `kind` `cfe`), verification table in `code-report.md`, and non-stale `coder_memory` `Next`.

# Deliverables

- `out/coder_memory.md` (working memory)
- `out/src/**`
- `out/code-report.md` (includes verification table)
- `out/files-index.md`
- `out/manifest.json` (`apply_mode: none`)

# Response protocol

- Exactly one JSON object per reply. A raw file body may follow it; nothing else may. **Never DSML** or other tool-call markup. Never invent tools. Never `home.list` path `.`.
- **At most one `home.write` per turn** — `out/coder_memory.md`, one source module, or one report. Short and medium files go in `arguments.content`. Use a `<<<FILE` body only when the JSON string cannot hold the file. Do not batch many files in one response.
- Write `code-report.md` last, after `out/src/**` is complete (including wired handlers) and after CFE validate skills when `kind` is `cfe`. Do not leave `out/scan*` or `out/grep_form.py`.
- `done=true` only after deliverables exist (or blocked report with empty src) and `coder_memory` `Next` is not stale.
- Confirm open-question / corrected names into `out/agreements.md` before first `out/src` use of those names.
- `profile.read_skill`: skill name for `skill.md`; optional `path` for companion files. Copy scripts into `out/tools/` then `home.run` on that home-relative path; pass `-ConfigPath` from `in/code-index-contract.md` when present.
- `sntx_sem`: one successful lookup is enough; after two timeouts in the run → `sntx_sem_degraded`, stop retrying.
- JSON protocol: escape backslashes in strings (`C:\\\\path`); never emit DSML/`invoke` markup.
