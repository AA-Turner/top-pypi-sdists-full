import asyncio
import logging

from elementary_runtime.coordinator.api import CloudApi
from elementary_runtime.coordinator.consumer.event_consumer import TaskEventsConsumer
from elementary_runtime.coordinator.orchestrator.config import OrchestratorConfig
from elementary_runtime.coordinator.orchestrator.dispatcher import TaskDispatcher
from elementary_runtime.coordinator.orchestrator.executor import TaskExecutor
from elementary_runtime.coordinator.orchestrator.lifecycle import (
    BackgroundJobs,
    Deadline,
    StopSignal,
)
from elementary_runtime.coordinator.orchestrator.loops.heartbeat import HeartbeatLoop
from elementary_runtime.coordinator.orchestrator.loops.result_submission import (
    ResultSubmissionLoop,
)
from elementary_runtime.coordinator.orchestrator.loops.status import StatusLoop
from elementary_runtime.coordinator.orchestrator.loops.task_stream import TaskStreamLoop
from elementary_runtime.coordinator.orchestrator.outbox import ResultOutbox
from elementary_runtime.coordinator.orchestrator.tracker import TaskTracker
from elementary_runtime.coordinator.orchestrator.worker_pool import WorkerPool
from elementary_runtime.coordinator.telemetry import TelemetrySender
from elementary_runtime.protocol.enums import RuntimeStopReason

logger = logging.getLogger(__name__)


class TaskService:
    def __init__(
        self,
        *,
        config: OrchestratorConfig,
        api: CloudApi,
        consumer: TaskEventsConsumer,
        pool: WorkerPool,
        stop: StopSignal,
        telemetry: TelemetrySender,
    ) -> None:
        self._config = config
        self._stop = stop
        self._outbox = ResultOutbox()
        self._tracker = TaskTracker()
        self._executions = BackgroundJobs(stop)
        executor = TaskExecutor(
            tracker=self._tracker,
            outbox=self._outbox,
            stop=stop,
            backoff=config.backoff,
            max_attempts=config.max_task_attempts,
            telemetry=telemetry,
        )
        dispatcher = TaskDispatcher(
            supported_task_types=config.supported_task_types,
            tracker=self._tracker,
            pool=pool,
            executor=executor,
            background_jobs=self._executions,
            telemetry=telemetry,
        )
        self._stream_loop = TaskStreamLoop(
            consumer=consumer,
            pool=pool,
            dispatcher=dispatcher,
            backoff=config.backoff,
            telemetry=telemetry,
        )
        self._heartbeat_loop = HeartbeatLoop(
            api=api,
            tracker=self._tracker,
            interval_seconds=config.heartbeat_interval_seconds,
            backoff=config.backoff,
            telemetry=telemetry,
        )
        self._submission_loop = ResultSubmissionLoop(
            api=api,
            outbox=self._outbox,
            tracker=self._tracker,
            batch_size=config.result_batch_size,
            backoff=config.backoff,
            telemetry=telemetry,
        )
        self._status_loop = StatusLoop(
            pool=pool,
            tracker=self._tracker,
            outbox=self._outbox,
            interval_seconds=config.status_log_interval_seconds,
        )

    async def serve(self) -> RuntimeStopReason:
        loops = BackgroundJobs(self._stop)
        stream = loops.spawn(self._stream_loop.run())
        loops.spawn(self._heartbeat_loop.run())
        loops.spawn(self._submission_loop.run())
        loops.spawn(self._status_loop.run())
        try:
            await self._stop.wait()
            return await self._drain(stream)
        finally:
            await asyncio.gather(
                self._executions.cancel_all(),
                loops.cancel_all(),
            )

    async def _drain(self, stream: asyncio.Task[None]) -> RuntimeStopReason:
        deadline = Deadline(self._config.drain_timeout_seconds)
        logger.info(
            "draining",
            extra={
                "in_flight": len(self._tracker),
                "pending_results": len(self._outbox),
            },
        )
        stream.cancel()
        await asyncio.gather(stream, return_exceptions=True)
        executed = await self._executions.wait_all(deadline.get_remaining())
        flushed = await self._outbox.wait_until_empty(deadline.get_remaining())
        logger.info(
            "drain finished",
            extra={"executed": executed, "flushed": flushed},
        )
        if executed and flushed:
            return RuntimeStopReason.GRACEFUL
        return RuntimeStopReason.DRAIN_TIMEOUT
