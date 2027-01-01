"""Wall-clock time in epoch milliseconds."""

import time
from collections.abc import Callable

MS_PER_SECOND = 1000
NS_PER_MS = 1_000_000

Clock = Callable[[], int]


def epoch_ms() -> int:
    """Return the current time in milliseconds since the Unix epoch."""
    return time.time_ns() // NS_PER_MS
