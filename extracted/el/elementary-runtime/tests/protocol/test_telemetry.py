from datetime import datetime, timedelta, timezone

import pytest
from pydantic import TypeAdapter, ValidationError

from elementary_runtime.protocol import (
    RuntimeExceptionEvent,
    RuntimeStartedEvent,
    TelemetryRequest,
    TelemetryResponse,
)

from .factory import Factory


def test_telemetry_request_round_trip() -> None:
    model = TelemetryRequest.model_validate(
        {
            "events": [
                {
                    "event_id": Factory.EVENT_ID,
                    "occurred_at": Factory.OCCURRED_AT,
                    "type": "runtime_started",
                    "fields": {"agent_version": "0.0.0"},
                },
                {
                    "event_id": Factory.STOPPED_EVENT_ID,
                    "occurred_at": Factory.OCCURRED_AT,
                    "type": "runtime_stopped",
                    "fields": {"reason": "graceful"},
                },
                {
                    "event_id": Factory.SUMMARY_EVENT_ID,
                    "occurred_at": Factory.OCCURRED_AT,
                    "type": "task_execution_summary",
                    "fields": {
                        "task_type": "run_sql.v1",
                        "outcome": "completed",
                        "duration_seconds": 1.0,
                    },
                },
                {
                    "event_id": Factory.EXCEPTION_EVENT_ID,
                    "occurred_at": Factory.OCCURRED_AT,
                    "type": "runtime_exception",
                    "fields": {
                        "component": "coordinator",
                        "operation": "stream_tasks",
                        "exception_type": "TimeoutError",
                        "error_code": "stream_timeout",
                        "retryable": True,
                        "fingerprint": "coord.stream.TimeoutError",
                        "frames": [
                            {
                                "module": "elementary_runtime.coordinator",
                                "function": "stream_tasks",
                                "line_number": 10,
                            }
                        ],
                    },
                },
            ]
        }
    )
    again = TelemetryRequest.model_validate_json(model.model_dump_json())
    assert again == model
    assert again.events[0].type.value == "runtime_started"


def test_telemetry_rejects_unknown_type_and_fields_and_duplicate_ids() -> None:
    with pytest.raises(ValidationError):
        TelemetryRequest.model_validate(
            {
                "events": [
                    {
                        "event_id": Factory.EVENT_ID,
                        "occurred_at": Factory.OCCURRED_AT,
                        "type": "runtime_started",
                        "fields": {"agent_version": "0.0.0", "extra": True},
                    }
                ]
            }
        )
    with pytest.raises(ValidationError):
        TelemetryRequest.model_validate(
            {
                "events": [
                    {
                        "event_id": Factory.EVENT_ID,
                        "occurred_at": Factory.OCCURRED_AT,
                        "type": "unknown_event",
                        "fields": {},
                    }
                ]
            }
        )
    with pytest.raises(ValidationError, match="duplicate event_id"):
        TelemetryRequest.model_validate(
            {
                "events": [
                    {
                        "event_id": Factory.EVENT_ID,
                        "occurred_at": Factory.OCCURRED_AT,
                        "type": "runtime_started",
                        "fields": {"agent_version": "0.0.0"},
                    },
                    {
                        "event_id": Factory.EVENT_ID,
                        "occurred_at": Factory.OCCURRED_AT,
                        "type": "runtime_stopped",
                        "fields": {"reason": "drain_timeout"},
                    },
                ]
            }
        )


def _runtime_exception_payload(**field_overrides: object) -> dict[str, object]:
    fields: dict[str, object] = {
        "component": "coordinator",
        "operation": "stream_tasks",
        "exception_type": "TimeoutError",
        "error_code": "stream_timeout",
        "retryable": True,
        "fingerprint": "coord.stream.TimeoutError",
        "frames": [
            {
                "module": "elementary_runtime.coordinator",
                "function": "stream_tasks",
                "line_number": 10,
            }
        ],
    }
    fields.update(field_overrides)
    return {
        "event_id": Factory.EXCEPTION_EVENT_ID,
        "occurred_at": Factory.OCCURRED_AT,
        "type": "runtime_exception",
        "fields": fields,
    }


def test_exception_count_covers_the_summary_range() -> None:
    omitted = RuntimeExceptionEvent.model_validate(_runtime_exception_payload())
    assert omitted.fields.count == 1
    assert omitted.fields.started_at is None
    event = RuntimeExceptionEvent.model_validate(
        _runtime_exception_payload(count=4, started_at=Factory.OCCURRED_AT)
    )
    again = RuntimeExceptionEvent.model_validate_json(event.model_dump_json())
    assert again.fields.count == 4
    assert again.fields.started_at == event.fields.started_at
    with pytest.raises(ValidationError):
        RuntimeExceptionEvent.model_validate(_runtime_exception_payload(count=4))
    with pytest.raises(ValidationError):
        RuntimeExceptionEvent.model_validate(_runtime_exception_payload(count=0))
    with pytest.raises(ValidationError):
        RuntimeExceptionEvent.model_validate(
            _runtime_exception_payload(count=-1, started_at=Factory.OCCURRED_AT)
        )


def test_occurred_at_rejects_naive_and_normalizes_to_utc() -> None:
    with pytest.raises(ValidationError):
        RuntimeStartedEvent.model_validate(
            {
                "event_id": Factory.EVENT_ID,
                "occurred_at": "2026-09-10T08:00:00",
                "type": "runtime_started",
                "fields": {"agent_version": "0.0.0"},
            }
        )
    offset = timezone(timedelta(hours=3))
    event = RuntimeStartedEvent.model_validate(
        {
            "event_id": Factory.EVENT_ID,
            "occurred_at": datetime(2026, 9, 10, 11, 0, tzinfo=offset).isoformat(),
            "type": "runtime_started",
            "fields": {"agent_version": "0.0.0"},
        }
    )
    assert event.occurred_at.utcoffset() == timedelta(0)
    assert event.model_dump(mode="json")["occurred_at"] == "2026-09-10T08:00:00Z"


def test_telemetry_response_round_trip() -> None:
    model = TelemetryResponse.model_validate({"accepted_event_ids": [Factory.EVENT_ID]})
    again = TelemetryResponse.model_validate_json(model.model_dump_json())
    assert again == model
    with pytest.raises(ValidationError):
        TypeAdapter(TelemetryResponse).validate_python(
            {"accepted_event_ids": [Factory.EVENT_ID, Factory.EVENT_ID]}
        )
