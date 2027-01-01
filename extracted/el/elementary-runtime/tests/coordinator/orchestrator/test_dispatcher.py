import logging

import pytest

from elementary_runtime.coordinator.errors import UnsupportedTaskError
from elementary_runtime.coordinator.orchestrator.dispatcher import TaskDispatcher
from elementary_runtime.coordinator.orchestrator.executor import TaskExecutor
from elementary_runtime.coordinator.orchestrator.lifecycle import (
    BackgroundJobs,
    StopSignal,
)
from elementary_runtime.coordinator.orchestrator.outbox import ResultOutbox
from elementary_runtime.coordinator.orchestrator.tracker import TaskTracker
from elementary_runtime.coordinator.orchestrator.worker_pool import WorkerPool
from elementary_runtime.execution.errors import TaskRetryableError
from elementary_runtime.protocol.enums import ExceptionOperation

from ._support import (
    RecordingTelemetry,
    RecordingWorker,
    orchestrator_config,
    run_sql_task,
)


async def test_redelivery_does_not_run_twice() -> None:
    worker = RecordingWorker()
    pool = WorkerPool([worker])
    tracker = TaskTracker()
    stop = StopSignal()
    executions = BackgroundJobs(stop)
    config = orchestrator_config()
    dispatcher = TaskDispatcher(
        supported_task_types=config.supported_task_types,
        tracker=tracker,
        pool=pool,
        executor=TaskExecutor(
            tracker=tracker,
            outbox=ResultOutbox(),
            stop=stop,
            backoff=config.backoff,
            max_attempts=config.max_task_attempts,
            telemetry=RecordingTelemetry(),
        ),
        background_jobs=executions,
        telemetry=RecordingTelemetry(),
    )
    task = run_sql_task()
    dispatcher.dispatch(task)
    dispatcher.dispatch(run_sql_task(delivery_id="delivery-2"))
    assert await executions.wait_all(1) is True
    assert len(worker.tasks) == 1
    tracked = tracker.get(task.task_id)
    assert tracked is not None
    assert tracked.delivery_id == "delivery-2"
    pool.shutdown()


async def test_unsupported_task_is_ignored() -> None:
    pool = WorkerPool([RecordingWorker()])
    tracker = TaskTracker()
    telemetry = RecordingTelemetry()
    dispatcher = TaskDispatcher(
        supported_task_types=(),
        tracker=tracker,
        pool=pool,
        executor=TaskExecutor(
            tracker=tracker,
            outbox=ResultOutbox(),
            stop=StopSignal(),
            backoff=orchestrator_config().backoff,
            max_attempts=1,
            telemetry=telemetry,
        ),
        background_jobs=BackgroundJobs(StopSignal()),
        telemetry=telemetry,
    )
    dispatcher.dispatch(run_sql_task())
    assert len(tracker) == 0
    assert pool.idle_count == 1
    assert telemetry.exceptions == [
        (UnsupportedTaskError, ExceptionOperation.STREAM_TASKS, None, None)
    ]
    pool.shutdown()


async def test_task_without_a_free_worker_is_ignored() -> None:
    worker = RecordingWorker()
    worker.release.clear()
    pool = WorkerPool([worker])
    tracker = TaskTracker()
    stop = StopSignal()
    executions = BackgroundJobs(stop)
    config = orchestrator_config()
    dispatcher = TaskDispatcher(
        supported_task_types=config.supported_task_types,
        tracker=tracker,
        pool=pool,
        executor=TaskExecutor(
            tracker=tracker,
            outbox=ResultOutbox(),
            stop=stop,
            backoff=config.backoff,
            max_attempts=1,
            telemetry=RecordingTelemetry(),
        ),
        background_jobs=executions,
        telemetry=RecordingTelemetry(),
    )
    dispatcher.dispatch(run_sql_task())
    dispatcher.dispatch(run_sql_task(task_id="task-2", delivery_id="delivery-2"))
    assert tracker.get("task-2") is None
    worker.release.set()
    assert await executions.wait_all(1) is True
    pool.shutdown()


_SECRET_SQL = "select secret_marker from customers"


def _secret_payload() -> dict[str, object]:
    return {
        "sql": _SECRET_SQL,
        "query_timeout_seconds": 30,
        "sample_row_limit": 10,
    }


async def test_task_logs_do_not_include_sql(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    worker = RecordingWorker()
    worker.failures = [TaskRetryableError(_SECRET_SQL)]
    pool = WorkerPool([worker])
    tracker = TaskTracker()
    stop = StopSignal()
    executions = BackgroundJobs(stop)
    config = orchestrator_config()
    dispatcher = TaskDispatcher(
        supported_task_types=config.supported_task_types,
        tracker=tracker,
        pool=pool,
        executor=TaskExecutor(
            tracker=tracker,
            outbox=ResultOutbox(),
            stop=stop,
            backoff=config.backoff,
            max_attempts=config.max_task_attempts,
            telemetry=RecordingTelemetry(),
        ),
        background_jobs=executions,
        telemetry=RecordingTelemetry(),
    )
    dispatcher.dispatch(run_sql_task(payload=_secret_payload()))
    dispatcher.dispatch(
        run_sql_task(delivery_id="delivery-2", payload=_secret_payload())
    )
    assert await executions.wait_all(1) is True
    logged = caplog.text + "".join(str(record.__dict__) for record in caplog.records)
    assert "secret_marker" not in logged
    pool.shutdown()
