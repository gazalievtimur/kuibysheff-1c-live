"""Job-scoped admin calls for an agent. Prints the response, never the token."""

from __future__ import annotations

import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

COMMANDS = {
    "status": ("GET", "/api/admin/v1/jobs/{job}"),
    "log": ("GET", "/api/admin/v1/jobs/{job}/log"),
    "health": ("GET", "/api/admin/v1/services"),
    "reindex": ("POST", "/api/admin/v1/jobs/{job}/reindex"),
}


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) < 1 or args[0] not in COMMANDS:
        print("команда: status, log, health, reindex", file=sys.stderr)
        return 2
    if len(args) > 2:
        print("лишние аргументы", file=sys.stderr)
        return 2
    token_file = args[1] if len(args) == 2 else ""
    if token_file.startswith("http://") or token_file.startswith("https://"):
        print("произвольный URL запрещён", file=sys.stderr)
        return 2
    method, path = COMMANDS[args[0]]
    job_id = os.environ.get("KBSHFF_JOB_ID") or ""
    if not job_id or "/" in job_id or "\\" in job_id:
        print("нет KBSHFF_JOB_ID", file=sys.stderr)
        return 2
    base = (os.environ.get("KBSHFF_ADMIN_URL") or "").rstrip("/")
    if not base:
        print("нет KBSHFF_ADMIN_URL", file=sys.stderr)
        return 2
    token = _token(token_file)
    url = base + path.format(job=job_id)
    data = b"{}" if method == "POST" else None
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            body = response.read().decode("utf-8", errors="replace")
            code = response.status
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        code = exc.code
    except urllib.error.URLError as exc:
        print(str(exc.reason), file=sys.stderr)
        return 1
    sys.stdout.write(body)
    if not body.endswith("\n"):
        sys.stdout.write("\n")
    return 0 if 200 <= code < 300 else 1


def _token(token_file: str) -> str:
    value = (os.environ.get("KBSHFF_JOB_TOKEN") or "").strip()
    if value:
        return value
    path = (os.environ.get("KBSHFF_JOB_TOKEN_FILE") or token_file or "").strip()
    if not path:
        print("нет токена задания", file=sys.stderr)
        raise SystemExit(2)
    try:
        text = Path(path).read_text(encoding="utf-8").strip()
    except OSError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(2) from exc
    if not text:
        print("нет токена задания", file=sys.stderr)
        raise SystemExit(2)
    return text


if __name__ == "__main__":
    raise SystemExit(main())
