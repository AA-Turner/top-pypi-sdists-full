import pytest
from pydantic import ValidationError

from elementary_runtime.protocol import SqlTestResult, SqlTestTask, TaskType

from .factory import Factory


def test_sql_test_task_and_result_round_trip() -> None:
    task = SqlTestTask.model_validate(Factory.sql_test_task())
    result = SqlTestResult.model_validate(Factory.sql_test_result())
    assert task.task_type is TaskType.SQL_TEST_V1
    assert task.warehouse_connection_id == Factory.CONNECTION_ID
    assert task.payload.source.type.value == "cloud_test"
    assert "warehouse_connection_id" not in result.model_dump()
    assert SqlTestTask.model_validate_json(task.model_dump_json()) == task
    assert SqlTestResult.model_validate_json(result.model_dump_json()) == result
    assert result.payload.row_count == 1


def test_sql_test_task_requires_source() -> None:
    with pytest.raises(ValidationError):
        SqlTestTask.model_validate(
            Factory.sql_test_task(payload=Factory.sql_task_payload())
        )
