"""State that belongs to the process that built it, with no fork hook.

A fork copies every object, lock and socket into the child, but only the thread
that called ``fork``. A lock another thread held at that instant stays held in the
child for ever. A client or a TLS context the parent still uses must not be closed
or freed by the child, and a child that is about to exec must run nothing unsafe
after a fork, such as macOS CoreFoundation.

So the transport registers no ``os.register_at_fork`` hook. Each holder of state
records the pid that built it and checks it on every entry. A child that finds its
parent's pid builds fresh state on first use and keeps the parent's objects in
:data:`_inherited`, which nothing reads, so nothing the parent built is ever freed
in the child. A child that only execs does neither.

Locks are the exception to keeping: freeing a lock, even a held one, releases no
resource the parent uses, so a child drops its parent's locks.
"""

from __future__ import annotations

import os
import threading
from typing import Any

# Objects a forked child inherited and must neither use nor free: the parent's
# clients, loops and queues. Held until the child execs or exits.
_inherited: list[object] = []

# The named locks of this process, keyed by (pid, name). A lock taken from here was
# built by the process that takes it, so no thread of another process can hold it.
# dict.setdefault is atomic, so two threads of a new child agree on one lock. The
# first lock a child builds drops its parent's, so the map holds one process's
# names, a fixed handful.
_locks: dict[tuple[int, str], threading.Lock] = {}


def lock(name: str) -> threading.Lock:
    """This process's lock for ``name``, one of a fixed set of module-level names."""
    pid = os.getpid()
    key = (pid, name)
    found = _locks.get(key)
    if found is None:
        found = _locks.setdefault(key, threading.Lock())
        for stale in [other for other in list(_locks) if other[0] != pid]:
            _locks.pop(stale, None)
    return found


class Lock:
    """A lock that a forked child never inherits held.

    It records the process that built its lock. The first use in a forked child
    builds a new one, so a lock another thread of the parent held at the fork never
    blocks the child. Each holder owns its instance, so nothing outside it keeps the
    lock alive or hands it to another holder.
    """

    __slots__ = ("_owned",)

    def __init__(self) -> None:
        self._owned = (os.getpid(), threading.Lock())

    def _lock(self) -> threading.Lock:
        pid = os.getpid()
        owned = self._owned
        if owned[0] != pid:
            # Two threads of a new child must agree on one lock.
            with lock("process_local.Lock"):
                owned = self._owned
                if owned[0] != pid:
                    owned = self._owned = (pid, threading.Lock())
        return owned[1]

    def acquire(self, blocking: bool = True, timeout: float = -1) -> bool:
        return self._lock().acquire(blocking, timeout)

    def release(self) -> None:
        self._owned[1].release()

    def locked(self) -> bool:
        return self._lock().locked()

    def __enter__(self) -> bool:
        return self._lock().acquire()

    def __exit__(self, *exc: Any) -> None:
        self._owned[1].release()


def keep(*objects: object) -> None:
    """Hold objects a forked child inherited, so the child never frees them."""
    _inherited.extend(obj for obj in objects if obj is not None)
