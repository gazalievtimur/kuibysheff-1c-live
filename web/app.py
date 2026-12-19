"""Portal: client requests for 1C artifacts and a separate operator console."""

from __future__ import annotations

import asyncio
import io
import json
import os
import threading
import zipfile
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.templating import Jinja2Templates

from web import access, auth, codeindex, control, registry, runner, services
from web.api import admin_router, client_router
from web.auth import Principal
from web.filesetup import AGENTS, load_settings
from web.mcp_server import McpBearerMiddleware, McpEndpoint, open_session

TEMPLATES = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))

_TERMINAL = {"passed", "failed", "error", "done", "interrupted", "finished"}


def _startup() -> None:
    auth.ensure_operator_token()
    runner.reconcile_disk()
    if os.environ.get("KUIBYSHEFF_SKIP_BOOTSTRAP") == "1":
        return

    def later() -> None:
        import time

        for _ in range(60):
            try:
                services.collect()
                ok = next(item["ok"] for item in services.collect() if item["id"] == "conf-doc")
            except Exception:
                ok = False
            if ok:
                break
            time.sleep(2)
        try:
            codeindex.reload()
        except Exception:
            pass
        for row in registry.load():
            if row.get("status") in {"pending", "error", ""}:
                registry.index_config(row)
            elif row.get("status") == "indexing" and row.get("job_id"):
                registry.resume_job(row["id"], row["job_id"], bool(row.get("embeddings")))

    threading.Thread(target=later, name="bootstrap-index", daemon=True).start()


@asynccontextmanager
async def _lifespan(_app: FastAPI):
    _startup()
    async with open_session():
        yield


app = FastAPI(title="kuibysheff-1c-live", lifespan=_lifespan)
app.include_router(client_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api/admin/v1")
app.add_middleware(McpBearerMiddleware)
app.add_route("/mcp", McpEndpoint(), methods=["GET", "POST", "DELETE"])


def _ctx(request: Request, **extra):
    host = request.url.hostname or "127.0.0.1"
    scheme = request.url.scheme
    found = access.principal_from(request)
    extra["ui"] = {
        "confdoc": f"{scheme}://{host}:8050/",
        "sntx": f"{scheme}://{host}:8051/admin",
        "searx": f"{scheme}://{host}:8888/",
    }
    extra["job"] = runner.snapshot()
    extra["admin"] = bool(found and found.role == "operator")
    extra["client_id"] = found.client_id if found else ""
    return {"request": request, **extra}


def _session(url: str, principal: Principal) -> RedirectResponse:
    response = RedirectResponse(url, status_code=303)
    response.set_cookie(
        auth.COOKIE,
        auth.create_session(principal),
        httponly=True,
        samesite="lax",
        max_age=12 * 3600,
        path="/",
    )
    return response


def _client(request: Request) -> Principal | RedirectResponse:
    found = access.principal_from(request)
    if found and found.role == "operator":
        return RedirectResponse("/admin", status_code=303)
    if found is None or found.role != "client":
        return RedirectResponse("/login", status_code=303)
    return found


def _operator(request: Request) -> Principal | RedirectResponse:
    found = access.principal_from(request)
    if found is None or found.role != "operator":
        return RedirectResponse("/admin/login", status_code=303)
    return found


def _redirect(path: str, notice: str = "", error: str = "") -> RedirectResponse:
    if error:
        return RedirectResponse(path + "?error=" + quote(error), status_code=303)
    if notice:
        return RedirectResponse(path + "?notice=" + quote(notice), status_code=303)
    return RedirectResponse(path, status_code=303)


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request, error: str = ""):
    found = access.principal_from(request)
    if found and found.role == "client":
        return RedirectResponse("/", status_code=303)
    return TEMPLATES.TemplateResponse(request, "login.html", _ctx(request, error=error))


@app.post("/login")
def login(token: str = Form(...)):
    principal = auth.resolve_token(token.strip())
    if principal is None or principal.role != "client":
        return _redirect("/login", error="клиентский токен не принят")
    return _session("/", principal)


@app.get("/admin/login", response_class=HTMLResponse)
def admin_login_page(request: Request, error: str = ""):
    found = access.principal_from(request)
    if found and found.role == "operator":
        return RedirectResponse("/admin", status_code=303)
    return TEMPLATES.TemplateResponse(request, "admin_login.html", _ctx(request, error=error))


@app.post("/admin/login")
def admin_login(user: str = Form(...), password: str = Form(...)):
    if not auth.check_password(user, password):
        return _redirect("/admin/login", error="логин или пароль не принят")
    return _session("/admin", Principal(role="operator", token_id="operator"))


@app.post("/logout")
def logout(request: Request):
    auth.drop_session(request.cookies.get(auth.COOKIE) or "")
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie(auth.COOKIE, path="/")
    return response


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    found = _client(request)
    if isinstance(found, RedirectResponse):
        return found
    runs = control.list_requests(found)
    return TEMPLATES.TemplateResponse(request, "runs.html", _ctx(request, runs=runs))


@app.get("/tasks/new", response_class=HTMLResponse)
def new_task(request: Request, error: str = ""):
    found = _client(request)
    if isinstance(found, RedirectResponse):
        return found
    bins = services.platform_bins()
    return TEMPLATES.TemplateResponse(
        request,
        "task.html",
        _ctx(request, configs=control.catalog(), platform=bool(bins), error=error),
    )


@app.post("/tasks")
def start_task(
    request: Request,
    config_id: str = Form(...),
    title: str = Form(...),
    brief: str = Form(...),
    artifact: str = Form("cfe"),
    with_searxng: str = Form(""),
    require_platform: str = Form(""),
):
    found = _client(request)
    if isinstance(found, RedirectResponse):
        return found
    try:
        job = control.create_request(found, {
            "config_id": config_id,
            "title": title,
            "brief": brief,
            "artifact": artifact,
            "with_searxng": with_searxng == "1",
            "require_platform": require_platform == "1",
        })
    except control.ControlError as exc:
        return _redirect("/tasks/new", error=exc.message)
    return RedirectResponse(f"/jobs/{job['id']}", status_code=303)


@app.get("/jobs/{job_id}", response_class=HTMLResponse)
def job_page(request: Request, job_id: str):
    found = _client(request)
    if isinstance(found, RedirectResponse):
        return found
    try:
        control.client_request(found, job_id)
    except control.ControlError as exc:
        raise HTTPException(exc.status, exc.message) from exc
    return TEMPLATES.TemplateResponse(request, "job.html", _ctx(request, job_id=job_id))


@app.get("/runs", response_class=HTMLResponse)
def runs_page(request: Request):
    found = _client(request)
    if isinstance(found, RedirectResponse):
        return found
    return TEMPLATES.TemplateResponse(request, "runs.html", _ctx(request, runs=control.list_requests(found)))


@app.get("/runs/{run_id}", response_class=HTMLResponse)
def run_page(request: Request, run_id: str):
    found = _client(request)
    if isinstance(found, RedirectResponse):
        return found
    try:
        view = control.client_request(found, run_id)
    except control.ControlError as exc:
        raise HTTPException(exc.status, exc.message) from exc
    return TEMPLATES.TemplateResponse(request, "run.html", _ctx(request, run_id=run_id, task=view, status=view))


@app.get("/runs/{run_id}/artifact")
def download_artifact(request: Request, run_id: str):
    found = _client(request)
    if isinstance(found, RedirectResponse):
        return found
    try:
        info = control.client_artifact(found, run_id)
    except control.ControlError as exc:
        raise HTTPException(exc.status, exc.message) from exc
    return FileResponse(info["path"], filename=info["filename"])


@app.get("/settings")
def old_settings():
    return RedirectResponse("/admin/settings", status_code=307)


@app.get("/configs")
def old_configs():
    return RedirectResponse("/admin/configs", status_code=307)


@app.get("/admin", response_class=HTMLResponse)
def admin_home(request: Request):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    rows = services.collect()
    bins = []
    for row in rows:
        if row["id"] == "platform":
            bins = row.get("bins") or []
    hint = ""
    if bins:
        hint = f"docker exec <container> sntx-sem ingest --platform-path {bins[0]}"
    return TEMPLATES.TemplateResponse(request, "services.html", _ctx(request, services=rows, ingest_hint=hint))


@app.post("/admin/services/{service_id}/restart")
def admin_restart_form(request: Request, service_id: str):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    try:
        result = control.restart_service(found, service_id)
    except control.ControlError as exc:
        return _redirect("/admin", error=exc.message)
    notice = "Сервис перезапущен." if result["ok"] else "Перезапуск не удался."
    return _redirect("/admin", notice=notice)


@app.get("/admin/settings", response_class=HTMLResponse)
def settings_page(request: Request, notice: str = "", error: str = ""):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    settings = load_settings()
    settings.setdefault("llm_providers", [])
    settings.setdefault("llm_models", [])
    settings.setdefault("llm_agents", {agent: "" for agent in AGENTS})
    settings.setdefault("embeddings", {})
    provider_by_id = {
        row["id"]: row
        for row in settings["llm_providers"]
        if isinstance(row, dict) and row.get("id")
    }
    return TEMPLATES.TemplateResponse(
        request,
        "settings.html",
        _ctx(
            request,
            settings=settings,
            agents=AGENTS,
            provider_by_id=provider_by_id,
            notice=notice,
            error=error,
        ),
    )


@app.post("/admin/settings/providers")
def add_provider(
    request: Request,
    alias: str = Form(...),
    base_url: str = Form(...),
    api_key: str = Form(""),
):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    try:
        control.add_provider(found, alias, base_url, api_key)
    except control.ControlError as exc:
        return _redirect("/admin/settings", error=exc.message)
    return _redirect("/admin/settings", notice="Провайдер добавлен")


@app.post("/admin/settings/providers/{provider_id}")
def update_provider(
    request: Request,
    provider_id: str,
    alias: str = Form(...),
    base_url: str = Form(...),
    api_key: str = Form(""),
    keep_key: str = Form(""),
):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    try:
        control.update_provider(found, provider_id, alias, base_url, api_key, keep_key == "1")
    except control.ControlError as exc:
        return _redirect("/admin/settings", error=exc.message)
    return _redirect("/admin/settings", notice="Провайдер сохранён")


@app.post("/admin/settings/providers/{provider_id}/delete")
def delete_provider(request: Request, provider_id: str):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    try:
        control.delete_provider(found, provider_id)
    except control.ControlError as exc:
        return _redirect("/admin/settings", error=exc.message)
    return _redirect("/admin/settings", notice="Провайдер удалён")


@app.post("/admin/settings/providers/{provider_id}/check")
def check_provider(request: Request, provider_id: str):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    try:
        ok, detail = control.check_provider(found, provider_id)
    except control.ControlError as exc:
        return _redirect("/admin/settings", error=exc.message)
    return _redirect("/admin/settings", notice=detail) if ok else _redirect("/admin/settings", error=detail)


@app.post("/admin/settings/models")
def add_model(
    request: Request,
    alias: str = Form(...),
    provider_id: str = Form(...),
    model: str = Form(...),
):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    try:
        control.add_model(found, alias, provider_id, model)
    except control.ControlError as exc:
        return _redirect("/admin/settings", error=exc.message)
    return _redirect("/admin/settings", notice="Модель добавлена")


@app.post("/admin/settings/models/{model_id}")
def update_model(
    request: Request,
    model_id: str,
    alias: str = Form(...),
    provider_id: str = Form(...),
    model: str = Form(...),
):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    try:
        control.update_model(found, model_id, alias, provider_id, model)
    except control.ControlError as exc:
        return _redirect("/admin/settings", error=exc.message)
    return _redirect("/admin/settings", notice="Модель сохранена")


@app.post("/admin/settings/models/{model_id}/delete")
def delete_model(request: Request, model_id: str):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    try:
        control.delete_model(found, model_id)
    except control.ControlError as exc:
        return _redirect("/admin/settings", error=exc.message)
    return _redirect("/admin/settings", notice="Модель удалена")


@app.post("/admin/settings/agents")
async def save_agents(request: Request):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    form = await request.form()
    selected = {agent: str(form.get(agent) or "") for agent in AGENTS}
    try:
        control.save_agents(found, selected)
    except control.ControlError as exc:
        return _redirect("/admin/settings", error=exc.message)
    return _redirect("/admin/settings", notice="Назначения агентов сохранены")


@app.post("/admin/settings/embeddings")
def save_embeddings(
    request: Request,
    base_url: str = Form(...),
    api_key: str = Form(""),
    keep_key: str = Form(""),
    model: str = Form(...),
    model_sntx: str = Form(""),
    model_confdoc: str = Form(""),
):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    try:
        notice = control.save_embeddings(found, {
            "base_url": base_url,
            "api_key": api_key,
            "keep_key": keep_key == "1",
            "model": model,
            "model_sntx": model_sntx,
            "model_confdoc": model_confdoc,
        })
    except control.ControlError as exc:
        return _redirect("/admin/settings", error=exc.message)
    return _redirect("/admin/settings", notice=notice)


@app.post("/admin/settings/embeddings/check")
def check_embeddings(request: Request):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    try:
        ok, detail = control.check_embeddings(found)
    except control.ControlError as exc:
        return _redirect("/admin/settings", error=exc.message)
    return _redirect("/admin/settings", notice=detail) if ok else _redirect("/admin/settings", error=detail)


@app.post("/admin/settings/reindex")
def reindex(request: Request):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    try:
        control.reindex_all(found)
    except control.ControlError as exc:
        return _redirect("/admin/configs", error=exc.message)
    return _redirect("/admin/configs", notice="Переиндексация conf-doc запущена. Справку sntx-sem пересоберите в её /admin.")


@app.get("/admin/configs", response_class=HTMLResponse)
def configs_page(request: Request, notice: str = "", error: str = ""):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    return TEMPLATES.TemplateResponse(
        request,
        "configs.html",
        _ctx(
            request,
            configs=registry.load(),
            notice=notice,
            error=error,
            embeddings=registry.embeddings_configured(),
        ),
    )


@app.post("/admin/configs/upload")
async def upload_config(request: Request, archive: UploadFile = File(...)):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    raw = await archive.read()
    try:
        row = control.upload_config(found, raw)
    except control.ControlError as exc:
        return _redirect("/admin/configs", error=exc.message)
    return _redirect("/admin/configs", notice=f"Конфигурация {row['product_name']} поставлена в индексацию")


@app.post("/admin/configs/{config_id}/delete")
def delete_config(request: Request, config_id: str):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    try:
        control.delete_config(found, config_id)
    except control.ControlError as exc:
        return _redirect("/admin/configs", error=exc.message)
    return _redirect("/admin/configs", notice="Удалено")


@app.post("/admin/configs/{config_id}/reindex")
def reindex_one(request: Request, config_id: str):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    try:
        control.reindex_config(found, config_id)
    except control.ControlError as exc:
        return _redirect("/admin/configs", error=exc.message)
    return _redirect("/admin/configs", notice="Индексация запущена")


@app.get("/admin/runs", response_class=HTMLResponse)
def admin_runs(request: Request):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    return TEMPLATES.TemplateResponse(request, "runs.html", _ctx(request, runs=runner.list_tasks()))


@app.get("/admin/runs/{run_id}", response_class=HTMLResponse)
def admin_run(request: Request, run_id: str):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    try:
        view = runner.task_view(run_id)
    except (ValueError, FileNotFoundError):
        raise HTTPException(404) from None
    return TEMPLATES.TemplateResponse(
        request,
        "run.html",
        _ctx(
            request,
            run_id=run_id,
            task=view["task"],
            status=view["status"],
            report=view["report"],
            cost=view["cost"],
            notes=view["notes"],
            artifact=view["artifact"],
            files=_out_files(view["folder"]),
        ),
    )


@app.get("/admin/runs/{run_id}/artifact")
def admin_download_artifact(request: Request, run_id: str):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    try:
        info = runner.artifact_info(run_id)
    except ValueError:
        raise HTTPException(404) from None
    if info is None:
        raise HTTPException(404, "бинарник не собран")
    return FileResponse(info["path"], filename=info["filename"])


@app.get("/admin/runs/{run_id}/sources.zip")
def download_sources(request: Request, run_id: str):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    try:
        folder = runner.sources_dir(run_id)
    except ValueError:
        raise HTTPException(404) from None
    if folder is None:
        raise HTTPException(404, "каталог исходников не найден")
    return _zip_dir(folder, f"{run_id}-sources.zip")


@app.get("/admin/runs/{run_id}/file")
def run_file(request: Request, run_id: str, path: str):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    try:
        run_dir = runner.task_dir(run_id)
    except ValueError:
        raise HTTPException(404) from None
    root = run_dir.resolve()
    target = (run_dir / path).resolve()
    if target != root and not str(target).startswith(str(root) + "\\") and not str(target).startswith(str(root) + "/"):
        raise HTTPException(404)
    if not target.is_file():
        raise HTTPException(404)
    text = target.read_text(encoding="utf-8", errors="replace")
    if len(text) > 200_000:
        text = text[:200_000] + "\n…обрезано"
    return HTMLResponse(f"<pre>{_escape(text)}</pre>")


@app.get("/admin/runs/{run_id}/cfe.zip")
def download_cfe(request: Request, run_id: str, kind: str = "cfe"):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    try:
        runner.task_dir(run_id)
    except ValueError:
        raise HTTPException(404) from None
    if kind == "cfe-tests":
        packed = (
            runner.task_dir(run_id)
            / "project"
            / ".kuibysheff"
            / "homes"
            / run_id
            / "yaxunit"
            / "out"
            / "cfe-tests"
        )
        if not packed.is_dir():
            raise HTTPException(404, "каталог не найден")
        return _zip_dir(packed, f"{run_id}-cfe-tests.zip")
    packed = runner.coder_sources(run_id)
    if packed is None:
        raise HTTPException(404, "каталог не найден")
    return _zip_dir(packed, f"{run_id}-src.zip")


@app.get("/admin/jobs/{job_id}", response_class=HTMLResponse)
def admin_job_page(request: Request, job_id: str):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    return TEMPLATES.TemplateResponse(request, "job.html", _ctx(request, job_id=job_id))


@app.get("/admin/jobs/{job_id}/meta")
def admin_job_meta(request: Request, job_id: str):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        raise HTTPException(401)
    meta = runner.job_meta(job_id)
    if meta.get("artifact_url"):
        meta["artifact_url"] = f"/admin/runs/{job_id}/artifact"
    meta["page_url"] = f"/admin/runs/{job_id}"
    return meta


@app.get("/admin/jobs/{job_id}/events")
async def admin_job_events(request: Request, job_id: str):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        raise HTTPException(401)

    async def stream():
        offset = 0
        idle = 0
        while True:
            chunk, offset = runner.read_log(job_id, offset)
            if chunk:
                idle = 0
                for line in chunk.splitlines():
                    yield f"data: {json.dumps(line, ensure_ascii=False)}\n\n"
            else:
                idle += 1
            status = runner.job_status(job_id)
            if status in _TERMINAL and idle > 2:
                yield f"event: end\ndata: {status}\n\n"
                return
            if idle > 3600:
                return
            await asyncio.sleep(0.7)

    return StreamingResponse(stream(), media_type="text/event-stream")


@app.post("/admin/jobs/stop")
def stop_job(request: Request):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    control.stop_job(found)
    return RedirectResponse("/admin", status_code=303)


@app.get("/admin/tokens", response_class=HTMLResponse)
def tokens_page(request: Request, notice: str = "", error: str = "", issued: str = ""):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    return TEMPLATES.TemplateResponse(
        request,
        "tokens.html",
        _ctx(request, tokens=auth.list_clients(), notice=notice, error=error, issued=issued),
    )


@app.post("/admin/tokens")
def create_token(request: Request, label: str = Form("")):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    issued = control.issue_client(found, label)
    return TEMPLATES.TemplateResponse(
        request,
        "tokens.html",
        _ctx(request, tokens=auth.list_clients(), notice="Токен выпущен. Сохраните его: повторно он не показывается.", error="", issued=issued["token"]),
    )


@app.post("/admin/tokens/{token_id}/revoke")
def revoke_token(request: Request, token_id: str):
    found = _operator(request)
    if isinstance(found, RedirectResponse):
        return found
    try:
        control.revoke_client(found, token_id)
    except control.ControlError as exc:
        return _redirect("/admin/tokens", error=exc.message)
    return _redirect("/admin/tokens", notice="Токен отозван")


def _zip_dir(root: Path, filename: str) -> StreamingResponse:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as bundle:
        for file in root.rglob("*"):
            if file.is_file():
                bundle.write(file, file.relative_to(root).as_posix())
    buffer.seek(0)
    return StreamingResponse(
        buffer,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _out_files(run_dir: Path) -> list[str]:
    files = []
    root_names = {"report.json", "cost.json", "NOTES.md", "build.log", "portal.log", "task.json", "status.json"}
    for dirpath, dirnames, filenames in os.walk(run_dir):
        dirnames[:] = [name for name in dirnames if name not in {"cf", "__pycache__"}]
        for name in filenames:
            path = Path(dirpath) / name
            rel = path.relative_to(run_dir).as_posix()
            if name in root_names or "/out/" in f"/{rel}" or "/logs/" in f"/{rel}" or rel.startswith("logs/") or rel.startswith("artifact/"):
                files.append(rel)
    return sorted(files)[:400]


def _escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
