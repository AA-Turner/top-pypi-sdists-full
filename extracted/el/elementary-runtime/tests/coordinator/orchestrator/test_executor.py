from elementary_runtime.coordinator.orchestrator.executor import TaskExecutor
from elementary_runtime.coordinator.orchestrator.lifecycle import StopSignal
from elementary_runtime.coordinator.orchestrator.outbox import ResultOutbox
from elementary_runtime.coordinator.orchestrator.tracker import LeaseState, TaskTracker
from elementary_runtime.coordinator.orchestrator.worker_pool import WorkerPool
from elementary_runtime.execution.errors import TaskRetryableError
from elementary_runtime.protocol.enums import ExceptionOperation
from elementary_runtime.protocol.tasks.registry import Task, TaskResult

from ._support import (
    RecordingTelemetry,
    RecordingWorker,
    orchestrator_config,
    run_sql_task,
)


class _StoppingWorker(RecordingWorker):
    def __init__(self, stop: StopSignal) -> None:
        super().__init__()
        self._stop = stop

    def run(self, task: Task) -> TaskResult:
        del task
        self._stop.request_stop()
        raise TaskRetryableError("temporary")


def _executor(
    tracker: TaskTracker,
    outbox: ResultOutbox,
    stop: StopSignal,
    *,
    max_attempts: int = 2,
    telemetry: RecordingTelemetry | None = None,
) -> TaskExecutor:
    config = orchestrator_config(max_task_attempts=max_attempts)
    return TaskExecutor(
        tracker=tracker,
        outbox=outbox,
        stop=stop,
        backoff=config.backoff,
        max_attempts=config.max_task_attempts,
        telemetry=RecordingTelemetry() if telemetry is None else telemetry,
    )


async def test_success_puts_the_result_and_releases_the_lease() -> None:
    worker = RecordingWorker()
    pool = WorkerPool([worker])
    tracker = TaskTracker()
    outbox = ResultOutbox()
    task = run_sql_task()
    tracker.track(task)
    lease = pool.try_lease()
    assert lease is not None
    await _executor(tracker, outbox, StopSignal()).execute(lease, task)
    assert len(outbox) == 1
    assert len(tracker) == 1
    assert pool.idle_count == 1
    pool.shutdown()


async def test_retryable_failure_is_abandoned_after_the_last_attempt() -> None:
    worker = RecordingWorker()
    worker.failures = [TaskRetryableError("temporary"), TaskRetryableError("temporary")]
    pool = WorkerPool([worker])
    tracker = TaskTracker()
    outbox = ResultOutbox()
    task = run_sql_task()
    tracker.track(task)
    lease = pool.try_lease()
    assert lease is not None
    telemetry = RecordingTelemetry()
    await _executor(tracker, outbox, StopSignal(), telemetry=telemetry).execute(
        lease, task
    )
    assert len(worker.tasks) == 2
    assert len(outbox) == 0
    assert len(tracker) == 0
    assert pool.idle_count == 1
    assert telemetry.exceptions == [
        (TaskRetryableError, ExceptionOperation.EXECUTE, "retries_exhausted", True)
    ]
    pool.shutdown()


async def test_unexpected_error_releases_the_task_and_is_reported() -> None:
    worker = RecordingWorker()
    worker.failures = [RuntimeError("boom")]
    pool = WorkerPool([worker])
    tracker = TaskTracker()
    outbox = ResultOutbox()
    task = run_sql_task()
    tracker.track(task)
    lease = pool.try_lease()
    assert lease is not None
    telemetry = RecordingTelemetry()
    await _executor(tracker, outbox, StopSignal(), telemetry=telemetry).execute(
        lease, task
    )
    assert len(outbox) == 0
    assert len(tracker) == 0
    assert pool.idle_count == 1
    assert telemetry.exceptions == [
        (RuntimeError, ExceptionOperation.EXECUTE, "unexpected_error", False)
    ]
    pool.shutdown()


async def test_stale_lease_is_not_retried() -> None:
    worker = RecordingWorker()
    worker.failures = [TaskRetryableError("temporary"), TaskRetryableError("temporary")]
    pool = WorkerPool([worker])
    tracker = TaskTracker()
    task = run_sql_task()
    tracker.track(task)
    tracked = tracker.get(task.task_id)
    assert tracked is not None
    tracked.state = LeaseState.STALE
    lease = pool.try_lease()
    assert lease is not None
    await _executor(tracker, ResultOutbox(), StopSignal(), max_attempts=3).execute(
        lease, task
    )
    assert len(worker.tasks) == 1
    assert len(tracker) == 0
    pool.shutdown()


async def test_stop_during_backoff_releases_the_task() -> None:
    stop = StopSignal()
    worker = _StoppingWorker(stop)
    pool = WorkerPool([worker])
    tracker = TaskTracker()
    task = run_sql_task()
    tracker.track(task)
    lease = pool.try_lease()
    assert lease is not None
    await _executor(tracker, ResultOutbox(), stop, max_attempts=3).execute(lease, task)
    assert len(tracker) == 0
    assert pool.idle_count == 1
    pool.shutdown()
