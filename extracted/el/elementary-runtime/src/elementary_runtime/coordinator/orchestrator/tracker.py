import enum
import logging
from collections.abc import Iterable
from dataclasses import dataclass

from elementary_runtime.protocol.enums import HeartbeatStatus
from elementary_runtime.protocol.tasks.heartbeat import (
    TaskHeartbeat,
    TaskHeartbeatStatus,
)
from elementary_runtime.protocol.tasks.registry import Task

logger = logging.getLogger(__name__)


class LeaseState(enum.Enum):
    ACTIVE = "active"
    STALE = "stale"
    REVOKED = "revoked"


@dataclass
class TrackedTask:
    task_id: str
    delivery_id: str
    state: LeaseState = LeaseState.ACTIVE

    @property
    def needs_heartbeat(self) -> bool:
        return self.state is LeaseState.ACTIVE

    @property
    def can_retry(self) -> bool:
        return self.state is LeaseState.ACTIVE

    @property
    def should_submit(self) -> bool:
        return self.state is not LeaseState.REVOKED


class TaskTracker:
    def __init__(self) -> None:
        self._tasks: dict[str, TrackedTask] = {}

    def track(self, task: Task) -> None:
        self._tasks[task.task_id] = TrackedTask(
            task_id=task.task_id,
            delivery_id=task.delivery_id,
        )

    def renew(self, task: Task) -> bool:
        tracked = self._tasks.get(task.task_id)
        if tracked is None:
            return False
        tracked.delivery_id = task.delivery_id
        tracked.state = LeaseState.ACTIVE
        return True

    def get(self, task_id: str) -> TrackedTask | None:
        return self._tasks.get(task_id)

    def list_heartbeats(self) -> list[TaskHeartbeat]:
        return [
            TaskHeartbeat(task_id=tracked.task_id, delivery_id=tracked.delivery_id)
            for tracked in self._tasks.values()
            if tracked.needs_heartbeat
        ]

    def apply_heartbeat_statuses(self, statuses: Iterable[TaskHeartbeatStatus]) -> None:
        for status in statuses:
            tracked = self._tasks.get(status.task_id)
            if (
                tracked is None
                or tracked.state is LeaseState.REVOKED
                or status.status is HeartbeatStatus.EXTENDED
            ):
                continue
            if status.status is HeartbeatStatus.STALE:
                tracked.state = LeaseState.STALE
                logger.info(
                    "task delivery is stale",
                    extra={
                        "task_id": status.task_id,
                        "status": status.status.value,
                    },
                )
                continue
            if status.status in {HeartbeatStatus.COMPLETED, HeartbeatStatus.NOT_FOUND}:
                tracked.state = LeaseState.REVOKED
                logger.info(
                    "task revoked by cloud",
                    extra={
                        "task_id": status.task_id,
                        "status": status.status.value,
                    },
                )

    def release(self, task_id: str) -> None:
        self._tasks.pop(task_id, None)

    def __len__(self) -> int:
        return len(self._tasks)
