# Coder brief — Подбор остатков по складам

This file is the execution order for the coder stage of this task. Its presence is the mode: do not search the configuration for names already written here.
Read it once, write `out/coder_memory.md` once, then implement. `cfe-borrow` creates an empty `Module.bsl`; that empty file is not done — overwrite it with the handlers and the query.

## Already known

- Object: DataProcessors/ПодборТоваровВДокументПродажи, form Форма.
- Table ОстаткиТоваров already exists in borrowed Form.xml (Tree, default Visible=false). Columns shown: СкладОписание, ПериодОписание, ЗапасОписание, ДоступноОписание. Do not create form elements.
- No form columns named ВНаличииОстаток / КОтгрузкеОстаток on this table; those names must appear in the **query text** (expect needles). Map into tree row fields Склад/СкладОписание/Запас/Доступно like tipovaya ПодборТоваровКлиент.ПолучитьИнформациюОТовареПриПродаже.
- ОстаткиТоваров is a ValueTree: clear via ОстаткиТоваров.ПолучитьЭлементы().Очистить(), add via ПолучитьЭлементы().Добавить().

## CF handler signatures (copy exactly for &После)

```bsl
// CF Module.bsl
&НаКлиенте
Процедура ПодборТаблицаХарактеристикиПриАктивизацииСтроки(Элемент) // line 853
&НаКлиенте
Процедура ПодборТаблицаНоменклатураПриАктивизацииСтроки(Элемент) // line 924 — NOT *Номенклатуры*
&НаКлиенте
Процедура ОтображатьОстаткиНадписьНажатие(Элемент, СтандартнаяОбработка) // line 348
```

Extension module must contain three `&После("...")` wrappers with matching parameter lists, plus server ЗаполнитьОстаткиТоваровПоСкладам. No &Перед / &Вместо.

## Query shape (needles: РАЗРЕШЕННЫЕ, ТоварыНаСкладах, ВНаличииОстаток, КОтгрузкеОстаток)

```bsl
Запрос.Текст =
"ВЫБРАТЬ РАЗРЕШЕННЫЕ
|	Остатки.Склад КАК Склад,
|	Остатки.ВНаличииОстаток КАК ВНаличииОстаток,
|	Остатки.КОтгрузкеОстаток КАК КОтгрузкеОстаток
|ИЗ
|	РегистрНакопления.ТоварыНаСкладах.Остатки(,
|			Номенклатура = &Номенклатура
|				И Характеристика = &Характеристика) КАК Остатки";
```

РАЗРЕШЕННЫЕ belongs after ВЫБРАТЬ, not inside Остатки(...). Do not call РегистрыНакопления.ТоварыНаСкладах.Остатки().

## Delivery order

1. cfe-init + borrow processor/form (if out/src/Configuration.xml missing).
2. Immediately overwrite Forms/Форма/Ext/Form/Module.bsl with &После + query (do not re-grep CF for the table). An empty file left by borrow does not count.
3. bsl-language-server.analyze, then code-report.md, done=true.
4. Accept requires &После and ТоварыНаСкладах in out/src. Borrow-only goal_reached fails.

## If Module.bsl already contains &После and ТоварыНаСкладах

Do **not** call code-index. Read Module.bsl once, write/refresh code-report.md + files-index.md + manifest.json, then **done=true** on the next turn.
