# /erf-validate — валидация внешнего отчёта (ERF)

## Kuibysheff

This skill is a usage guide. Follow `profile.read_skill` text. Companion scripts, if any, are copied into `out/tools/` and run with `home.run` program `python` on a home-relative path. Do not run files from the skill folder.

Валидация внешнего отчёта 1С (ERF). Используй после создания или модификации отчёта для проверки корректности

## Параметры

| Параметр   | Обяз. | Умолч. | Описание                                      |
|------------|:-----:|---------|-------------------------------------------------|
| ObjectPath | да    | —       | Путь к корневому XML или каталогу отчёта        |
| Detailed   | нет   | —       | Подробный вывод (все проверки, включая успешные) |
| MaxErrors  | нет   | 30      | Остановиться после N ошибок                     |
| OutFile    | нет   | —       | Записать результат в файл (UTF-8 BOM)           |

## Команда

```powershell
python out/tools/../epf-validate/scripts/epf-validate.py -ObjectPath "src/МойОтчёт"
python out/tools/../epf-validate/scripts/epf-validate.py -ObjectPath "src/МойОтчёт/МойОтчёт.xml"
```
