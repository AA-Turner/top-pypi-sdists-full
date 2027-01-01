import pytest
from pydantic import TypeAdapter, ValidationError

from elementary_runtime.protocol import TASK_MODELS, Headers, Paths, TaskType
from elementary_runtime.protocol.base import IdStr, InstanceId
from elementary_runtime.protocol.limits import MAX_ID_LENGTH, MAX_INSTANCE_ID_LENGTH


def test_paths_and_headers_match_the_contract() -> None:
    assert Paths.REGISTER_INSTANCE == "/instances/register"
    assert Paths.STREAM_TASKS == "/tasks/stream"
    assert Paths.HEARTBEAT_TASKS == "/tasks/heartbeat"
    assert Paths.SUBMIT_RESULTS == "/tasks/results"
    assert Paths.TELEMETRY == "/telemetry"
    assert Headers.INSTANCE_ID == "X-Elementary-Runtime-Instance-ID"
    assert Headers.REQUEST_ID == "X-Request-ID"
    assert Headers.RETRY_AFTER == "Retry-After"
    assert str(TaskType.SQL_TEST_V1) == "sql_test.v1"


def test_every_task_type_has_registry_models() -> None:
    assert set(TASK_MODELS) == set(TaskType)
    for models in TASK_MODELS.values():
        assert "task_type" in models.task.model_fields
        assert "payload" in models.task.model_fields
        assert "payload" in models.result.model_fields


def test_instance_id_pattern() -> None:
    adapter = TypeAdapter(InstanceId)
    assert adapter.validate_python("docker:runtime-1") == "docker:runtime-1"
    assert adapter.validate_python("helm:pod-uid") == "helm:pod-uid"
    assert adapter.validate_python("airflow:dag_id") == "airflow:dag_id"
    with pytest.raises(ValidationError):
        adapter.validate_python("-leading-dash")
    with pytest.raises(ValidationError):
        adapter.validate_python("has space")
    with pytest.raises(ValidationError):
        adapter.validate_python("x" * (MAX_INSTANCE_ID_LENGTH + 1))


def test_id_str_is_a_bounded_string() -> None:
    adapter: TypeAdapter[IdStr] = TypeAdapter(IdStr)
    assert adapter.validate_python("task-1") == "task-1"
    with pytest.raises(ValidationError):
        adapter.validate_python("")
    with pytest.raises(ValidationError):
        adapter.validate_python("x" * (MAX_ID_LENGTH + 1))
