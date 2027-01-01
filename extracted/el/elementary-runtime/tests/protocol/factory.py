from typing import Any


class Factory:
    CONNECTION_ID = "connection-id"
    TASK_ID = "task-id"
    OTHER_TASK_ID = "other-task-id"
    DELIVERY_ID = "delivery-id"
    SOURCE_ID = "cloud-test-id"
    EVENT_ID = "event-id"
    STOPPED_EVENT_ID = "stopped-event-id"
    SUMMARY_EVENT_ID = "summary-event-id"
    EXCEPTION_EVENT_ID = "exception-event-id"
    REQUEST_ID = "request-id"
    OCCURRED_AT = "2026-09-10T08:00:00Z"

    @classmethod
    def sql_task_payload(cls, **overrides: Any) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "sql": "select 1",
            "query_timeout_seconds": 30,
            "sample_row_limit": 10,
        }
        payload.update(overrides)
        return payload

    @classmethod
    def sql_test_task(cls, **overrides: Any) -> dict[str, Any]:
        data: dict[str, Any] = {
            "task_id": cls.TASK_ID,
            "delivery_id": cls.DELIVERY_ID,
            "warehouse_connection_id": cls.CONNECTION_ID,
            "task_type": "sql_test.v1",
            "payload": {
                **cls.sql_task_payload(),
                "source": {"type": "cloud_test", "id": cls.SOURCE_ID},
            },
        }
        data.update(overrides)
        return data

    @classmethod
    def run_sql_task(cls, **overrides: Any) -> dict[str, Any]:
        data: dict[str, Any] = {
            "task_id": cls.TASK_ID,
            "delivery_id": cls.DELIVERY_ID,
            "warehouse_connection_id": cls.CONNECTION_ID,
            "task_type": "run_sql.v1",
            "payload": cls.sql_task_payload(),
        }
        data.update(overrides)
        return data

    @classmethod
    def completed_sql_result_payload(cls, **overrides: Any) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "execution_status": "completed",
            "row_count": 1,
            "sample": {
                "headers": [{"id": "c1", "display_name": "C1", "type": "int"}],
                "rows": [{"c1": 1}],
            },
            "error": None,
        }
        payload.update(overrides)
        return payload

    @classmethod
    def sql_test_result(cls, **overrides: Any) -> dict[str, Any]:
        data: dict[str, Any] = {
            "task_id": cls.TASK_ID,
            "delivery_id": cls.DELIVERY_ID,
            "task_type": "sql_test.v1",
            "duration_seconds": 1.25,
            "payload": cls.completed_sql_result_payload(),
        }
        data.update(overrides)
        return data

    @classmethod
    def run_sql_result(cls, **overrides: Any) -> dict[str, Any]:
        data: dict[str, Any] = {
            "task_id": cls.OTHER_TASK_ID,
            "delivery_id": cls.DELIVERY_ID,
            "task_type": "run_sql.v1",
            "duration_seconds": 0.5,
            "payload": cls.completed_sql_result_payload(),
        }
        data.update(overrides)
        return data

    @classmethod
    def healthy_connection(cls, **overrides: Any) -> dict[str, Any]:
        data: dict[str, Any] = {
            "warehouse_connection_id": cls.CONNECTION_ID,
            "health": "healthy",
            "observed_warehouse_identity": {
                "warehouse_type": "snowflake",
                "logical_identifier": "ab12345",
                "database": "ANALYTICS",
            },
            "error_code": None,
        }
        data.update(overrides)
        return data

    @classmethod
    def register_instance(cls, **overrides: Any) -> dict[str, Any]:
        data: dict[str, Any] = {
            "display_name": "runtime-1",
            "agent_version": "0.0.0",
            "supported_task_types": ["sql_test.v1", "run_sql.v1"],
            "connections": [cls.healthy_connection()],
        }
        data.update(overrides)
        return data
