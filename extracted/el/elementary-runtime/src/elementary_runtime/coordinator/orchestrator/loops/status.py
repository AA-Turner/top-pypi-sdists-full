import asyncio
import logging

from elementary_runtime.coordinator.orchestrator.outbox import ResultOutbox
from elementary_runtime.coordinator.orchestrator.tracker import TaskTracker
from elementary_runtime.coordinator.orchestrator.worker_pool import WorkerPool

logger = logging.getLogger(__name__)


class StatusLoop:
    def __init__(
        self,
        *,
        pool: WorkerPool,
        tracker: TaskTracker,
        outbox: ResultOutbox,
        interval_seconds: float,
    ) -> None:
        self._pool = pool
        self._tracker = tracker
        self._outbox = outbox
        self._interval_seconds = interval_seconds

    async def run(self) -> None:
        while True:
            await asyncio.sleep(self._interval_seconds)
            idle_workers = self._pool.idle_count
            logger.info(
                "runtime status",
                extra={
                    "busy_workers": self._pool.size - idle_workers,
                    "idle_workers": idle_workers,
                    "in_flight_tasks": len(self._tracker),
                    "pending_results": len(self._outbox),
                },
            )
