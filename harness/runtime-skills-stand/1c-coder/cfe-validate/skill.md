# /cfe-validate — валидация расширения конфигурации (CFE)

## Kuibysheff

Do not run scripts from the skill folder. Call `profile.read_skill` with this skill name to read `skill.md`. If there is a companion `.py`, call `profile.list_skill` then `profile.read_skill` with `path` set to that relative file. Copy the script into the home with `home.write` as `out/tools/<script>.py`. Run with `home.run` program `python` and a home-relative path. cwd is the home root. Pass a CF dump only as a script argument (`-ConfigPath` from `in/code-index-contract.md` when needed). Write results only under `out/`. Do not use Bash, `powershell.exe`, or an absolute `runtime/skills` path.

Companion python: `scripts/cfe-validate.py`. Copy the file you need to `out/tools/`.

Валидация расширения конфигурации 1С (CFE). Используй после создания или модификации расширения для проверки корректности

## Параметры

| Параметр      | Обяз. | Умолч. | Описание                                        |
|---------------|:-----:|---------|-------------------------------------------------|
| ExtensionPath | да    | —       | Путь к каталогу или Configuration.xml расширения |
| Detailed      | нет   | —       | Подробный вывод (все проверки, включая успешные)  |
| MaxErrors     | нет   | 30      | Остановиться после N ошибок                      |
| OutFile       | нет   | —       | Записать результат в файл                        |

## Команда

```powershell
python out/tools/cfe-validate.py -ExtensionPath "src"
python out/tools/cfe-validate.py -ExtensionPath "src/Configuration.xml"
```
