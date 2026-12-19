"""Operations shared by the HTML portal and the remote admin/client API."""

from __future__ import annotations

import io
import json
import os
import re
import shutil
import subprocess
import threading
import zipfile
from pathlib import Path

from web import auth, checks, jobstate, registry, runner, services
from web.auth import Principal
from web.cfmeta import dump_root
from web.filesetup import (
    AGENTS,
    DATA,
    find_model,
    find_provider,
    load_settings,
    new_entity_id,
    save_settings,
    write_service_configs,
)

RESTARTABLE = ("code-index", "conf-doc", "sntx-sem", "searxng", "mcp-searxng")
_PATH = re.compile(r"([A-Za-z]:\\[^\s\"']+|/(?:data|app|opt|home|Users|tmp|var)[^\s\"']*)")
_SECRET = re.compile(r"(KBSHFF_\w*TOKEN\w*|api_key|Bearer\s+\S+)", re.IGNORECASE)


class ControlError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


def _operator(principal: Principal) -> None:
    if principal is None or principal.role != "operator":
        raise ControlError(403, "нужен оператор")


def _client(principal: Principal) -> None:
    if principal is None or principal.role != "client":
        raise ControlError(403, "нужен клиентский токен")


def redact(text: str) -> str:
    """Drop host paths and secrets. Keeps newlines so a log stays readable."""
    cleaned = _PATH.sub("", text or "")
    return _SECRET.sub("", cleaned)


def public_error(text: str) -> str:
    cleaned = re.sub(r"\s+", " ", redact(text)).strip()
    return cleaned[:500]


def catalog() -> list[dict]:
    items = []
    for row in registry.load():
        status = str(row.get("status") or "")
        items.append({
            "id": row.get("id") or "",
            "product_name": row.get("product_name") or row.get("id") or "",
            "status": status,
            "ready": status == "ready",
        })
    return items


def create_request(principal: Principal, spec: dict) -> dict:
    _client(principal)
    if not services.platform_bins():
        raise ControlError(400, "платформа не смонтирована: нужны ibcmd и 1cv8")
    kind = str(spec.get("artifact") or "cfe").strip().lower()
    if kind not in runner.ARTIFACTS:
        raise ControlError(400, "неизвестный вид результата")
    row = registry.get(str(spec.get("config_id") or ""))
    if row is None:
        raise ControlError(404, "конфигурация не найдена")
    title = str(spec.get("title") or "").strip()
    brief = str(spec.get("brief") or "")
    if not title or not brief.strip():
        raise ControlError(400, "нужны заголовок и текст задачи")
    try:
        runner.provider_bindings()
    except ValueError as exc:
        raise ControlError(400, str(exc)) from exc
    job = runner.submit({
        "title": title,
        "brief": brief,
        "artifact": kind,
        "config_id": row["id"],
        "product_id": row["product_id"],
        "product_name": row["product_name"],
        "cf_dir": row["path"],
        "conf_name": row.get("conf_name") or "",
        "with_searxng": bool(spec.get("with_searxng", True)),
        "require_platform": bool(spec.get("require_platform")) and kind == "cfe",
        "client_id": principal.client_id,
    })
    return client_request(principal, job["id"])


def list_requests(principal: Principal) -> list[dict]:
    _client(principal)
    rows = []
    for row in runner.list_tasks():
        if row.get("client_id") != principal.client_id:
            continue
        rows.append({
            "id": row["id"],
            "title": row["title"],
            "artifact": row["artifact"],
            "status": row["status"],
            "product_name": row.get("product") or "",
        })
    return rows


def _owned_status(principal: Principal, job_id: str) -> tuple[Path, dict]:
    try:
        folder = runner.task_dir(job_id)
    except ValueError as exc:
        raise ControlError(404, "заявка не найдена") from exc
    if not folder.is_dir() or not (folder / "status.json").is_file():
        raise ControlError(404, "заявка не найдена")
    status = jobstate.read(folder)
    owner = str(status.get("client_id") or "")
    if principal.role != "client" or not owner or owner != principal.client_id:
        raise ControlError(404, "заявка не найдена")
    return folder, status


def client_request(principal: Principal, job_id: str) -> dict:
    _folder, status = _owned_status(principal, job_id)
    info = runner.artifact_info(job_id)
    task = {}
    task_path = _folder / "task.json"
    if task_path.is_file():
        try:
            loaded = json.loads(task_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                task = loaded
        except json.JSONDecodeError:
            task = {}
    return {
        "id": job_id,
        "title": status.get("title") or task.get("title") or "",
        "brief": task.get("brief") or "",
        "artifact": status.get("artifact") or task.get("artifact") or "",
        "config_id": status.get("config_id") or "",
        "product_name": status.get("product_name") or "",
        "status": runner.job_status(job_id),
        "error": public_error(str(status.get("error") or "")),
        "stages": status.get("stages") or [],
        "artifact_ready": bool(info),
        "filename": info["filename"] if info else "",
    }


def client_events(principal: Principal, job_id: str, offset: int) -> tuple[list[str], int, str]:
    folder, _status = _owned_status(principal, job_id)
    lines, new_offset = jobstate.read_events(folder, offset)
    return lines, new_offset, runner.job_status(job_id)


def client_artifact(principal: Principal, job_id: str) -> dict:
    _owned_status(principal, job_id)
    info = runner.artifact_info(job_id)
    if info is None:
        raise ControlError(404, "бинарник не собран")
    return info


def _job_scope(principal: Principal, job_id: str) -> Path:
    if principal.role == "operator":
        pass
    elif principal.role == "job" and principal.job_id == job_id:
        pass
    else:
        raise ControlError(403, "нет доступа к заявке")
    try:
        folder = runner.task_dir(job_id)
    except ValueError as exc:
        raise ControlError(404, "заявка не найдена") from exc
    if not folder.is_dir() or not (folder / "status.json").is_file():
        raise ControlError(404, "заявка не найдена")
    return folder


def job_status_view(principal: Principal, job_id: str) -> dict:
    folder = _job_scope(principal, job_id)
    status = jobstate.read(folder)
    info = runner.artifact_info(job_id)
    return {
        "id": job_id,
        "title": status.get("title") or "",
        "artifact": status.get("artifact") or "",
        "config_id": status.get("config_id") or "",
        "product_name": status.get("product_name") or "",
        "status": runner.job_status(job_id),
        "error": str(status.get("error") or ""),
        "stages": status.get("stages") or [],
        "artifact_ready": bool(info),
        "filename": info["filename"] if info else "",
    }


def job_log(principal: Principal, job_id: str, offset: int) -> dict:
    _job_scope(principal, job_id)
    text, new_offset = runner.read_log(job_id, offset)
    return {"text": text, "offset": new_offset}


def record_event(principal: Principal, job_id: str, stage: str, state: str) -> dict:
    _operator(principal)
    if state not in {"pending", "started", "finished", "failed"}:
        raise ControlError(400, "неизвестное состояние")
    if not stage or "/" in stage or "\\" in stage:
        raise ControlError(400, "некорректная стадия")
    try:
        folder = runner.task_dir(job_id)
    except ValueError as exc:
        raise ControlError(404, "заявка не найдена") from exc
    if not (folder / "status.json").is_file():
        raise ControlError(404, "заявка не найдена")
    return jobstate.append_event(folder, stage, state)


def register_artifact(principal: Principal, job_id: str) -> dict:
    _operator(principal)
    try:
        folder = runner.task_dir(job_id)
    except ValueError as exc:
        raise ControlError(404, "заявка не найдена") from exc
    if not folder.is_dir():
        raise ControlError(404, "заявка не найдена")
    info = runner.artifact_info(job_id)
    if info is None:
        raise ControlError(404, "бинарник не собран")
    jobstate.update(folder, artifact_ready=True, artifact_name=info["filename"])
    return {"ready": True, "filename": info["filename"]}


def services_view(principal: Principal) -> list[dict]:
    if principal.role not in {"operator", "job"}:
        raise ControlError(403, "нет доступа")
    full = principal.role == "operator"
    rows = []
    for item in services.collect():
        detail = str(item.get("detail") or "")
        if not full:
            detail = "ok" if item.get("ok") else "down"
        rows.append({
            "id": item.get("id") or "",
            "ok": bool(item.get("ok")),
            "detail": detail,
        })
    return rows


def restart_service(principal: Principal, service_id: str) -> dict:
    _operator(principal)
    if service_id not in RESTARTABLE:
        raise ControlError(404, "сервис не найден")
    return {"id": service_id, "ok": supervisor_restart(service_id)}


def supervisor_restart(*names: str) -> bool:
    try:
        result = subprocess.run(
            ["supervisorctl", "-c", "/app/docker/supervisord.conf", "restart", *names],
            capture_output=True,
            text=True,
            timeout=40,
        )
        return result.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def reindex_job(principal: Principal, job_id: str) -> dict:
    folder = _job_scope(principal, job_id)
    if principal.role == "job" and principal.job_id != job_id:
        raise ControlError(403, "нет доступа к заявке")
    status = jobstate.read(folder)
    config_id = str(status.get("config_id") or "")
    if principal.role == "job" and principal.config_id and principal.config_id != config_id:
        raise ControlError(403, "нет доступа к конфигурации заявки")
    row = registry.get(config_id)
    if row is None:
        raise ControlError(404, "конфигурация не найдена")
    threading.Thread(target=registry.index_config, args=(row,), daemon=True).start()
    return {"config_id": config_id, "status": "indexing"}


def reindex_config(principal: Principal, config_id: str) -> None:
    _operator(principal)
    row = registry.get(config_id)
    if row is None:
        raise ControlError(404, "конфигурация не найдена")
    threading.Thread(target=registry.index_config, args=(row,), daemon=True).start()


def reindex_all(principal: Principal) -> None:
    _operator(principal)
    registry.reindex_all()


def delete_config(principal: Principal, config_id: str) -> None:
    _operator(principal)
    try:
        registry.delete(config_id)
    except ValueError as exc:
        raise ControlError(400, str(exc)) from exc


def upload_config(principal: Principal, raw: bytes) -> dict:
    _operator(principal)
    if not raw:
        raise ControlError(400, "пустой файл")
    tmp = DATA / "configs" / "_upload"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as bundle:
            _safe_extract(bundle, tmp)
    except zipfile.BadZipFile as exc:
        shutil.rmtree(tmp, ignore_errors=True)
        raise ControlError(400, f"не zip: {exc}") from exc
    except ControlError:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    if dump_root(tmp) is None:
        shutil.rmtree(tmp, ignore_errors=True)
        raise ControlError(400, "В архиве нет Configuration.xml")
    try:
        return registry.register_upload(tmp)
    except Exception as exc:
        shutil.rmtree(tmp, ignore_errors=True)
        raise ControlError(400, str(exc)) from exc


def stop_job(principal: Principal) -> None:
    _operator(principal)
    runner.stop()


def issue_client(principal: Principal, label: str) -> dict:
    _operator(principal)
    return auth.issue_client(label)


def revoke_client(principal: Principal, token_id: str) -> None:
    _operator(principal)
    if not auth.revoke_client(token_id):
        raise ControlError(404, "токен не найден")


def list_client_tokens(principal: Principal) -> list[dict]:
    _operator(principal)
    return auth.list_clients()


def settings_view(principal: Principal) -> dict:
    _operator(principal)
    settings = load_settings()
    providers = []
    for row in settings.get("llm_providers") or []:
        if not isinstance(row, dict):
            continue
        providers.append({
            "id": row.get("id") or "",
            "alias": row.get("alias") or "",
            "base_url": row.get("base_url") or "",
            "api_key_set": bool(row.get("api_key")),
        })
    models = []
    for row in settings.get("llm_models") or []:
        if not isinstance(row, dict):
            continue
        models.append({
            "id": row.get("id") or "",
            "alias": row.get("alias") or "",
            "provider_id": row.get("provider_id") or "",
            "model": row.get("model") or "",
        })
    emb = settings.get("embeddings") if isinstance(settings.get("embeddings"), dict) else {}
    return {
        "providers": providers,
        "models": models,
        "agents": settings.get("llm_agents") if isinstance(settings.get("llm_agents"), dict) else {},
        "embeddings": {
            "base_url": emb.get("base_url") or "",
            "model": emb.get("model") or "",
            "model_sntx": emb.get("model_sntx") or "",
            "model_confdoc": emb.get("model_confdoc") or "",
            "api_key_set": bool(emb.get("api_key")),
        },
    }


def add_provider(principal: Principal, alias: str, base_url: str, api_key: str) -> dict:
    _operator(principal)
    settings = load_settings()
    providers = settings.setdefault("llm_providers", [])
    existing = {str(row.get("id") or "") for row in providers if isinstance(row, dict)}
    provider_id = new_entity_id(alias, existing, "provider")
    row = {
        "id": provider_id,
        "alias": alias.strip() or provider_id,
        "base_url": base_url.strip() or "https://api.openai.com/v1",
        "api_key": api_key.strip(),
    }
    providers.append(row)
    save_settings(settings)
    return {"id": provider_id, "alias": row["alias"], "base_url": row["base_url"], "api_key_set": bool(row["api_key"])}


def update_provider(principal: Principal, provider_id: str, alias: str, base_url: str, api_key: str, keep_key: bool) -> None:
    _operator(principal)
    settings = load_settings()
    row = find_provider(settings, provider_id)
    if row is None:
        raise ControlError(404, "провайдер не найден")
    row["alias"] = alias.strip() or provider_id
    row["base_url"] = base_url.strip() or "https://api.openai.com/v1"
    if api_key.strip():
        row["api_key"] = api_key.strip()
    elif not keep_key:
        row["api_key"] = ""
    save_settings(settings)


def delete_provider(principal: Principal, provider_id: str) -> None:
    _operator(principal)
    settings = load_settings()
    models = [
        row for row in (settings.get("llm_models") or [])
        if isinstance(row, dict) and row.get("provider_id") == provider_id
    ]
    if models:
        raise ControlError(400, "сначала удалите модели этого провайдера")
    providers = settings.setdefault("llm_providers", [])
    settings["llm_providers"] = [
        row for row in providers if not (isinstance(row, dict) and row.get("id") == provider_id)
    ]
    save_settings(settings)


def check_provider(principal: Principal, provider_id: str) -> tuple[bool, str]:
    _operator(principal)
    settings = load_settings()
    row = find_provider(settings, provider_id)
    if row is None:
        raise ControlError(404, "провайдер не найден")
    return checks.check_models(row.get("base_url") or "", row.get("api_key") or "")


def add_model(principal: Principal, alias: str, provider_id: str, model: str) -> dict:
    _operator(principal)
    settings = load_settings()
    if find_provider(settings, provider_id) is None:
        raise ControlError(404, "провайдер не найден")
    models = settings.setdefault("llm_models", [])
    existing = {str(row.get("id") or "") for row in models if isinstance(row, dict)}
    model_id = new_entity_id(alias, existing, "model")
    row = {
        "id": model_id,
        "alias": alias.strip() or model_id,
        "provider_id": provider_id,
        "model": model.strip(),
    }
    models.append(row)
    save_settings(settings)
    return row


def update_model(principal: Principal, model_id: str, alias: str, provider_id: str, model: str) -> None:
    _operator(principal)
    settings = load_settings()
    row = find_model(settings, model_id)
    if row is None:
        raise ControlError(404, "модель не найдена")
    if find_provider(settings, provider_id) is None:
        raise ControlError(404, "провайдер не найден")
    row["alias"] = alias.strip() or model_id
    row["provider_id"] = provider_id
    row["model"] = model.strip()
    save_settings(settings)


def delete_model(principal: Principal, model_id: str) -> None:
    _operator(principal)
    settings = load_settings()
    agents = settings.get("llm_agents") if isinstance(settings.get("llm_agents"), dict) else {}
    used_by = [agent for agent, selected in agents.items() if selected == model_id]
    if used_by:
        raise ControlError(400, "модель выбрана у агентов: " + ", ".join(used_by))
    models = settings.setdefault("llm_models", [])
    settings["llm_models"] = [
        row for row in models if not (isinstance(row, dict) and row.get("id") == model_id)
    ]
    save_settings(settings)


def save_agents(principal: Principal, selected: dict[str, str]) -> None:
    _operator(principal)
    settings = load_settings()
    agents = settings.setdefault("llm_agents", {})
    model_ids = {str(row.get("id") or "") for row in (settings.get("llm_models") or []) if isinstance(row, dict)}
    for agent in AGENTS:
        choice = str(selected.get(agent) or "").strip()
        if choice and choice not in model_ids:
            raise ControlError(400, f"модель для {agent} не найдена")
        agents[agent] = choice
    save_settings(settings)


def save_embeddings(principal: Principal, fields: dict) -> str:
    _operator(principal)
    settings = load_settings()
    previous = json.dumps(settings.get("embeddings") or {}, sort_keys=True)
    emb = settings.setdefault("embeddings", {})
    emb["base_url"] = str(fields.get("base_url") or "").strip()
    api_key = str(fields.get("api_key") or "")
    if api_key.strip():
        emb["api_key"] = api_key.strip()
    elif not fields.get("keep_key"):
        emb["api_key"] = ""
    emb["model"] = str(fields.get("model") or "").strip()
    emb["model_sntx"] = str(fields.get("model_sntx") or "").strip()
    emb["model_confdoc"] = str(fields.get("model_confdoc") or "").strip()
    save_settings(settings)
    write_service_configs(settings)
    restarted = supervisor_restart("sntx-sem", "conf-doc")
    changed = previous != json.dumps(emb, sort_keys=True)
    notice = "Эмбеддинги сохранены, сервисы перезапущены." if restarted else "Эмбеддинги сохранены, перезапуск не удался."
    if changed:
        notice += " Если модель или размерность изменились, старые индексы несовместимы — переиндексируйте."
    return notice


def check_embeddings(principal: Principal) -> tuple[bool, str]:
    _operator(principal)
    emb = load_settings().get("embeddings") or {}
    model = emb.get("model_confdoc") or emb.get("model") or "text-embedding-3-small"
    return checks.check_embeddings(emb.get("base_url") or "", emb.get("api_key") or "", model)


def list_configs(principal: Principal) -> list[dict]:
    _operator(principal)
    return registry.load()


def _safe_extract(bundle: zipfile.ZipFile, dest: Path) -> None:
    root = dest.resolve()
    for info in bundle.infolist():
        target = (root / info.filename).resolve()
        if target != root and not str(target).startswith(str(root) + "\\") and not str(target).startswith(str(root) + "/"):
            raise ControlError(400, f"недопустимый путь в архиве: {info.filename}")
    bundle.extractall(root)


def harness_env(job: dict) -> dict[str, str]:
    """Environment for one orchestrator process. The job token is not the operator token."""
    url = os.environ.get("KBSHFF_ADMIN_URL") or "http://127.0.0.1:18080"
    env = {
        "KBSHFF_ADMIN_URL": url.rstrip("/"),
        "KBSHFF_OPERATOR_TOKEN": auth.operator_token(),
        "KBSHFF_JOB_ID": str(job.get("id") or ""),
        "KBSHFF_CONFIG_ID": str(job.get("config_id") or ""),
        "KBSHFF_SERVICE_ADMIN_PY": str(runner.APP / "harness" / "tools" / "service_admin.py"),
    }
    job_id = str(job.get("id") or "")
    token = auth.read_job_token(job_id)
    if token:
        env["KBSHFF_JOB_TOKEN"] = token
        env["KBSHFF_JOB_TOKEN_FILE"] = str(auth.job_token_path(job_id))
    pythonpath = os.environ.get("PYTHONPATH") or ""
    env["PYTHONPATH"] = str(runner.APP) + (os.pathsep + pythonpath if pythonpath else "")
    repo = os.environ.get("REPO_ROOT") or str(runner.APP)
    env["REPO_ROOT"] = repo
    return env
