"""Resolve the caller of an HTTP request."""

from __future__ import annotations

from fastapi import HTTPException, Request

from web import auth
from web.auth import Principal


def principal_from(request: Request) -> Principal | None:
    header = request.headers.get("authorization") or ""
    if header.lower().startswith("bearer "):
        return auth.resolve_token(header[7:].strip())
    return auth.resolve_session(request.cookies.get(auth.COOKIE) or "")


def require(request: Request, *roles: str) -> Principal:
    found = principal_from(request)
    if found is None or not found.role:
        raise HTTPException(401, "нужна авторизация")
    if roles and found.role not in roles:
        raise HTTPException(403, "недостаточно прав")
    return found


def require_job(request: Request, job_id: str) -> Principal:
    found = require(request)
    if found.role == "operator":
        return found
    if found.role == "job" and found.job_id == job_id:
        return found
    raise HTTPException(403, "недостаточно прав")
