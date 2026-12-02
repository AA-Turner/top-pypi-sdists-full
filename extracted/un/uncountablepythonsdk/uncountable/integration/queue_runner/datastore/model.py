from sqlalchemy import JSON, BigInteger, Column, DateTime, Enum, Index, Text, or_
from sqlalchemy.orm import declarative_base
from sqlalchemy.sql import func

from uncountable.types import queued_job_t

Base = declarative_base()


class QueuedJob(Base):
    __tablename__ = "queued_jobs"

    id = Column(Text, primary_key=True)
    job_ref_name = Column(Text, nullable=False, index=True)
    submitted_at = Column(
        DateTime(timezone=True),
        server_default=func.current_timestamp(),
        nullable=False,
        index=True,
    )
    payload = Column(JSON, nullable=False)
    num_attempts = Column(BigInteger, nullable=False, default=0, server_default="0")
    status = Column(
        Enum(queued_job_t.JobStatus, length=None, native_enum=False),
        default=queued_job_t.JobStatus.QUEUED,
        nullable=True,
        index=True,
    )

    __table_args__ = (
        Index(
            "ix_queued_jobs_job_ref_name_status_submitted_at",
            job_ref_name,
            status,
            submitted_at,
        ),
    )


_QUEUED_STATUS_CONDITION = or_(
    QueuedJob.__table__.c.status == queued_job_t.JobStatus.QUEUED,
    QueuedJob.__table__.c.status.is_(None),
)
_QUEUED_STATUS_INDEX = Index(
    "ix_queued_jobs_queued_job_ref_name_submitted_at",
    QueuedJob.__table__.c.job_ref_name,
    QueuedJob.__table__.c.submitted_at,
    sqlite_where=_QUEUED_STATUS_CONDITION,
    postgresql_where=_QUEUED_STATUS_CONDITION,
)
