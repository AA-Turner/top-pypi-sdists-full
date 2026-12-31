from datetime import datetime

from uncountable.integration.queue_runner.datastore import Datastore
from uncountable.types import queued_job_t


class JobQueue:
    def __init__(self, datastore: Datastore) -> None:
        self._datastore = datastore

    def enqueue(
        self, *, job_ref_name: str, payload: queued_job_t.QueuedJobPayload
    ) -> str:
        return self._datastore.add_job_to_queue(
            job_payload=payload, job_ref_name=job_ref_name
        ).queued_job_uuid

    def enqueue_many(
        self,
        *,
        job_ref_name: str,
        payloads: tuple[queued_job_t.QueuedJobPayload, ...],
    ) -> list[str]:
        return [
            queued_job.queued_job_uuid
            for queued_job in self._datastore.add_jobs_to_queue(
                job_payloads=payloads, job_ref_name=job_ref_name
            )
        ]

    def list_queued_job_metadata(
        self,
        *,
        offset: int = 0,
        limit: int | None = 100,
        status: queued_job_t.JobStatus | None = None,
        job_ref_name: str | None = None,
        submitted_from: datetime | None = None,
        submitted_to: datetime | None = None,
    ) -> list[queued_job_t.QueuedJobMetadata]:
        return self._datastore.list_queued_job_metadata(
            offset=offset,
            limit=limit,
            status=status,
            job_ref_name=job_ref_name,
            submitted_from=submitted_from,
            submitted_to=submitted_to,
        )
