"""Private helpers for v1 timer store implementations."""

from __future__ import annotations

import time
from typing import Iterable, Optional

from rasa.api.timers.v1.types import SessionTimer


def normalize_cutoff_time(cutoff_time: Optional[float]) -> float:
    """Return the expiration cutoff, defaulting to the current time."""
    return cutoff_time if cutoff_time is not None else time.time()


def filter_expired(
    timers: Iterable[SessionTimer], check_time: float
) -> list[SessionTimer]:
    """Return timers scheduled at or before the cutoff."""
    return [timer for timer in timers if timer.scheduled_time <= check_time]


def should_skip_delete(
    timer: Optional[SessionTimer],
    only_if_scheduled_time: Optional[float],
) -> bool:
    """Return whether a conditional timer deletion must be skipped."""
    if timer is None:
        return True
    return (
        only_if_scheduled_time is not None
        and timer.scheduled_time != only_if_scheduled_time
    )
