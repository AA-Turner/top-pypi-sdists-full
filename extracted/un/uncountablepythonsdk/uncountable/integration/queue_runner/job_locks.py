import threading
import uuid
from collections.abc import Generator
from contextlib import contextmanager
from typing import Protocol

from sqlalchemy import Connection
from sqlalchemy.engine import Engine

from uncountable.core.environment import get_job_shutdown_drain_secs
from uncountable.integration.ownership_lock import (
    release_advisory_lock,
    try_acquire_advisory_lock,
)

JOB_LOCK_KEY_BYTES = 8


class JobLocks(Protocol):
    def try_acquire(self, *, queued_job_uuid: str) -> bool: ...

    def release(self, *, queued_job_uuid: str) -> None: ...


class NoJobLocks:
    def try_acquire(self, *, queued_job_uuid: str) -> bool:
        return True

    def release(self, *, queued_job_uuid: str) -> None:
        return None


def _job_lock_key(*, queued_job_uuid: str) -> int:
    return int.from_bytes(
        uuid.UUID(queued_job_uuid).bytes[:JOB_LOCK_KEY_BYTES], signed=True
    )


class PostgresJobLocks:
    def __init__(self, *, connection: Connection) -> None:
        self._connection = connection
        self._connection_lock = threading.Lock()

    def try_acquire(self, *, queued_job_uuid: str) -> bool:
        with self._connection_lock:
            return try_acquire_advisory_lock(
                connection=self._connection,
                advisory_lock_key=_job_lock_key(queued_job_uuid=queued_job_uuid),
            )

    def release(self, *, queued_job_uuid: str) -> None:
        with self._connection_lock:
            release_advisory_lock(
                connection=self._connection,
                advisory_lock_key=_job_lock_key(queued_job_uuid=queued_job_uuid),
            )


@contextmanager
def open_job_locks(*, engine: Engine) -> Generator[JobLocks]:
    if get_job_shutdown_drain_secs() is None:
        yield NoJobLocks()
        return
    dialect_name = engine.dialect.name
    match dialect_name:
        case "postgresql":
            with engine.connect().execution_options(
                isolation_level="AUTOCOMMIT"
            ) as connection:
                yield PostgresJobLocks(connection=connection)
        case _:
            raise ValueError(
                "UNC_JOB_SHUTDOWN_DRAIN_SECS needs a postgresql runner datastore, "
                f"got {dialect_name!r}"
            )
