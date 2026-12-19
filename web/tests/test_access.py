"""Access matrix: client, operator, and job tokens."""

from __future__ import annotations

import importlib.util
import os
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TMP = Path(tempfile.mkdtemp(prefix="kb-access-"))
os.environ["DATA_DIR"] = str(TMP)
os.environ["REPO_ROOT"] = str(ROOT)
os.environ["WEB_USER"] = "admin"
os.environ["WEB_PASSWORD"] = "secret-pass"
os.environ["KUIBYSHEFF_SKIP_BOOTSTRAP"] = "1"

from fastapi.testclient import TestClient  # noqa: E402

from web import auth, jobstate, registry  # noqa: E402
from web.app import app  # noqa: E402
from web.runner import task_dir  # noqa: E402


def _seed(job_id: str, client_id: str, config_id: str = "sklad") -> None:
    folder = task_dir(job_id)
    folder.mkdir(parents=True, exist_ok=True)
    jobstate.update(
        folder,
        id=job_id,
        title=job_id,
        artifact="cfe",
        config_id=config_id,
        product_name="Склад",
        client_id=client_id,
        status="queued",
        error="failed at /data/tasks/secret",
        stages=[{"stage": "analyst", "state": "pending"}],
    )


def test_service_admin_rejects_url() -> None:
    path = ROOT / "harness" / "tools" / "service_admin.py"
    spec = importlib.util.spec_from_file_location("service_admin_tool", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.main(["status", "https://evil.example"]) == 2
    assert module.main(["nope"]) == 2


def test_access_matrix(monkeypatch) -> None:
    called: list[str] = []
    started = threading.Event()

    def fake_index(row: dict) -> None:
        called.append(row["id"])
        started.set()

    cf = TMP / "cf"
    cf.mkdir(exist_ok=True)
    registry.save([{
        "id": "sklad",
        "product_id": "sklad",
        "product_name": "Склад",
        "path": str(cf),
        "builtin": True,
        "conf_name": "Склад",
        "status": "ready",
        "embeddings": False,
        "job_id": "",
        "error": "",
    }])
    monkeypatch.setattr(registry, "index_config", fake_index)

    with TestClient(app) as client:
        operator = {"Authorization": f"Bearer {auth.operator_token()}"}
        issued_a = auth.issue_client("a")
        issued_b = auth.issue_client("b")
        client_a = {"Authorization": f"Bearer {issued_a['token']}"}
        _seed("job-a", issued_a["client_id"])
        _seed("job-b", issued_b["client_id"])

        assert client.get("/api/admin/v1/providers").status_code == 401
        denied = client.get("/api/admin/v1/providers", headers=client_a)
        assert denied.status_code == 403
        assert client.get("/api/v1/requests/job-b", headers=client_a).status_code == 404
        own = client.get("/api/v1/requests/job-a", headers=client_a)
        assert own.status_code == 200
        assert "/data/" not in own.text
        listed = client.get("/api/v1/requests", headers=client_a)
        assert [row["id"] for row in listed.json()] == ["job-a"]

        job_token = auth.issue_job_token("job-a", "sklad")
        job = {"Authorization": f"Bearer {job_token}"}
        assert client.delete("/api/admin/v1/configs/sklad", headers=job).status_code == 403
        assert client.post("/api/admin/v1/services/conf-doc/restart", headers=job).status_code == 403
        assert client.post("/api/admin/v1/configs/other/reindex", headers=job).status_code == 403
        assert client.get("/api/admin/v1/jobs/job-b", headers=job).status_code == 403

        reindex = client.post(
            "/api/admin/v1/jobs/job-a/reindex",
            headers=job,
            json={"config_id": "other"},
        )
        assert reindex.status_code == 200
        assert reindex.json()["config_id"] == "sklad"
        assert started.wait(2)
        assert called == ["sklad"]

        restarted = client.post("/api/admin/v1/services/conf-doc/restart", headers=operator)
        assert restarted.status_code == 200
        assert "ok" in restarted.json()

        created = client.post("/api/admin/v1/clients", headers=operator, json={"label": "shop"})
        assert created.status_code == 200
        body = created.json()
        assert body["token"]
        assert body["client_id"]
        assert "api_key" not in body

        added = client.post(
            "/api/admin/v1/providers",
            headers=operator,
            json={"alias": "polza", "base_url": "https://example.invalid/v1", "api_key": "secret-key"},
        )
        assert added.status_code == 200
        assert "secret-key" not in added.text
        providers = client.get("/api/admin/v1/providers", headers=operator)
        assert providers.status_code == 200
        assert "secret-key" not in providers.text
        assert providers.json()[0]["api_key_set"] is True

        assert client.get("/login").status_code == 200
        assert client.get("/admin/login").status_code == 200
        assert client.get("/", follow_redirects=False).status_code == 303
        page = client.get("/runs/job-a", headers=client_a)
        assert page.status_code == 200
        assert "failed at" in page.text
        assert "/data/" not in page.text
        assert "cost.json" not in page.text

        assert client.post("/mcp", json=_rpc("settings_get")).status_code == 401
        assert _mcp(client, client_a, "settings_get").status_code == 403
        session = auth.create_session(auth.resolve_token(auth.operator_token()))
        cookie = client.post(
            "/mcp",
            cookies={auth.COOKIE: session},
            json=_rpc("settings_get"),
        )
        assert cookie.status_code == 401

        own = _mcp(client, job, "job_get", {"job_id": "job-a"})
        assert own.status_code == 200
        assert "job-a" in own.text
        assert "/data/" not in own.text
        foreign = _mcp(client, job, "job_get", {"job_id": "job-b"})
        assert "нет доступа" in foreign.text
        before = client.get("/api/admin/v1/providers", headers=operator).json()
        blocked = _mcp(client, job, "provider_delete", {"provider_id": before[0]["id"]})
        assert "нужен оператор" in blocked.text
        after = client.get("/api/admin/v1/providers", headers=operator).json()
        assert [row["id"] for row in before] == [row["id"] for row in after]

        view = _mcp(client, operator, "settings_get")
        assert view.status_code == 200
        assert "api_key_set" in view.text
        assert "secret-key" not in view.text
        configs = _mcp(client, operator, "configs_list")
        assert configs.status_code == 200
        assert "sklad" in configs.text
        assert str(cf) not in configs.text
        assert "secret-key" not in configs.text


def _rpc(name: str, arguments: dict | None = None) -> dict:
    return {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": name, "arguments": arguments or {}},
    }


def _mcp(client, headers: dict, name: str, arguments: dict | None = None):
    merged = {
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json",
    }
    merged.update(headers)
    return client.post("/mcp", headers=merged, json=_rpc(name, arguments))
