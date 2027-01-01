"""When and how long to wait before retrying a request."""

from __future__ import annotations

import math
import time
from collections.abc import Callable
from email.utils import parsedate_to_datetime

from ovok_sdk.clock import MS_PER_SECOND
from ovok_sdk.http.request import HttpRequest

RETRYABLE_STATUSES = frozenset({429, 502, 503, 504})
IDEMPOTENT_METHODS = frozenset({"GET", "HEAD", "PUT", "DELETE"})
BASE_DELAY_SECONDS = 0.3
MAX_DELAY_SECONDS = 5.0
BACKOFF_FACTOR = 2

Sleep = Callable[[float], None]


class RetryPolicy:
    """Retries safe requests on network failures and 429, 502, 503 and 504, with backoff.

    Args:
        max_retries: Retries allowed after the first attempt.
        sleep: Waits the given number of seconds.
    """

    def __init__(self, max_retries: int, sleep: Sleep = time.sleep) -> None:
        self._max_retries = max_retries
        self._sleep = sleep

    def allows(self, request: HttpRequest, attempt: int) -> bool:
        """Whether `request` may be retried after failed attempt number `attempt` (0-based)."""
        repeatable = request.method in IDEMPOTENT_METHODS if request.idempotent is None else request.idempotent
        return repeatable and attempt < self._max_retries

    def is_retryable_status(self, status: int) -> bool:
        """Whether a response with `status` is worth retrying."""
        return status in RETRYABLE_STATUSES

    def pause(self, attempt: int, retry_after_ms: int | None) -> None:
        """Wait before the next attempt: `retry_after_ms` if given, else exponential backoff, at most 5 s."""
        backoff = BASE_DELAY_SECONDS * BACKOFF_FACTOR**attempt
        delay = backoff if retry_after_ms is None else retry_after_ms / MS_PER_SECOND
        self._sleep(min(delay, MAX_DELAY_SECONDS))


def retry_after_ms(header: str | None) -> int | None:
    """Reads Retry-After as seconds or an HTTP date; a past moment means now.

    Returns:
        The delay in milliseconds, or None when the header is absent or unreadable.
    """
    if header is None:
        return None
    seconds = _delay_seconds(header.strip())
    return None if seconds is None else max(0, round(seconds * MS_PER_SECOND))


def _delay_seconds(value: str) -> float | None:
    try:
        seconds = float(value)
    except ValueError:
        return _seconds_until(value)
    return seconds if math.isfinite(seconds) else None


def _seconds_until(http_date: str) -> float | None:
    try:
        moment = parsedate_to_datetime(http_date)
    except (TypeError, ValueError, IndexError):
        return None
    return moment.timestamp() - time.time()
