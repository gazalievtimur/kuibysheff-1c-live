# УТ Инфостарт → PostgresPro 1C (ubuntu-laptop)

## Стек

| | |
|---|---|
| СУБД | PostgresPro **1c-18** (`/opt/pgpro/1c-18`), порт **5433** (не путать с apt PostgreSQL на 5432) |
| Кластер 1С | `srv1cv8-8.3.27.2342@default` |
| Имя ИБ | `ut11pg` (старая битая регистрация `ut11` в кластере не используется) |
| Строка | `Srvr="localhost";Ref="ut11pg";` |
| Пользователь ИБ | `Администратор` (без пароля) |
| Эталон | `/home/aidev/data/ut11-infostart-golden.dt` |
| Web | `http://192.168.68.119/ut11/` |

## Разворот с нуля

```bash
# 1) роль usr1cv8 в PostgresPro (один раз)
sudo bash /home/aidev/bin/ut11-pg-migrate.sh sudo-prep

# 2) DumpIB с файловой ИБ → golden.dt + создание серверной ИБ + LoadIB
bash /home/aidev/bin/ut11-pg-migrate.sh migrate

# 3) переопубликовать web на Srvr/Ref
sudo bash /home/aidev/bin/ut11-pg-migrate.sh publish
```

## Быстрый сброс к эталону

```bash
bash /home/aidev/bin/ut11-pg-migrate.sh restore-from-dt
# при необходимости снова publish
```

## Vanessa

- Windows/harness: `.kuibysheff/runtime/test-infobase.json` → `Srvr=192.168.68.119;Ref=ut11pg`
- `Run-Vanessa.ps1` читает этот файл и синхронизирует `tools/VAParams.json`
- Ubuntu: `/home/aidev/vanessa-ut11` → `Srvr=localhost;Ref=ut11pg` (`run-vanessa.sh`, `VAParams.json`)

Переменные по умолчанию migrate: `PG_USER=usr1cv8` `PG_PASS=usr1cv8` `PG_DB=ut11pg` `IB_NAME=ut11pg`.
