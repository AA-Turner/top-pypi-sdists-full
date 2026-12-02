import time
from collections.abc import Callable, Generator
from contextlib import contextmanager
from enum import StrEnum

from opentelemetry.trace import get_current_span
from sqlalchemy import BigInteger, Boolean, Connection, cast, func, select
from sqlalchemy.engine import Engine

from uncountable.integration.telemetry import Logger

OWNERSHIP_ADVISORY_LOCK_KEY = 0x756E635F696E7467
DEDICATED_JOB_PROCESSING_OWNERSHIP_LOCK_KEY = 0x756E635F646A6F62
OWNERSHIP_LOCK_POLL_INTERVAL_SECS = 1


class OwnershipOutcome(StrEnum):
    ACQUIRED = "acquired"
    SHUTDOWN_REQUESTED = "shutdown_requested"


def _try_acquire_advisory_lock(
    *, connection: Connection, advisory_lock_key: int
) -> bool:
    return bool(
        connection.execute(
            select(
                func.pg_try_advisory_lock(
                    cast(advisory_lock_key, BigInteger), type_=Boolean
                )
            )
        ).scalar_one()
    )


def _release_advisory_lock(*, connection: Connection, advisory_lock_key: int) -> None:
    connection.execute(
        select(
            func.pg_advisory_unlock(cast(advisory_lock_key, BigInteger), type_=Boolean)
        )
    )


def _wait_for_advisory_lock(
    *,
    connection: Connection,
    advisory_lock_key: int,
    is_shutdown_requested: Callable[[], bool],
) -> OwnershipOutcome:
    logger = Logger(get_current_span())
    if is_shutdown_requested():
        return OwnershipOutcome.SHUTDOWN_REQUESTED
    if _try_acquire_advisory_lock(
        connection=connection, advisory_lock_key=advisory_lock_key
    ):
        return OwnershipOutcome.ACQUIRED
    logger.log_info("waiting for the integration ownership lock held by another pod")
    while not is_shutdown_requested():
        time.sleep(OWNERSHIP_LOCK_POLL_INTERVAL_SECS)
        if is_shutdown_requested():
            return OwnershipOutcome.SHUTDOWN_REQUESTED
        if _try_acquire_advisory_lock(
            connection=connection, advisory_lock_key=advisory_lock_key
        ):
            logger.log_info("acquired the integration ownership lock")
            return OwnershipOutcome.ACQUIRED
    return OwnershipOutcome.SHUTDOWN_REQUESTED


@contextmanager
def hold_integration_ownership(
    *,
    engine: Engine,
    is_shutdown_requested: Callable[[], bool],
    advisory_lock_key: int = OWNERSHIP_ADVISORY_LOCK_KEY,
) -> Generator[OwnershipOutcome]:
    dialect_name = engine.dialect.name
    match dialect_name:
        case "sqlite":
            yield OwnershipOutcome.ACQUIRED
        case "postgresql":
            with engine.connect().execution_options(
                isolation_level="AUTOCOMMIT"
            ) as connection:
                outcome = _wait_for_advisory_lock(
                    connection=connection,
                    advisory_lock_key=advisory_lock_key,
                    is_shutdown_requested=is_shutdown_requested,
                )
                try:
                    yield outcome
                finally:
                    if outcome == OwnershipOutcome.ACQUIRED:
                        _release_advisory_lock(
                            connection=connection, advisory_lock_key=advisory_lock_key
                        )
        case _:
            raise ValueError(f"unsupported database dialect: {dialect_name!r}")
