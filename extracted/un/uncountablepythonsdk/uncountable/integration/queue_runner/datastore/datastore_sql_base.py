import datetime as dt
import uuid
from collections.abc import Sequence
from datetime import UTC
from typing import assert_never, override

from sqlalchemy import delete, insert, or_, select, update

from pkgs.argument_parser import CachedParser
from pkgs.serialization_util import serialize_for_storage
from uncountable.integration.db.session import DBSessionMaker
from uncountable.integration.queue_runner.datastore.interface import Datastore
from uncountable.integration.queue_runner.datastore.model import QueuedJob
from uncountable.integration.queue_runner.types import (
    ExcludedJobRefNameSelection,
    IncludedJobRefNameSelection,
    JobRefNameSelection,
)
from uncountable.types import queued_job_t

queued_job_payload_parser = CachedParser(queued_job_t.QueuedJobPayload)

MAX_QUEUE_WINDOW_DAYS = 30
RETRIED_JOB_ATTEMPT_COUNT = 0


def _normalize_submitted_at(*, submitted_at: dt.datetime) -> dt.datetime:
    if submitted_at.tzinfo is None:
        return submitted_at.replace(tzinfo=UTC)
    return submitted_at.astimezone(UTC)


class DatastoreSqlBase(Datastore):
    def __init__(self, session_maker: DBSessionMaker) -> None:
        self.session_maker = session_maker
        super().__init__()

    @override
    def add_job_to_queue(
        self, job_payload: queued_job_t.QueuedJobPayload, job_ref_name: str
    ) -> queued_job_t.QueuedJob:
        return self.add_jobs_to_queue(
            job_payloads=(job_payload,), job_ref_name=job_ref_name
        )[0]

    @override
    def add_jobs_to_queue(
        self,
        *,
        job_payloads: Sequence[queued_job_t.QueuedJobPayload],
        job_ref_name: str,
    ) -> list[queued_job_t.QueuedJob]:
        if not job_payloads:
            return []

        submitted_at = dt.datetime.now(UTC)
        queued_jobs = [
            queued_job_t.QueuedJob(
                queued_job_uuid=str(uuid.uuid4()),
                job_ref_name=job_ref_name,
                payload=job_payload,
                status=queued_job_t.JobStatus.QUEUED,
                submitted_at=submitted_at,
                num_attempts=0,
            )
            for job_payload in job_payloads
        ]

        with self.session_maker() as session:
            insert_stmt = insert(QueuedJob)
            session.execute(
                insert_stmt,
                [
                    {
                        QueuedJob.id.key: queued_job.queued_job_uuid,
                        QueuedJob.job_ref_name.key: job_ref_name,
                        QueuedJob.payload.key: serialize_for_storage(
                            queued_job.payload
                        ),
                        QueuedJob.status.key: queued_job_t.JobStatus.QUEUED,
                        QueuedJob.num_attempts.key: 0,
                        QueuedJob.submitted_at.key: submitted_at,
                    }
                    for queued_job in queued_jobs
                ],
            )
        return queued_jobs

    @override
    def retry_job(
        self,
        queued_job_uuid: str,
    ) -> queued_job_t.QueuedJob | None:
        with self.session_maker() as session:
            select_stmt = select(
                QueuedJob.id,
                QueuedJob.payload,
                QueuedJob.job_ref_name,
                QueuedJob.status,
                QueuedJob.submitted_at,
            ).filter(QueuedJob.id == queued_job_uuid)
            existing_job = session.execute(select_stmt).one_or_none()

            if (
                existing_job is None
                or existing_job.status != queued_job_t.JobStatus.FAILED
            ):
                return None

            update_stmt = (
                update(QueuedJob)
                .values({
                    QueuedJob.status.key: queued_job_t.JobStatus.QUEUED,
                    QueuedJob.num_attempts.key: RETRIED_JOB_ATTEMPT_COUNT,
                })
                .filter(QueuedJob.id == queued_job_uuid)
            )
            session.execute(update_stmt)

            return queued_job_t.QueuedJob(
                queued_job_uuid=existing_job.id,
                job_ref_name=existing_job.job_ref_name,
                num_attempts=RETRIED_JOB_ATTEMPT_COUNT,
                status=queued_job_t.JobStatus.QUEUED,
                submitted_at=_normalize_submitted_at(
                    submitted_at=existing_job.submitted_at
                ),
                payload=queued_job_payload_parser.parse_storage(existing_job.payload),
            )

    @override
    def increment_num_attempts(self, queued_job_uuid: str) -> int:
        with self.session_maker() as session:
            update_stmt = (
                update(QueuedJob)
                .values({QueuedJob.num_attempts.key: QueuedJob.num_attempts + 1})
                .filter(QueuedJob.id == queued_job_uuid)
            )
            session.execute(update_stmt)
            session.flush()
            # IMPROVE: python3's sqlite does not support the RETURNING clause
            select_stmt = select(QueuedJob.num_attempts).filter(
                QueuedJob.id == queued_job_uuid
            )
            return int(session.execute(select_stmt).one().num_attempts)

    @override
    def decrement_num_attempts(self, *, queued_job_uuids: list[str]) -> None:
        with self.session_maker() as session:
            update_stmt = (
                update(QueuedJob)
                .values({QueuedJob.num_attempts.key: QueuedJob.num_attempts - 1})
                .filter(QueuedJob.id.in_(queued_job_uuids))
            )
            session.execute(update_stmt)

    @override
    def remove_job_from_queue(self, queued_job_uuid: str) -> None:
        with self.session_maker() as session:
            delete_stmt = delete(QueuedJob).filter(QueuedJob.id == queued_job_uuid)
            session.execute(delete_stmt)

    @override
    def update_job_status(
        self, queued_job_uuid: str, status: queued_job_t.JobStatus
    ) -> None:
        with self.session_maker() as session:
            update_stmt = (
                update(QueuedJob)
                .values({QueuedJob.status.key: status})
                .filter(QueuedJob.id == queued_job_uuid)
            )
            session.execute(update_stmt)

    @override
    def list_queued_job_metadata(
        self,
        *,
        offset: int = 0,
        limit: int | None = 100,
        status: queued_job_t.JobStatus | None = None,
        job_ref_name: str | None = None,
        submitted_from: dt.datetime | None = None,
        submitted_to: dt.datetime | None = None,
    ) -> list[queued_job_t.QueuedJobMetadata]:
        with self.session_maker() as session:
            select_statement = (
                select(
                    QueuedJob.id,
                    QueuedJob.job_ref_name,
                    QueuedJob.num_attempts,
                    QueuedJob.status,
                    QueuedJob.submitted_at,
                )
                .order_by(QueuedJob.submitted_at.desc())
                .offset(offset)
                .limit(limit)
            )

            if status is not None:
                select_statement = select_statement.filter(QueuedJob.status == status)
            if job_ref_name is not None:
                select_statement = select_statement.filter(
                    QueuedJob.job_ref_name == job_ref_name
                )
            if submitted_from is not None:
                select_statement = select_statement.filter(
                    QueuedJob.submitted_at >= submitted_from
                )
            if submitted_to is not None:
                select_statement = select_statement.filter(
                    QueuedJob.submitted_at < submitted_to
                )

            queued_job_metadata: list[queued_job_t.QueuedJobMetadata] = [
                queued_job_t.QueuedJobMetadata(
                    queued_job_uuid=row.id,
                    job_ref_name=row.job_ref_name,
                    num_attempts=row.num_attempts,
                    status=row.status or queued_job_t.JobStatus.QUEUED,
                    submitted_at=_normalize_submitted_at(submitted_at=row.submitted_at),
                )
                for row in session.execute(select_statement)
            ]

            return queued_job_metadata

    @override
    def get_next_queued_job_for_ref_name(
        self, job_ref_name: str
    ) -> queued_job_t.QueuedJob | None:
        with self.session_maker() as session:
            select_stmt = (
                select(
                    QueuedJob.id,
                    QueuedJob.payload,
                    QueuedJob.num_attempts,
                    QueuedJob.job_ref_name,
                    QueuedJob.status,
                    QueuedJob.submitted_at,
                )
                .filter(QueuedJob.job_ref_name == job_ref_name)
                .filter(
                    or_(
                        QueuedJob.status == queued_job_t.JobStatus.QUEUED,
                        QueuedJob.status.is_(None),
                    )
                )
                .limit(1)
                .order_by(QueuedJob.submitted_at)
            )

            for row in session.execute(select_stmt):
                parsed_payload = queued_job_payload_parser.parse_storage(row.payload)
                return queued_job_t.QueuedJob(
                    queued_job_uuid=row.id,
                    job_ref_name=row.job_ref_name,
                    num_attempts=row.num_attempts,
                    status=row.status or queued_job_t.JobStatus.QUEUED,
                    submitted_at=_normalize_submitted_at(submitted_at=row.submitted_at),
                    payload=parsed_payload,
                )

            return None

    @override
    def list_queued_job_uuids(
        self, *, job_ref_name_selection: JobRefNameSelection
    ) -> list[str]:
        with self.session_maker() as session:
            select_stmt = select(QueuedJob.id).filter(
                or_(
                    QueuedJob.status == queued_job_t.JobStatus.QUEUED,
                    QueuedJob.status.is_(None),
                )
            )
            match job_ref_name_selection:
                case IncludedJobRefNameSelection():
                    select_stmt = select_stmt.filter(
                        QueuedJob.job_ref_name.in_(
                            sorted(job_ref_name_selection.job_ref_names)
                        )
                    )
                case ExcludedJobRefNameSelection():
                    select_stmt = select_stmt.filter(
                        QueuedJob.job_ref_name.not_in(
                            sorted(job_ref_name_selection.job_ref_names)
                        )
                    )
                case _:
                    assert_never(job_ref_name_selection)
            return [row.id for row in session.execute(select_stmt)]

    @override
    def load_queued_jobs(
        self, *, queued_job_uuids: list[str]
    ) -> list[queued_job_t.QueuedJob]:
        with self.session_maker() as session:
            select_stmt = (
                select(
                    QueuedJob.id,
                    QueuedJob.payload,
                    QueuedJob.num_attempts,
                    QueuedJob.job_ref_name,
                    QueuedJob.status,
                    QueuedJob.submitted_at,
                )
                .filter(QueuedJob.id.in_(queued_job_uuids))
                .order_by(QueuedJob.submitted_at)
            )

            queued_jobs: list[queued_job_t.QueuedJob] = []
            for row in session.execute(select_stmt):
                parsed_payload = queued_job_payload_parser.parse_storage(row.payload)
                queued_jobs.append(
                    queued_job_t.QueuedJob(
                        queued_job_uuid=row.id,
                        job_ref_name=row.job_ref_name,
                        num_attempts=row.num_attempts,
                        status=row.status or queued_job_t.JobStatus.QUEUED,
                        submitted_at=_normalize_submitted_at(
                            submitted_at=row.submitted_at
                        ),
                        payload=parsed_payload,
                    )
                )

            return queued_jobs

    @override
    def get_queued_job(self, *, uuid: str) -> queued_job_t.QueuedJob | None:
        with self.session_maker() as session:
            select_stmt = select(
                QueuedJob.id,
                QueuedJob.payload,
                QueuedJob.num_attempts,
                QueuedJob.job_ref_name,
                QueuedJob.status,
                QueuedJob.submitted_at,
            ).filter(QueuedJob.id == uuid)

            row = session.execute(select_stmt).one_or_none()
            return (
                queued_job_t.QueuedJob(
                    queued_job_uuid=row.id,
                    job_ref_name=row.job_ref_name,
                    num_attempts=row.num_attempts,
                    status=row.status or queued_job_t.JobStatus.QUEUED,
                    submitted_at=_normalize_submitted_at(submitted_at=row.submitted_at),
                    payload=queued_job_payload_parser.parse_storage(row.payload),
                )
                if row is not None
                else None
            )

    @override
    def vaccuum_queued_jobs(self) -> list[str]:
        with self.session_maker() as session:
            select_stmt = (
                select(QueuedJob.id)
                .filter(QueuedJob.status == queued_job_t.JobStatus.QUEUED)
                .filter(
                    QueuedJob.submitted_at
                    <= (dt.datetime.now(UTC) - dt.timedelta(days=MAX_QUEUE_WINDOW_DAYS))
                )
            )
            deleted_uuids: list[str] = [row.id for row in session.execute(select_stmt)]

            delete_stmt = delete(QueuedJob).filter(QueuedJob.id.in_(deleted_uuids))
            session.execute(delete_stmt)

        return deleted_uuids
