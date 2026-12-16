"""BackgroundRead: a value read from a file in the home on a thread of its own, so a relayed call never waits on a
home that stopped answering (a hard NFS mount whose server went away held every relayed answer, cluster smoke S6)."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from typing import Generic, TypeVar

T = TypeVar("T")

#: A value serves this long after its read began (main's own bound: the relay re-read its config every 30 s).
MAX_AGE_S = 30.0
#: A call that finds no value young enough waits for a read only this long after the read started.
FIRST_WAIT_S = 1.0


class BackgroundRead(Generic[T]):
    """`get()`: the last value `read` returned while its read began less than `max_age_s` ago, else None. A call that
    finds it half that old starts a read on a thread of its own (a failed one is tried again half `max_age_s` later)
    and still gets the value; one that finds it too old (a quiet spell) waits for the read until `FIRST_WAIT_S` after
    it started. A home that stopped answering: None once the value is too old (the caller fails closed)."""

    def __init__(self, read: Callable[[], T], *, name: str, max_age_s: float = MAX_AGE_S) -> None:
        self._read = read
        self._name = name
        self._max_age_s = max_age_s
        self._changed = threading.Condition()  # notified after each read, answered or failed
        self._value: T | None = None
        self._read_at = self._tried_at = float("-inf")
        self._reader: threading.Thread | None = None

    def start(self) -> None:
        """Starts a read when one is due, waiting for nothing."""
        with self._changed:
            self._start_if_due(time.monotonic())

    def get(self) -> T | None:
        with self._changed:
            now = time.monotonic()
            self._start_if_due(now)
            wanted_since = now - self._max_age_s
            if self._read_at < wanted_since and self._reader is not None:
                until = self._tried_at + FIRST_WAIT_S
                while self._reader is not None and self._read_at < wanted_since and time.monotonic() < until:
                    self._changed.wait(until - time.monotonic())
            return self._value if self._read_at >= wanted_since else None

    def _start_if_due(self, now: float) -> None:
        """Under the lock: a read once the value is half `max_age_s` old, unless one runs or failed lately."""
        due_s = self._max_age_s / 2
        if now - self._read_at < due_s or self._reader is not None or now - self._tried_at < due_s:
            return
        reader = threading.Thread(target=self._read_once, name=self._name, daemon=True)
        try:
            reader.start()
        except RuntimeError:  # no thread to read with (a thread limit, the interpreter exiting): what is known serves
            return
        self._reader, self._tried_at = reader, now

    def _read_once(self) -> None:
        began = time.monotonic()  # a value is as old as its read: one that stalled past `max_age_s` never serves
        try:
            value = self._read()
            with self._changed:
                self._value, self._read_at = value, began
        except Exception:  # noqa: BLE001 -- tried again half `max_age_s` later
            pass
        finally:
            with self._changed:
                self._reader = None
                self._changed.notify_all()
