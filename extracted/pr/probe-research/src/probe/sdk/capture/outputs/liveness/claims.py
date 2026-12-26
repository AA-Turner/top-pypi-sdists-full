"""One recoverer per window, across processes: a claim file beside its record, locked, which ends with its maker."""

from __future__ import annotations

import contextlib
import json
import os
import socket
import time
import uuid
from pathlib import Path

from .....foundation.durable.durable import AppendLockBusy, _poll_lock
from .....foundation.identity import get_pid_namespace
from .....foundation.os_backend.filesystems import LockReach, get_lock_reach
from ..host_registry import _alive, _process_started
from .liveness import have_same_reach, is_locked, is_same_file

#: Where nobody can tell whether its maker lives, a claim older than this is of one that died.
CLAIM_STALE_SECONDS = 600
#: How long a claimer tries for the lock: one who asks for it (`is_locked`) has it for a moment.
_LOCK_SECONDS = 0.5

#: This process's claims: path -> the open file, whose lock is let go when it is closed.
_held: dict[Path, int] = {}


def _claim_path(entry: Path) -> Path:
    return Path(str(entry) + ".recovering")


def _claim_fresh(entry: Path) -> bool:
    """Whether a recoverer has the window."""
    path = _claim_path(entry)
    try:
        made_at = path.stat().st_mtime
    except OSError:
        return False
    if is_locked(path):
        return True
    is_alive = _is_maker_alive(path)
    return time.time() - made_at < CLAIM_STALE_SECONDS if is_alive is None else is_alive


def _claim(entry: Path) -> bool:
    path = _claim_path(entry)
    maker = _describe_maker()  # first: it takes 10 ms, and a claim that names nobody holds the window for ten minutes
    for _ in range(3):
        try:
            fd = _make_signed(path, maker)
        except FileExistsError:
            if _claim_fresh(entry):
                return False
            fd = _take_over(path)
            if fd is None:
                continue
            _sign(fd, path, maker)
        except OSError:
            return False
        _held[path] = fd
        return True
    return False


def _make_signed(path: Path, maker: dict) -> int:
    """Under a name of its own until it is signed and locked, so whoever sees the claim can tell who made it. Raises
    `FileExistsError` when there is one."""
    if os.name == "nt":  # an open file cannot be removed there
        return _create_signed(path, maker)
    staged = path.with_name(f"{path.name}.{uuid.uuid4().hex}")
    fd = _create_signed(staged, maker)
    try:
        os.link(staged, path)
        return fd
    except FileExistsError:
        os.close(fd)
        raise
    except OSError:  # no hard links here
        os.close(fd)
        return _create_signed(path, maker)
    finally:
        with contextlib.suppress(OSError):
            staged.unlink()


def _create_signed(path: Path, maker: dict) -> int:
    fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o600)
    _sign(fd, path, maker)
    return fd


def release_claim(entry: Path) -> None:
    path = _claim_path(entry)
    fd = _held.pop(path, None)
    if fd is not None and not is_same_file(fd, path):  # an older package took it for a dead one's
        os.close(fd)
        return
    if fd is not None and os.name == "nt":  # an open file cannot be removed there
        os.close(fd)
        fd = None
    path.unlink(missing_ok=True)
    if fd is not None:
        os.close(fd)


def _take_over(path: Path) -> int | None:
    """The file of a claim whose maker is gone. Never a new one in its place: two that take it over would each remove the
    other's. On one file, the lock lets one win."""
    try:
        fd = os.open(path, os.O_RDWR)
    except OSError:
        return None  # given back meanwhile
    is_ours = _lock(fd, path)
    if is_ours and is_same_file(fd, path):
        return fd
    os.close(fd)
    if is_ours is None:  # no locks here: the name alone decides
        path.unlink(missing_ok=True)
    return None


def _lock(fd: int, path: Path) -> bool | None:
    """None: this file system has no locks."""
    try:
        _poll_lock(fd, path, _LOCK_SECONDS)
        return True
    except AppendLockBusy:
        return False
    except OSError:
        return None


def _describe_maker() -> dict:
    pid = os.getpid()
    return {"host": socket.gethostname(), "pidns": get_pid_namespace(), "pid": pid, "start": _process_started(pid)}


def _sign(fd: int, path: Path, maker: dict) -> None:
    """Locked first, so a claim that names its maker has its lock wherever there are locks. In one write, over all that
    was there: a claim taken over is never empty either. The new time tells an older package that somebody is at it."""
    text = json.dumps({**maker, "lock_reach": get_lock_reach(path) if _lock(fd, path) else None}).encode()
    try:
        os.lseek(fd, 0, os.SEEK_SET)
        os.write(fd, text.ljust(os.fstat(fd).st_size))
    except OSError:
        pass  # a full disk: it counts by its age


def _is_maker_alive(path: Path) -> bool | None:
    """Of a claim nobody holds locked here; None when nobody can tell. The lock alone says it only on a disk of one
    machine: a file server lets go of the lock of a client it lost, which may work on."""
    try:
        maker = json.loads(path.read_text())
    except (OSError, ValueError):
        return None
    if not isinstance(maker, dict):
        return None
    if maker.get("host") == socket.gethostname() and "pidns" in maker and maker["pidns"] == get_pid_namespace():
        return _alive(maker.get("pid"), maker.get("start"))
    is_sure = maker.get("lock_reach") == LockReach.MACHINE and have_same_reach(path, maker["lock_reach"])
    return False if is_sure else None
