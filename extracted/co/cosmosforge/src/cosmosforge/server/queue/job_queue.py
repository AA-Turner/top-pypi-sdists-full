"""Select the configured durable queue backend at service startup."""

import os

if os.environ.get("COSMOSFORGE_DATABASE_URL"):
    from psycopg import OperationalError
    from psycopg_pool import PoolTimeout

    connection_errors = (OperationalError, PoolTimeout)

    from cosmosforge.server.queue.postgres_queue import (  # noqa: F401
        attach_runner, cancel_run, cancellation_requested, catalog_snapshots, claim, counts, defer_capacity, worker_status,
        expired_count, finish, heartbeat, initialize,
        migrate_reports, migrate_sqlite, poll_cancellation, reconcile_expired, recover, snapshot,
        prepare_submission, submit, submit_prepared, try_claim,
    )
else:
    connection_errors = ()

    from cosmosforge.server.queue.sqlite_queue import (  # noqa: F401
        _connect, cancel_run, catalog_snapshots, claim, counts, finish, migrate_reports, recover,
        prepare_submission, snapshot, submit, submit_prepared,
    )

    try_claim = claim

    def initialize() -> None:
        """SQLite initializes on first connection."""

    def heartbeat(run_id: str, task_id: str, attempt_id: str) -> bool:
        return True

    def attach_runner(run_id: str, task_id: str, attempt_id: str, pid: int) -> bool:
        return True

    def cancellation_requested(run_id: str, task_id: str, attempt_id: str) -> bool:
        return False

    poll_cancellation = cancellation_requested

    def expired_count() -> int:
        return 0

    migrate_sqlite = reconcile_expired = expired_count
    worker_status = initialize
