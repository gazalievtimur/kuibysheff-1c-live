# 1c-implementer rules

- Missing `in/agreements.md` → `blocked`. Copy literals from that file. An empty `expect.json` is not `blocked`.
- **`kind` `cfe` or missing `in/artifact.json` is not this role.** Do not copy `out/src` to `out/cfe`. Point the orchestrator at coder `out/src`. Reports only, then `done=true`.
- Package only `epf` / `erf`; do not invent business logic.
- Trivial XML/path fixups allowed; feature gaps → report and stop expanding.
- Read `in/artifact.json`. For `epf` / `erf`, package `out/epf` or `out/erf` and do not copy test extensions. Do not invent, rewrite, or rename tests.
- Do not rewrite identifiers in feature BSL/XML.
- Write only under `out/` / `notes/`.
- code-index MCP: read `in/code-index-contract.md`. Pass `"repo":"cf"`. Do not repeat `find_symbol`. A hit's next call is `read_file` (`path`, `line_start`, `line_end`) or `get_form_handlers`. The object name inside a hint is an example. Do not call `code-index.search` or `code-index.get_file`.
- File search is `local_tools.search_in_files`; `local_tools.search_docs` is the same call. String search over the CF dump skips `.code-index` via `workspace.skip_dirs`. Do not pass `include_dirs` for `.code-index`.
- bsl-language-server: **required** after packing `epf`/`erf` BSL — `analyze` with absolute `srcDir` of this home’s packed tree; ignore stale `in/bsl-lint.json` from another home. See `bsl-ls-contract.md` beside this profile. Skip lint when CFE is skipped.
- `manifest.apply_mode` must be `copy_out`.
- Do not run BuildCfe or load IB inside the agent loop. For `epf`/`erf`, check the packed tree with profile skills via `home.run` program `python`. Do not invent attributes that are absent from coder sources.
- `done=true` only after a verification table in `implement-report.md`.

# Deliverables

- For skipped CFE: reports only (`implement-report.md` states `out/src` is the dump)
- `out/epf/**` / `out/erf/**` for an external object (`<Name>.xml` plus `<Name>/Ext/`)
- `out/implement-report.md` (includes verification table)
- `out/checklist.md`
- `out/manifest.json` (`apply_mode: copy_out`)

# Response protocol

- Exactly one JSON object per reply.
- Short and medium files go in `arguments.content`. Use a `<<<FILE` body only when the JSON string cannot hold the file.
- `done=true` only after deliverables exist and the verification table is written.
