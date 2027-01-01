import logging
from collections.abc import Collection

from elementary_runtime.coordinator.errors import UnsupportedTaskError
from elementary_runtime.coordinator.orchestrator.executor import TaskExecutor
from elementary_runtime.coordinator.orchestrator.lifecycle import BackgroundJobs
from elementary_runtime.coordinator.orchestrator.tracker import TaskTracker
from elementary_runtime.coordinator.orchestrator.worker_pool import WorkerPool
from elementary_runtime.coordinator.telemetry import TelemetrySender
from elementary_runtime.protocol.enums import (
    ExceptionComponent,
    ExceptionOperation,
    TaskType,
)
from elementary_runtime.protocol.tasks.registry import Task

logger = logging.getLogger(__name__)


class TaskDispatcher:
    def __init__(
        self,
        *,
        supported_task_types: Collection[TaskType],
        tracker: TaskTracker,
        pool: WorkerPool,
        executor: TaskExecutor,
        background_jobs: BackgroundJobs,
        telemetry: TelemetrySender,
    ) -> None:
        self._supported_task_types = supported_task_types
        self._tracker = tracker
        self._pool = pool
        self._executor = executor
        self._background_jobs = background_jobs
        self._telemetry = telemetry

    def dispatch(self, task: Task) -> None:
        if task.task_type not in self._supported_task_types:
            logger.warning(
                "ignored unsupported task",
                extra={"task_id": task.task_id, "task_type": task.task_type.value},
            )
            self._telemetry.record_exception(
                UnsupportedTaskError(task.task_type),
                component=ExceptionComponent.COORDINATOR,
                operation=ExceptionOperation.STREAM_TASKS,
            )
            return
        if self._tracker.renew(task):
            logger.info(
                "task redelivered, renewed delivery",
                extra={"task_id": task.task_id, "delivery_id": task.delivery_id},
            )
            return
        lease = self._pool.try_lease()
        if lease is None:
            logger.warning(
                "ignored task without a free worker",
                extra={"task_id": task.task_id},
            )
            return
        self._tracker.track(task)
        logger.info(
            "task received",
            extra={
                "task_id": task.task_id,
                "delivery_id": task.delivery_id,
                "task_type": task.task_type.value,
                "warehouse_connection_id": task.warehouse_connection_id,
            },
        )
        self._background_jobs.spawn(self._executor.execute(lease, task))
