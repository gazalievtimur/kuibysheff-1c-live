# Бриф: код-ревью архитектора (post-acceptance)

Режим: **не** писать новый architecture binding с нуля. Нужен артефакт **`out/architect-code-review.md`**.

## Контекст
- CFE: `<ИМЯ_РАСШИРЕНИЯ>`, объект/форма: `<ОБЪЕКТ.Форма>`.
- Исходный binding: `in/architecture.md`.
- Код на ревью: `in/Module.bsl` (и/или `out/src/**` в том же home).
- Отчёты (если есть): `in/code-report.md`, `in/vanessa-run-description.md`, `in/orchestrator-report.md`.
- Vanessa: уже прогнана / ещё нет — указать статус (`bdd=0` / pending).

## Известные отклонения факта от binding (если есть)
1. …

## Требования к `out/architect-code-review.md`
Структура (русский):
1. **Вердикт** — approve / approve with changes / request changes.
2. **Must fix** — баги, несоответствие платформе, риски применения CFE (файл, место, почему, конкретный фикс).
3. **Should fix** — производительность, поддерживаемость.
4. **Nit** — стилистика.
5. **Обновление binding** — что поправить в architecture.md.
6. **Поручение кодеру** — нумерованный список правок.

Не писать `out/src/**`. Не собирать cfe. `done=true` когда review-файл и `manifest.json` готовы.
