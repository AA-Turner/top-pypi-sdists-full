import pytest
from pydantic import TypeAdapter, ValidationError

from elementary_runtime.protocol import (
    ErrorBody,
    RunSqlTask,
    SqlTestTask,
    StreamEndEvent,
    StreamEndReason,
    StreamErrorEvent,
    StreamEvent,
    StreamEventType,
    StreamTasksQuery,
    TaskEvent,
)
from elementary_runtime.protocol.limits import MAX_AVAILABLE_SLOTS

from .factory import Factory


def test_stream_query_round_trip_and_dump() -> None:
    model = StreamTasksQuery.model_validate({"available_slots": 4})
    again = StreamTasksQuery.model_validate_json(model.model_dump_json())
    assert again == model
    assert again.available_slots == 4
    assert model.to_params() == {"available_slots": "4"}


def test_stream_query_coerces_string_params() -> None:
    model = StreamTasksQuery.model_validate({"available_slots": "8"})
    assert model.available_slots == 8
    assert model.to_params() == {"available_slots": "8"}


def test_stream_query_rejects_unknown_fields_and_out_of_range() -> None:
    with pytest.raises(ValidationError):
        StreamTasksQuery.model_validate({"available_slots": 1, "extra": True})
    with pytest.raises(ValidationError):
        StreamTasksQuery.model_validate({"available_slots": 0})
    with pytest.raises(ValidationError):
        StreamTasksQuery.model_validate({"available_slots": -1})
    with pytest.raises(ValidationError):
        StreamTasksQuery.model_validate({"available_slots": MAX_AVAILABLE_SLOTS + 1})


def test_task_event_round_trip() -> None:
    model = TaskEvent.model_validate({"event": "task", "data": Factory.sql_test_task()})
    again = TaskEvent.model_validate_json(model.model_dump_json())
    assert again == model
    assert again.event is StreamEventType.TASK
    assert isinstance(again.data, SqlTestTask)

    run_sql = TaskEvent.model_validate(
        {"event": "task", "data": Factory.run_sql_task()}
    )
    assert isinstance(run_sql.data, RunSqlTask)


def test_task_event_rejects_unknown_task_type() -> None:
    with pytest.raises(ValidationError):
        TaskEvent.model_validate(
            {
                "event": "task",
                "data": Factory.sql_test_task(task_type="profiling.v1"),
            }
        )


def test_unknown_event_type_is_a_discriminator_error() -> None:
    with pytest.raises(ValidationError):
        TypeAdapter(StreamEvent).validate_python(
            {"event": "keepalive", "data": {"reason": "capacity_filled"}}
        )


@pytest.mark.parametrize("reason", list(StreamEndReason))
def test_stream_end_event_round_trip(reason: StreamEndReason) -> None:
    model = StreamEndEvent.model_validate(
        {"event": "stream_end", "data": {"reason": reason.value}}
    )
    again = StreamEndEvent.model_validate_json(model.model_dump_json())
    assert again == model
    assert again.event is StreamEventType.STREAM_END
    assert again.data.reason is reason


def test_stream_error_event_round_trip() -> None:
    model = StreamErrorEvent.model_validate(
        {
            "event": "error",
            "data": {
                "code": "rate_limited",
                "message": "slow down",
                "request_id": Factory.REQUEST_ID,
                "retryable": True,
                "details": None,
            },
        }
    )
    again = StreamErrorEvent.model_validate_json(model.model_dump_json())
    assert again == model
    assert again.event is StreamEventType.ERROR
    assert isinstance(again.data, ErrorBody)
    assert again.data.retryable is True
