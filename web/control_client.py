"""Orchestrator calls into the admin API. The token stays in the environment."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

from web.control import RESTARTABLE


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not os.environ.get("KBSHFF_OPERATOR_TOKEN") or not os.environ.get("KBSHFF_ADMIN_URL"):
        return 0
    if not args:
        print("usage: health | event <stage> <state> | artifact", file=sys.stderr)
        return 2
    command = args[0]
    if command == "health":
        return _health()
    if command == "event":
        if len(args) != 3:
            print("usage: event <stage> <state>", file=sys.stderr)
            return 2
        return _finish(_request("POST", f"/api/admin/v1/jobs/{_job()}/events", {"stage": args[1], "state": args[2]}))
    if command == "artifact":
        code, text = _request("POST", f"/api/admin/v1/jobs/{_job()}/artifact", {})
        if code == 404:
            return 0
        return _finish((code, text))
    print("unknown command", file=sys.stderr)
    return 2


def _job() -> str:
    job_id = os.environ.get("KBSHFF_JOB_ID") or ""
    if not job_id or "/" in job_id or "\\" in job_id:
        print("нет KBSHFF_JOB_ID", file=sys.stderr)
        raise SystemExit(2)
    return job_id


def _health() -> int:
    code, text = _request("GET", "/api/admin/v1/services")
    if code != 200:
        return _finish((code, text))
    try:
        rows = json.loads(text)
    except json.JSONDecodeError:
        print(text[:300], file=sys.stderr)
        return 1
    if not isinstance(rows, list):
        return 1
    for row in rows:
        if not isinstance(row, dict) or row.get("ok"):
            continue
        service_id = str(row.get("id") or "")
        if service_id not in RESTARTABLE:
            continue
        restarted, detail = _request("POST", f"/api/admin/v1/services/{service_id}/restart", {})
        print(f"{service_id}: restart {restarted} {detail[:200]}")
    return 0


def _finish(result: tuple[int, str]) -> int:
    code, text = result
    if code < 200 or code >= 300:
        if text:
            print(text[:300], file=sys.stderr)
        return 1
    return 0


def _request(method: str, path: str, body: dict | None = None) -> tuple[int, str]:
    base = (os.environ.get("KBSHFF_ADMIN_URL") or "").rstrip("/")
    token = os.environ.get("KBSHFF_OPERATOR_TOKEN") or ""
    data = None
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(base + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="replace")
    except urllib.error.URLError as exc:
        return 0, str(exc.reason)


if __name__ == "__main__":
    raise SystemExit(main())
