"""Resolve retained files and trial traces for an authorized run."""

import json
import os
from contextlib import closing
from itertools import islice
from pathlib import Path
from stat import S_ISREG

from anyio import to_thread
from fastapi import HTTPException
from fastapi.responses import FileResponse, StreamingResponse

from cosmosforge import config
from cosmosforge.server.storage import state as storage_state


def _files(directory, prefix="", parent=None):
    # Pin each directory and refuse symlinks, even if renamed during a live run.
    try:
        fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
    except (FileNotFoundError, NotADirectoryError):
        return
    try:
        with os.scandir(fd) as entries:
            # Include the separator so "a.log" sorts before "a/child".
            ordered = sorted((e.name + ("/" if e.is_dir(follow_symlinks=False) else ""), e)
                             for e in entries)
        for name, entry in ordered:
            if name.endswith("/"):
                yield from _files(entry.name, prefix + name, fd)
            elif entry.is_file(follow_symlinks=False):
                try:
                    info = entry.stat(follow_symlinks=False)
                except FileNotFoundError:
                    continue
                if S_ISREG(info.st_mode):
                    yield {"path": prefix + name, "bytes": info.st_size}
    finally:
        os.close(fd)


async def _manifest(files, limiter):
    def batch():
        return json.dumps(list(islice(files, 512)), separators=(",", ":"))[1:-1]

    with closing(files):
        yield b'{"files":['
        separator = ""
        while chunk := await to_thread.run_sync(batch, limiter=limiter):
            yield separator + chunk
            separator = ","
        yield b"]}"


def list_files(run_id, meta, limit=None, *, limiter=None):
    root = config.run_dir(run_id) / "harbor"
    if not root.is_dir() or root.is_symlink():
        return {"files": [], "storage_state": meta.get("storage_state", "available")}
    files = _files(root)
    if limit is None:
        return StreamingResponse(_manifest(files, limiter), media_type="application/json")
    with closing(files):
        page = list(islice(files, limit))
        return {"files": page, "has_more": next(files, None) is not None}


def download(run_id, meta, artifact_path):
    root = (config.run_dir(run_id) / "harbor").resolve()
    path = (root / artifact_path).resolve()
    if not path.is_relative_to(root):
        raise HTTPException(status_code=404, detail="artifact not found")
    if meta.get("storage_state") == "archived":
        manifest = storage_state.read(config.run_dir(run_id) / "core/manifest.json", {})
        if artifact_path in manifest.get("artifact_paths", []):
            raise HTTPException(status_code=410, detail="artifact_deleted")
        raise HTTPException(status_code=404, detail="artifact not found")
    if not path.is_file():
        raise HTTPException(status_code=404, detail="artifact not found")
    return FileResponse(path, media_type="application/octet-stream")


def trace(run_id, run, task_id, trial):
    if run["meta"].get("storage_state") == "archived":
        raise HTTPException(status_code=410, detail="artifact_deleted")
    report = run.get("report")
    if run["meta"].get("kind") != "rollout" or not report or not isinstance(report, dict):
        raise HTTPException(status_code=404, detail="trace not available")
    tasks = report.get("tasks", [report])
    match = next((task for task in tasks if task.get("task_id") == task_id), None)
    trials = match.get("trials", []) if match else []
    entry = next((item for item in trials if item["index"] == trial), None)
    if not entry or not entry.get("trace"):
        raise HTTPException(status_code=404, detail="trace not available")
    path = Path(entry["trace"]).resolve()
    if not path.is_relative_to(config.run_dir(run_id).resolve()) or not path.is_file():
        raise HTTPException(status_code=404, detail="trace not available")
    media_type = "application/x-ndjson" if path.suffix == ".jsonl" else "application/json"
    return FileResponse(path, media_type=media_type)
