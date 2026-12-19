import time
from collections import deque
from collections.abc import Callable

DEFAULT_FLUSH_INTERVAL_SECONDS = 60.0
DEFAULT_MAX_REQUESTS_PER_SECOND = 100
MAX_REQUESTS_PER_ASYNC_JOB = 1_000


class WriteBudget:
    _clock: Callable[[], float]
    _flush_interval_seconds: float
    _max_requests_per_second: int
    _last_flush_at: float | None
    _request_times: deque[float]

    def __init__(
        self,
        *,
        clock: Callable[[], float] = time.monotonic,
        flush_interval_seconds: float = DEFAULT_FLUSH_INTERVAL_SECONDS,
        max_requests_per_second: int = DEFAULT_MAX_REQUESTS_PER_SECOND,
    ) -> None:
        if flush_interval_seconds < 0:
            raise ValueError("flush interval must not be negative")
        if max_requests_per_second <= 0:
            raise ValueError("request rate must be positive")
        self._clock = clock
        self._flush_interval_seconds = flush_interval_seconds
        self._max_requests_per_second = max_requests_per_second
        self._last_flush_at = None
        self._request_times = deque()

    def should_flush(self) -> bool:
        if self._last_flush_at is None:
            return True
        return self._clock() - self._last_flush_at >= self._flush_interval_seconds

    def mark_flush(self) -> None:
        self._last_flush_at = self._clock()

    def available_requests(self) -> int:
        now = self._clock()
        self._discard_expired_requests(now=now)
        return self._max_requests_per_second - len(self._request_times)

    def record_requests(self, *, count: int) -> None:
        if count < 0:
            raise ValueError("request count must not be negative")
        now = self._clock()
        self._discard_expired_requests(now=now)
        if len(self._request_times) + count > self._max_requests_per_second:
            raise ValueError("request rate budget exceeded")
        self._request_times.extend([now] * count)

    def _discard_expired_requests(self, *, now: float) -> None:
        cutoff = now - 1.0
        while self._request_times and self._request_times[0] <= cutoff:
            self._request_times.popleft()
