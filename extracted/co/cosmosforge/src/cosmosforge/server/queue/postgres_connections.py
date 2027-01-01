"""Bound concurrent queue connections within each service process."""

import os
import threading
import time

import psycopg
from contextlib import contextmanager

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

_pools = {}
_lock = threading.Lock()


def _after_fork():
    # Pool threads and libpq connections belong to the parent.
    global _pools, _lock
    _pools, _lock = {}, threading.Lock()


os.register_at_fork(after_in_child=_after_fork)


@contextmanager
def connect():
    dsn = os.environ["COSMOSFORGE_DATABASE_URL"]
    if os.environ.get("COSMOSFORGE_PG_SHORT_CONNECTIONS") == "1":
        # Trial subprocesses use the database only for retry reservations. Do not
        # retain one pool (and background threads) per long-running trial.
        deadline = time.monotonic() + 120
        while True:
            try:
                db = psycopg.connect(dsn, row_factory=dict_row, connect_timeout=10,
                                     application_name="cosmosforge-trial")
                break
            except psycopg.OperationalError:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(2)
        with db as connection:
            yield connection
        return
    size = int(os.environ.get("COSMOSFORGE_PG_POOL_SIZE", "8"))
    with _lock:
        pool = _pools.get((dsn, size))
        if pool is None:
            pool = ConnectionPool(dsn, kwargs={"row_factory": dict_row, "connect_timeout": 10,
                                              "application_name": "cosmosforge-queue"},
                                  min_size=0, max_size=size, max_idle=5, timeout=30, open=True)
            _pools[dsn, size] = pool
    with pool.connection() as db:
        yield db
