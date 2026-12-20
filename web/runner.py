"""One live-eval at a time. Each web task keeps its own folder under /data/tasks."""

from __future__ import annotations

import json
import os
import signal
import subprocess
import threading
import time
import uuid
from pathlib import Path

from web import auth, jobstate
from web.filesetup import AGENTS, APP, DATA, agent_env_suffix, load_settings, resolve_agent_provider

# Упаковка .cfe/.epf/.erf — СборкаАртефакта.os из coder/out/src (агент implementer не нужен).
ARTIFACTS = {
    "cfe": ["analyst", "architect", "yaxunit", "coder", "review"],
    "epf": ["analyst", "coder"],
    "erf": ["analyst", "coder"],
}

_lock = threading.Lock()
_queue: list[dict] = []
_current: dict | None = None
_process: subprocess.Popen | None = None
_worker_started = False
_known: dict[str, dict] = {}


def task_dir(task_id: str) -> Path:
    if not task_id or task_id in {".", ".."} or "/" in task_id or "\\" in task_id:
        raise ValueError("недопустимый id задачи")
    for bucket in ("tasks", "runs"):
        root = (DATA / bucket).resolve()
        path = (root / task_id).resolve()
        if path != root and not str(path).startswith(str(root) + os.sep):
            raise ValueError("недопустимый id задачи")
        if path.is_dir():
            return path
    return (DATA / "tasks" / task_id).resolve()


def snapshot() -> dict:
    with _lock:
        return {
            "current": _public(_current) if _current else None,
            "queued": [_public(item) for item in _queue],
        }


def submit(spec: dict) -> dict:
    kind = spec.get("artifact") or "cfe"
    if kind not in ARTIFACTS:
        raise ValueError("неизвестный вид результата")
    job = {
        "id": time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6],
        "title": spec["title"],
        "brief": spec["brief"],
        "artifact": kind,
        "config_id": spec["config_id"],
        "product_id": spec["product_id"],
        "product_name": spec["product_name"],
        "cf_dir": spec["cf_dir"],
        "conf_name": spec["conf_name"],
        "with_searxng": bool(spec.get("with_searxng", True)),
        "require_platform": bool(spec.get("require_platform")),
        "status": "queued",
        "error": "",
        "run_dir": "",
        "exit_code": None,
        "log": "",
        "client_id": spec.get("client_id") or "",
    }
    folder = task_dir(job["id"])
    folder.mkdir(parents=True, exist_ok=True)
    log_path = folder / "portal.log"
    log_path.write_text("", encoding="utf-8")
    job["log"] = str(log_path)
    job["run_dir"] = str(folder)
    _write_task_json(job)
    _write_status(job)
    if job.get("client_id"):
        auth.issue_job_token(job["id"], job.get("config_id") or "")
    with _lock:
        _known[job["id"]] = job
        _queue.append(job)
        _ensure_worker()
    return _public(job)


def stop() -> None:
    global _process
    with _lock:
        proc = _process
    if proc is None or proc.poll() is not None:
        return
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except OSError:
        proc.terminate()


def reconcile_disk() -> None:
    """A restart drops the in-memory queue. Mark leftover running tasks."""
    root = DATA / "tasks"
    if not root.is_dir():
        return
    for child in root.iterdir():
        if not child.is_dir():
            continue
        path = child / "status.json"
        if not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        if not isinstance(data, dict):
            continue
        if data.get("status") in {"queued", "running"}:
            data["status"] = "interrupted"
            data["error"] = "процесс портала перезапущен"
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            auth.revoke_job(child.name)


def list_tasks() -> list[dict]:
    rows: list[dict] = []
    seen: set[str] = set()
    for bucket in ("tasks", "runs"):
        root = DATA / bucket
        if not root.is_dir():
            continue
        for child in sorted((item for item in root.iterdir() if item.is_dir()), key=lambda item: item.name, reverse=True):
            if child.name in seen or child.name in {"LATEST"}:
                continue
            status = _read_json(child / "status.json")
            task = _read_json(child / "task.json")
            report = _read_json(child / "report.json")
            cost = _read_json(child / "cost.json")
            if not status and not task and not report:
                continue
            seen.add(child.name)
            total = (cost.get("total") or {}) if isinstance(cost.get("total"), dict) else {}
            title = status.get("title") or task.get("title") or ""
            if not title and isinstance(report.get("tasks"), list) and report["tasks"]:
                first = report["tasks"][0] if isinstance(report["tasks"][0], dict) else {}
                title = str(first.get("id") or first.get("title") or "")
            artifact = status.get("artifact") or task.get("artifact") or ""
            if not artifact and isinstance(report.get("tasks"), list) and report["tasks"]:
                first = report["tasks"][0] if isinstance(report["tasks"][0], dict) else {}
                artifact = str(first.get("artifact") or "")
            if report.get("failed") == 0 and report.get("passed"):
                derived = "passed"
            elif report.get("failed"):
                derived = "failed"
            else:
                derived = "finished"
            rows.append({
                "id": child.name,
                "title": title or child.name,
                "artifact": artifact,
                "product": report.get("product") or status.get("product_name") or "",
                "status": status.get("status") or derived,
                "passed": report.get("passed"),
                "failed": report.get("failed"),
                "total_tasks": report.get("total"),
                "tokens": total.get("total_tokens"),
                "elapsed_ms": total.get("elapsed_ms"),
                "client_id": status.get("client_id") or "",
            })
    return rows


def task_view(task_id: str) -> dict:
    folder = task_dir(task_id)
    if not folder.is_dir():
        raise FileNotFoundError(task_id)
    return {
        "id": task_id,
        "folder": folder,
        "status": _read_json(folder / "status.json"),
        "task": _read_json(folder / "task.json"),
        "report": _read_json(folder / "report.json"),
        "cost": _read_json(folder / "cost.json"),
        "notes": _read_text(folder / "NOTES.md"),
        "artifact": artifact_info(task_id),
    }


def coder_sources(task_id: str) -> Path | None:
    folder = task_dir(task_id)
    candidates = [
        folder / "project" / ".kuibysheff" / "homes" / task_id / "coder" / "out" / "src",
    ]
    # Harness CLI run: <run>/<task-id>/project/.kuibysheff/homes/<task-id>/coder/out/src
    for child in folder.iterdir() if folder.is_dir() else []:
        if child.is_dir() and child.name not in {"logs", "artifact", "project"}:
            candidates.append(
                child / "project" / ".kuibysheff" / "homes" / child.name / "coder" / "out" / "src"
            )
            candidates.append(folder / "project" / ".kuibysheff" / "homes" / child.name / "coder" / "out" / "src")
    for home in candidates:
        if home.is_dir():
            return home
    return None


def artifact_info(task_id: str) -> dict | None:
    folder = task_dir(task_id)
    arts = [folder / "artifact"]
    if folder.is_dir():
        for child in folder.iterdir():
            if child.is_dir():
                arts.append(child / "artifact")
    found = None
    art = None
    for candidate in arts:
        for ext in (".cfe", ".epf", ".erf"):
            path = candidate / f"result{ext}"
            if path.is_file() and path.stat().st_size > 0:
                found = path
                art = candidate
                break
        if found is not None:
            break
    if found is None or art is None:
        return None
    meta = _read_json(art / "meta.json")
    filename = str(meta.get("filename") or found.name)
    if "/" in filename or "\\" in filename or filename in {"", ".", ".."}:
        filename = found.name
    return {"path": found, "filename": filename, "kind": meta.get("kind") or found.suffix.lstrip(".")}


def sources_dir(task_id: str) -> Path | None:
    return coder_sources(task_id)


def _ensure_worker() -> None:
    global _worker_started
    if _worker_started:
        return
    _worker_started = True
    threading.Thread(target=_loop, name="eval-worker", daemon=True).start()


def _loop() -> None:
    global _current, _process
    while True:
        with _lock:
            if not _queue:
                _current = None
                _worker_started_reset()
                return
            job = _queue.pop(0)
            job["status"] = "running"
            _current = job
        _write_status(job)
        try:
            _run(job)
        except Exception as exc:
            job["status"] = "error"
            job["error"] = str(exc)
            _append(job, f"\nERROR: {exc}\n")
            _write_status(job)
        finally:
            with _lock:
                _process = None
                if job.get("status") == "running":
                    job["status"] = "finished"
                    _write_status(job)
            if job.get("status") in {"passed", "failed", "error", "finished", "interrupted", "done"}:
                try:
                    auth.revoke_job(job["id"])
                except Exception:
                    pass


def _worker_started_reset() -> None:
    global _worker_started
    _worker_started = False


def _run(job: dict) -> None:
    global _process
    folder = task_dir(job["id"])
    folder.mkdir(parents=True, exist_ok=True)
    _write_task_json(job)
    kind = job["artifact"]
    repo = str(APP)
    cmd = [
        os.environ.get("OSCRIPT_BIN", "oscript"),
        "-encoding=utf-8",
        str(APP / "harness" / "run.os"),
        "--repo-root", repo,
        "--bank-dir", str(folder),
        "--task-id", job["id"],
        "--cf-dir", job["cf_dir"],
        "--runs-root", str(folder),
        "--run-dir", str(folder),
        "--product-id", job["product_id"],
        "--product-name", job["product_name"],
        "--skip-build",
        "--build-artifact",
        "--ib-cache", str(DATA / "ibs" / _safe_cache_id(job["config_id"])),
    ]
    if job.get("conf_name"):
        cmd.extend(["--conf-doc-configuration", job["conf_name"]])
    if job["with_searxng"]:
        cmd.append("--with-searxng")
    if job["require_platform"] and kind == "cfe":
        cmd.append("--require-platform")
    env = os.environ.copy()
    env.update(_provider_env())
    env["KUIBYSHEFF_ALLOW_UNSANDBOXED_MCP"] = "1"
    from web import control
    env.update(control.harness_env(job))
    _append(job, "$ " + " ".join(cmd) + "\n")
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        env=env,
        start_new_session=True,
        cwd=repo,
    )
    with _lock:
        _process = proc
    assert proc.stdout is not None
    for line in proc.stdout:
        _append(job, line)
    code = proc.wait()
    job["run_dir"] = str(folder)
    job["exit_code"] = code
    job["status"] = "passed" if code == 0 else "failed"
    _append(job, f"\nexit {code}\n")
    _write_status(job)


def _write_task_json(job: dict) -> None:
    folder = task_dir(job["id"])
    task = {
        "id": job["id"],
        "title": job["title"],
        "brief": job["brief"],
        "artifact": job["artifact"],
        "stages": list(ARTIFACTS[job["artifact"]]),
        "expect": {},
    }
    (folder / "task.json").write_text(json.dumps(task, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _write_status(job: dict) -> None:
    folder = task_dir(job["id"])
    folder.mkdir(parents=True, exist_ok=True)
    current = jobstate.update(
        folder,
        id=job["id"],
        title=job.get("title") or "",
        artifact=job.get("artifact") or "",
        config_id=job.get("config_id") or "",
        product_name=job.get("product_name") or "",
        client_id=job.get("client_id") or "",
        status=job.get("status") or "",
        error=job.get("error") or "",
        exit_code=job.get("exit_code"),
    )
    if not current.get("stages"):
        kind = job.get("artifact") or ""
        if kind in ARTIFACTS:
            jobstate.update(
                folder,
                stages=[{"stage": name, "state": "pending"} for name in ARTIFACTS[kind]],
            )


def _safe_cache_id(config_id: str) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in str(config_id)).strip("-")
    return cleaned or "config"


def provider_bindings(settings: dict | None = None) -> dict[str, dict]:
    data = settings if settings is not None else load_settings()
    return {agent: resolve_agent_provider(data, agent) for agent in AGENTS}


def _provider_env() -> dict[str, str]:
    bindings = provider_bindings()
    first = bindings[AGENTS[0]]
    env = {
        "KBSHFF_PROVIDER_BASE_URL": first["base_url"],
        "KBSHFF_PROVIDER_API_KEY_ENV": first["api_key_env"],
        "KBSHFF_PROVIDER_MODEL": first["model"] or "gpt-4o",
    }
    for agent, binding in bindings.items():
        suffix = agent_env_suffix(agent)
        env["KBSHFF_PROVIDER_BASE_URL_" + suffix] = binding["base_url"]
        env["KBSHFF_PROVIDER_MODEL_" + suffix] = binding["model"] or env["KBSHFF_PROVIDER_MODEL"]
        env["KBSHFF_PROVIDER_API_KEY_ENV_" + suffix] = binding["api_key_env"]
        env[binding["api_key_env"]] = binding["api_key"] or ""
    # Shared fallback key env also carries the first agent's secret for older paths.
    env[first["api_key_env"]] = first["api_key"] or env.get(first["api_key_env"], "")
    # Passed through so a portal job prices usage.cost in the operator's unit.
    for name in ("KBSHFF_BILLING_CURRENCY", "KBSHFF_LIMIT_MAX_COST"):
        value = os.environ.get(name, "").strip()
        if value:
            env[name] = value
    return env


def _append(job: dict, text: str) -> None:
    path = Path(job["log"])
    with path.open("a", encoding="utf-8") as handle:
        handle.write(text)


def _public(job: dict | None) -> dict | None:
    if job is None:
        return None
    return {key: job.get(key) for key in (
        "id", "title", "artifact", "config_id", "status", "error", "run_dir", "exit_code", "with_searxng", "require_platform", "client_id",
    )}


def read_log(job_id: str, offset: int) -> tuple[str, int]:
    folder_log = task_dir(job_id) / "portal.log"
    legacy = DATA / "jobs" / f"{job_id}.log"
    path = folder_log if folder_log.is_file() else legacy
    if not path.is_file():
        return "", offset
    data = path.read_text(encoding="utf-8", errors="replace")
    if offset > len(data):
        offset = 0
    return data[offset:], len(data)


def job_status(job_id: str) -> str:
    with _lock:
        if _current and _current.get("id") == job_id:
            return str(_current.get("status") or "running")
        for item in _queue:
            if item.get("id") == job_id:
                return "queued"
        known = _known.get(job_id)
        if known and known.get("status"):
            return str(known["status"])
    try:
        data = _read_json(task_dir(job_id) / "status.json")
    except ValueError:
        return "done"
    if data.get("status"):
        return str(data["status"])
    return "done"


def job_meta(job_id: str) -> dict:
    status = job_status(job_id)
    try:
        info = artifact_info(job_id)
        cost = _read_json(task_dir(job_id) / "cost.json")
    except ValueError:
        info = None
        cost = {}
    total = cost.get("total") if isinstance(cost.get("total"), dict) else {}
    return {
        "id": job_id,
        "status": status,
        "artifact_url": f"/runs/{job_id}/artifact" if info else "",
        "filename": info["filename"] if info else "",
        "page_url": f"/runs/{job_id}",
        "total_tokens": total.get("total_tokens"),
        "elapsed_ms": total.get("elapsed_ms"),
    }


def _read_json(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def _read_text(path: Path) -> str:
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")
