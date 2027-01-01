import asyncio
import logging
from collections import deque
from collections.abc import Callable
from contextlib import suppress

import httpx

from elementary_runtime.common.timeouts import TIMEOUT_ERRORS
from elementary_runtime.coordinator.errors import TelemetryRequestError
from elementary_runtime.coordinator.telemetry.client import TelemetryClient
from elementary_runtime.protocol.limits import MAX_TELEMETRY_EVENTS
from elementary_runtime.protocol.telemetry import TelemetryEvent

logger = logging.getLogger(__name__)

_TRANSPORT_ERRORS = (httpx.HTTPError, *TIMEOUT_ERRORS)


def get_backoff_seconds(
    attempt: int, *, base_seconds: float, max_seconds: float
) -> float:
    delay = base_seconds * (2.0 ** (attempt - 1))
    return min(delay, max_seconds)


class TelemetryEventBuffer:
    def __init__(self, max_buffered_events: int) -> None:
        self._events: deque[TelemetryEvent] = deque(maxlen=max_buffered_events)
        self.dropped_count = 0

    def __len__(self) -> int:
        return len(self._events)

    def __bool__(self) -> bool:
        return bool(self._events)

    def append(self, event: TelemetryEvent) -> bool:
        was_full = (
            self._events.maxlen is not None and len(self._events) >= self._events.maxlen
        )
        self._events.append(event)
        if was_full:
            self.dropped_count += 1
        return was_full

    def pop_batch(self, max_batch_size: int) -> list[TelemetryEvent]:
        size = min(max_batch_size, MAX_TELEMETRY_EVENTS, len(self._events))
        return [self._events.popleft() for _ in range(size)]

    def requeue(self, batch: list[TelemetryEvent]) -> None:
        for event in reversed(batch):
            was_full = (
                self._events.maxlen is not None
                and len(self._events) >= self._events.maxlen
            )
            self._events.appendleft(event)
            if was_full:
                self.dropped_count += 1


class TelemetryFlushTask:
    def __init__(
        self,
        client: TelemetryClient,
        buffer: TelemetryEventBuffer,
        *,
        max_batch_size: int,
        flush_interval_seconds: float,
        max_attempts: int,
        backoff_base_seconds: float,
        backoff_max_seconds: float,
        on_wake: Callable[[], None] | None = None,
    ) -> None:
        self._client = client
        self._buffer = buffer
        self._max_batch_size = max_batch_size
        self._flush_interval_seconds = flush_interval_seconds
        self._max_attempts = max_attempts
        self._backoff_base_seconds = backoff_base_seconds
        self._backoff_max_seconds = backoff_max_seconds
        self._on_wake = on_wake
        self._flush_requested = asyncio.Event()
        self._stop = asyncio.Event()

    def request_flush(self) -> None:
        self._flush_requested.set()

    def stop(self) -> None:
        self._stop.set()
        self._flush_requested.set()

    async def run(self) -> None:
        try:
            while not self._stop.is_set():
                with suppress(*TIMEOUT_ERRORS):
                    await asyncio.wait_for(
                        self._flush_requested.wait(),
                        timeout=self._flush_interval_seconds,
                    )
                self._flush_requested.clear()
                self._wake()
                await self._flush_once()
            await self._drain()
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("telemetry sender loop stopped after unexpected error")

    def _wake(self) -> None:
        if self._on_wake is None:
            return
        try:
            self._on_wake()
        except Exception:
            logger.exception("telemetry wake callback failed")

    async def _drain(self) -> None:
        while self._buffer:
            await self._flush_once()

    async def _flush_once(self) -> None:
        batch = self._buffer.pop_batch(self._max_batch_size)
        if not batch:
            return
        try:
            await self._send_with_retries(batch)
        except asyncio.CancelledError:
            self._buffer.requeue(batch)
            raise

    async def _send_with_retries(self, batch: list[TelemetryEvent]) -> None:
        for attempt in range(1, self._max_attempts + 1):
            try:
                response = await self._client.send(batch)
                logger.debug(
                    "telemetry flush sent events=%s accepted=%s",
                    len(batch),
                    len(response.accepted_event_ids),
                )
                return
            except asyncio.CancelledError:
                raise
            except TelemetryRequestError as error:
                if not error.retryable or attempt >= self._max_attempts:
                    logger.warning(
                        "telemetry flush dropped events=%s status=%s retryable=%s",
                        len(batch),
                        error.status_code,
                        error.retryable,
                    )
                    return
                await asyncio.sleep(self._retry_delay(error, attempt))
            except _TRANSPORT_ERRORS:
                if attempt >= self._max_attempts:
                    logger.warning(
                        "telemetry flush dropped events=%s after transport failure",
                        len(batch),
                    )
                    return
                await asyncio.sleep(self._backoff(attempt))
            except Exception:
                logger.warning(
                    "telemetry flush dropped events=%s after unexpected error",
                    len(batch),
                )
                return

    def _retry_delay(self, error: TelemetryRequestError, attempt: int) -> float:
        if error.retry_after is not None:
            try:
                parsed = float(error.retry_after)
            except ValueError:
                parsed = None
            if parsed is not None:
                return min(parsed, self._backoff_max_seconds)
        return self._backoff(attempt)

    def _backoff(self, attempt: int) -> float:
        return get_backoff_seconds(
            attempt,
            base_seconds=self._backoff_base_seconds,
            max_seconds=self._backoff_max_seconds,
        )
