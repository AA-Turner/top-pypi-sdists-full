import asyncio
import logging
import time
import uuid
from contextlib import suppress
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Self

from pydantic import ValidationError

from elementary_runtime.common.timeouts import TIMEOUT_ERRORS
from elementary_runtime.coordinator.errors import TelemetryConfigError
from elementary_runtime.coordinator.telemetry.client import TelemetryClient
from elementary_runtime.coordinator.telemetry.flush import (
    TelemetryEventBuffer,
    TelemetryFlushTask,
    get_backoff_seconds,
)
from elementary_runtime.execution.redaction.exceptions import build_exception_fields
from elementary_runtime.protocol.enums import (
    ExceptionComponent,
    ExceptionOperation,
    RuntimeStopReason,
    TaskExecutionOutcome,
    TaskType,
    TelemetryEventType,
)
from elementary_runtime.protocol.limits import MAX_TELEMETRY_EVENTS
from elementary_runtime.protocol.telemetry import (
    RuntimeExceptionEvent,
    RuntimeExceptionFields,
    RuntimeStartedEvent,
    RuntimeStartedFields,
    RuntimeStoppedEvent,
    RuntimeStoppedFields,
    TaskExecutionSummaryEvent,
    TaskExecutionSummaryFields,
    TelemetryEvent,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class TelemetrySenderConfig:
    max_buffered_events: int = 1024
    max_batch_size: int = MAX_TELEMETRY_EVENTS
    flush_interval_seconds: float = 30.0
    max_attempts: int = 3
    backoff_base_seconds: float = 1.0
    backoff_max_seconds: float = 30.0
    exception_dedup_window_seconds: float = 300.0
    drain_timeout_seconds: float = 10.0

    def __post_init__(self) -> None:
        _require_at_least(self.max_buffered_events, 1, "max_buffered_events")
        _require_at_least(self.max_batch_size, 1, "max_batch_size")
        _require_at_least(self.max_attempts, 1, "max_attempts")
        _require_non_negative(self.flush_interval_seconds, "flush_interval_seconds")
        _require_non_negative(self.backoff_base_seconds, "backoff_base_seconds")
        _require_non_negative(self.backoff_max_seconds, "backoff_max_seconds")
        _require_non_negative(
            self.exception_dedup_window_seconds, "exception_dedup_window_seconds"
        )
        _require_non_negative(self.drain_timeout_seconds, "drain_timeout_seconds")
        if self.max_batch_size > MAX_TELEMETRY_EVENTS:
            raise TelemetryConfigError(
                "max_batch_size cannot exceed the protocol batch limit"
            )
        if self.max_batch_size > self.max_buffered_events:
            raise TelemetryConfigError(
                "max_batch_size cannot exceed max_buffered_events"
            )
        if self.backoff_max_seconds < self.backoff_base_seconds:
            raise TelemetryConfigError(
                "backoff_max_seconds cannot be below backoff_base_seconds"
            )
        required_drain = sum(
            get_backoff_seconds(
                attempt,
                base_seconds=self.backoff_base_seconds,
                max_seconds=self.backoff_max_seconds,
            )
            for attempt in range(1, self.max_attempts)
        )
        if self.drain_timeout_seconds < required_drain:
            raise TelemetryConfigError(
                "drain_timeout_seconds must cover the summed retry backoff"
            )


@dataclass
class _TrackedException:
    fields: RuntimeExceptionFields
    first_seen: float
    count: int = 0
    started_at: datetime | None = None
    last_occurred_at: datetime | None = None


class TelemetrySender:
    def __init__(
        self,
        client: TelemetryClient,
        config: TelemetrySenderConfig | None = None,
    ) -> None:
        self._client = client
        self._config = config or TelemetrySenderConfig()
        self._buffer = TelemetryEventBuffer(self._config.max_buffered_events)
        self._flush: TelemetryFlushTask | None = None
        self._task: asyncio.Task[None] | None = None
        self._tracked_exceptions: dict[str, _TrackedException] = {}

    async def start(self) -> None:
        if self._task is not None:
            return
        flush = TelemetryFlushTask(
            self._client,
            self._buffer,
            max_batch_size=self._config.max_batch_size,
            flush_interval_seconds=self._config.flush_interval_seconds,
            max_attempts=self._config.max_attempts,
            backoff_base_seconds=self._config.backoff_base_seconds,
            backoff_max_seconds=self._config.backoff_max_seconds,
            on_wake=self._expire_tracked_exceptions,
        )
        self._flush = flush
        self._task = asyncio.create_task(flush.run())

    async def aclose(self) -> None:
        self._emit_pending_summaries()
        task = self._task
        flush = self._flush
        if task is None or flush is None:
            return
        flush.stop()
        try:
            await asyncio.wait_for(task, timeout=self._config.drain_timeout_seconds)
        except TIMEOUT_ERRORS:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
        self._task = None
        self._flush = None

    async def __aenter__(self) -> Self:
        await self.start()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: object,
    ) -> None:
        await self.aclose()

    def send(self, event: TelemetryEvent) -> None:
        try:
            dropped_oldest = self._buffer.append(event)
            if dropped_oldest:
                logger.warning(
                    "telemetry buffer full, dropping oldest event dropped_total=%s",
                    self._buffer.dropped_count,
                )
            flush = self._flush
            if flush is not None and len(self._buffer) >= self._config.max_batch_size:
                flush.request_flush()
        except Exception:
            logger.warning("failed to buffer telemetry event")

    def record_started(self, agent_version: str) -> None:
        try:
            event: TelemetryEvent = RuntimeStartedEvent(
                event_id=_create_event_id(),
                occurred_at=_get_occurred_at(),
                type=TelemetryEventType.RUNTIME_STARTED,
                fields=RuntimeStartedFields(agent_version=agent_version),
            )
        except ValidationError:
            logger.warning("failed to build telemetry event")
            return
        self.send(event)

    def record_stopped(self, reason: RuntimeStopReason) -> None:
        try:
            event: TelemetryEvent = RuntimeStoppedEvent(
                event_id=_create_event_id(),
                occurred_at=_get_occurred_at(),
                type=TelemetryEventType.RUNTIME_STOPPED,
                fields=RuntimeStoppedFields(reason=reason),
            )
        except ValidationError:
            logger.warning("failed to build telemetry event")
            return
        self.send(event)

    def record_task_summary(
        self,
        *,
        task_type: TaskType,
        outcome: TaskExecutionOutcome,
        duration_seconds: float,
    ) -> None:
        try:
            event: TelemetryEvent = TaskExecutionSummaryEvent(
                event_id=_create_event_id(),
                occurred_at=_get_occurred_at(),
                type=TelemetryEventType.TASK_EXECUTION_SUMMARY,
                fields=TaskExecutionSummaryFields(
                    task_type=task_type,
                    outcome=outcome,
                    duration_seconds=duration_seconds,
                ),
            )
        except ValidationError:
            logger.warning("failed to build telemetry event")
            return
        self.send(event)

    def record_exception(
        self,
        exc: BaseException,
        *,
        component: ExceptionComponent,
        operation: ExceptionOperation,
        error_code: str | None = None,
        retryable: bool | None = None,
    ) -> None:
        try:
            fields = build_exception_fields(
                exc,
                component=component,
                operation=operation,
                error_code=error_code,
                retryable=retryable,
            )
            # Cloud dedups retries of one event_id. A failing loop mints a new
            # event each time, so the runtime drops repeats of one fingerprint
            # before they leave the process.
            now = time.monotonic()
            self._prune_tracked_exceptions(now)
            tracked = self._tracked_exceptions.get(fields.fingerprint)
            if tracked is not None:
                occurred_at = _get_occurred_at()
                if tracked.started_at is None:
                    tracked.started_at = occurred_at
                tracked.count += 1
                tracked.last_occurred_at = occurred_at
                return
            self._tracked_exceptions[fields.fingerprint] = _TrackedException(
                fields=fields,
                first_seen=now,
            )
            self.send(
                RuntimeExceptionEvent(
                    event_id=_create_event_id(),
                    occurred_at=_get_occurred_at(),
                    type=TelemetryEventType.RUNTIME_EXCEPTION,
                    fields=fields,
                )
            )
        except ValidationError:
            logger.warning("failed to build runtime exception telemetry event")
        except Exception:
            logger.warning("failed to record runtime exception")

    def _expire_tracked_exceptions(self) -> None:
        self._prune_tracked_exceptions(time.monotonic())

    def _prune_tracked_exceptions(self, now: float) -> None:
        cutoff = now - self._config.exception_dedup_window_seconds
        expired = [
            fingerprint
            for fingerprint, tracked in self._tracked_exceptions.items()
            if tracked.first_seen <= cutoff
        ]
        for fingerprint in expired:
            tracked = self._tracked_exceptions.pop(fingerprint)
            self._emit_suppressed_summary(tracked)

    def _emit_pending_summaries(self) -> None:
        pending = list(self._tracked_exceptions.values())
        self._tracked_exceptions.clear()
        for tracked in pending:
            self._emit_suppressed_summary(tracked)

    def _emit_suppressed_summary(self, tracked: _TrackedException) -> None:
        if (
            tracked.count == 0
            or tracked.started_at is None
            or tracked.last_occurred_at is None
        ):
            return
        self.send(
            RuntimeExceptionEvent(
                event_id=_create_event_id(),
                occurred_at=tracked.last_occurred_at,
                type=TelemetryEventType.RUNTIME_EXCEPTION,
                fields=tracked.fields.model_copy(
                    update={
                        "count": tracked.count,
                        "started_at": tracked.started_at,
                    }
                ),
            )
        )


def _require_at_least(value: int, minimum: int, name: str) -> None:
    if value < minimum:
        raise TelemetryConfigError(f"{name} must be at least {minimum}")


def _require_non_negative(value: float, name: str) -> None:
    if value < 0:
        raise TelemetryConfigError(f"{name} cannot be negative")


def _create_event_id() -> str:
    return str(uuid.uuid4())


def _get_occurred_at() -> datetime:
    return datetime.now(UTC)
