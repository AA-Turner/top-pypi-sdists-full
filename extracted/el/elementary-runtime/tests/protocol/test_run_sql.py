import pytest
from pydantic import ValidationError

from elementary_runtime.protocol import RunSqlResult, RunSqlTask, TaskType
from elementary_runtime.protocol.limits import MAX_QUERY_TAGS

from .factory import Factory


def test_run_sql_task_and_result_round_trip() -> None:
    task = RunSqlTask.model_validate(Factory.run_sql_task())
    result = RunSqlResult.model_validate(Factory.run_sql_result())
    assert task.task_type is TaskType.RUN_SQL_V1
    assert task.warehouse_connection_id == Factory.CONNECTION_ID
    assert "source" not in task.payload.model_dump()
    assert "warehouse_connection_id" not in result.model_dump()
    assert RunSqlTask.model_validate_json(task.model_dump_json()) == task
    assert RunSqlResult.model_validate_json(result.model_dump_json()) == result


def test_sql_task_tags_default_to_empty() -> None:
    task = RunSqlTask.model_validate(Factory.run_sql_task())
    assert task.payload.tags == {}


def test_sql_task_rejects_too_many_tags() -> None:
    tags = {f"k{index}": "v" for index in range(MAX_QUERY_TAGS + 1)}
    with pytest.raises(ValidationError):
        RunSqlTask.model_validate(
            Factory.run_sql_task(payload=Factory.sql_task_payload(tags=tags))
        )


def test_sql_task_rejects_an_unsafe_tag() -> None:
    with pytest.raises(ValidationError):
        RunSqlTask.model_validate(
            Factory.run_sql_task(
                payload=Factory.sql_task_payload(tags={"bad tag": "value"})
            )
        )


def test_run_sql_task_rejects_source() -> None:
    with pytest.raises(ValidationError):
        RunSqlTask.model_validate(
            Factory.run_sql_task(
                payload=Factory.sql_task_payload(
                    source={"type": "cloud_test", "id": Factory.SOURCE_ID}
                )
            )
        )
