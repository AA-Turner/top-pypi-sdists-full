"""SlowWaitWatch: an append that waits without a bound by design (a run's terminal status, an upload) says once, after
30 s, what it waits on: the outbox, its network mount and PROBE_OUTBOX_DIR (T2)."""

from __future__ import annotations

from contextlib import contextmanager
import itertools
import os
import threading
import time
from typing import Any, Iterator

SLOW_WAIT_SECONDS = 30.0


class SlowWaitWatch:
    """One daemon thread per process, idle until a watched wait passes `SLOW_WAIT_SECONDS`; then one line for it."""

    def __init__(self) -> None:
        self._changed = threading.Condition()
        #: token -> (when it is due, the outbox folder).
        self._waits: dict[int, tuple[float, Any]] = {}
        self._tokens = itertools.count()
        self._thread: threading.Thread | None = None
        self.pid = os.getpid()

    @contextmanager
    def watch(self, directory: Any) -> Iterator[None]:
        token = self._add(directory)
        try:
            yield
        finally:
            with self._changed:
                self._waits.pop(token, None)

    def _add(self, directory: Any) -> int | None:
        with self._changed:
            if self._thread is None:
                thread = threading.Thread(target=self._watch_waits, name="probe-outbox-slow-wait", daemon=True)
                try:
                    thread.start()
                except RuntimeError:  # no thread at interpreter shutdown: the wait goes on unwatched
                    return None
                self._thread = thread
            token = next(self._tokens)
            if not self._waits:
                self._changed.notify_all()  # else the thread already wakes at an earlier due time
            self._waits[token] = (time.monotonic() + SLOW_WAIT_SECONDS, directory)
            return token

    def _watch_waits(self) -> None:
        while True:
            with self._changed:
                while not self._waits:
                    self._changed.wait()
                token, (due, directory) = min(self._waits.items(), key=lambda item: item[1][0])
                left = due - time.monotonic()
                if left > 0:
                    self._changed.wait(left)
                    continue
                del self._waits[token]
            say_slow_wait(directory)


def say_slow_wait(directory: Any) -> None:
    """One stderr line naming the outbox and, on a network filesystem, its mount. Never raises."""
    try:
        from probe.foundation.os_backend.filesystems import NETWORK_FSTYPES, get_mount_without_touching
        from probe.foundation.safe_warn import safe_warn as _diagnostics

        mount = get_mount_without_touching(directory)
        if mount is not None and mount[1] in NETWORK_FSTYPES:
            _diagnostics.warn(
                f"probe: waited {SLOW_WAIT_SECONDS:g} s so far to queue a write in the outbox at {directory}, on the "
                f"{mount[1]} mount {mount[0]}; a network filesystem that stopped answering holds this until it "
                "answers. Set PROBE_OUTBOX_DIR to a local disk."
            )
        else:
            _diagnostics.warn(
                f"probe: waited {SLOW_WAIT_SECONDS:g} s so far to queue a write in the outbox at {directory} (another "
                "process holds its append lock, or the disk is slow); it waits until the outbox takes it. "
                "PROBE_OUTBOX_DIR moves the outbox."
            )
    except Exception:  # noqa: BLE001 -- a hint, never a failure
        pass


_WATCH: list[SlowWaitWatch] = []
_WATCH_LOCK = threading.Lock()


def _reset_after_fork() -> None:
    """A forked child starts with a free lock: another thread may have held it at the fork."""
    global _WATCH_LOCK
    _WATCH_LOCK = threading.Lock()
    _WATCH.clear()


if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_reset_after_fork)


@contextmanager
def watch_slow_wait(directory: Any) -> Iterator[None]:
    """`SlowWaitWatch.watch` on this process's watch (a forked child gets its own)."""
    with _WATCH_LOCK:
        if not _WATCH or _WATCH[0].pid != os.getpid():
            _WATCH[:] = [SlowWaitWatch()]
        watch = _WATCH[0]
    with watch.watch(directory):
        yield
