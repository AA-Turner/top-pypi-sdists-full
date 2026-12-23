"""One advisory lock on a file, shared by every AgntSpace process.

:func:`hold` waits without blocking the event loop. The operating system
releases the lock when its holder exits, so a crashed process never leaves
one behind. The file itself stays on disk; only the lock on it means anything.
"""

from __future__ import annotations

import asyncio
import contextlib
import os
import time
from collections.abc import AsyncIterator
from pathlib import Path
from typing import IO


def try_lock(fh: IO[bytes]) -> bool:
    """Take the lock on an open file now, or return False when it is held.

    A file system that cannot lock raises its own :class:`OSError`, so it is
    never mistaken for a holder that will let go.
    """
    try:
        if os.name == "nt":
            import msvcrt

            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except (BlockingIOError, PermissionError):  # held: POSIX, Windows
        return False
    return True


def unlock(fh: IO[bytes]) -> None:
    """Release a lock taken by :func:`try_lock`."""
    if os.name == "nt":
        import msvcrt

        fh.seek(0)
        msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        import fcntl

        fcntl.flock(fh.fileno(), fcntl.LOCK_UN)


@contextlib.asynccontextmanager
async def hold(path: Path, *, timeout_s: float, poll_s: float = 0.1) -> AsyncIterator[None]:
    """Hold the lock on ``path`` for the block.

    Raises :class:`TimeoutError` when another holder keeps it for
    ``timeout_s``, and :class:`OSError` when the file cannot be opened or locked.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    fh = open(path, "a+b")  # noqa: SIM115 - held for the duration of the block
    try:
        deadline = time.monotonic() + timeout_s
        while not try_lock(fh):
            if time.monotonic() >= deadline:
                raise TimeoutError(f"{path.name} is still held after {timeout_s:.0f} seconds")
            await asyncio.sleep(poll_s)
        try:
            yield
        finally:
            with contextlib.suppress(OSError):
                unlock(fh)
    finally:
        fh.close()
