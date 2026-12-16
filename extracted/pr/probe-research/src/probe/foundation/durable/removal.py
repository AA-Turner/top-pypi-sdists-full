"""Was Probe's state removed under this process (`probe uninstall` while a run kept training)? Then
nothing of Probe's makes it again here: no queued write, no capture file, no service (vespper U-D5).

Stdlib only. A folder counts as removed when this process saw it and it is gone or replaced
(another inode: a reinstall in between) the next time it looks. Once one is, `was_removed` holds
for the rest of the process in the home that folder lies in: a process has one home, so for the
whole process. Why and the traps: DESIGN.md (removal.py).
"""

from __future__ import annotations

import os
import threading
from pathlib import Path

_lock = threading.Lock()
#: str(path) -> st_ino of each watched folder, as this process first saw it (never st_dev: a
#: remounted network home keeps its inodes and may change its device number).
_seen: dict[str, int] = {}
#: str(path) of each watched folder seen removed. Only ever added to, and only in `is_removed`.
_removed: set[str] = set()
#: Bumped by `forget`: a look that began before it is void (its `stat` may be of the removed folder).
_generation = 0


def _get_home() -> str:
    """`~` as `get_watched_folder` names it (`Path.home()` reads HOME on POSIX)."""
    return str(Path(os.path.expanduser("~")))


def _is_removed_in(home: str) -> bool:
    """Was a watched folder in `home` removed? A removal counts for its own home only: a thread
    still holding another home's folder (a test whose HOME is gone) never stops this one's writes."""
    prefix = home.rstrip(os.sep) + os.sep
    return any(folder == home or folder.startswith(prefix) for folder in tuple(_removed))


def _get_inode(key: str) -> int | None:
    """`key`'s inode, None when it is not there; OSError when that cannot be told."""
    try:
        return os.stat(key).st_ino
    except FileNotFoundError:
        return None


def is_removed(path: str | os.PathLike) -> bool:
    """Was `path` removed under this process? One `stat` (two on a mismatch); remembers the folder the
    first time it is there. True also once anything watched in this home was removed (`was_removed`). A hard
    network mount that stopped answering holds that `stat` for as long as it is gone: a write looks off its own
    thread (`sdk.delivery.sink.run_on_home`)."""
    key = str(Path(path))
    if key in _removed or was_removed():
        return True
    generation = _generation
    try:
        found = _get_inode(key)
    except OSError:
        return False  # cannot tell (no permission, a soft mount's timeout): never a removal
    with _lock:
        if generation != _generation:
            return False  # looked before a `forget`: void
        seen = _seen.get(key)
        if seen is None and found is not None:
            _seen[key] = found
    if seen is not None and found != seen:
        # Look again, outside the lock (a hung mount stalls only this caller): our `stat` may predate
        # another thread's first sight of the folder being made, and a stale "not there" is no removal.
        try:
            again = _get_inode(key)
        except OSError:
            return False  # cannot tell: never a removal
        with _lock:
            if generation == _generation and _seen.get(key) == seen and again != seen:
                _removed.add(key)
    return key in _removed or was_removed()


def get_watched_folder() -> Path | None:
    """This machine's Probe service folder where `probe uninstall` removes it,
    `~/.local/state/probe/service/<machine key>`, never a root an environment or a fallback names
    (a tmp reaper may take that); None when it cannot be named."""
    from probe.foundation.durable import homedir

    if homedir.real_home() is None:
        return None  # a stand-in home under $TMPDIR: a reaper's to take, never an uninstall
    try:
        from probe.foundation.service_api import paths

        return paths.state_dir() / paths.SERVICE_DIRNAME / paths.machine_key()
    except Exception:  # noqa: BLE001 -- cannot tell: nothing watched
        return None


def was_removed() -> bool:
    """Has a watched folder in this process's home been removed under it (no file is touched)?"""
    return bool(_removed) and _is_removed_in(_get_home())  # nothing removed: no home read on a write


def forget() -> None:
    """This process removed it itself (`probe uninstall`, an installer finishing one and going
    on): it is no bystander, and may make Probe's state again."""
    global _generation
    with _lock:
        _generation += 1
        _seen.clear()
        _removed.clear()
