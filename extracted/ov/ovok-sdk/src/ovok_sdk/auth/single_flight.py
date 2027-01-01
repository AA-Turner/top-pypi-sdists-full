"""Deduplication of concurrent calls, such as token refreshes."""

from __future__ import annotations

import threading
from collections.abc import Callable
from functools import partial
from typing import Generic, NoReturn, TypeVar

T = TypeVar("T")

Settled = Callable[[], T]


class SingleFlight(Generic[T]):
    """Runs one call at a time; callers who arrive while it runs share its outcome instead of repeating it."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._finished_calls = 0
        self._latest: Settled[T] = _nothing_ran

    def run(self, call: Callable[[], T]) -> T:
        """Run `call`, or wait for the run in progress and share its outcome.

        Returns:
            The call's result.

        Raises:
            Exception: Whatever the shared call raised.
        """
        calls_seen = self._finished_calls
        with self._lock:
            if self._finished_calls == calls_seen:
                self._latest = _settle(call)
                self._finished_calls += 1
            latest = self._latest
        return latest()


def _settle(call: Callable[[], T]) -> Settled[T]:
    try:
        value = call()
    except Exception as error:
        return partial(_reraise, error)
    return lambda: value


def _reraise(error: Exception) -> NoReturn:
    raise error


def _nothing_ran() -> NoReturn:
    raise RuntimeError("SingleFlight has run nothing yet.")
