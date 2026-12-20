# /cfe-diff — Анализ расширения конфигурации

## Kuibysheff

Do not run scripts from the skill folder. Call `profile.read_skill` with this skill name to read `skill.md`. If there is a companion `.py`, call `profile.list_skill` then `profile.read_skill` with `path` set to that relative file. Copy the script into the home with `home.write` as `out/tools/<script>.py`. Run with `home.run` program `python` and a home-relative path. cwd is the home root. Pass a CF dump only as a script argument (`-ConfigPath` from `in/code-index-contract.md` when needed). Write results only under `out/`. Do not use Bash, `powershell.exe`, or an absolute `runtime/skills` path.

Companion python: `scripts/cfe-diff.py`. Copy the file you need to `out/tools/`.

Анализ расширения конфигурации 1С (CFE) — состав, заимствованные объекты, перехватчики, проверка переноса. Используй когда нужно понять что содержит расширение или проверить перенесены ли вставки в конфигурацию

## Параметры

| Параметр | Описание | По умолчанию |
|----------|----------|--------------|
| `ExtensionPath` | Путь к расширению (обязат.) | — |
| `ConfigPath` | Путь к конфигурации (обязат.) | — |
| `Mode` | `A` (обзор) / `B` (проверка переноса) | `A` |

## Команда

```powershell
python out/tools/cfe-diff.py -ExtensionPath src -ConfigPath C:\cfsrc\erp -Mode A
```

## Mode A — обзор расширения

Для каждого объекта показывает:
- `[BORROWED]` — заимствованный: перехватчики (`&Перед`, `&После`, `&ИзменениеИКонтроль`, `&Вместо`), собственные реквизиты/ТЧ/формы
- `[OWN]` — собственный: количество реквизитов, ТЧ, форм

Для каждой формы заимствованного объекта показывается:
- `(borrowed)` / `(own)` — заимствованная или собственная форма
- callType-события формы и элементов
- callType на командах

## Mode B — проверка переноса

Для каждого `&ИзменениеИКонтроль` извлекает блоки `#Вставка`/`#КонецВставки` из расширения и ищет их в соответствующем модуле конфигурации.

Статусы:
- `[TRANSFERRED]` — код найден в конфигурации
- `[NOT_TRANSFERRED]` — код не найден
- `[NEEDS_REVIEW]` — нет блоков `#Вставка` или модуль конфигурации не найден

## Примеры

```powershell
# Обзор — что изменено в расширении
... -ExtensionPath src -ConfigPath C:\cfsrc\erp -Mode A

# Проверка переноса — все ли #Вставка перенесены
... -ExtensionPath src -ConfigPath C:\cfsrc\erp -Mode B
```
