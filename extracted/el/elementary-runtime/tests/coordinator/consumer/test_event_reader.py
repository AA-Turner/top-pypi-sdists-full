import asyncio
import json
from collections.abc import AsyncIterator

from elementary_runtime.coordinator.consumer.event_reader import (
    EventReader,
    StreamParseFailure,
    StreamParseReason,
)
from elementary_runtime.protocol.enums import StreamEndReason, StreamEventType
from elementary_runtime.protocol.tasks.stream import (
    StreamEndEvent,
    StreamErrorEvent,
    StreamEvent,
    TaskEvent,
)

from ..factory import Factory


def _collect(lines: list[str]) -> list[StreamEvent | StreamParseFailure]:
    async def run() -> list[StreamEvent | StreamParseFailure]:
        async def gen() -> AsyncIterator[str]:
            for line in lines:
                yield line

        reader = EventReader()
        return [event async for event in reader.async_read_lines(gen())]

    return asyncio.run(run())


def _assert_no_sql(marker: StreamParseFailure) -> None:
    assert Factory.SQL not in repr(marker)
    assert Factory.SQL not in str(marker.event)
    assert Factory.SQL not in str(marker.reason)
    for value in vars(marker).values():
        assert Factory.SQL not in str(value)


def test_reads_task_stream_end_and_error_events() -> None:
    text = (
        Factory.task_event_text()
        + Factory.stream_end_text()
        + Factory.error_event_text()
    )
    events = _collect(Factory.split_sse_lines(text))
    assert len(events) == 3
    task, stream_end, error = events
    assert isinstance(task, TaskEvent)
    assert task.event is StreamEventType.TASK
    assert task.data.task_id == Factory.TASK_ID
    assert task.data.payload.sql == Factory.SQL
    assert isinstance(stream_end, StreamEndEvent)
    assert stream_end.data.reason is StreamEndReason.CAPACITY_FILLED
    assert isinstance(error, StreamErrorEvent)
    assert error.data.request_id == Factory.REQUEST_ID


def test_ignores_comments_id_and_retry_fields() -> None:
    lines = [
        ": keepalive",
        "",
        "id: 1",
        "retry: 3000",
        "event: task",
        f"data: {json.dumps(Factory.run_sql_task())}",
        "",
    ]
    events = _collect(lines)
    assert len(events) == 1
    assert isinstance(events[0], TaskEvent)
    assert events[0].data.task_id == Factory.TASK_ID


def test_concatenates_multiline_data() -> None:
    lines = [
        "event: stream_end",
        'data: {"reason":',
        'data: "capacity_filled"}',
        "",
    ]
    events = _collect(lines)
    assert len(events) == 1
    assert isinstance(events[0], StreamEndEvent)
    assert events[0].data.reason is StreamEndReason.CAPACITY_FILLED


def test_malformed_json_yields_payload_free_failure() -> None:
    lines = [
        "event: task",
        f'data: {{sql: "{Factory.SQL}"}}',
        "",
    ]
    events = _collect(lines)
    assert len(events) == 1
    failure = events[0]
    assert isinstance(failure, StreamParseFailure)
    assert failure.event == "task"
    assert failure.reason is StreamParseReason.MALFORMED_JSON
    _assert_no_sql(failure)


def test_unknown_event_type_yields_payload_free_failure() -> None:
    lines = Factory.split_sse_lines(
        Factory.sse_event("keepalive", {"sql": Factory.SQL})
    )
    events = _collect(lines)
    assert len(events) == 1
    failure = events[0]
    assert isinstance(failure, StreamParseFailure)
    assert failure.event == "keepalive"
    assert failure.reason is StreamParseReason.INVALID_EVENT
    _assert_no_sql(failure)


def test_invalid_task_event_does_not_leak_sql() -> None:
    lines = Factory.split_sse_lines(Factory.sse_event("task", {"sql": Factory.SQL}))
    events = _collect(lines)
    assert len(events) == 1
    failure = events[0]
    assert isinstance(failure, StreamParseFailure)
    assert failure.reason is StreamParseReason.INVALID_EVENT
    _assert_no_sql(failure)


def test_incomplete_event_fails_without_parsing() -> None:
    missing_data = _collect(["event: task", ""])
    assert len(missing_data) == 1
    assert isinstance(missing_data[0], StreamParseFailure)
    assert missing_data[0].event == "task"
    assert missing_data[0].reason is StreamParseReason.INCOMPLETE_EVENT

    missing_event = _collect(
        [
            f'data: {{"sql": "{Factory.SQL}"}}',
            "",
            "event: stream_end",
            'data: {"reason": "capacity_filled"}',
            "",
        ]
    )
    assert len(missing_event) == 2
    failure, following = missing_event
    assert isinstance(failure, StreamParseFailure)
    assert failure.event is None
    assert failure.reason is StreamParseReason.INCOMPLETE_EVENT
    _assert_no_sql(failure)
    assert isinstance(following, StreamEndEvent)
    assert following.data.reason is StreamEndReason.CAPACITY_FILLED


def test_flushes_event_without_trailing_blank_line() -> None:
    lines = [
        "event: stream_end",
        'data: {"reason": "max_duration"}',
    ]
    events = _collect(lines)
    assert len(events) == 1
    assert isinstance(events[0], StreamEndEvent)
    assert events[0].data.reason is StreamEndReason.MAX_DURATION


def test_empty_stream_yields_nothing() -> None:
    assert _collect([]) == []
    assert _collect([": keepalive", "", ": still idle", ""]) == []
