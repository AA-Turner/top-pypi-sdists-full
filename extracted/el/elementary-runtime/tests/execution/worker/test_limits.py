from elementary_runtime.config.sections import LimitsConfig
from elementary_runtime.execution.worker.limits import SqlQueryLimits
from elementary_runtime.protocol.tasks.sql_query import SqlQueryTaskPayload


def test_from_task_uses_the_stricter_limit() -> None:
    payload = SqlQueryTaskPayload(
        sql="select 1",
        query_timeout_seconds=100,
        sample_row_limit=50,
    )
    config = LimitsConfig(
        max_query_timeout_seconds=30,
        max_sample_rows_returned=10,
        max_result_bytes=1_000,
    )
    limits = SqlQueryLimits.from_task(payload, config)
    assert limits.query_timeout_seconds == 30
    assert limits.sample_row_limit == 10
    assert limits.max_result_bytes == 1_000


def test_result_byte_limit_can_be_unset() -> None:
    limits = SqlQueryLimits(
        query_timeout_seconds=30,
        sample_row_limit=10,
        max_result_bytes=None,
    )
    assert limits.max_result_bytes is None


def test_from_task_keeps_the_task_limit_when_it_is_stricter() -> None:
    payload = SqlQueryTaskPayload(
        sql="select 1",
        query_timeout_seconds=10,
        sample_row_limit=5,
    )
    limits = SqlQueryLimits.from_task(payload, LimitsConfig())
    assert limits.query_timeout_seconds == 10
    assert limits.sample_row_limit == 5
    assert limits.max_result_bytes == LimitsConfig().max_result_bytes
