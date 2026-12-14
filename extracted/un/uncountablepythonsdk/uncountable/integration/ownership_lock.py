import time
from collections.abc import Callable, Generator
from contextlib import contextmanager
from enum import StrEnum
from functools import partial
from typing import assert_never

from opentelemetry.trace import get_current_span
from sqlalchemy import BigInteger, Boolean, cast, func, select
from sqlalchemy.engine import Connection, Engine

from uncountable.integration.telemetry import Logger

OWNERSHIP_ADVISORY_LOCK_KEY = 0x756E635F696E7467
DEDICATED_JOB_PROCESSING_OWNERSHIP_LOCK_KEY = 0x756E635F646A6F62
OWNERSHIP_LOCK_POLL_INTERVAL_SECS = 1


class OwnershipOutcome(StrEnum):
    ACQUIRED = "acquired"
    SHUTDOWN_REQUESTED = "shutdown_requested"


def try_acquire_advisory_lock(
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


def release_advisory_lock(*, connection: Connection, advisory_lock_key: int) -> None:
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
    if try_acquire_advisory_lock(
        connection=connection, advisory_lock_key=advisory_lock_key
    ):
        return OwnershipOutcome.ACQUIRED
    logger.log_info("waiting for the integration ownership lock held by another pod")
    while not is_shutdown_requested():
        time.sleep(OWNERSHIP_LOCK_POLL_INTERVAL_SECS)
        if is_shutdown_requested():
            return OwnershipOutcome.SHUTDOWN_REQUESTED
        if try_acquire_advisory_lock(
            connection=connection, advisory_lock_key=advisory_lock_key
        ):
            logger.log_info("acquired the integration ownership lock")
            return OwnershipOutcome.ACQUIRED
    return OwnershipOutcome.SHUTDOWN_REQUESTED


class IntegrationOwnership:
    def __init__(
        self, *, outcome: OwnershipOutcome, release_lock: Callable[[], None]
    ) -> None:
        self.outcome = outcome
        self._release_lock = release_lock
        self._released = False

    def release(self) -> None:
        if self._released:
            return
        self._released = True
        self._release_lock()


def _release_no_lock() -> None:
    return None


def _ownership_lock_release(
    *, connection: Connection, advisory_lock_key: int, outcome: OwnershipOutcome
) -> Callable[[], None]:
    match outcome:
        case OwnershipOutcome.ACQUIRED:
            return partial(
                release_advisory_lock,
                connection=connection,
                advisory_lock_key=advisory_lock_key,
            )
        case OwnershipOutcome.SHUTDOWN_REQUESTED:
            return _release_no_lock
        case _:
            assert_never(outcome)


@contextmanager
def hold_integration_ownership(
    *,
    engine: Engine,
    is_shutdown_requested: Callable[[], bool],
    advisory_lock_key: int = OWNERSHIP_ADVISORY_LOCK_KEY,
) -> Generator[IntegrationOwnership]:
    dialect_name = engine.dialect.name
    match dialect_name:
        case "sqlite":
            yield IntegrationOwnership(
                outcome=OwnershipOutcome.ACQUIRED, release_lock=_release_no_lock
            )
        case "postgresql":
            with engine.connect().execution_options(
                isolation_level="AUTOCOMMIT"
            ) as connection:
                outcome = _wait_for_advisory_lock(
                    connection=connection,
                    advisory_lock_key=advisory_lock_key,
                    is_shutdown_requested=is_shutdown_requested,
                )
                ownership = IntegrationOwnership(
                    outcome=outcome,
                    release_lock=_ownership_lock_release(
                        connection=connection,
                        advisory_lock_key=advisory_lock_key,
                        outcome=outcome,
                    ),
                )
                try:
                    yield ownership
                finally:
                    ownership.release()
        case _:
            raise ValueError(f"unsupported database dialect: {dialect_name!r}")
