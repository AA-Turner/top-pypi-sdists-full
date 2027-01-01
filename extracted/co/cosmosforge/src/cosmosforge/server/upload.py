"""Stage and install task uploads without exposing incomplete payloads."""

import os
import stat
import tarfile
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import HTTPException, UploadFile

from cosmosforge import config
from cosmosforge.server.errors import translate
from cosmosforge.core.structure import check_structure
from cosmosforge.core.submission_refine import RefineRejected, plan_refinement
from cosmosforge.core.task_content import content_hash
from cosmosforge.server import store
from cosmosforge.server.storage import state as storage_state, admission, usage


async def write_upload(file: UploadFile, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    total = 0
    with destination.open("wb") as output:
        while chunk := await file.read(1024 * 1024):
            total += len(chunk)
            if total > usage.policy()["upload_bytes"]:
                storage_state.fail("upload_too_large", "Compressed upload exceeds the limit", 413)
            output.write(chunk)


def _stored_hash(task_base: Path) -> str:
    cached = store.read_optional_json(task_base / "upload.json", {}).get("content_hash")
    if cached:
        return cached
    with translate(status=400):
        return content_hash(task_base / "task")


def existing_hash(user: str, folder: str, name: str) -> str | None:
    import fcntl

    folder_dir = config.folder_dir(user, folder)
    target = folder_dir / "tasks" / name
    if not target.exists():
        return None
    try:
        lock = (folder_dir / ".upload.lock").open("rb")
    except FileNotFoundError:
        # Historical tasks may predate the upload lock. Writes still recheck the hash.
        return _stored_hash(target)
    with lock:
        fcntl.flock(lock, fcntl.LOCK_SH)
        return _stored_hash(target) if target.exists() else None


@contextmanager
def _task_lock(directory: Path, name: str):
    import fcntl

    directory.mkdir(parents=True, exist_ok=True)
    with (directory / name).open("ab") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def _exchange(source: Path, destination: Path) -> None:
    """Atomically swap task directories on Linux, including their metadata."""
    import ctypes

    libc = ctypes.CDLL(None, use_errno=True)
    renameat2 = getattr(libc, "renameat2", None)
    if renameat2 is None:
        raise HTTPException(status_code=501, detail="atomic task overwrite is unavailable")
    # AT_FDCWD and RENAME_EXCHANGE from Linux's renameat2 interface.
    if renameat2(-100, os.fsencode(source), -100, os.fsencode(destination), 2) != 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error))


def _apply_account_refinement(user: str, payload: Path) -> None:
    settings = storage_state.read(config.USERS_DIR / user / "submission.json", {})
    if settings.get("auto_refine") is not True:
        return
    with translate((RefineRejected, OSError), status=422):
        changes, _ = plan_refinement(payload)
        for relative, text in changes.items():
            path = payload / relative
            mode = stat.S_IMODE(path.stat().st_mode)
            # Replace the directory entry so archive hard links retain their original content.
            with TemporaryDirectory(prefix=".refine-", dir=path.parent) as directory:
                replacement = Path(directory) / path.name
                replacement.write_bytes(text.encode("utf-8", errors="surrogateescape"))
                replacement.chmod(mode)
                replacement.replace(path)


def install_upload(archive: Path, user: str, folder: str, name: str,
                   action: str | None, expected_hash: str | None, budget: int | None = None) -> dict:
    folder_dir = config.folder_dir(user, folder)
    target_root = folder_dir / "tasks"
    task_id = f"{folder}/{name}"
    # Extraction and hashing must not monopolize the owner's submission lock.
    staging_root = config.SERVER_ROOT / "incoming"
    staging_root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".upload-", dir=staging_root) as directory:
        staged = Path(directory) / "task-entry"
        staged.mkdir()
        with translate((tarfile.TarError, EOFError, OSError), status=400, detail='invalid tar.gz bundle'):
            payload = store.unpack_upload(archive, staged, max_bytes=budget)
        errors = check_structure(payload)
        if errors:
            raise HTTPException(status_code=400, detail="; ".join(errors))
        _apply_account_refinement(user, payload)
        with translate(status=400):
            incoming_hash = content_hash(payload)

        allocated_bytes, logical_bytes = usage.allocated([staged])

        # Every writer to this folder uses the same lock, including version allocation.
        with storage_state.lock(user):
            admission.check_upload(user, folder, name)
            if folder != "default" and not folder_dir.is_dir():
                raise HTTPException(status_code=404, detail="folder no longer exists")
            with _task_lock(folder_dir, ".upload.lock"):
                target_root.mkdir(parents=True, exist_ok=True)
                target = target_root / name
                status = "created"
                if target.exists():
                    if action is None:
                        raise HTTPException(status_code=409, detail=f"task already exists: {task_id}")
                    current_hash = _stored_hash(target)
                    if current_hash == incoming_hash:
                        return {"task_id": task_id, "status": "unchanged"}
                    if action == "compare" or (action == "write" and current_hash != expected_hash):
                        raise HTTPException(status_code=409, detail={
                            "code": "task_content_conflict", "task_id": task_id,
                            "content_hash": current_hash,
                        })
                    if action == "new":
                        version = 0
                        while (target_root / f"{name}-v{version}").exists():
                            version += 1
                        target = target_root / f"{name}-v{version}"
                        task_id = f"{folder}/{target.name}"
                    else:
                        status = "overwritten"
                if status == "overwritten":
                    storage_state.assert_idle(user, task_ids=[task_id])
                admission.deduplicate(user, payload, incoming_hash, target)
                store.record_upload(staged, user, task_id, target.name,
                                    content_hash=incoming_hash, size_bytes=logical_bytes)
                if status == "overwritten":
                    _exchange(staged, target)
                else:
                    staged.rename(target)
                usage.charge_upload(user, allocated_bytes, logical_bytes)
                result = {"task_id": task_id}
                if action is not None:
                    result["status"] = status
                return result
