"""SQL dialect for read-only queue queries used by server status and storage."""

import os
from contextlib import contextmanager

POSTGRES_K8S = "COALESCE((settings->>'k8s')::boolean, false)"
SQLITE_K8S = "COALESCE(json_extract(settings, '$.k8s'), 0)"


@contextmanager
def queue():
    postgres = bool(os.environ.get("COSMOSFORGE_DATABASE_URL"))
    if postgres:
        from cosmosforge.server.queue.postgres_queue import _connect

        table, param = "cf_jobs", "%s"
        k8s = POSTGRES_K8S
    else:
        from cosmosforge.server.queue.sqlite_queue import _connect

        table, param = "jobs", "?"
        k8s = SQLITE_K8S
    with _connect() as db:
        yield db, postgres, table, param, k8s


def counts(db, table):
    row = db.execute(f"""SELECT
        (SELECT count(*) FROM {table} WHERE state='queued') AS queued,
        (SELECT count(*) FROM {table} WHERE state='running') AS running""").fetchone()
    return row["queued"], row["running"]
