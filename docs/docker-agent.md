# Установка контейнера kuibysheff-1c-live (для агента)

Цель: один контейнер `linux/amd64` с `kbshff`, code-index, sntx-sem, conf-doc, SearXNG, BSL Language Server и веб-порталом. Хостовые `scripts/install.sh` и `scripts/install.ps1` для этого пути не запускать: OneScript, Java, Node и бинарники уже внутри образа.

Человеческое описание тех же портов и ограничений: [docker.md](docker.md).

## Что нужно на машине

- Docker Engine с Compose v2 и BuildKit. Образ только `linux/amd64` (на Apple Silicon сборка идёт через эмуляцию amd64).
- Доступ в интернет на время сборки: GitHub Releases, clone `1c-sntx-sem`, `1c-conf-doc`, SearXNG, NodeSource.
- `GITHUB_TOKEN` или `gh auth token`. Compose передаёт его как BuildKit secret (`secrets.github_token`). Токен в слои образа не записывается. Без токена GitHub API часто отвечает 403, и сборка обрывается на скачивании OneScript.
- Свободные порты хоста `8080`, `8050`, `8051`, `8888`. Если заняты, меняется только левая часть проброса в [docker-compose.yml](../docker-compose.yml). Порты внутри контейнера не менять.

Платформа 1С в образ не входит. Для ingest справки и `--require-platform` её каталог монтируется с хоста в `/opt/1cv8` (строка в compose закомментирована).

## Сборка и запуск

Рабочий каталог — корень репозитория.

```bash
export GITHUB_TOKEN="$(gh auth token)"
docker compose build
export WEB_USER=admin
export WEB_PASSWORD='choose-a-password'
docker compose up -d
```

```powershell
$env:GITHUB_TOKEN = (gh auth token).Trim()
docker compose build
$env:WEB_USER = 'admin'
$env:WEB_PASSWORD = 'choose-a-password'
docker compose up -d
```

`WEB_PASSWORD` пустой: Caddy не спрашивает пароль и пишет предупреждение в лог. Для машины, доступной не только с localhost, пароль задавать.

Переменные `LLM_BASE_URL`, `OPENAI_API_KEY`, `EMBEDDINGS_*` в compose необязательны. Их можно задать до первого `up`, тогда портал возьмёт их как начальные значения. Дальше источник истины — форма **Настройки**, том `/data`. Ключ в git не коммитить.

## Проверка, что контейнер жив

```bash
docker compose ps
docker compose exec kuibysheff-1c-live kbshff --version
docker compose exec kuibysheff-1c-live oscript -version
docker compose exec kuibysheff-1c-live bsl-indexer daemon status
curl -fsS -o /dev/null -w "portal %{http_code}\n" http://127.0.0.1:8080/login
curl -s -o /dev/null -w "mcp %{http_code}\n" -X POST http://127.0.0.1:8080/mcp
curl -fsS -u "$WEB_USER:$WEB_PASSWORD" -o /dev/null -w "conf-doc %{http_code}\n" http://127.0.0.1:8050/health
curl -fsS -u "$WEB_USER:$WEB_PASSWORD" -o /dev/null -w "sntx %{http_code}\n" http://127.0.0.1:8051/
curl -fsS -u "$WEB_USER:$WEB_PASSWORD" -o /dev/null -w "searx %{http_code}\n" "http://127.0.0.1:8888/search?q=test&format=json"
```

Ожидание: `kbshff` печатает версию, демон code-index в статусе `running`, четыре URL портала и sidecar отвечают `200`. `POST /mcp` без bearer отвечает `401`. Портал на `:8080` Basic Auth не спрашивает: без сессии `/login` открывается, `/api/v1/configs` отвечает `401`. Порты 8050, 8051 и 8888 без `-u` при заданном пароле отвечают `401`. На Ubuntu в этих URL вместо `8080` стоит `18080`.

В окружениях `sntx-sem` и `conf-doc` не должно быть `torch` и `sentence_transformers`. Эмбеддинги только внешние.

Логи сервисов: `docker compose logs -f kuibysheff-1c-live` и файлы в томе `/data/logs/`.

## Первый запуск задачи через портал

1. Открыть `http://127.0.0.1:8080/admin/login` (логин `WEB_USER` / `WEB_PASSWORD`). Клиентский вход — `/login` с токеном из `/admin/tokens`.
2. **Настройки.** `base_url` OpenAI-compatible API, ключ и модель для стадий (`1c-analyst`, `1c-architect`, `1c-reviewer`, `1c-yaxunit`, `1c-coder`, `1c-vanessa`). Кнопка «Проверить /models».
3. Там же **Эмбеддинги**: `base_url`, ключ, модель (по умолчанию `text-embedding-3-small`). «Проверить /embeddings». Сохранение перезаписывает `/data/sntx-sem/config.yaml` и `/data/conf-doc/config.yaml` и перезапускает оба сервиса. У conf-doc ключ лежит в `config.yaml` на томе `/data`. У sntx-sem ключ читается из `EMBEDDINGS_API_KEY`.
4. **Конфигурации.** Учебный «Склад» индексируется сам. Своя XML-выгрузка — zip с `Configuration.xml`. Портал регистрирует путь в code-index и индексирует conf-doc. Пока ключа эмбеддингов нет, индексируются только метаданные.
5. **Заявка** (клиентский вход). Конфигурация, заголовок, текст брифа. «Веб-поиск» включает SearXNG на analyst и yaxunit. Одновременно выполняется один прогон, остальные ждут в очереди.
6. Клиент скачивает бинарник со своей карточки. Полный лог, `report.json` и исходники — у оператора в `/admin/runs`.

Родные UI закрыты Basic Auth оператора, не клиентским токеном: conf-doc `:8050`, sntx-sem `:8051/admin`, SearXNG `:8888`.

## MCP управления

Агент снаружи подключается к порталу, путь `/mcp`. Отдельный порт не нужен. На обычном compose это `http://<хост>:8080/mcp`, на Ubuntu (`docker-compose.ubuntu.yml`) — `http://<хост>:18080/mcp`. Транспорт Streamable HTTP, каждый запрос со своим заголовком. Cookie сессии браузера сервер не принимает.

Токен оператора:

```bash
docker compose exec kuibysheff-1c-live cat /data/auth/operator.token
```

Фрагмент для клиента MCP (подставьте адрес и токен, секрет в репозиторий не класть):

```json
{
  "mcpServers": {
    "kuibysheff": {
      "url": "http://127.0.0.1:8080/mcp",
      "headers": {
        "Authorization": "Bearer <operator token>"
      }
    }
  }
}
```

Оператор читает и меняет провайдеров, модели, привязки агентов, эмбеддинги, список конфигураций, сервисы и заявки, выпускает и отзывает клиентские токены. В ответах есть `api_key_set`, самого ключа нет. Перезапуск ограничен `code-index`, `conf-doc`, `sntx-sem`, `searxng`, `mcp-searxng`. Zip выгрузки загружается формой или `POST /api/admin/v1/configs/upload`, не инструментом MCP.

Токен заявки вызывает только `job_get`, `job_log`, `services_list` и `job_reindex` для своей заявки. Чужой `job_id` и операторские инструменты сервер отклоняет. Клиентский токен получает 403. Агенты конвейера этот MCP не подключают: у них по-прежнему `service_admin.py` и REST.

## Платформа 1С

Хост со сборкой артефактов — Ubuntu Desktop. Linux-пакеты ставятся в `/opt/1cv8/x86_64/<версия>/`: `ibcmd` и `1cv8` лежат в каталоге версии. Каталог `bin` бывает у Windows-раскладки и у некоторых копий, его тоже надо узнавать.

Запуск на Ubuntu (порт портала 18080, потому что 8080 часто занят):

```bash
export GITHUB_TOKEN="$(gh auth token)"
export WEB_USER=admin
export WEB_PASSWORD='choose-a-password'
docker compose -f docker-compose.yml -f docker-compose.ubuntu.yml up -d --build
```

Когда `/opt/1cv8` уже есть, добавьте третий файл, иначе Compose откажется монтировать несуществующий путь:

```bash
docker compose -f docker-compose.yml -f docker-compose.ubuntu.yml -f docker-compose.platform.yml up -d
```

`docker-compose.platform.yml` монтирует `/opt/1cv8:/opt/1cv8:ro`. Windows-каталог `C:\Program Files\1cv8` (`ibcmd.exe`) в этот контейнер не подставлять: `.exe` не запускаются.

Ingest справки (без него семантический поиск sntx-sem пустой):

```bash
docker compose exec kuibysheff-1c-live sntx-sem ingest --platform-path /opt/1cv8/x86_64/<версия>
```

Запуск задачи требует `ibcmd` и `1cv8` под `/opt/1cv8`. Флаг «Прогон YAxUnit на платформе» виден только для расширения. Готовый файл и логи лежат в `/data/tasks/<id>`.

## Сбои

| Симптом | Что сделать |
| --- | --- |
| `HTTP Error 403: rate limit exceeded` на `fetch.sh` | Задать `GITHUB_TOKEN` в окружении процесса, который запускает `docker compose build`, и собрать снова. |
| `Bind for 0.0.0.0:8080 failed: port is already allocated` | Узнать, кто слушает порт (`docker ps`). Поменять левую часть проброса, не правую. |
| `GLIBC_2.39 not found` у `kbshff` | Образ должен быть на Debian 13 (`debian:trixie-slim`). Не менять базу на bookworm. |
| `oscript: Permission denied` | Бинарник OneScript в слое должен быть `chmod +x`. Пересобрать образ с текущим Dockerfile. |
| SearXNG не ставится (`msgspec` / `yaml` при `pip install -e`) | Ставить зависимости из `requirements.txt` и запускать `python -m searx.webapp` с `PYTHONPATH=/opt/searxng`, как в Dockerfile. |
| Портал открылся, прогон сразу `missing provider API key env` | В **Настройках** не сохранены `base_url`, имя env и значение ключа. |
| conf-doc без семантического поиска | Нет ключа эмбеддингов или индексация шла с `skip_embeddings`. Сохранить эмбеддинги и нажать «Переиндексировать». |
| sntx-sem ищет пусто | Нет ingest с монтированной платформы. Команда ingest выше; пересборка индекса после смены модели — в `:8051/admin`. |

Повторный `docker compose up -d` сохраняет том `kbshff-data` (настройки, выгрузки, прогоны, индексы). Сброс данных: `docker compose down` и удаление этого тома.
