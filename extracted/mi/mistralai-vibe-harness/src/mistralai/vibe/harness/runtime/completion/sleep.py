"""Give a model call its retries back when the machine sleeps.

A laptop with its lid closed still wakes for a minute now and then, often with no network.
The attempt that runs then, and the one the next sleep cuts, fail like any broken connection
and would spend the call's retries hours before the user is back. A sleep of the machine
since the last failed attempt gives the retries back, so the call goes on until an attempt
runs on a machine that stays awake.

Each retry layer keeps its own count and restarts it when `SleepEpoch.observe()` has moved
since it last looked. The epoch moves for a sleep only while the call is younger than its
limit, time asleep included, so a laptop closed for days does not keep paying for attempts
each sleep cuts.

The sleep is the gap between two clocks of one source, one that stops while the machine
sleeps and one that does not. Windows' monotonic clock counts sleep and Python's ``time`` has
no such pair there, so a sleep on Windows gives nothing back.
"""

import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from contextvars import ContextVar

from ..logging import get_logger

logger = get_logger(__name__)

MAX_TIME_WITH_SLEEP_SECONDS = 86_400.0
"""The default age of a call, asleep time included, past which a sleep gives no retries back."""

RETRY_SECONDS_AFTER_SLEEP = 300.0
"""The default awake time after a sleep during which a call unable to reach a provider retries."""

_RETRY_BACKOFF_INITIAL_SECONDS = 0.5
_RETRY_BACKOFF_FACTOR = 1.5
_RETRY_BACKOFF_MAX_SECONDS = 30.0


def retry_backoff_seconds(retry_number: int) -> float:
    """The wait before the given retry, from 1, of the backoff both layers use after a wake.

    It is the local runtime's: half a second, growing by half each time up to 30 seconds. Each
    layer adds its own jitter.
    """
    return min(
        _RETRY_BACKOFF_INITIAL_SECONDS * _RETRY_BACKOFF_FACTOR ** min(retry_number - 1, 16),
        _RETRY_BACKOFF_MAX_SECONDS,
    )


# Above the jitter between two reads of a pair of clocks, below any real sleep.
_MIN_SLEEP_SECONDS = 1.0


# Twin: mistralai_vibe_local_harness.vibe.adapters._retry._sleep_clock_ids picks the same pair.
def _sleep_clock_ids() -> tuple[int, int] | None:
    """The clock that counts the time asleep and the one that does not, of the pairs `time` has:
    Linux's, then macOS's; `None` without either.

    They come from `time` and not from `sys.platform`, which a host's tests may set to another
    platform's name.
    """
    for counts_sleep, stops_asleep in (
        ("CLOCK_BOOTTIME", "CLOCK_MONOTONIC"),
        ("CLOCK_MONOTONIC_RAW", "CLOCK_UPTIME_RAW"),
    ):
        if hasattr(time, counts_sleep) and hasattr(time, stops_asleep):
            return getattr(time, counts_sleep), getattr(time, stops_asleep)
    return None


_SLEEP_CLOCK_IDS = _sleep_clock_ids()


def _clocks() -> tuple[float, float] | None:
    """The time on the clock that counts the time asleep and on the one that does not."""
    if _SLEEP_CLOCK_IDS is None:
        return None
    counts_sleep, stops_asleep = _SLEEP_CLOCK_IDS
    return time.clock_gettime(counts_sleep), time.clock_gettime(stops_asleep)


class SleepEpoch:
    """The number of sleeps of the machine that gave a call its retries back."""

    def __init__(
        self,
        max_time_with_sleep_seconds: float = MAX_TIME_WITH_SLEEP_SECONDS,
        retry_seconds_after_sleep: float = RETRY_SECONDS_AFTER_SLEEP,
    ) -> None:
        self._max_time_with_sleep_seconds = max_time_with_sleep_seconds
        self._retry_seconds_after_sleep = retry_seconds_after_sleep
        clocks = _clocks()
        self._started, self._asleep = (0.0, 0.0) if clocks is None else (clocks[0], _gap(clocks))
        self._awake_at_last_sleep: float | None = None
        self._retries_in_window = 0
        self._epoch = 0

    def observe(self) -> int:
        """The epoch after looking at the clocks: it moves once for every sleep seen.

        It may be called any number of times for one failure: it returns the cumulative epoch,
        and the layer that looks first takes the sleep, so every layer compares the epoch it gets
        with the one it last saw.
        """
        clocks = _clocks()
        if clocks is None:
            return self._epoch
        asleep = _gap(clocks)
        slept_seconds, self._asleep = asleep - self._asleep, asleep
        age_seconds = clocks[0] - self._started
        if slept_seconds >= _MIN_SLEEP_SECONDS and age_seconds < self._max_time_with_sleep_seconds:
            self._epoch += 1
            self._awake_at_last_sleep = clocks[1]
            self._retries_in_window = 0
            logger.warning(
                "model_retries_restarted_after_sleep",
                slept_seconds=round(slept_seconds),
                call_age_seconds=round(age_seconds),
            )
        return self._epoch

    def count_retry_in_window(self) -> int:
        """The number of the retry the call makes now, from 1 at each sleep, for any layer.

        Both layers that retry within the window (opening the stream, and a stream that breaks)
        take their backoff from this one count, so a retry of one layer goes on from the wait the
        other had reached.
        """
        self._retries_in_window += 1
        return self._retries_in_window

    def wake_window_spent(self) -> bool:
        """Whether a sleep opened the window and the call has used all of it.

        The retries a sleep gave back end with the window, as the local runtime's budget does; a
        window of zero seconds is no window, and a new sleep opens it again.
        """
        return (
            self._retry_seconds_after_sleep > 0
            and self._awake_at_last_sleep is not None
            and self.wake_window_seconds_left() <= 0
        )

    def wake_window_seconds_left(self) -> float:
        """The awake seconds left to a call that a sleep gave retries back, `0` outside the window.

        The window opens when a sleep gives retries back and closes after
        `retry_seconds_after_sleep` awake seconds; only a new sleep, and not past the call's age
        limit, opens it again.
        """
        clocks = _clocks()
        if clocks is None or self._awake_at_last_sleep is None:
            return 0.0
        return max(0.0, self._retry_seconds_after_sleep - (clocks[1] - self._awake_at_last_sleep))


def _gap(clocks: tuple[float, float]) -> float:
    return clocks[0] - clocks[1]


_active_sleep_epoch: ContextVar[SleepEpoch | None] = ContextVar("active_sleep_epoch", default=None)


def active_sleep_epoch() -> SleepEpoch | None:
    """The epoch of the call this code runs for, `None` outside of one."""
    return _active_sleep_epoch.get()


@asynccontextmanager
async def sleep_epoch_scope(
    max_time_with_sleep_seconds: float = MAX_TIME_WITH_SLEEP_SECONDS,
    retry_seconds_after_sleep: float = RETRY_SECONDS_AFTER_SLEEP,
) -> AsyncIterator[SleepEpoch]:
    """Run one model call under an epoch, which each layer of its retries reads.

    A scope inside another one shares its epoch, so a host that retries a call and the call's own
    retries restart together, and the call's age is the outer one's.
    """
    active = _active_sleep_epoch.get()
    if active is not None:
        yield active
        return
    epoch = SleepEpoch(max_time_with_sleep_seconds, retry_seconds_after_sleep)
    token = _active_sleep_epoch.set(epoch)
    try:
        yield epoch
    finally:
        _active_sleep_epoch.reset(token)


__all__ = [
    "MAX_TIME_WITH_SLEEP_SECONDS",
    "RETRY_SECONDS_AFTER_SLEEP",
    "SleepEpoch",
    "active_sleep_epoch",
    "retry_backoff_seconds",
    "sleep_epoch_scope",
]
