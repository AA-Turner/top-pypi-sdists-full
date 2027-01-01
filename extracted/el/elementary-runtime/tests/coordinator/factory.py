import json
from typing import Any


class Factory:
    CONNECTION_ID = "connection-id"
    TASK_ID = "task-id"
    DELIVERY_ID = "delivery-id"
    REQUEST_ID = "request-id"
    INSTANCE_ID = "docker:testhost"
    TOKEN = "runtime-token"
    API_URL = "https://app.example.test/runtime/v1"
    SQL = "select secret_column from customers"
    EVENT_ID = "event-id"
    OCCURRED_AT = "2026-09-10T08:00:00Z"
    AGENT_VERSION = "0.1.0"

    @classmethod
    def run_sql_result(cls, **overrides: Any) -> dict[str, Any]:
        data: dict[str, Any] = {
            "task_id": cls.TASK_ID,
            "delivery_id": cls.DELIVERY_ID,
            "duration_seconds": 1.0,
            "task_type": "run_sql.v1",
            "payload": {
                "execution_status": "completed",
                "row_count": 1,
                "sample": None,
                "error": None,
            },
        }
        data.update(overrides)
        return data

    @classmethod
    def heartbeat_response(cls, status: str = "extended") -> dict[str, Any]:
        return {"tasks": [{"task_id": cls.TASK_ID, "status": status}]}

    @classmethod
    def submit_response(cls, status: str = "accepted") -> dict[str, Any]:
        return {"results": [{"task_id": cls.TASK_ID, "status": status}]}

    @classmethod
    def error_body(cls, **overrides: Any) -> dict[str, Any]:
        data: dict[str, Any] = {
            "error": {
                "code": "processing_failed",
                "message": "try again",
                "request_id": cls.REQUEST_ID,
                "retryable": True,
                "details": None,
            }
        }
        data["error"].update(overrides)
        return data

    @classmethod
    def run_sql_task(cls, **overrides: Any) -> dict[str, Any]:
        data: dict[str, Any] = {
            "task_id": cls.TASK_ID,
            "delivery_id": cls.DELIVERY_ID,
            "warehouse_connection_id": cls.CONNECTION_ID,
            "task_type": "run_sql.v1",
            "payload": {
                "sql": cls.SQL,
                "query_timeout_seconds": 30,
                "sample_row_limit": 10,
            },
        }
        data.update(overrides)
        return data

    @classmethod
    def stream_end_data(cls, reason: str = "capacity_filled") -> dict[str, str]:
        return {"reason": reason}

    @classmethod
    def error_event_data(cls, **overrides: Any) -> dict[str, Any]:
        data: dict[str, Any] = {
            "code": "rate_limited",
            "message": "slow down",
            "request_id": cls.REQUEST_ID,
            "retryable": True,
            "details": None,
        }
        data.update(overrides)
        return data

    @classmethod
    def sse_event(cls, event: str, data: dict[str, Any] | str) -> str:
        encoded = data if isinstance(data, str) else json.dumps(data)
        return f"event: {event}\ndata: {encoded}\n\n"

    @classmethod
    def task_event_text(cls, **overrides: Any) -> str:
        return cls.sse_event("task", cls.run_sql_task(**overrides))

    @classmethod
    def stream_end_text(cls, reason: str = "capacity_filled") -> str:
        return cls.sse_event("stream_end", cls.stream_end_data(reason))

    @classmethod
    def error_event_text(cls, **overrides: Any) -> str:
        return cls.sse_event("error", cls.error_event_data(**overrides))

    @classmethod
    def split_sse_lines(cls, text: str) -> list[str]:
        return text.split("\n")

    @classmethod
    def runtime_started_event(cls, **overrides: Any) -> dict[str, Any]:
        data: dict[str, Any] = {
            "event_id": cls.EVENT_ID,
            "occurred_at": cls.OCCURRED_AT,
            "type": "runtime_started",
            "fields": {"agent_version": cls.AGENT_VERSION},
        }
        data.update(overrides)
        return data

    @classmethod
    def error_response(cls, **overrides: Any) -> dict[str, Any]:
        return {"error": cls.error_event_data(**overrides)}
