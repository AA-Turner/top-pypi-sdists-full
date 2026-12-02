"""The memory every lane of this process may hold in records it has not yet sent.

One budget per process, shared by every lane. A lane is one endpoint and API key, so an
app that sends under several keys has several lanes, and a budget per lane would let
it hold that many times the memory a user configured. The budget holds a record from
the moment it is queued until the server acknowledges it or the lane drops it, so a
record waiting out a retry still counts.

Each lane checks the process total against its own ``max_queue_bytes``. Lanes left at
the default share one bound. A lane configured higher may fill the process up to its
own bound, and one configured lower sheds sooner, so no lane holds the others to a
setting it did not choose.

A forked child starts with an empty budget, as it starts with empty queues: the
records its parent held are the parent's to send.
"""

from __future__ import annotations

import os
import threading

from . import process_local


class QueueBudget:
    """Bytes held by queued and in-flight records, against a limit each caller names."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._held = 0

    def hold(self, size: int, limit: int) -> bool:
        """Count ``size`` more bytes if the total stays within ``limit``. False sheds the record."""
        with self._lock:
            if self._held + size > limit:
                return False
            self._held += size
            return True

    def release(self, size: int) -> None:
        if size <= 0:
            return
        with self._lock:
            self._held = max(0, self._held - size)

    @property
    def held(self) -> int:
        return self._held


_budget: QueueBudget | None = None
_budget_pid = 0


def current() -> QueueBudget:
    """This process's budget, new in a forked child."""
    global _budget, _budget_pid
    found = _budget
    pid = os.getpid()
    if found is not None and _budget_pid == pid:
        return found
    with process_local.lock("queue_budget"):
        if _budget is None or _budget_pid != pid:
            _budget, _budget_pid = QueueBudget(), pid
        return _budget
