"""Health of the processes that share this container."""

from __future__ import annotations

import os
import socket
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx


def _tcp(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1.0):
            return True
    except OSError:
        return False


def _get(url: str, timeout: float = 2.5) -> tuple[bool, str]:
    try:
        response = httpx.get(url, timeout=timeout)
        if response.status_code < 500:
            return True, f"HTTP {response.status_code}"
        return False, f"HTTP {response.status_code}"
    except Exception as exc:
        return False, str(exc)


def _executable(path: Path) -> bool:
    if not path.is_file() or not os.access(path, os.X_OK):
        return False
    # Windows ibcmd.exe, смонтированный в Linux-контейнер, не запускается.
    if os.name != "nt" and path.suffix.lower() == ".exe":
        return False
    return True


def _platform_roots() -> list[Path]:
    roots = [Path("/opt/1cv8"), Path(r"C:\Program Files\1cv8"), Path(r"C:\Program Files (x86)\1cv8")]
    return [root for root in roots if root.is_dir()]


def platform_bins() -> list[str]:
    """Каталоги bin, где рядом лежат исполняемые ibcmd и 1cv8."""
    found = []
    names = ("ibcmd.exe", "1cv8.exe") if os.name == "nt" else ("ibcmd", "1cv8")
    ibcmd_name, v8_name = names
    for root in _platform_roots():
        for ibcmd in root.rglob(ibcmd_name):
            if _executable(ibcmd) and _executable(ibcmd.parent / v8_name):
                found.append(str(ibcmd.parent))
    return sorted(set(found))


def _code_index() -> tuple[bool, str]:
    indexer = os.environ.get("BSL_INDEXER", "/opt/tools/bsl-indexer")
    try:
        result = subprocess.run([indexer, "daemon", "status"], capture_output=True, text=True, timeout=3)
        detail = (result.stdout or result.stderr or "").strip().splitlines()
        detail = detail[-1] if detail else f"exit {result.returncode}"
        return result.returncode == 0, detail
    except Exception as exc:
        return False, str(exc)


def _http_or_tcp(url: str, port: int) -> tuple[bool, str]:
    ok, detail = _get(url)
    if ok:
        return ok, detail
    if _tcp(port):
        return True, f"127.0.0.1:{port}"
    return False, detail


def collect() -> list[dict]:
    with ThreadPoolExecutor(max_workers=5) as pool:
        fut_code = pool.submit(_code_index)
        fut_conf = pool.submit(_http_or_tcp, "http://127.0.0.1:18050/health", 18050)
        # /health у sntx-sem трогает LanceDB и иногда зависает — для статусной плитки достаточно TCP.
        fut_sntx = pool.submit(_tcp, 18051)
        fut_searx = pool.submit(_http_or_tcp, "http://127.0.0.1:18888/", 18888)
        fut_mcp = pool.submit(_tcp, 3000)
        fut_bins = pool.submit(platform_bins)
        code_ok, code_detail = fut_code.result()
        conf_ok, conf_detail = fut_conf.result()
        sntx_ok = fut_sntx.result()
        sntx_detail = "127.0.0.1:18051" if sntx_ok else "порт 18051 закрыт"
        searx_ok, searx_detail = fut_searx.result()
        mcp_ok = fut_mcp.result()
        bins = fut_bins.result()
    return [
        {"id": "code-index", "title": "code-index", "ok": code_ok, "detail": code_detail, "href": ""},
        {"id": "conf-doc", "title": "1c-conf-doc", "ok": conf_ok, "detail": conf_detail, "href_port": 8050, "href_path": "/"},
        {"id": "sntx-sem", "title": "1c-sntx-sem", "ok": sntx_ok, "detail": sntx_detail, "href_port": 8051, "href_path": "/admin"},
        {"id": "searxng", "title": "SearXNG", "ok": searx_ok, "detail": searx_detail, "href_port": 8888, "href_path": "/"},
        {"id": "mcp-searxng", "title": "mcp-searxng", "ok": mcp_ok, "detail": "127.0.0.1:3000" if mcp_ok else "порт 3000 закрыт", "href": ""},
        {
            "id": "platform",
            "title": "Платформа 1С",
            "ok": bool(bins),
            "detail": bins[0] if bins else "не смонтирована (/opt/1cv8)",
            "href": "",
            "bins": bins,
        },
    ]
