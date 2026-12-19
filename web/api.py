"""Client and admin HTTP contracts."""

from __future__ import annotations

import asyncio

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, StreamingResponse

from web import access, control

client_router = APIRouter()
admin_router = APIRouter()

_TERMINAL = {"passed", "failed", "error", "done", "interrupted", "finished"}


def _call(action):
    try:
        return action()
    except control.ControlError as exc:
        raise HTTPException(exc.status, exc.message) from exc


@client_router.get("/configs")
def client_configs(request: Request):
    access.require(request, "client")
    return control.catalog()


@client_router.post("/requests")
async def create_request(request: Request):
    principal = access.require(request, "client")
    try:
        payload = await request.json()
    except Exception as exc:
        raise HTTPException(400, "нужен JSON") from exc
    if not isinstance(payload, dict):
        raise HTTPException(400, "нужен JSON-объект")
    return _call(lambda: control.create_request(principal, payload))


@client_router.get("/requests")
def list_requests(request: Request):
    principal = access.require(request, "client")
    return _call(lambda: control.list_requests(principal))


@client_router.get("/requests/{job_id}")
def get_request(request: Request, job_id: str):
    principal = access.require(request, "client")
    return _call(lambda: control.client_request(principal, job_id))


@client_router.get("/requests/{job_id}/events")
async def request_events(request: Request, job_id: str):
    principal = access.require(request, "client")
    _call(lambda: control.client_request(principal, job_id))

    async def stream():
        offset = 0
        idle = 0
        while True:
            lines, offset, status = control.client_events(principal, job_id, offset)
            if lines:
                idle = 0
                for line in lines:
                    yield f"data: {line}\n\n"
            else:
                idle += 1
            if status in _TERMINAL and idle > 2:
                yield f"event: end\ndata: {status}\n\n"
                return
            if idle > 3600:
                return
            await asyncio.sleep(0.7)

    return StreamingResponse(stream(), media_type="text/event-stream")


@client_router.get("/requests/{job_id}/artifact")
def request_artifact(request: Request, job_id: str):
    principal = access.require(request, "client")
    info = _call(lambda: control.client_artifact(principal, job_id))
    return FileResponse(info["path"], filename=info["filename"])


@admin_router.get("/settings")
def admin_settings(request: Request):
    principal = access.require(request, "operator")
    return _call(lambda: control.settings_view(principal))


@admin_router.get("/providers")
def admin_providers(request: Request):
    principal = access.require(request, "operator")
    view = _call(lambda: control.settings_view(principal))
    return view["providers"]


@admin_router.post("/providers")
async def admin_add_provider(request: Request):
    principal = access.require(request, "operator")
    payload = await _json(request)
    return _call(lambda: control.add_provider(
        principal,
        str(payload.get("alias") or ""),
        str(payload.get("base_url") or ""),
        str(payload.get("api_key") or ""),
    ))


@admin_router.post("/providers/{provider_id}")
async def admin_update_provider(request: Request, provider_id: str):
    principal = access.require(request, "operator")
    payload = await _json(request)
    _call(lambda: control.update_provider(
        principal,
        provider_id,
        str(payload.get("alias") or ""),
        str(payload.get("base_url") or ""),
        str(payload.get("api_key") or ""),
        bool(payload.get("keep_key", True)),
    ))
    return {"ok": True}


@admin_router.delete("/providers/{provider_id}")
def admin_delete_provider(request: Request, provider_id: str):
    principal = access.require(request, "operator")
    _call(lambda: control.delete_provider(principal, provider_id))
    return {"ok": True}


@admin_router.post("/providers/{provider_id}/check")
def admin_check_provider(request: Request, provider_id: str):
    principal = access.require(request, "operator")
    ok, detail = _call(lambda: control.check_provider(principal, provider_id))
    return {"ok": ok, "detail": detail}


@admin_router.post("/models")
async def admin_add_model(request: Request):
    principal = access.require(request, "operator")
    payload = await _json(request)
    return _call(lambda: control.add_model(
        principal,
        str(payload.get("alias") or ""),
        str(payload.get("provider_id") or ""),
        str(payload.get("model") or ""),
    ))


@admin_router.post("/models/{model_id}")
async def admin_update_model(request: Request, model_id: str):
    principal = access.require(request, "operator")
    payload = await _json(request)
    _call(lambda: control.update_model(
        principal,
        model_id,
        str(payload.get("alias") or ""),
        str(payload.get("provider_id") or ""),
        str(payload.get("model") or ""),
    ))
    return {"ok": True}


@admin_router.delete("/models/{model_id}")
def admin_delete_model(request: Request, model_id: str):
    principal = access.require(request, "operator")
    _call(lambda: control.delete_model(principal, model_id))
    return {"ok": True}


@admin_router.post("/agents")
async def admin_agents(request: Request):
    principal = access.require(request, "operator")
    payload = await _json(request)
    selected = payload.get("agents") if isinstance(payload.get("agents"), dict) else payload
    _call(lambda: control.save_agents(principal, {str(key): str(value) for key, value in selected.items()}))
    return {"ok": True}


@admin_router.post("/embeddings")
async def admin_embeddings(request: Request):
    principal = access.require(request, "operator")
    payload = await _json(request)
    notice = _call(lambda: control.save_embeddings(principal, payload))
    return {"notice": notice}


@admin_router.post("/embeddings/check")
def admin_check_embeddings(request: Request):
    principal = access.require(request, "operator")
    ok, detail = _call(lambda: control.check_embeddings(principal))
    return {"ok": ok, "detail": detail}


@admin_router.get("/configs")
def admin_configs(request: Request):
    principal = access.require(request, "operator")
    return _call(lambda: control.list_configs(principal))


@admin_router.post("/configs/upload")
async def admin_upload(request: Request, archive: UploadFile = File(...)):
    principal = access.require(request, "operator")
    raw = await archive.read()
    row = _call(lambda: control.upload_config(principal, raw))
    return {"id": row.get("id"), "product_name": row.get("product_name"), "status": row.get("status")}


@admin_router.delete("/configs/{config_id}")
def admin_delete_config(request: Request, config_id: str):
    principal = access.require(request, "operator")
    _call(lambda: control.delete_config(principal, config_id))
    return {"ok": True}


@admin_router.post("/configs/reindex")
def admin_reindex_all(request: Request):
    principal = access.require(request, "operator")
    _call(lambda: control.reindex_all(principal))
    return {"ok": True}


@admin_router.post("/configs/{config_id}/reindex")
def admin_reindex_config(request: Request, config_id: str):
    principal = access.require(request, "operator")
    _call(lambda: control.reindex_config(principal, config_id))
    return {"config_id": config_id, "status": "indexing"}


@admin_router.get("/services")
def admin_services(request: Request):
    principal = access.require(request, "operator", "job")
    return _call(lambda: control.services_view(principal))


@admin_router.post("/services/{service_id}/restart")
def admin_restart(request: Request, service_id: str):
    principal = access.require(request, "operator")
    return _call(lambda: control.restart_service(principal, service_id))


@admin_router.get("/jobs")
def admin_jobs(request: Request):
    from web import runner

    access.require(request, "operator")
    return runner.list_tasks()


@admin_router.post("/jobs/stop")
def admin_stop(request: Request):
    principal = access.require(request, "operator")
    _call(lambda: control.stop_job(principal))
    return {"ok": True}


@admin_router.get("/jobs/{job_id}")
def admin_job(request: Request, job_id: str):
    principal = access.require_job(request, job_id)
    return _call(lambda: control.job_status_view(principal, job_id))


@admin_router.get("/jobs/{job_id}/log")
def admin_job_log(request: Request, job_id: str, offset: int = 0):
    principal = access.require_job(request, job_id)
    return _call(lambda: control.job_log(principal, job_id, offset))


@admin_router.post("/jobs/{job_id}/events")
async def admin_job_event(request: Request, job_id: str):
    principal = access.require(request, "operator")
    payload = await _json(request)
    return _call(lambda: control.record_event(
        principal,
        job_id,
        str(payload.get("stage") or ""),
        str(payload.get("state") or ""),
    ))


@admin_router.post("/jobs/{job_id}/artifact")
def admin_job_artifact(request: Request, job_id: str):
    principal = access.require(request, "operator")
    return _call(lambda: control.register_artifact(principal, job_id))


@admin_router.post("/jobs/{job_id}/reindex")
async def admin_job_reindex(request: Request, job_id: str):
    principal = access.require_job(request, job_id)
    # config_id in the body is ignored: the job record is the source.
    if request.headers.get("content-type", "").startswith("application/json"):
        try:
            await request.json()
        except Exception:
            pass
    return _call(lambda: control.reindex_job(principal, job_id))


@admin_router.get("/clients")
def admin_clients(request: Request):
    principal = access.require(request, "operator")
    return _call(lambda: control.list_client_tokens(principal))


@admin_router.post("/clients")
async def admin_issue_client(request: Request):
    principal = access.require(request, "operator")
    payload = {}
    if request.headers.get("content-type", "").startswith("application/json"):
        payload = await _json(request)
    issued = _call(lambda: control.issue_client(principal, str(payload.get("label") or "")))
    return issued


@admin_router.delete("/clients/{token_id}")
def admin_revoke_client(request: Request, token_id: str):
    principal = access.require(request, "operator")
    _call(lambda: control.revoke_client(principal, token_id))
    return {"ok": True}


async def _json(request: Request) -> dict:
    try:
        payload = await request.json()
    except Exception as exc:
        raise HTTPException(400, "нужен JSON") from exc
    if not isinstance(payload, dict):
        raise HTTPException(400, "нужен JSON-объект")
    return payload
