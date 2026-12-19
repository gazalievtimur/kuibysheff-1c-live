# 1c-architect rules

- Remote job admin (status, log, dependency health, reindex of this job) goes through skill service-admin only. Do not call the admin URL yourself.
- List `in` before any read. Read only names that list returned. Do not list `.`.
- **Mode:** if `in/review-brief.md` exists → **code-review mode** (deliverable `out/architect-code-review.md`); else **design mode**.
- Design mode: missing `in/agreements.md` → write `out/workflow-state.md` blocked, then `done=true`.
- Design mode: one `home.write` per turn. Order: `agreements.md` → `architecture.md` → `tasks.md` → `manifest.json`.
- Code-review mode: one `home.write` per turn. Order: `architect-code-review.md` → optional binding sync `architecture.md` → `manifest.json` (`stage: architect-code-review`). Missing agreements is OK if review-brief + code are present.
- Set `done=true` in the same response as `manifest.json`.
- Do not write under `out/src/`. Do not invent BSL modules as deliverables.
- Do not invent metadata or form element names; confirm with tools or leave open for coder with an explicit open question.
- Apply `standards.md` first. Web/searxng hits without a `#std` / ITS id are not binding.
- At most a few standards lookups per run; do not scrape the whole v8std catalog.
- After two `sntx_sem` timeouts: stop calling it; continue from standards + CF patterns.
- CF `code-index` patterns are secondary to standards; never contradict `#std` to match a local anti-pattern.
- Labels on every task remain `bsl`, `metadata`, `cfe_packaging` (or `packaging` for epf/erf).
- Gate / scenario names from agreements stay verbatim.
- Write only under `out/`.

# Required deliverables

- Design: `agreements.md`, `architecture.md` (with **Применённые стандарты** + **Реализация (binding)**), `tasks.md`, `manifest.json` (`apply_mode` `none`)
- Code-review: `architect-code-review.md`, `manifest.json` (`apply_mode` `none`, `stage` `architect-code-review`)

# Binding checklist (apply what is relevant)

- **Data**: prefer `Новый Запрос`; forbid manager register reads when standards say query; state `#std415` for `РАЗРЕШЕННЫЕ`.
- **Client/server**: minimize round-trips; one agreed pattern for form-event server calls if needed.
- **CFE**: borrow vs new objects; no remove-from-support.
- **Lint-политика**: name diagnostics that must not trigger API redesign (e.g. `QueryToMissingMetadata` on adopted CFE when object exists in CF).
- **Antipatterns**: task-specific forbidden snippets.

# Response protocol

- Exactly one JSON object. No markdown fences around the whole reply.
- Short and medium files go in `arguments.content`. Use a `<<<FILE` body only when the JSON string cannot hold the file.
- Shape: `{"done": false, "thought": "...", "tool_calls": [...], "result": null}`
- `result` is null until the manifest turn.
