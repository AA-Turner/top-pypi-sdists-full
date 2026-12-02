from dataclasses import dataclass, field
from functools import partial

from uncountable.integration.queue_runner import run_blocking_operation
from uncountable.integration.queue_runner.datastore import Datastore
from uncountable.integration.queue_runner.types import (
    JobRefNameSelection,
    is_job_ref_name_selected,
)
from uncountable.integration.queue_runner.worker import Worker
from uncountable.integration.telemetry import Logger
from uncountable.types import queued_job_t


@dataclass(kw_only=True, frozen=True)
class JobDispatcher:
    datastore: Datastore
    job_worker_lookup: dict[str, Worker]
    job_ref_name_selection: JobRefNameSelection
    logger: Logger
    max_attempts: int
    dispatched_job_uuids: set[str] = field(default_factory=set, init=False)

    async def enqueue_queued_job(self, *, queued_job: queued_job_t.QueuedJob) -> None:
        if not is_job_ref_name_selected(
            job_ref_name_selection=self.job_ref_name_selection,
            job_ref_name=queued_job.job_ref_name,
        ):
            return

        if queued_job.num_attempts >= self.max_attempts:
            self.logger.log_error(
                "Job exceeded maximum dispatch attempts after crash or restart.",
                attributes={
                    "event.type": "job_dispatch_attempts_exceeded",
                    "job.id": queued_job.job_ref_name,
                    "job.queued_job_uuid": queued_job.queued_job_uuid,
                    "job.num_attempts": queued_job.num_attempts,
                    "job.max_attempts": self.max_attempts,
                },
            )
            await run_blocking_operation(
                operation=partial(
                    self.datastore.update_job_status,
                    queued_job.queued_job_uuid,
                    queued_job_t.JobStatus.FAILED,
                )
            )
            return

        worker = self.job_worker_lookup.get(queued_job.job_ref_name)
        if worker is None:
            self.logger.log_error(
                "No worker found for job.",
                attributes={
                    "job.id": queued_job.job_ref_name,
                    "job.queued_job_uuid": queued_job.queued_job_uuid,
                },
            )
            await run_blocking_operation(
                operation=partial(
                    self.datastore.update_job_status,
                    queued_job.queued_job_uuid,
                    queued_job_t.JobStatus.FAILED,
                )
            )
            return
        self.dispatched_job_uuids.add(queued_job.queued_job_uuid)
        await worker.listen_queue.put(queued_job)

    async def dispatch_undispatched_queued_jobs(self) -> None:
        queued_job_uuids = await run_blocking_operation(
            operation=partial(
                self.datastore.list_queued_job_uuids,
                job_ref_name_selection=self.job_ref_name_selection,
            )
        )
        undispatched_job_uuids = [
            queued_job_uuid
            for queued_job_uuid in queued_job_uuids
            if queued_job_uuid not in self.dispatched_job_uuids
        ]
        if len(undispatched_job_uuids) == 0:
            return
        queued_jobs = await run_blocking_operation(
            operation=partial(
                self.datastore.load_queued_jobs,
                queued_job_uuids=undispatched_job_uuids,
            )
        )
        for queued_job in queued_jobs:
            await self.enqueue_queued_job(queued_job=queued_job)
