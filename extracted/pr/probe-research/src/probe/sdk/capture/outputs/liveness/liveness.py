"""LifeLock: a file a process keeps locked for as long as it lives, so another one can tell where a pid says nothing (another
container, another host name)."""

from __future__ import annotations

import contextlib
import os
from pathlib import Path

from .....foundation.os_backend import os_backend as oscompat
from .....foundation.os_backend.filesystems import LockReach, get_lock_reach


def get_life_lock_path(entry: Path) -> Path:
    return Path(str(entry) + ".lock")


def is_locked(path: str | os.PathLike | None) -> bool | None:
    """Whether somebody holds ``path``, as far as locks reach here (`have_same_reach`); None: there is no lock to ask."""
    try:
        fd = os.open(str(path or ""), os.O_RDWR)
    except OSError:
        return None
    try:
        oscompat.flock(fd, oscompat.LOCK_SH | oscompat.LOCK_NB)
        return False  # and closing it lets go
    except BlockingIOError:
        return True
    except OSError:
        return None
    finally:
        os.close(fd)


def have_same_reach(path: str | os.PathLike, recorded: object) -> bool:
    """Whether a lock on ``path`` that is free here is free for the process that wrote down ``recorded``, how far its
    locks reach (`get_lock_reach`)."""
    return recorded is not None and get_lock_reach(path) == recorded


class LifeLock:
    """Freed by the kernel when the process is gone, and every process forked from it: such a one may go on with the run.
    A program it runs does not have it."""

    def __init__(self, path: Path, fd: int) -> None:
        self.path, self._fd, self._file = path, fd, os.fstat(fd)
        self.reach: LockReach | None = get_lock_reach(path)

    @classmethod
    def take(cls, path: Path) -> LifeLock | None:
        """Makes ``path``. None where files cannot be locked: the run goes on without."""
        if os.name == "nt":
            return None  # an open file cannot be removed there
        try:
            fd = _move_high(os.open(path, os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o600))
        except OSError:
            return None
        try:
            oscompat.flock(fd, oscompat.LOCK_EX | oscompat.LOCK_NB)
        except OSError:
            os.close(fd)
            with contextlib.suppress(OSError):
                path.unlink()
            return None
        return cls(path, fd)

    def release(self) -> None:
        """Lets go and removes the file."""
        with contextlib.suppress(OSError):
            self.path.unlink(missing_ok=True)
        self.unlock()

    def unlock(self) -> None:
        """A script that closes every descriptor may have put another file under its number."""
        with contextlib.suppress(OSError):
            if os.path.samestat(os.fstat(self._fd), self._file):
                os.close(self._fd)


def is_same_file(fd: int, path: Path) -> bool:
    try:
        return os.path.samestat(os.fstat(fd), os.stat(path))
    except OSError:
        return False


def _move_high(fd: int) -> int:
    from ...logs.tee import _move_high as move_high

    return move_high(fd)
