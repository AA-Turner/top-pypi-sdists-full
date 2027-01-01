import asyncio
from collections.abc import Callable, Sequence
from typing import Any

from elementary_runtime.config.sections import CloudConfig
from elementary_runtime.coordinator.errors import TelemetryRequestError
from elementary_runtime.coordinator.http import HttpConfig
from elementary_runtime.coordinator.telemetry.client import TelemetryClient
from elementary_runtime.coordinator.telemetry.sender import (
    TelemetrySender,
    TelemetrySenderConfig,
)
from elementary_runtime.protocol.enums import (
    ExceptionComponent,
    ExceptionOperation,
    RuntimeStopReason,
    TaskExecutionOutcome,
    TaskType,
    TelemetryEventType,
)
from elementary_runtime.protocol.telemetry import (
    RuntimeExceptionEvent,
    RuntimeStartedEvent,
    RuntimeStoppedEvent,
    TaskExecutionSummaryEvent,
    TelemetryEvent,
    TelemetryResponse,
)

from ..factory import Factory


class RecordingClient(TelemetryClient):
    def __init__(self) -> None:
        cloud = CloudConfig.model_validate(
            {"token": Factory.TOKEN, "api_url": Factory.API_URL}
        )
        super().__init__(HttpConfig.from_cloud_config(cloud, Factory.INSTANCE_ID))
        self.batches: list[list[TelemetryEvent]] = []
        self.attempts = 0
        self._fail_remaining = 0
        self._error: BaseException | None = None
        self._hang = asyncio.Event()
        self._hang.clear()
        self._should_hang = False

    def fail(self, times: int, error: BaseException) -> None:
        self._fail_remaining = times
        self._error = error

    def hang(self) -> None:
        self._should_hang = True
        self._hang = asyncio.Event()

    def release(self) -> None:
        self._hang.set()

    async def send(self, events: Sequence[TelemetryEvent]) -> TelemetryResponse:
        self.attempts += 1
        if self._should_hang:
            await self._hang.wait()
        if self._fail_remaining > 0:
            self._fail_remaining -= 1
            assert self._error is not None
            raise self._error
        self.batches.append(list(events))
        return TelemetryResponse(
            accepted_event_ids=[event.event_id for event in events]
        )


def _started_event(event_id: str) -> RuntimeStartedEvent:
    return RuntimeStartedEvent.model_validate(
        Factory.runtime_started_event(event_id=event_id)
    )


def _config(**overrides: Any) -> TelemetrySenderConfig:
    values: dict[str, Any] = {
        "max_buffered_events": 32,
        "max_batch_size": 8,
        "flush_interval_seconds": 0.05,
        "max_attempts": 3,
        "backoff_base_seconds": 0.0,
        "backoff_max_seconds": 0.0,
        "exception_dedup_window_seconds": 300.0,
        "drain_timeout_seconds": 1.0,
    }
    values.update(overrides)
    return TelemetrySenderConfig(**values)


async def _wait_until(predicate: Callable[[], bool], timeout: float = 1.0) -> None:
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    while loop.time() < deadline:
        if predicate():
            return
        await asyncio.sleep(0.01)
    raise AssertionError("condition not met before timeout")


def _retryable_error() -> TelemetryRequestError:
    return TelemetryRequestError(
        "telemetry request failed with status 503",
        status_code=503,
        retry_after="0",
        code=None,
        request_id=None,
        retryable=True,
    )


def _non_retryable_error() -> TelemetryRequestError:
    return TelemetryRequestError(
        "telemetry request failed with status 422",
        status_code=422,
        retry_after=None,
        code=None,
        request_id=None,
        retryable=False,
    )


async def test_flushes_when_batch_is_full() -> None:
    client = RecordingClient()
    async with TelemetrySender(
        client, _config(max_batch_size=2, flush_interval_seconds=60)
    ) as sender:
        sender.send(_started_event("e1"))
        sender.send(_started_event("e2"))
        await _wait_until(lambda: len(client.batches) == 1)
    assert [event.event_id for event in client.batches[0]] == ["e1", "e2"]


async def test_flushes_on_interval() -> None:
    client = RecordingClient()
    async with TelemetrySender(
        client, _config(max_batch_size=32, flush_interval_seconds=0.05)
    ) as sender:
        sender.send(_started_event("e1"))
        await _wait_until(lambda: len(client.batches) == 1)
    assert [event.event_id for event in client.batches[0]] == ["e1"]


async def test_full_buffer_drops_oldest() -> None:
    client = RecordingClient()
    sender = TelemetrySender(client, _config(max_buffered_events=2, max_batch_size=2))
    sender.send(_started_event("e1"))
    sender.send(_started_event("e2"))
    sender.send(_started_event("e3"))
    await sender.start()
    await sender.aclose()
    sent = [event.event_id for batch in client.batches for event in batch]
    assert sent == ["e2", "e3"]


async def test_send_returns_without_waiting_for_client() -> None:
    client = RecordingClient()
    client.hang()
    sender = TelemetrySender(
        client,
        _config(max_batch_size=1, flush_interval_seconds=60, drain_timeout_seconds=0.2),
    )
    await sender.start()
    try:
        sender.send(_started_event("e1"))
        sender.send(_started_event("e2"))
        await _wait_until(lambda: client.attempts >= 1)
        assert len(client.batches) == 0
    finally:
        client.release()
        await sender.aclose()


async def test_loop_survives_failures_and_sends_later_events() -> None:
    client = RecordingClient()
    client.fail(3, _retryable_error())
    async with TelemetrySender(
        client, _config(max_batch_size=1, max_attempts=2, flush_interval_seconds=60)
    ) as sender:
        sender.send(_started_event("e1"))
        await _wait_until(lambda: client.attempts >= 2)
        sender.send(_started_event("e2"))
        await _wait_until(lambda: len(client.batches) == 1)
    assert [event.event_id for event in client.batches[0]] == ["e2"]


async def test_retryable_failure_is_retried_then_dropped() -> None:
    client = RecordingClient()
    client.fail(10, _retryable_error())
    async with TelemetrySender(
        client, _config(max_batch_size=1, max_attempts=3, flush_interval_seconds=60)
    ) as sender:
        sender.send(_started_event("e1"))
        await _wait_until(lambda: client.attempts >= 3)
    assert client.attempts == 3
    assert client.batches == []


async def test_non_retryable_failure_is_dropped_immediately() -> None:
    client = RecordingClient()
    client.fail(10, _non_retryable_error())
    async with TelemetrySender(
        client, _config(max_batch_size=1, max_attempts=3, flush_interval_seconds=60)
    ) as sender:
        sender.send(_started_event("e1"))
        await _wait_until(lambda: client.attempts >= 1)
    assert client.attempts == 1
    assert client.batches == []


async def test_send_never_raises_when_client_always_fails() -> None:
    client = RecordingClient()
    client.fail(10, _retryable_error())
    async with TelemetrySender(
        client, _config(max_batch_size=8, max_attempts=1, flush_interval_seconds=60)
    ) as sender:
        sender.send(_started_event("e1"))
        sender.record_started("")
        sender.record_task_summary(
            task_type=TaskType.RUN_SQL_V1,
            outcome=TaskExecutionOutcome.COMPLETED,
            duration_seconds=-1.0,
        )


async def test_record_exception_deduplicates_by_fingerprint() -> None:
    client = RecordingClient()
    async with TelemetrySender(
        client, _config(max_batch_size=8, flush_interval_seconds=60)
    ) as sender:
        try:
            raise RuntimeError(Factory.SQL)
        except RuntimeError as exc:
            sender.record_exception(
                exc,
                component=ExceptionComponent.COORDINATOR,
                operation=ExceptionOperation.STREAM_TASKS,
            )
            sender.record_exception(
                exc,
                component=ExceptionComponent.COORDINATOR,
                operation=ExceptionOperation.STREAM_TASKS,
            )
    events = [event for batch in client.batches for event in batch]
    assert len(events) == 2
    assert isinstance(events[0], RuntimeExceptionEvent)
    assert isinstance(events[1], RuntimeExceptionEvent)
    assert events[0].fields.count == 1
    assert events[0].fields.started_at is None
    assert events[1].fields.count == 1
    assert events[1].fields.started_at == events[1].occurred_at
    assert events[0].fields.fingerprint == events[1].fields.fingerprint
    assert Factory.SQL not in events[0].fields.exception_type
    assert Factory.SQL not in events[0].fields.fingerprint


async def test_record_exception_sends_again_when_dedup_window_is_zero() -> None:
    client = RecordingClient()
    async with TelemetrySender(
        client,
        _config(
            max_batch_size=8,
            flush_interval_seconds=60,
            exception_dedup_window_seconds=0,
        ),
    ) as sender:
        try:
            raise RuntimeError("boom")
        except RuntimeError as exc:
            sender.record_exception(
                exc,
                component=ExceptionComponent.COORDINATOR,
                operation=ExceptionOperation.EXECUTE,
            )
            sender.record_exception(
                exc,
                component=ExceptionComponent.COORDINATOR,
                operation=ExceptionOperation.EXECUTE,
            )
    events = [event for batch in client.batches for event in batch]
    assert len(events) == 2
    assert all(
        isinstance(event, RuntimeExceptionEvent) and event.fields.count == 1
        for event in events
    )


def _record(sender: TelemetrySender, operation: ExceptionOperation) -> None:
    try:
        raise RuntimeError("boom")
    except RuntimeError as exc:
        sender.record_exception(
            exc,
            component=ExceptionComponent.COORDINATOR,
            operation=operation,
        )


async def test_repeated_exception_emits_suppressed_count_after_window() -> None:
    client = RecordingClient()
    sender = TelemetrySender(
        client,
        _config(
            max_batch_size=1,
            flush_interval_seconds=60,
            exception_dedup_window_seconds=0.05,
        ),
    )
    await sender.start()
    try:
        _record(sender, ExceptionOperation.EXECUTE)
        _record(sender, ExceptionOperation.EXECUTE)
        _record(sender, ExceptionOperation.EXECUTE)
        await asyncio.sleep(0.08)
        _record(sender, ExceptionOperation.SHUTDOWN)

        def _execute_counts() -> list[int]:
            return [
                event.fields.count
                for batch in client.batches
                for event in batch
                if isinstance(event, RuntimeExceptionEvent)
                and event.fields.operation is ExceptionOperation.EXECUTE
            ]

        await _wait_until(lambda: _execute_counts() == [1, 2])
        execute = [
            event
            for batch in client.batches
            for event in batch
            if isinstance(event, RuntimeExceptionEvent)
            and event.fields.operation is ExceptionOperation.EXECUTE
        ]
        assert execute[0].fields.fingerprint == execute[1].fields.fingerprint
        assert execute[0].fields.started_at is None
        assert execute[1].fields.started_at is not None
        assert execute[1].fields.started_at <= execute[1].occurred_at
    finally:
        await sender.aclose()


async def test_flush_interval_emits_summary_after_the_dedup_window() -> None:
    client = RecordingClient()
    sender = TelemetrySender(
        client,
        _config(
            max_batch_size=8,
            flush_interval_seconds=0.05,
            exception_dedup_window_seconds=0.05,
        ),
    )
    await sender.start()
    try:
        _record(sender, ExceptionOperation.EXECUTE)
        _record(sender, ExceptionOperation.EXECUTE)
        _record(sender, ExceptionOperation.EXECUTE)

        def _execute_counts() -> list[int]:
            return [
                event.fields.count
                for batch in client.batches
                for event in batch
                if isinstance(event, RuntimeExceptionEvent)
                and event.fields.operation is ExceptionOperation.EXECUTE
            ]

        await _wait_until(lambda: _execute_counts() == [1, 2])
    finally:
        await sender.aclose()


async def test_close_emits_pending_suppressed_summary() -> None:
    client = RecordingClient()
    async with TelemetrySender(
        client, _config(max_batch_size=8, flush_interval_seconds=60)
    ) as sender:
        _record(sender, ExceptionOperation.EXECUTE)
        _record(sender, ExceptionOperation.EXECUTE)
        _record(sender, ExceptionOperation.EXECUTE)
    exceptions = [
        event
        for batch in client.batches
        for event in batch
        if isinstance(event, RuntimeExceptionEvent)
    ]
    assert [event.fields.count for event in exceptions] == [1, 2]
    summary = exceptions[1]
    assert summary.fields.started_at is not None
    assert summary.fields.started_at <= summary.occurred_at


async def test_close_skips_summary_when_nothing_was_suppressed() -> None:
    client = RecordingClient()
    async with TelemetrySender(
        client, _config(max_batch_size=8, flush_interval_seconds=60)
    ) as sender:
        _record(sender, ExceptionOperation.EXECUTE)
    exceptions = [
        event
        for batch in client.batches
        for event in batch
        if isinstance(event, RuntimeExceptionEvent)
    ]
    assert len(exceptions) == 1
    assert exceptions[0].fields.count == 1
    assert exceptions[0].fields.started_at is None


async def test_convenience_recorders_and_drain_on_exit() -> None:
    client = RecordingClient()
    async with TelemetrySender(
        client, _config(max_batch_size=32, flush_interval_seconds=60)
    ) as sender:
        sender.record_started(Factory.AGENT_VERSION)
        sender.record_task_summary(
            task_type=TaskType.RUN_SQL_V1,
            outcome=TaskExecutionOutcome.COMPLETED,
            duration_seconds=1.5,
        )
        sender.record_stopped(RuntimeStopReason.GRACEFUL)
    events = [event for batch in client.batches for event in batch]
    assert [type(event) for event in events] == [
        RuntimeStartedEvent,
        TaskExecutionSummaryEvent,
        RuntimeStoppedEvent,
    ]
    assert events[0].type is TelemetryEventType.RUNTIME_STARTED
    assert events[2].type is TelemetryEventType.RUNTIME_STOPPED
