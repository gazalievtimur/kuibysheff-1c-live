# Конвейер стенда Kuibysheff (CFE / Vanessa)

Обязательная цепочка для задач вроде TASK1* (УТ CFE + UI-приёмка):

```text
analyst → architect (design) → coder → vanessa (feature)
       → architect (code-review) → [если Must fix] coder (post-review)
       → оркестратор: LoadConfigFromFiles/DumpCfg → Vanessa re-verify
```

Без шага **architect code-review** цикл **не считается завершённым**, даже если первая Vanessa уже зелёная.

## Роли

| Шаг | Агент / кто | Триггер / вход | Выход |
|-----|-------------|----------------|-------|
| Design | `1c-architect` | план analyst | `architecture.md` binding |
| Implement | `1c-coder` | binding + tasks | `out/src/**` |
| UI feature | `1c-vanessa` / оркестратор | agreements + steps | `.feature` |
| Accept | оркестратор | `Run-Vanessa.ps1` | `bdd=0` |
| **Code-review** | `1c-architect` | `in/review-brief.md` + код + binding | `out/architect-code-review.md` |
| **Fix** | `1c-coder` | `in/architect-code-review.md` + Must | правки `out/src` |
| Re-verify | оркестратор | после Must | reload CFE + Vanessa |

Лимит циклов review→fix→reverify: **2**. При незакрытых Must после 2 — эскалация оператору.

## Оркестратор (Cursor / человек с `kbshff run`)

После **зелёной** Vanessa (или после coder, если Vanessa ещё не гонялась, но `out/src` готов — предпочтительно **после** первой Vanessa):

1. Подготовить `homes/<TASK>/in/`:
   - `review-brief.md` — из шаблона `protected/agents/1c-architect/review-brief.template.md` (подставить пути/имя CFE).
   - `architecture.md` — актуальный binding.
   - Код на ревью: скопировать ключевой `Module.bsl` в `in/Module.bsl` и/или указать путь в brief; при необходимости `code-report.md`, `vanessa-run-description.md`.
2. `kbshff run --agent 1c-architect --home homes/<TASK> --prompt "Code-review mode: follow in/review-brief.md"`.
3. Прочитать `out/architect-code-review.md`:
   - **approve** и пустой Must → записать в `orchestrator-report.md`, **конец**.
   - **request changes** / Must непустой → шаг 4.
4. Положить `architect-code-review.md` в `in/`, убедиться что `out/src` на месте, `kbshff run --agent 1c-coder` с Goal «post-review fix».
5. LoadConfigFromFiles + UpdateDBCfg + DumpCfg расширения; `Run-Vanessa.ps1` (лог `vanessa-run-after-review*.out.txt`).
6. При fail Vanessa — чинить feature/код по правилам стенда; при новых Must — ещё один review-цикл (счётчик ≤ 2). Перед правкой снять сводку ошибок журнала расширением `КБ_ДиагностикаЖурнала` (см. ниже) и положить JSON рядом с логом прогона.

Агент `1c-implementer` **не** запускать: бинарь `.cfe` / `.epf` / `.erf` собирает оркестратор из `coder/out/src`.

## Журнал регистрации

На стендовой базе при настройке среды должно быть загружено расширение [`harness/cfe/КБ_ДиагностикаЖурнала`](../harness/cfe/КБ_ДиагностикаЖурнала). Пользователь запуска имеет право на журнал регистрации. Требование и команда загрузки — [prerequisites.md](prerequisites.md). Контракт вызова — [README расширения](../harness/cfe/КБ_ДиагностикаЖурнала/README.md).

Оркестратор вызывает сводку после сбоя Vanessa, загрузки или фона:

```text
/C "КБ_Журнал;<файл-запроса.json>;<файл-сводки.json>"
```

Токена `КБ_Журнал` в обычном сеансе и в прогоне Vanessa нет, поэтому приёмка не перехватывается.

## Профили

- Architect: режим по наличию `in/review-brief.md` (`master_prompt` / `rules`).
- Coder: режим по наличию `in/architect-code-review.md` с Must (`master_prompt` / `rules`).

## Артефакты

| Файл | Кто |
|------|-----|
| `out/architect-code-review.md` | architect (review) |
| `out/code-report.md` § Post-review | coder (fix) |
| `out/orchestrator-report.md` | оркестратор (вкл. review → reverify) |
| `logs/vanessa-run-after-review*.out.txt` | оркестратор |
