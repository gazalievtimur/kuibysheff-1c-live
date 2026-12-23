# Конвейер стенда Kuibysheff (CFE / Vanessa)

Обязательная цепочка для задач вроде TASK1* (УТ CFE + UI-приёмка):

```text
analyst → architect (design) → coder
       → vanessa (feature) → оркестратор: LoadConfigFromFiles/DumpCfg → Vanessa accept
       → [если Vanessa красная] правка feature/кода → re-verify
```

**1c-reviewer временно не в цепочке** (профиль остаётся, харнес стадию `review` пропускает). После `coder/out/src` сразу Vanessa / сборка CFE.

## Роли

| Шаг | Агент / кто | Триггер / вход | Выход |
|-----|-------------|----------------|-------|
| Design | `1c-architect` | план analyst | `architecture.md` binding |
| Implement | `1c-coder` | binding + tasks | `out/src/**` |
| **Code-review** | `1c-reviewer` | `in/review-brief.md` + код + binding | `out/architect-code-review.md` |
| **Fix** | `1c-coder` | `in/architect-code-review.md` + Must | правки `out/src` |
| UI feature | `1c-vanessa` / оркестратор | agreements + steps | `.feature` |
| Accept | оркестратор | `Run-Vanessa.ps1` | `bdd=0` |
| Re-verify | оркестратор | после fail Vanessa / Must | reload CFE + Vanessa |

Пока **1c-reviewer выключен**, лимит review→fix не действует. После Vanessa — циклы по fail feature/кода.

## Оркестратор (Cursor / человек с `kbshff run`)

После **готового** `coder/out/src`:

1. Не запускать `1c-reviewer` (стадия временно пропущена харнесом).
2. LoadConfigFromFiles + UpdateDBCfg + DumpCfg расширения; стадия vanessa + `Run-Vanessa.ps1`.
3. При fail Vanessa — чинить feature/код по правилам стенда. Перед правкой снять сводку ошибок журнала расширением `КБ_ДиагностикаЖурнала` (см. ниже) и положить JSON рядом с логом прогона.

Агент `1c-implementer` **не** запускать: бинарь `.cfe` / `.epf` / `.erf` собирает оркестратор из `coder/out/src`.

## Журнал регистрации

На стендовой базе при настройке среды должно быть загружено расширение [`harness/cfe/КБ_ДиагностикаЖурнала`](../harness/cfe/КБ_ДиагностикаЖурнала). Пользователь запуска имеет право на журнал регистрации. Требование и команда загрузки — [prerequisites.md](prerequisites.md). Контракт вызова — [README расширения](../harness/cfe/КБ_ДиагностикаЖурнала/README.md).

Оркестратор вызывает сводку после сбоя Vanessa, загрузки или фона:

```text
/C "КБ_Журнал;<файл-запроса.json>;<файл-сводки.json>"
```

Токена `КБ_Журнал` в обычном сеансе и в прогоне Vanessa нет, поэтому приёмка не перехватывается.

## Профили

- Architect: только design (`master_prompt` / `rules`). Code-review — отдельный агент `1c-reviewer`.
- Coder: режим по наличию `in/architect-code-review.md` с Must (`master_prompt` / `rules`).

## Артефакты

| Файл | Кто |
|------|-----|
| `out/architect-code-review.md` | 1c-reviewer |
| `out/code-report.md` § Post-review | coder (fix) |
| `out/orchestrator-report.md` | оркестратор (вкл. review → reverify) |
| `logs/vanessa-run-after-review*.out.txt` | оркестратор |
