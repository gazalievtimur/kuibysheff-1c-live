"""Single writer for status.json and the client-visible stage log."""

from __future__ import annotations

import json
import threading
import time
from pathlib import Path

_lock = threading.Lock()


def read(folder: Path) -> dict:
    path = folder / "status.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def update(folder: Path, **fields) -> dict:
    with _lock:
        folder.mkdir(parents=True, exist_ok=True)
        current = read(folder)
        current.update(fields)
        _write(folder, current)
        return current


def _write(folder: Path, payload: dict) -> None:
    (folder / "status.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def append_event(folder: Path, stage: str, state: str) -> dict:
    event = {"stage": stage, "state": state, "at": time.time()}
    with _lock:
        folder.mkdir(parents=True, exist_ok=True)
        with (folder / "events.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, ensure_ascii=False) + "\n")
        current = read(folder)
        stages = [item for item in (current.get("stages") or []) if isinstance(item, dict)]
        found = False
        for item in stages:
            if item.get("stage") == stage:
                item["state"] = state
                found = True
        if not found:
            stages.append({"stage": stage, "state": state})
        current["stages"] = stages
        _write(folder, current)
    return event


def read_events(folder: Path, offset: int) -> tuple[list[str], int]:
    path = folder / "events.jsonl"
    if not path.is_file():
        return [], offset
    data = path.read_text(encoding="utf-8", errors="replace")
    if offset < 0 or offset > len(data):
        offset = 0
    chunk = data[offset:]
    lines = [line for line in chunk.splitlines() if line.strip()]
    return lines, len(data)
