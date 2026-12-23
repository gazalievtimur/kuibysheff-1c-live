# Odata

## Kuibysheff

This skill is a usage guide. Follow `profile.read_skill` text. Companion scripts, if any, are copied into `out/tools/` and run with `home.run` program `python` on a home-relative path. Do not run files from the skill folder.

## Instructions

Для получения данных конкретного документа можно использовать запрос к 1С через интерфейс oData

## Данные для подключения
- **Сервер для подключения**: http://localhost/zup_gazaliev/odata/standard.odata
- **Пользователь**: АдминБИТ
- **Пароль**: АдминБИТ

## Важное примечание по URL-кодированию
При использовании curl в Windows cmd.exe кириллические символы в URL должны быть URL-кодированы.
- `ЗаявкаНаОтпуск` → `%D0%97%D0%B0%D1%8F%D0%B2%D0%BA%D0%B0%D0%9D%D0%B0%D0%9E%D1%82%D0%BF%D1%83%D1%81%D0%BA`
- `Отпуск` → `%D0%9E%D1%82%D0%BF%D1%83%D1%81%D0%BA`
- `Ц0000158049` → `%D0%A60000158049`

## Получить список всех документов (без фильтра)
```bash
curl -u "АдминБИТ:АдминБИТ" -H "Accept: application/json" "http://localhost/zup_gazaliev/odata/standard.odata/Document_ЗаявкаНаОтпуск?$format=json&$top=5"
```

## Получить документ "Отпуск"
```bash
curl -u "АдминБИТ:АдминБИТ" -H "Accept: application/json" "http://localhost/zup_gazaliev/odata/standard.odata/Document_%D0%9E%D1%82%D0%BF%D1%83%D1%81%D0%BA?$format=json&$top=1"
```

## Получить документ "Заявка на отпуск" по номеру
```bash
curl -u "АдминБИТ:АдминБИТ" -H "Accept: application/json" "http://localhost/zup_gazaliev/odata/standard.odata/Document_%D0%97%D0%B0%D1%8F%D0%B2%D0%BA%D0%B0%D0%9D%D0%B0%D0%9E%D1%82%D0%BF%D1%83%D1%81%D0%BA?$filter=Number%20eq%20'%D0%A60000158049'&$format=json"
```

## Получить список всех доступных документов
```bash
curl -u "АдминБИТ:АдминБИТ" -H "Accept: application/json" "http://localhost/zup_gazaliev/odata/standard.odata/"
```

## Таблица URL-кодирования для часто используемых документов
| Русское название | URL-кодированное название |
|-----------------|---------------------------|
| ЗаявкаНаОтпуск | %D0%97%D0%B0%D1%8F%D0%B2%D0%BA%D0%B0%D0%9D%D0%B0%D0%9E%D1%82%D0%BF%D1%83%D1%81%D0%BA |
| Отпуск | %D0%9E%D1%82%D0%BF%D1%83%D1%81%D0%BA |
| ОтпускБезСохраненияОплаты | %D0%9E%D1%82%D0%BF%D1%83%D1%81%D0%BA%D0%91%D0%B5%D0%B7%D0%A1%D0%BE%D1%85%D1%80%D0%B0%D0%BD%D0%B5%D0%BD%D0%B8%D1%8F%D0%9E%D0%BF%D0%BB%D0%B0%D1%82%D1%8B |
