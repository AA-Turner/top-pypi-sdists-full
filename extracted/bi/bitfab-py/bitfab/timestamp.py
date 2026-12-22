from __future__ import annotations

import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone

_lock = threading.Lock()
_last_timestamp_us = 0
_recorded_clock: ContextVar[list[int] | None] = ContextVar(
    "bitfab_recorded_clock", default=None
)


def _iso(timestamp_us: int) -> str:
    seconds, microseconds = divmod(timestamp_us, 1_000_000)
    return (
        datetime.fromtimestamp(seconds, timezone.utc)
        .replace(microsecond=microseconds)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )


def now_iso_timestamp() -> str:
    global _last_timestamp_us
    recorded = _recorded_clock.get()
    if recorded is not None:
        recorded[0] += 1
        return _iso(recorded[0])
    wall_clock_us = time.time_ns() // 1_000
    with _lock:
        _last_timestamp_us = max(wall_clock_us, _last_timestamp_us + 1)
        timestamp_us = _last_timestamp_us
    return _iso(timestamp_us)


@contextmanager
def recorded_clock(started_at: float) -> Iterator[RecordedClock]:
    clock = RecordedClock([int(started_at * 1_000_000) - 1])
    token = _recorded_clock.set(clock.now_us)
    try:
        yield clock
    finally:
        _recorded_clock.reset(token)


class RecordedClock:
    def __init__(self, now_us: list[int]) -> None:
        self.now_us = now_us

    def move_to(self, seconds: float | None) -> None:
        if seconds is not None:
            self.now_us[0] = max(self.now_us[0], int(seconds * 1_000_000) - 1)
