# Контракт вызовов bsl-language-server (1c-live)

Upstream: [`1c-syntax/bsl-language-server`](https://github.com/1c-syntax/bsl-language-server).

Имя сервера: **`bsl-language-server`**. Мост поднимает JAR как долгоживущий LSP-сервер (`java -jar … lsp`) на сессию стадии и отдаёт агенту MCP tools. Пакетный `analyze` остаётся отдельным вызовом CLI.

Каталог выгрузки CF в workspace LSP харнес не передаёт: индекс полной конфигурации на стенде не уложился в устойчивый старт. Поиск символа по CF остаётся у `code-index`. LSP разбирает символ в уже найденном файле.

## Анализ языка до архитектора

Факты языка имеют приоритет над догадкой следующей стадии.

1. **Аналитик** после `form-info` / `meta-info` вызывает `document_symbols`, затем `hover` / `definition` по найденным обработчикам модуля формы или объекта. В `agreements.md` попадают только имена и сигнатуры из ответа инструмента.
2. **Архитектор** читает эти факты первыми. При сомнении повторяет LSP по тому же месту. Binding строится после сверки. Архитектор может немного выдумать решение (точка перехвата, новый элемент, слой приёмки, каркас), имена и вызовы берутся из анализа языка.

`sntx_sem` остаётся справкой платформы. Аналитик `sntx_sem` не вызывает.

## Когда обязателен `analyze`

На стадиях **yaxunit**, **coder** и **implementer**:

1. Записать BSL под `out/…`.
2. Прочитать абсолютные каталоги из `in/bsl-lint.json` → `src_dirs`.
3. Вызвать `analyze` по каждому записанному дереву (или один раз по основному).
4. Исправить ошибки / важные предупреждения и при изменениях вызвать `analyze` снова.
5. Кратко отметить результат в `test-report.md` / `code-report.md` / `implement-report.md`.

**Не** пропускать lint со словами «тесты — не прод» — модули YAxUnit тоже BSL.

## Форма вызова

```json
{
  "server": "bsl-language-server",
  "tool": "document_symbols",
  "arguments": {
    "path": "C:/absolute/path/to/Module.bsl"
  }
}
```

```json
{
  "server": "bsl-language-server",
  "tool": "hover",
  "arguments": {
    "path": "C:/absolute/path/to/Module.bsl",
    "line": 12,
    "character": 8
  }
}
```

`line` и `character` считаются с 1. `path` — абсолютный путь. Не повторять тот же `definition` / `hover` по той же позиции.

```json
{
  "server": "bsl-language-server",
  "tool": "analyze",
  "arguments": {
    "srcDir": "C:/absolute/path/from/in/bsl-lint.json"
  }
}
```

Опционально: `configFile` → путь к `.bsl-language-server.json`.

## Tools

| Tool | Use |
| --- | --- |
| `document_symbols` | Дерево процедур модуля уже найденного файла |
| `hover` | Сигнатура и тип символа в позиции |
| `definition` | Определение символа в позиции |
| `find_references` | Ссылки на символ в позиции |
| `analyze` | Lint каталога; обязателен после записи BSL у кодера и yaxunit |
| `version` | Проверка, что JAR отвечает |

## Env (harness)

| Переменная | Смысл |
| --- | --- |
| `BSL_LS_MCP` / `BSL_LS_SERVER` | Абсолютный путь к `bsl-ls-mcp/server.js` |
| `BSL_LS_JAR` | Абсолютный путь к `bsl-language-server-*-exec.jar` |
| `JAVA_HOME` | Java 17+ |
| `BSL_LS_NODE` | Опциональный override для `node` |
| `BSL_LS_XMX` | Опционально; heap LSP-процесса, по умолчанию `1536m` |
| `BSL_LS_WORKSPACE` | Опционально; каталог workspace. Харнес эту переменную не ставит |

Значения по умолчанию совпадают с layout ЗУП: `%USERPROFILE%\.claude\bsl-ls-mcp\` и `bsl-ls\`.
