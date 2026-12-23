# Vanessa brief: остатки по складам в подборе

Execution order for the Vanessa stage of this task. `in/vanessa-goal.md` keeps the exact scenario title; this file says what to write and what not to open. Do not search the configuration.

## Gate (exact title)

`Таблица остатков по складам обновляется по текущему выбранному товару`

## Literals from agreements (copy as-is)

- object: `ПодборТоваровВДокументПродажи`
- form: `Форма`
- table: `ОстаткиТоваров`
- register context: `ТоварыНаСкладах`
- test_layer: `vanessa`

## What to write

1. By iteration **8**: one gate `.feature` under `out/features/` (`#language: ru`, exact scenario title above).
2. Steps only from `in/docs/standard-steps.md`.
3. Open selection via the document path already named in agreements/architecture — do **not** grep CF for `ОткрытьПодбор`.
4. Assert `ОстаткиТоваров` updates on row activation; do not invent new form elements.
5. By iteration **12**: `vanessa-report.md` (verification table) + `manifest.json` (`apply_mode: none`).

## Do not

- Call searxng / web search
- Call code-index more than twice (and only if a UI name is missing from agreements)
- Block or loop because `prd.md` / `cfe-scope.md` are absent
- Reuse or invent balances by posting documents in the feature
