import asyncio
import random
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

from elementary_runtime.coordinator.errors import ApiRequestError

_HTTP_DATE_MIN_LENGTH = 4
_MAX_BACKOFF_EXPONENT = 32


@dataclass(frozen=True)
class BackoffPolicy:
    base_seconds: float = 1.0
    max_seconds: float = 30.0
    min_seconds: float = 0.5

    def create_backoff(self) -> "RetryBackoff":
        return RetryBackoff(self)


class RetryBackoff:
    def __init__(self, policy: BackoffPolicy) -> None:
        self._policy = policy
        self._attempt = 0

    def get_next_delay(self, error: ApiRequestError | None = None) -> float:
        self._attempt += 1
        if error is None:
            return get_backoff_seconds(
                self._attempt,
                base_seconds=self._policy.base_seconds,
                max_seconds=self._policy.max_seconds,
                min_seconds=self._policy.min_seconds,
            )
        return get_retry_delay(
            error,
            self._attempt,
            base_seconds=self._policy.base_seconds,
            max_seconds=self._policy.max_seconds,
            min_seconds=self._policy.min_seconds,
        )

    def reset(self) -> None:
        self._attempt = 0

    async def sleep(self, error: ApiRequestError | None = None) -> None:
        await asyncio.sleep(self.get_next_delay(error))


def get_backoff_seconds(
    attempt: int,
    *,
    base_seconds: float,
    max_seconds: float,
    min_seconds: float,
) -> float:
    exponent = min(attempt - 1, _MAX_BACKOFF_EXPONENT)
    capped = min(base_seconds * (2.0**exponent), max_seconds)
    return random.uniform(min(min_seconds, capped), capped)


def get_retry_delay(
    error: ApiRequestError,
    attempt: int,
    *,
    base_seconds: float,
    max_seconds: float,
    min_seconds: float,
    now: datetime | None = None,
) -> float:
    retry_after = _parse_retry_after(error.retry_after, now)
    if retry_after is not None:
        return retry_after
    return get_backoff_seconds(
        attempt,
        base_seconds=base_seconds,
        max_seconds=max_seconds,
        min_seconds=min_seconds,
    )


def _parse_retry_after(value: str | None, now: datetime | None) -> float | None:
    if value is None:
        return None
    try:
        seconds = float(value)
    except ValueError:
        seconds = None
    if seconds is not None:
        return max(seconds, 0.0)
    if len(value) < _HTTP_DATE_MIN_LENGTH:
        return None
    try:
        parsed = parsedate_to_datetime(value)
    except (TypeError, ValueError, IndexError, OverflowError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    current = now if now is not None else datetime.now(UTC)
    return max((parsed - current).total_seconds(), 0.0)
