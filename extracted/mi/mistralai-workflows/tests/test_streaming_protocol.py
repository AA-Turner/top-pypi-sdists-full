from datetime import datetime, timezone

from mistralai.workflows.protocol.v1.streaming import StreamEventSse, StreamEventSseErrorData, StreamEventSsePayload


class TestStreamEventSse:
    def test_error_event_data_preserves_reason_and_message(self) -> None:
        event = StreamEventSse.model_validate(
            {
                "event": "error",
                "data": {
                    "error": "Stream read error: Failed to read stream: nats: timeout",
                    "reason": "read_error",
                },
            }
        )

        assert isinstance(event.data, StreamEventSseErrorData)
        assert event.data.reason == "read_error"
        assert event.data.error == "Stream read error: Failed to read stream: nats: timeout"


class TestStreamEventSsePayloadTimestamp:
    _SERVER_NANOS = 1_700_000_000_123_456_789

    def _payload(self, **extra: object) -> StreamEventSsePayload:
        return StreamEventSsePayload.model_validate(
            {
                "stream": "events",
                "timestamp_unix_nano": self._SERVER_NANOS,
                "data": {
                    "event_id": "event-1",
                    "root_workflow_exec_id": "exec-1",
                    "workflow_exec_id": "exec-1",
                    "workflow_run_id": "run-1",
                    "workflow_name": "workflow-1",
                    "event_type": "WORKFLOW_EXECUTION_COMPLETED",
                    "attributes": {"task_id": "task-1", "result": {"type": "json", "value": "done"}},
                },
                "workflow_context": {
                    "namespace": "customer:workspace",
                    "workflow_name": "workflow-1",
                    "workflow_exec_id": "exec-1",
                },
                "broker_sequence": 1,
                **extra,
            }
        )

    def test_timestamp_derives_from_server_timestamp_unix_nano(self) -> None:
        assert self._payload().timestamp == datetime.fromtimestamp(self._SERVER_NANOS / 1e9, tz=timezone.utc)

    def test_explicit_timestamp_survives_validation(self) -> None:
        explicit = datetime(2099, 1, 1, tzinfo=timezone.utc)
        payload = self._payload(timestamp=explicit)

        assert payload.timestamp == explicit
