import signal
from typing import assert_never

from uncountable.integration.db.connect import IntegrationDBService, create_db_engine
from uncountable.integration.ownership_lock import (
    DEDICATED_JOB_PROCESSING_OWNERSHIP_LOCK_KEY,
    OwnershipOutcome,
    hold_integration_ownership,
)
from uncountable.integration.queue_runner.queue_runner import (
    start_dedicated_queue_runner,
)

shutdown_requested = False


def _sigterm_handler(signum: int, frame: object) -> None:
    global shutdown_requested
    shutdown_requested = True


def _is_shutdown_requested() -> bool:
    return shutdown_requested


signal.signal(signal.SIGTERM, _sigterm_handler)


with hold_integration_ownership(
    engine=create_db_engine(IntegrationDBService.RUNNER),
    is_shutdown_requested=_is_shutdown_requested,
    advisory_lock_key=DEDICATED_JOB_PROCESSING_OWNERSHIP_LOCK_KEY,
) as ownership_outcome:
    match ownership_outcome:
        case OwnershipOutcome.ACQUIRED:
            start_dedicated_queue_runner()
        case OwnershipOutcome.SHUTDOWN_REQUESTED:
            pass
        case _:
            assert_never(ownership_outcome)
