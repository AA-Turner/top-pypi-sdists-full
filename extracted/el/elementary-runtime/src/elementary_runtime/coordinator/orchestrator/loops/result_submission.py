import logging
from collections.abc import Iterable

from elementary_runtime.coordinator.api import CloudApi
from elementary_runtime.coordinator.backoff import BackoffPolicy
from elementary_runtime.coordinator.errors import ApiRequestError
from elementary_runtime.coordinator.orchestrator.outbox import ResultOutbox
from elementary_runtime.coordinator.orchestrator.tracker import TaskTracker
from elementary_runtime.coordinator.telemetry import TelemetrySender
from elementary_runtime.protocol.enums import (
    ExceptionComponent,
    ExceptionOperation,
    SubmittedResultStatus,
)
from elementary_runtime.protocol.tasks.registry import TaskResult
from elementary_runtime.protocol.tasks.results import SubmittedResult

logger = logging.getLogger(__name__)


class ResultSubmissionLoop:
    def __init__(
        self,
        *,
        api: CloudApi,
        outbox: ResultOutbox,
        tracker: TaskTracker,
        batch_size: int,
        backoff: BackoffPolicy,
        telemetry: TelemetrySender,
    ) -> None:
        self._api = api
        self._outbox = outbox
        self._tracker = tracker
        self._batch_size = batch_size
        self._backoff = backoff
        self._telemetry = telemetry

    async def run(self) -> None:
        retry = self._backoff.create_backoff()
        while True:
            batch = self._take_submittable_batch()
            if not batch:
                await self._outbox.wait_for_results()
                continue
            try:
                response = await self._api.submit_results(batch)
                self._log_acknowledged(batch, response.results)
                acknowledged = {result.task_id for result in response.results}
                self._complete(acknowledged)
                if any(result.task_id not in acknowledged for result in batch):
                    await retry.sleep()
                    continue
            except ApiRequestError as error:
                if error.retryable:
                    logger.warning(
                        "result submission failed, retrying",
                        extra={
                            "count": len(batch),
                            "status_code": error.status_code,
                            "error_code": (
                                None if error.code is None else error.code.value
                            ),
                        },
                    )
                    await retry.sleep(error)
                    continue
                self._complete(self._get_rejected_ids(batch, error))
            retry.reset()

    def _take_submittable_batch(self) -> list[TaskResult]:
        peeked = self._outbox.peek_batch(self._batch_size)
        revoked = [
            result.task_id
            for result in peeked
            if not self._should_submit(result.task_id)
        ]
        if revoked:
            logger.info(
                "dropped results revoked by cloud",
                extra={"task_ids": revoked},
            )
        self._complete(revoked)
        revoked_ids = set(revoked)
        return [result for result in peeked if result.task_id not in revoked_ids]

    def _log_acknowledged(
        self, batch: list[TaskResult], submitted: list[SubmittedResult]
    ) -> None:
        acknowledged = {result.task_id for result in submitted}
        accepted = sum(
            1 for result in submitted if result.status is SubmittedResultStatus.ACCEPTED
        )
        already_completed = sum(
            1
            for result in submitted
            if result.status is SubmittedResultStatus.ALREADY_COMPLETED
        )
        logger.info(
            "results acknowledged",
            extra={
                "count": len(batch),
                "accepted": accepted,
                "already_completed": already_completed,
                "unacknowledged": sum(
                    1 for result in batch if result.task_id not in acknowledged
                ),
            },
        )

    def _should_submit(self, task_id: str) -> bool:
        tracked = self._tracker.get(task_id)
        if tracked is None:
            return True
        return tracked.should_submit

    def _complete(self, task_ids: Iterable[str]) -> None:
        ids = list(task_ids)
        self._outbox.remove(ids)
        for task_id in ids:
            self._tracker.release(task_id)

    def _get_rejected_ids(
        self, batch: list[TaskResult], error: ApiRequestError
    ) -> list[str]:
        batch_ids = {result.task_id for result in batch}
        named = [task_id for task_id in error.task_ids if task_id in batch_ids]
        if named:
            logger.warning(
                "dropped result rejected by cloud",
                extra={"task_ids": named, "status_code": error.status_code},
            )
            self._report_submission_failure(error, len(named))
            return named
        logger.warning(
            "dropped result batch",
            extra={"count": len(batch), "status_code": error.status_code},
        )
        rejected = [result.task_id for result in batch]
        self._report_submission_failure(error, len(rejected))
        return rejected

    def _report_submission_failure(self, error: ApiRequestError, count: int) -> None:
        for _ in range(count):
            self._telemetry.record_exception(
                error,
                component=ExceptionComponent.COORDINATOR,
                operation=ExceptionOperation.SUBMIT_RESULTS,
                retryable=False,
            )
