import pytest

from elementary_runtime.config.sections import LimitsConfig
from elementary_runtime.execution.worker.handlers.run_sql import RunSqlHandler
from elementary_runtime.execution.worker.task_worker import TaskWorker
from elementary_runtime.protocol.tasks.run_sql import RunSqlResult, RunSqlTask

from ..factory import Factory, ScriptedClient


def test_run_dispatches_a_run_sql_task(monkeypatch: pytest.MonkeyPatch) -> None:
    task = Factory.run_sql_task()
    result = RunSqlResult.model_validate(
        {
            "task_id": task.task_id,
            "delivery_id": task.delivery_id,
            "duration_seconds": 1.0,
            "task_type": "run_sql.v1",
            "payload": {
                "execution_status": "completed",
                "row_count": 1,
                "sample": None,
                "error": None,
            },
        }
    )
    seen: list[RunSqlTask] = []

    def handle(_self: RunSqlHandler, received: RunSqlTask) -> RunSqlResult:
        seen.append(received)
        return result

    monkeypatch.setattr(RunSqlHandler, "handle", handle)
    worker = TaskWorker(
        clients=Factory.registry(ScriptedClient()),
        limits=LimitsConfig(),
    )
    assert worker.run(task) is result
    assert seen == [task]
