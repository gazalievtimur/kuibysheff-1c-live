#!/usr/bin/env python3
import json
from pathlib import Path

root = Path("/home/aidev/vanessa-ut11")
epf = "/home/aidev/.local/share/oscript/lib/vanessa-automation-single/vanessa-automation-single.epf"
# Postgres server IB on the local 1C cluster (not the old file IB)
ib_connect = 'Srvr="localhost";Ref="ut11pg";'
ibconnection = r"/Slocalhost\ut11pg"
dop = '/N"Администратор"'
platform_ver = "8.3.27.2342"

for p in (
    root / "features",
    root / "tools",
    root / "build/reports/junit",
    root / "build/client-out",
    root / "build/out/allure",
):
    p.mkdir(parents=True, exist_ok=True)

vap = {
    "КаталогПроекта": str(root),
    "КаталогФич": str(root / "features"),
    "КаталогИнструментов": "",
    "ВыполнитьСценарии": True,
    "ЗавершитьРаботуСистемы": True,
    "ЗакрытьTestClientПослеЗапускаСценариев": True,
    "ИспользоватьКомпонентуVanessaExt": False,
    "ДелатьОтчетВФорматеjUnit": True,
    "КаталогВыгрузкиJUnit": str(root / "build/reports/junit"),
    "ВыгружатьСтатусВыполненияСценариевВФайл": True,
    "ПутьКФайлуДляВыгрузкиСтатусаВыполненияСценариев": str(root / "build/va-exit.txt"),
    "ДиапазонПортовTestclient": "48100-48200",
    "КаталогФайловВыводаСлужебныхСообщений": str(root / "build/client-out"),
    "ТаймаутЗапуска1С": 120,
    "ЗапускатьКлиентТестированияСМаксимизированнымОкном": True,
    "ОтключитьЗапускРеглЗаданийВФайловойБазе": True,
    "ДанныеКлиентовТестирования": [
        {
            "Имя": "Этот клиент",
            "Синоним": "Этот клиент",
            "ТипКлиента": "Тонкий",
            "ПутьКИнфобазе": ib_connect,
            "ДопПараметры": dop,
            "ИмяКомпьютера": "localhost",
            "ПортЗапускаТестКлиента": "48100",
        }
    ],
}
(root / "tools/VAParams.json").write_text(
    json.dumps(vap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)

autumn = {
    "vrunner": {
        "ibconnection": ibconnection,
        "v8version": platform_ver,
        "run": {
            "enterprise": {
                "additional": "/TESTMANAGER",
                "execute": epf,
                "command": (
                    f"StartFeaturePlayer;VAParams={root}/tools/VAParams.json;"
                    "DisableCheckPossibilityOfSynchronousCalls;DisableLoadConfig"
                ),
                "exitCodePath": str(root / "build/va-exit.txt"),
            }
        },
    }
}
(root / "autumn-properties.json").write_text(
    json.dumps(autumn, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)

(root / "test-infobase.json").write_text(
    json.dumps(
        {
            "id": "ut11-infostart",
            "name": "UT Infostart (Vanessa / Postgres ut11pg)",
            "type": "server",
            "server": "localhost",
            "ref": "ut11pg",
            "user": "Администратор",
            "password": "",
            "v8path": f"/opt/1cv8/x86_64/{platform_ver}",
            "web": "http://127.0.0.1/ut11/",
        },
        ensure_ascii=False,
        indent=2,
    )
    + "\n",
    encoding="utf-8",
)
print("ok", root / "tools/VAParams.json", root / "autumn-properties.json")
