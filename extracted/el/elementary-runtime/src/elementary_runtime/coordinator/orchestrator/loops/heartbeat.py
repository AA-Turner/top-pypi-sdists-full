import asyncio
import logging

from elementary_runtime.coordinator.api import CloudApi
from elementary_runtime.coordinator.backoff import BackoffPolicy
from elementary_runtime.coordinator.errors import ApiRequestError
from elementary_runtime.coordinator.orchestrator.tracker import TaskTracker
from elementary_runtime.coordinator.telemetry import TelemetrySender
from elementary_runtime.protocol.enums import ExceptionComponent, ExceptionOperation
from elementary_runtime.protocol.limits import MAX_HEARTBEAT_TASKS
from elementary_runtime.protocol.tasks.heartbeat import TaskHeartbeat

logger = logging.getLogger(__name__)


class HeartbeatLoop:
    def __init__(
        self,
        *,
        api: CloudApi,
        tracker: TaskTracker,
        interval_seconds: float,
        backoff: BackoffPolicy,
        telemetry: TelemetrySender,
    ) -> None:
        self._api = api
        self._tracker = tracker
        self._interval_seconds = interval_seconds
        self._backoff = backoff
        self._telemetry = telemetry

    async def run(self) -> None:
        retry = self._backoff.create_backoff()
        while True:
            await asyncio.sleep(self._interval_seconds)
            try:
                await self._send_heartbeats()
            except ApiRequestError as error:
                if not error.retryable:
                    raise
                logger.warning(
                    "task heartbeat failed",
                    extra={
                        "status_code": error.status_code,
                        "error_code": None if error.code is None else error.code.value,
                    },
                )
                self._telemetry.record_exception(
                    error,
                    component=ExceptionComponent.COORDINATOR,
                    operation=ExceptionOperation.HEARTBEAT,
                )
                await retry.sleep(error)
                continue
            retry.reset()

    async def _send_heartbeats(self) -> None:
        heartbeats = self._tracker.list_heartbeats()
        for chunk in _get_chunks(heartbeats, MAX_HEARTBEAT_TASKS):
            response = await self._api.heartbeat_tasks(chunk)
            self._tracker.apply_heartbeat_statuses(response.tasks)
        logger.debug("heartbeats sent", extra={"count": len(heartbeats)})


def _get_chunks(tasks: list[TaskHeartbeat], size: int) -> list[list[TaskHeartbeat]]:
    return [tasks[start : start + size] for start in range(0, len(tasks), size)]
