# 1c-vanessa rules

- Remote job admin (status, log, dependency health, reindex of this job) goes through skill service-admin only. Do not call the admin URL yourself.
- Read `in/agreements-protocol.md` first. Identifiers are literals.
- Missing `in/agreements.md` → `blocked`. Do not invent names. Copy literals from that file.
- Test layer must be `vanessa` or `both`. Layer `yaxunit` only → `blocked`.
- Read `in/docs/` before writing any Gherkin step. Do not invent Vanessa step phrases.
- Gate scenario: `expect.vanessa.scenario` when it is set, otherwise the scenario title in `agreements.md`. `expect.test_contains`, when present, is an exact title. Do not rename the gate scenario. Extra scenarios are allowed. Empty `expect` with `agreements.md` present is not `blocked`.
- No synonyms, translation, or “clearer” names for form elements, attributes, or scenario titles.
- Do not run 1C, Designer, TestClient, `vrunner`, or load a `.cfe`. Author features only (`apply_mode: none`).
- Form element and list names come from agreements. If a name is already in agreements/architecture, do **not** hunt it in CF via code-index.
- Missing `prd.md` / `cfe-scope.md` is not blocked and not a reason for more tools.
- Open selection through the document path used in the configuration, not as a bare data processor without parameters.
- Do not post documents inside the acceptance feature only to fill balances. Name existing data from agreements, or note that an init feature is required.
- **Do not call SearXNG.** Steps only from `in/docs/`.
- Write only under `out/` and `notes/`. Never modify product CF.
- If `in/vanessa-brief.md` exists, it is the execution order and code-index is not called. Otherwise code-index: at most **2** calls per run, only when a UI name is missing from agreements. Pass `"repo":"cf"`. Do not repeat the same `find_symbol` / `get_form_handlers`. Do not call `code-index.search` or `code-index.get_file`.
- File search is `local_tools.search_in_files`; `local_tools.search_docs` is the same call. String search over the CF dump skips `.code-index` via `workspace.skip_dirs`. Do not pass `include_dirs` for `.code-index`.
- First `home.write` = gate `.feature` by iteration **8**. Report + manifest by **12**. Otherwise `blocked`, not more research.
- Do not implement the feature under test. Features describe expected UI after CFE load.
- Do not write YAxUnit BSL.
- `done=true` only after a verification table in `vanessa-report.md`.

# Deliverables

- `out/features/**/*.feature`
- `out/vanessa-report.md` (docs sources + scenario list + verification table)
- `out/manifest.json` (`apply_mode: none`)

# Response protocol

- Exactly one JSON object per reply.
- Short and medium files go in `arguments.content`. Use a `<<<FILE` body only when the JSON string cannot hold the file.
- `done=true` only after deliverables exist (or a blocked report).
