"""A virtual clock for tests of retry/backoff loops.

Stands in for a module's ``time``: ``sleep`` advances ``monotonic`` instead of
blocking, so a retry budget that spans a minute of wall clock costs nothing to
test while the elapsed-seconds bounds it enforces (caller deadlines, the
not-found grace) are still exercised for real.
"""

from __future__ import annotations


class FakeClock:
    """Patch over a module's ``time``: ``sleep()`` moves the clock forward."""

    def __init__(self, start: float = 0.0) -> None:
        self.now = start
        self._start = start
        self.sleeps: list[float] = []

    def monotonic(self) -> float:
        return self.now

    def time(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds

    @property
    def slept(self) -> float:
        # Read the elapsed time off the clock rather than re-adding ``sleeps``.
        # ``sum()`` uses compensated summation and ``+=`` above does not, so the
        # two disagree in the last bit — enough for an assertion that a retry
        # loop never sleeps past a deadline to fail on a timeline the loop itself
        # considers within budget. The loop reads ``monotonic``, so this must too.
        return self.now - self._start
