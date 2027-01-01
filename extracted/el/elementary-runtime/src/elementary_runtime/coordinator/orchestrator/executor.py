import logging

from elementary_runtime.coordinator.backoff import BackoffPolicy
from elementary_runtime.coordinator.orchestrator.lifecycle import StopSignal
from elementary_runtime.coordinator.orchestrator.outbox import ResultOutbox
from elementary_runtime.coordinator.orchestrator.tracker import TaskTracker
from elementary_runtime.coordinator.orchestrator.worker_pool import WorkerLease
from elementary_runtime.coordinator.telemetry import TelemetrySender
from elementary_runtime.execution.errors import TaskRetryableError
from elementary_runtime.protocol.enums import ExceptionComponent, ExceptionOperation
from elementary_runtime.protocol.tasks.registry import Task

logger = logging.getLogger(__name__)


class TaskExecutor:
    def __init__(
        self,
        *,
        tracker: TaskTracker,
        outbox: ResultOutbox,
        stop: StopSignal,
        backoff: BackoffPolicy,
        max_attempts: int,
        telemetry: TelemetrySender,
    ) -> None:
        self._tracker = tracker
        self._outbox = outbox
        self._stop = stop
        self._backoff = backoff
        self._max_attempts = max_attempts
        self._telemetry = telemetry

    async def execute(self, lease: WorkerLease, task: Task) -> None:
        retry = self._backoff.create_backoff()
        try:
            for attempt in range(1, self._max_attempts + 1):
                try:
                    logger.debug(
                        "task attempt started",
                        extra={"task_id": task.task_id, "attempt": attempt},
                    )
                    result = await lease.run(task)
                    self._outbox.put(result)
                    logger.info(
                        "task finished",
                        extra={
                            "task_id": task.task_id,
                            "task_type": task.task_type.value,
                            "execution_status": result.payload.execution_status.value,
                            "duration_seconds": result.duration_seconds,
                            "attempts": attempt,
                        },
                    )
                    return
                except TaskRetryableError as error:
                    if not self._should_retry(task, attempt):
                        self._abandon_task(task, attempt, error)
                        return
                    logger.warning(
                        "task attempt failed, retrying",
                        extra={
                            "task_id": task.task_id,
                            "attempt": attempt,
                            "exception_type": type(error).__name__,
                        },
                    )
                    if await self._stop.sleep(retry.get_next_delay()):
                        logger.info(
                            "task retry cancelled by stop",
                            extra={"task_id": task.task_id},
                        )
                        self._tracker.release(task.task_id)
                        return
                # One malformed task must not stop the runtime, or Cloud
                # redelivers it after restart and the runtime crash-loops.
                except Exception as error:
                    self._fail_task(task, attempt, error)
                    return
        finally:
            lease.release()

    def _should_retry(self, task: Task, attempt: int) -> bool:
        if attempt >= self._max_attempts:
            return False
        tracked = self._tracker.get(task.task_id)
        if tracked is None:
            return False
        return tracked.can_retry

    def _abandon_task(
        self, task: Task, attempts: int, error: TaskRetryableError
    ) -> None:
        logger.warning(
            "abandoned task after retryable failure",
            extra={"task_id": task.task_id, "attempts": attempts},
        )
        self._telemetry.record_exception(
            error,
            component=ExceptionComponent.COORDINATOR,
            operation=ExceptionOperation.EXECUTE,
            error_code="retries_exhausted",
            retryable=True,
        )
        self._tracker.release(task.task_id)

    def _fail_task(self, task: Task, attempts: int, error: Exception) -> None:
        logger.warning(
            "task failed with unexpected error",
            extra={
                "task_id": task.task_id,
                "attempts": attempts,
                "exception_type": type(error).__name__,
            },
        )
        self._telemetry.record_exception(
            error,
            component=ExceptionComponent.COORDINATOR,
            operation=ExceptionOperation.EXECUTE,
            error_code="unexpected_error",
            retryable=False,
        )
        self._tracker.release(task.task_id)
