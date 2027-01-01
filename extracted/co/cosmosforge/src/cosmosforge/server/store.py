"""Server-side storage: task snapshots and run records."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from cosmosforge import config
from cosmosforge.server import run_index


def new_run_id() -> str:
    import uuid

    return f"run-{uuid.uuid4().hex[:12]}"


def validate_name(name: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name) or name in {".", ".."}:
        raise ValueError(f"invalid name: {name!r}")
    return name


def create_folder(user: str, folder: str) -> None:
    validate_name(folder)
    if folder == "default":
        raise FileExistsError("default is reserved")
    config.folder_dir(user, folder).mkdir(parents=True, exist_ok=False)


def save_upload(tar_path: Path, user: str, task_id: str, original_name: str) -> Path:
    task_base = config.task_dir(user, task_id)
    task_base.mkdir(parents=True, exist_ok=False)
    payload = unpack_upload(tar_path, task_base)
    record_upload(task_base, user, task_id, original_name)
    return payload


def unpack_upload(tar_path: Path, task_base: Path, *, max_bytes: int | None = None) -> Path:
    import tarfile

    payload = task_base / "task"
    tmp = task_base / ".extract"
    tmp.mkdir()
    with tarfile.open(tar_path, "r:gz") as tar:
        from cosmosforge.server.storage import state, usage
        limits = usage.policy()
        ceiling = min(max_bytes if max_bytes is not None else limits['expanded_bytes'], limits['expanded_bytes'])
        total = 0
        for index, member in enumerate(tar):
            total += ((member.size + 4095) // 4096) * 4096 + 4096
            if total > ceiling or index >= limits['upload_entries']:
                state.fail('upload_too_large', 'Expanded upload exceeds storage or file-count limits', 413)
            tar.extract(member, tmp, filter='data')
    entries = list(tmp.iterdir())
    if len(entries) == 1 and not entries[0].is_symlink() and entries[0].is_dir():
        entries[0].rename(payload)
        tmp.rmdir()
    else:
        tmp.rename(payload)
    return payload


def record_upload(task_base: Path, user: str, task_id: str, original_name: str, *,
                  content_hash: str | None = None, size_bytes: int | None = None) -> None:
    meta = {
        "user": user,
        "task_id": task_id,
        "uploaded_at": datetime.now(timezone.utc).isoformat(),
        "original_name": original_name,
        "size_bytes": size_bytes if size_bytes is not None else payload_size(task_base / "task"),
    }
    if content_hash is not None:
        meta["content_hash"] = content_hash
    (task_base / "upload.json").write_text(json.dumps(meta, indent=2))


def find_task_payload(user: str, task_id: str) -> Path:
    base = config.task_payload_dir(user, task_id)
    if (base / "task.toml").is_file():
        return base
    entries = [p for p in base.iterdir() if p.is_dir() and (p / "task.toml").is_file()]
    if entries:
        return entries[0]
    raise FileNotFoundError(f"no harbor task found under {base}")


def harbor_dir(run_id: str, task_id: str, attempt_id: str | None = None) -> Path:
    root = config.run_dir(run_id) / "harbor" / task_id.replace("/", "__")
    return root if attempt_id is None else root / attempt_id


def save_run_meta(run_id: str, meta: dict) -> None:
    d = config.run_dir(run_id)
    d.mkdir(parents=True, exist_ok=True)
    _write_json(d / "meta.json", meta)


def save_task_report(run_id: str, ordinal: int, report: dict) -> str:
    relative = f"reports/{ordinal:06d}.json"
    path = config.run_dir(run_id) / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    _write_json(path, report)
    return relative


def _write_json(path: Path, value: dict) -> None:
    import uuid

    tmp = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    tmp.write_text(json.dumps(value, indent=2))
    tmp.replace(path)


def update_run_meta(run_id: str, **changes) -> None:
    path = config.run_dir(run_id) / "meta.json"
    meta = json.loads(path.read_text())
    meta.update(changes)
    _write_json(path, meta)


def read_optional_json(path: Path, default=None):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return default


def load_run_meta(run_id: str) -> dict:
    return json.loads((config.run_dir(run_id) / "meta.json").read_text())


def save_report(run_id: str, report_json: str) -> Path:
    d = config.run_dir(run_id)
    d.mkdir(parents=True, exist_ok=True)
    out = d / "report.json"
    out.write_text(report_json)
    return out


def _child_dirs(root: Path):
    return (path.name for path in root.iterdir() if path.is_dir()) if root.exists() else ()


def _filed_tasks(user: str, folder: str):
    return (f"{folder}/{name}" for name in _child_dirs(config.folder_dir(user, folder) / "tasks"))


def list_tasks(user: str) -> list[str]:
    found = list(_child_dirs(config.task_root(user)))
    for folder in list_folders(user):
        found.extend(_filed_tasks(user, folder))
    return sorted(found)


def list_folders(user: str) -> list[str]:
    return sorted({"default", *_child_dirs(config.folder_root(user))})


def folder_tasks(user: str, folder: str) -> list[str]:
    if folder not in list_folders(user):
        raise FileNotFoundError(folder)
    return sorted(_filed_tasks(user, folder))


def list_runs() -> list[str]:
    return sorted(run_index.directory_entries(config.RUNS_DIR))


def owner_run_records(user: str):
    return run_index.for_root(config.RUNS_DIR).runs(config.RUNS_DIR, user)


def owner_runs(user: str, *, validate=False):
    """List an owner's run records, optionally applying the public run ID checks."""
    for run_id, _, _ in owner_run_records(user):
        try:
            if validate:
                validate_name(run_id)
            meta = load_run_meta(run_id)
        except ((FileNotFoundError, ValueError) if validate else FileNotFoundError):
            continue
        if meta.get("user") == user:
            yield run_id, meta


def payload_size(root: Path) -> int:
    """Logical size of regular payload files; never follow symbolic links."""
    import os

    total = 0
    for directory, _, files in os.walk(root, followlinks=False):
        for name in files:
            path = Path(directory) / name
            if not path.is_symlink() and path.is_file():
                total += path.stat().st_size
    return total
