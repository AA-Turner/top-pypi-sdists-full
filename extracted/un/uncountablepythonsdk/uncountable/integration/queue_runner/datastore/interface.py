from abc import ABC, abstractmethod
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy.engine import Engine

from uncountable.integration.queue_runner.types import JobRefNameSelection
from uncountable.types import queued_job_t


class Datastore(ABC):
    @classmethod
    @abstractmethod
    def setup(cls, engine: Engine) -> None: ...

    @abstractmethod
    def add_job_to_queue(
        self, job_payload: queued_job_t.QueuedJobPayload, job_ref_name: str
    ) -> queued_job_t.QueuedJob: ...

    @abstractmethod
    def add_jobs_to_queue(
        self,
        *,
        job_payloads: Sequence[queued_job_t.QueuedJobPayload],
        job_ref_name: str,
    ) -> list[queued_job_t.QueuedJob]: ...

    @abstractmethod
    def remove_job_from_queue(self, queued_job_uuid: str) -> None: ...

    @abstractmethod
    def update_job_status(
        self, queued_job_uuid: str, status: queued_job_t.JobStatus
    ) -> None: ...

    @abstractmethod
    def retry_job(self, queued_job_uuid: str) -> queued_job_t.QueuedJob | None: ...

    @abstractmethod
    def increment_num_attempts(self, queued_job_uuid: str) -> int: ...

    @abstractmethod
    def decrement_num_attempts(self, *, queued_job_uuids: list[str]) -> None: ...

    @abstractmethod
    def list_queued_job_uuids(
        self, *, job_ref_name_selection: JobRefNameSelection
    ) -> list[str]: ...

    @abstractmethod
    def load_queued_jobs(
        self, *, queued_job_uuids: list[str]
    ) -> list[queued_job_t.QueuedJob]: ...

    @abstractmethod
    def get_next_queued_job_for_ref_name(
        self, job_ref_name: str
    ) -> queued_job_t.QueuedJob | None: ...

    @abstractmethod
    def list_queued_job_metadata(
        self,
        *,
        offset: int,
        limit: int | None,
        status: queued_job_t.JobStatus | None,
        job_ref_name: str | None,
        submitted_from: datetime | None,
        submitted_to: datetime | None,
    ) -> list[queued_job_t.QueuedJobMetadata]: ...

    @abstractmethod
    def get_queued_job(self, *, uuid: str) -> queued_job_t.QueuedJob | None: ...

    @abstractmethod
    def vaccuum_queued_jobs(self) -> list[str]: ...
