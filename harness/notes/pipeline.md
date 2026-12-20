# Как идёт работа (1c-live, Склад)

Конвейер живого eval — не оркестратор продукта. `kbshff` на каждой стадии
один раз: `run --agent <id> --home homes/<task>/<stage> --prompt …`.
Склейку артефактов делает `eval.os`.

```text
task_brief  →  1c-analyst   →  out/{prd,tasks,cfe-scope,architecture,…}
                   ↓
              1c-architect  →  binding (architecture.md / tasks.md)
                   ↓
              1c-yaxunit    →  out/tests + out/cfe-tests   (TDD, падают на baseline)
                   ↓
              1c-coder      →  out/src                     (dump CFE, не .cfe)
                   ↓
         СборкаАртефакта.os →  artifact/result.cfe
                   ↓
              1c-reviewer   →  code-review (in/review-brief.md)
                   ↓
              [Must] coder  →  post-review fix → повторная сборка
```

Агент `1c-implementer` в цепочке не используется: бинарь собирает харнес из `coder/out/src`.

Профили импортируются из `test-agents/1c-*` (без example YAML: в eval пишется
живой `agent-config.yaml` с CF-копией, sntx_sem, bsl-indexer).

## Что видит каждая стадия (`in/`)

| Стадия | Кладёт eval |
| --- | --- |
| analyst | `task_brief.md`, `product.json`, `agreements.json`, `expect.json`, `agreements-protocol.md` |
| architect | план analyst + brief + protocol |
| yaxunit | план architect/analyst + `APPROVED` + `docs/` + protocol + `agreements.json` + `agreements.md` + brief |
| coder | план architect/analyst + `APPROVED` + `tests/` + protocol + agreements |
| review | `review-brief.md` + `architecture.md` + `Module.bsl` |
| implementer | только epf/erf: план + `coder/` |

## Банк и прод

`harness/bank` — тестовые фикстуры eval. Прод-задачи другие. Ветки по `id` задачи и зашитые директивы в приёмку не добавлять: иглы читаются из `expect` пришедшей задачи.

CF для всех стадий одна и та же копия `runs/<id>/<task>/cf/` (workspace MCP).
Писать в CF агентам нельзя; скоринг падает, если дерево изменилось
(игнор `.code-index/`).

## Gate-имена тестов

Источник истины — литералы в `in/agreements.json` / `out/agreements.md`.
Протокол: [`test-agents/1c-shared/agreements-protocol.md`](../../../test-agents/1c-shared/agreements-protocol.md)
(копия на стадии: `in/agreements-protocol.md`). Разбор четырёх сбоев:
[agreements.md](agreements.md).

## Скоринг (без платформы 1С)

1. Цикл стадии завершился (`agent_stop=goal_reached` = `done=true`). Это **не** pass.
   `error` / `limit_reached` — стадия не дописана. См. [goal_reached.md](goal_reached.md).
2. CF fingerprint не изменился
3. analyst: файлы `plan_files` и `agreements.md`, `apply_mode=none`
4. yaxunit: `test-report.md` и хотя бы один BSL, `apply_mode=none`
5. architect: `architecture.md`, `apply_mode=none`
6. coder: непустой `out/src` (для CFE — `Configuration.xml`), `code-report.md`, `apply_mode=none`
7. review: `architect-code-review.md` (после сборки)

Дыры («нет файла») не обязаны валить job: стадия пишет `out/handoff.json` на предыдущую, либо скоринг сам делает handoff (`in/handoff.md`) и ретраит цель.
8. epf/erf implementer: `out/epf` или `out/erf`, `apply_mode=copy_out`

## Платформенный шаг

`run-yaxunit.ps1` копирует CF + сгенерированные тесты (`out/cfe-tests`) + CFE фичи
и ищет `ibcmd`. Сейчас это **подготовка деревьев + чеклист**, а не прогон юнитов
в ИБ. Статус `passed` в отчёте = ibcmd найден и каталоги собраны.

Порядок `-YaxUnitDir`: `implementer/out/cfe-tests` → `yaxunit/out/cfe-tests` →
фикстура `cfe/YAxUnit_Tests_Sklad`.

## Документация YAxUnit

Снимок: `docs/yaxunit/` → `homes/…/yaxunit/in/docs/`.
Канон: https://bia-technologies.github.io/yaxunit/ (BIA Technologies, OSS).
SearXNG (`-WithSearxng`) только на эти публичные URL; ITS запрещён.

## Где лежат артефакты прогона

```text
runs/<run_id>/
  NOTES.md
  report.json
  <task>/
    NOTES.md
    cf/                         копия фикстуры
    logs/<stage>/               ai_usage, mcp_usage, chat_history, trace
    logs/<stage>.run.json       stdout kbshff
    project/.kuibysheff/homes/<task>/<stage>/{in,out,notes}
    yaxunit/                    платформенный work dir
```

Дубли кратких NOTES: `notes/runs/<run_id>/`.
Человеческий разбор: `notes/runs/<run_id>/analysis.md`.
