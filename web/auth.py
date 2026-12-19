"""Bearer tokens and browser sessions for client, operator, and job scope."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

from web.filesetup import DATA

COOKIE = "kb_session"
_OPERATOR_ID = "operator"
_SESSION_TTL = 12 * 3600
_lock = threading.Lock()
_announced = False


@dataclass
class Principal:
    role: str
    token_id: str = ""
    client_id: str = ""
    job_id: str = ""
    config_id: str = ""


def _auth_dir() -> Path:
    path = DATA / "auth"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _tokens_path() -> Path:
    return _auth_dir() / "tokens.json"


def _sessions_path() -> Path:
    return _auth_dir() / "sessions.json"


def _operator_path() -> Path:
    return _auth_dir() / "operator.token"


def job_token_path(job_id: str) -> Path:
    safe = _safe_id(job_id)
    directory = _auth_dir() / "jobs"
    directory.mkdir(parents=True, exist_ok=True)
    return directory / f"{safe}.token"


def _safe_id(value: str) -> str:
    text = str(value or "")
    if not text or text in {".", ".."} or "/" in text or "\\" in text:
        raise ValueError("недопустимый id")
    return text


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _read_json(path: Path, fallback):
    if not path.is_file():
        return fallback
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return fallback


def _write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _write_secret(path: Path, token: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(token + "\n", encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def _load_tokens() -> list[dict]:
    rows = _read_json(_tokens_path(), [])
    return rows if isinstance(rows, list) else []


def _save_tokens(rows: list[dict]) -> None:
    _write_json(_tokens_path(), rows)


def _upsert(rows: list[dict], record: dict) -> None:
    for index, row in enumerate(rows):
        if row.get("id") == record["id"]:
            rows[index] = record
            return
    rows.append(record)


def ensure_operator_token() -> str:
    """Plaintext operator token for the orchestrator. Printed once if no password is set."""
    global _announced
    with _lock:
        path = _operator_path()
        if path.is_file():
            token = path.read_text(encoding="utf-8").strip()
        else:
            token = secrets.token_urlsafe(32)
            _write_secret(path, token)
        if not token:
            token = secrets.token_urlsafe(32)
            _write_secret(path, token)
        rows = _load_tokens()
        _upsert(rows, {
            "id": _OPERATOR_ID,
            "role": "operator",
            "hash": _hash(token),
            "label": "orchestrator",
            "client_id": "",
            "job_id": "",
            "config_id": "",
            "revoked": False,
        })
        _save_tokens(rows)
        if not (os.environ.get("WEB_PASSWORD") or "").strip() and not _announced:
            print(f"WEB_PASSWORD is empty. Operator token: {token}", flush=True)
            _announced = True
        return token


def operator_token() -> str:
    return ensure_operator_token()


def issue_client(label: str) -> dict:
    token = secrets.token_urlsafe(32)
    record = {
        "id": "client-" + uuid.uuid4().hex[:12],
        "role": "client",
        "hash": _hash(token),
        "label": (label or "").strip() or "client",
        "client_id": "c-" + uuid.uuid4().hex[:12],
        "job_id": "",
        "config_id": "",
        "revoked": False,
    }
    with _lock:
        rows = _load_tokens()
        rows.append(record)
        _save_tokens(rows)
    return {
        "id": record["id"],
        "client_id": record["client_id"],
        "label": record["label"],
        "token": token,
    }


def list_clients() -> list[dict]:
    with _lock:
        rows = _load_tokens()
    public = []
    for row in rows:
        if row.get("role") != "client":
            continue
        public.append({
            "id": row.get("id") or "",
            "client_id": row.get("client_id") or "",
            "label": row.get("label") or "",
            "revoked": bool(row.get("revoked")),
        })
    return public


def revoke_client(token_id: str) -> bool:
    with _lock:
        rows = _load_tokens()
        found = False
        for row in rows:
            if row.get("id") == token_id and row.get("role") == "client":
                row["revoked"] = True
                found = True
        if found:
            _save_tokens(rows)
        return found


def issue_job_token(job_id: str, config_id: str) -> str:
    safe = _safe_id(job_id)
    token = secrets.token_urlsafe(32)
    with _lock:
        rows = _load_tokens()
        for row in rows:
            if row.get("role") == "job" and row.get("job_id") == safe:
                row["revoked"] = True
        rows.append({
            "id": "job-" + uuid.uuid4().hex[:12],
            "role": "job",
            "hash": _hash(token),
            "label": safe,
            "client_id": "",
            "job_id": safe,
            "config_id": str(config_id or ""),
            "revoked": False,
        })
        _save_tokens(rows)
        _write_secret(job_token_path(safe), token)
    return token


def read_job_token(job_id: str) -> str:
    try:
        path = job_token_path(job_id)
    except ValueError:
        return ""
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8").strip()


def revoke_job(job_id: str) -> None:
    try:
        safe = _safe_id(job_id)
    except ValueError:
        return
    with _lock:
        rows = _load_tokens()
        changed = False
        for row in rows:
            if row.get("role") == "job" and row.get("job_id") == safe and not row.get("revoked"):
                row["revoked"] = True
                changed = True
        if changed:
            _save_tokens(rows)
        path = _auth_dir() / "jobs" / f"{safe}.token"
        if path.is_file():
            path.unlink()


def resolve_token(token: str) -> Principal | None:
    text = (token or "").strip()
    if not text:
        return None
    digest = _hash(text)
    with _lock:
        rows = _load_tokens()
    for row in rows:
        if row.get("revoked"):
            continue
        stored = str(row.get("hash") or "")
        if stored and hmac.compare_digest(stored, digest):
            return Principal(
                role=str(row.get("role") or ""),
                token_id=str(row.get("id") or ""),
                client_id=str(row.get("client_id") or ""),
                job_id=str(row.get("job_id") or ""),
                config_id=str(row.get("config_id") or ""),
            )
    return None


def check_password(user: str, password: str) -> bool:
    expected_user = os.environ.get("WEB_USER") or "admin"
    expected_password = os.environ.get("WEB_PASSWORD") or ""
    if not expected_password:
        return False
    user_ok = hmac.compare_digest(str(user or ""), expected_user)
    password_ok = hmac.compare_digest(str(password or ""), expected_password)
    return user_ok and password_ok


def create_session(principal: Principal) -> str:
    sid = secrets.token_urlsafe(32)
    record = {
        "role": principal.role,
        "token_id": principal.token_id,
        "client_id": principal.client_id,
        "job_id": principal.job_id,
        "config_id": principal.config_id,
        "expires": time.time() + _SESSION_TTL,
    }
    with _lock:
        sessions = _read_json(_sessions_path(), {})
        if not isinstance(sessions, dict):
            sessions = {}
        sessions[sid] = record
        _write_json(_sessions_path(), sessions)
    return sid


def resolve_session(sid: str) -> Principal | None:
    if not sid:
        return None
    with _lock:
        sessions = _read_json(_sessions_path(), {})
        if not isinstance(sessions, dict):
            return None
        record = sessions.get(sid)
        if not isinstance(record, dict):
            return None
        if float(record.get("expires") or 0) < time.time():
            sessions.pop(sid, None)
            _write_json(_sessions_path(), sessions)
            return None
    return Principal(
        role=str(record.get("role") or ""),
        token_id=str(record.get("token_id") or ""),
        client_id=str(record.get("client_id") or ""),
        job_id=str(record.get("job_id") or ""),
        config_id=str(record.get("config_id") or ""),
    )


def drop_session(sid: str) -> None:
    if not sid:
        return
    with _lock:
        sessions = _read_json(_sessions_path(), {})
        if not isinstance(sessions, dict) or sid not in sessions:
            return
        sessions.pop(sid, None)
        _write_json(_sessions_path(), sessions)
