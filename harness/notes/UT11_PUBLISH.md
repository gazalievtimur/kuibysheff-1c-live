# УТ Инфостарт на ubuntu-laptop — публикация и ручной тест

## Что есть

| | |
|---|---|
| ИБ | `/home/aidev/1c-bases/ut11` |
| Пользователь ИБ | `Администратор` (без пароля) |
| Платформа | `/opt/1cv8/x86_64/8.3.27.2342` |
| Web (после publish) | `http://<IP>/ut11/` (LAN IP ноута) |
| Скрипты | `harness/notes/{publish,load-cfe,open}-ut11*.sh` |

## 1. Один раз: опубликовать базу (sudo)

На ubuntu-laptop:

```bash
cd /home/aidev/src/kuibysheff-1c-live/harness/notes   # или куда скопированы скрипты
sudo bash publish-ut11-apache.sh
```

Скрипт ставит Apache 2.4, публикует через `webinst`, даёт `www-data` доступ к файловой ИБ.

Проверка: в браузере `http://127.0.0.1/ut11/` или `http://192.168.x.x/ut11/`.

Если страница даёт **Error loading component backbas** (типично для 8.3.25+):

```bash
sudo bash /home/aidev/bin/fix-ut11-web-mdwe.sh
```

Нужны `MemoryDenyWriteExecute=no` и MPM **prefork** (не event).

## 2. По просьбе: накатить расширение

```bash
# из .cfe
bash load-cfe-ut11.sh /path/to/Т1_ПодборОстаткиПоСкладам.cfe Т1_ПодборОстаткиПоСкладам

# из XML-исходников расширения
bash load-cfe-ut11.sh /path/to/out/src Т1_ПодборОстаткиПоСкладам --xml
```

Перед загрузкой лучше закрыть клиенты, держащие ИБ.

## 3. Открыть клиент тестировщику

```bash
# URL (и xdg-open, если есть DISPLAY)
bash open-ut11-client.sh web

# толстый клиент на экране пользователя (обычно :0)
bash open-ut11-client.sh desktop :0

# тонкий клиент
bash open-ut11-client.sh thin :0
```

Логин: **Администратор**, пароль пустой.

## Сценарий оркестратора

1. Собрать CFE из `out/src` (или взять готовый `.cfe`).
2. `load-cfe-ut11.sh …`
3. `open-ut11-client.sh web` или `desktop :0` — отдать ссылку/окно пользователю.
4. После приёмки — при необходимости снять расширение / вернуть чистую ИБ из `/home/aidev/data/ut11-infostart`.
