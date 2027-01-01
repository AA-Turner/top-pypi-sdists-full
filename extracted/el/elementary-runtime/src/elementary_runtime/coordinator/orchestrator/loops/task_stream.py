import asyncio
import logging

from elementary_runtime.coordinator.backoff import BackoffPolicy
from elementary_runtime.coordinator.consumer.event_consumer import TaskEventsConsumer
from elementary_runtime.coordinator.consumer.event_reader import StreamParseFailure
from elementary_runtime.coordinator.errors import (
    ApiRequestError,
    StreamEventParseError,
    StreamRequestError,
)
from elementary_runtime.coordinator.orchestrator.dispatcher import TaskDispatcher
from elementary_runtime.coordinator.orchestrator.worker_pool import WorkerPool
from elementary_runtime.coordinator.telemetry import TelemetrySender
from elementary_runtime.protocol.enums import (
    ExceptionComponent,
    ExceptionOperation,
    StreamEndReason,
)
from elementary_runtime.protocol.tasks.stream import (
    StreamEndEvent,
    StreamErrorEvent,
    TaskEvent,
)

logger = logging.getLogger(__name__)

_RECONNECT_IMMEDIATELY = frozenset(
    {
        StreamEndReason.CAPACITY_FILLED,
        StreamEndReason.MAX_DURATION,
        StreamEndReason.REAUTHENTICATION_REQUIRED,
        StreamEndReason.AUTHORIZATION_CHANGED,
    }
)


class TaskStreamLoop:
    def __init__(
        self,
        *,
        consumer: TaskEventsConsumer,
        pool: WorkerPool,
        dispatcher: TaskDispatcher,
        backoff: BackoffPolicy,
        telemetry: TelemetrySender,
    ) -> None:
        self._consumer = consumer
        self._pool = pool
        self._dispatcher = dispatcher
        self._backoff = backoff
        self._telemetry = telemetry

    async def run(self) -> None:
        retry = self._backoff.create_backoff()
        while True:
            await self._pool.wait_for_idle_worker()
            slots = self._pool.idle_count
            if slots < 1:
                continue
            try:
                reason = await self._read_stream(slots)
            except ApiRequestError as error:
                if not error.retryable:
                    raise
                logger.warning(
                    "task stream failed, retrying",
                    extra={
                        "status_code": error.status_code,
                        "error_code": None if error.code is None else error.code.value,
                    },
                )
                await retry.sleep(error)
                continue
            if reason in _RECONNECT_IMMEDIATELY:
                retry.reset()
                await asyncio.sleep(0)
                continue
            await retry.sleep()

    async def _read_stream(self, slots: int) -> StreamEndReason | None:
        logger.debug("task stream opened", extra={"available_slots": slots})
        async for event in self._consumer.consume(slots):
            if isinstance(event, StreamParseFailure):
                self._log_parse_failure(event)
                continue
            if isinstance(event, StreamErrorEvent):
                raise self._build_stream_error(event)
            if isinstance(event, StreamEndEvent):
                logger.debug(
                    "task stream ended",
                    extra={"reason": event.data.reason.value},
                )
                return event.data.reason
            if isinstance(event, TaskEvent):
                self._dispatcher.dispatch(event.data)
        logger.debug("task stream ended", extra={"reason": "eof"})
        return None

    def _log_parse_failure(self, event: StreamParseFailure) -> None:
        logger.warning(
            "ignored unreadable task stream event",
            extra={"event": event.event, "reason": event.reason.value},
        )
        self._telemetry.record_exception(
            StreamEventParseError(event.reason),
            component=ExceptionComponent.COORDINATOR,
            operation=ExceptionOperation.STREAM_TASKS,
        )

    def _build_stream_error(self, event: StreamErrorEvent) -> StreamRequestError:
        details = event.data.details
        return StreamRequestError(
            "task stream failed",
            status_code=0,
            retry_after=None,
            code=event.data.code,
            request_id=event.data.request_id,
            retryable=event.data.retryable,
            task_ids=[] if details is None else list(details.task_ids),
        )
