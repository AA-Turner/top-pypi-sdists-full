"""PostgreSQL queue initialization and import from the single-host queue."""

import json
import sqlite3
from datetime import datetime, timezone

from psycopg.types.json import Jsonb

from cosmosforge import config
from cosmosforge.server.queue.postgres_connections import connect as _connect

_SCHEMA_LOCK = 0x434F534D4F53
DEFAULT_WORKER_GENERATION = "default"


def initialize() -> None:
    with _connect() as db:
        db.execute("SELECT pg_advisory_xact_lock(%s)", (_SCHEMA_LOCK,))
        db.execute("""CREATE TABLE IF NOT EXISTS cf_jobs (
            run_id TEXT NOT NULL, task_id TEXT NOT NULL, owner TEXT NOT NULL,
            kind TEXT NOT NULL, settings JSONB NOT NULL, state TEXT NOT NULL,
            ordinal INTEGER NOT NULL, submitted_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            claimed_at TIMESTAMPTZ, finished_at TIMESTAMPTZ,
            attempt_id UUID, lease_expires_at TIMESTAMPTZ,
            worker_pid INTEGER, worker_tid INTEGER, worker_host TEXT,
            runner_pid INTEGER,
            report_path TEXT, error TEXT, passed BOOLEAN,
            retries INTEGER NOT NULL DEFAULT 0,
            cancel_requested BOOLEAN NOT NULL DEFAULT false,
            PRIMARY KEY (run_id, task_id))""")
        db.execute("""CREATE INDEX IF NOT EXISTS cf_jobs_dispatch
            ON cf_jobs (state, owner, submitted_at, ordinal)""")
        for column in ("worker_tid INTEGER", "runner_pid INTEGER", "restart_requested BOOLEAN NOT NULL DEFAULT false"):
            db.execute(f"ALTER TABLE cf_jobs ADD COLUMN IF NOT EXISTS {column}")
        db.execute("""CREATE TABLE IF NOT EXISTS cf_providers (name text PRIMARY KEY, policy jsonb NOT NULL)""")
        db.execute("""INSERT INTO cf_providers VALUES ('bingxing','{}'), ('deepseek','{}') ON CONFLICT DO NOTHING""")
        db.execute("""CREATE TABLE IF NOT EXISTS cf_capacity (
            id INTEGER PRIMARY KEY CHECK (id = 1), active INTEGER NOT NULL)""")
        db.execute("INSERT INTO cf_capacity VALUES (1, 0) ON CONFLICT DO NOTHING")
        db.execute("""CREATE TABLE IF NOT EXISTS cf_user_capacity (
            owner TEXT PRIMARY KEY, active INTEGER NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS cf_docker_dispatch (
            worker_host TEXT PRIMARY KEY, next_claim_at TIMESTAMPTZ NOT NULL)""")
        for table, column, initial in (("cf_scheduler", "last_owner", ""),
                                       ("cf_worker_dispatch", "generation", DEFAULT_WORKER_GENERATION)):
            db.execute(f"""CREATE TABLE IF NOT EXISTS {table} (
                id INTEGER PRIMARY KEY CHECK (id = 1), {column} TEXT NOT NULL)""")
            db.execute(f"INSERT INTO {table} VALUES (1, %s) ON CONFLICT DO NOTHING", (initial,))


def migrate_sqlite() -> int:
    """Import completed and queued jobs from the original single-host database."""
    from cosmosforge.server.queue.sqlite_queue import write_inline_report

    source = config.SERVER_ROOT / "queue.sqlite3"
    if not source.is_file():
        return 0
    with sqlite3.connect(source) as old:
        old.row_factory = sqlite3.Row
        rows = [dict(row) for row in old.execute("SELECT * FROM jobs ORDER BY rowid")]
    if any(row["state"] == "running" for row in rows):
        raise RuntimeError("SQLite has running jobs; wait for them before PostgreSQL migration")
    for row in rows:
        if row.get("report") and not row.get("report_path"):
            row["report_path"] = write_inline_report(row)
    with _connect() as db:
        existing = db.execute("SELECT COUNT(*) AS n FROM cf_jobs").fetchone()["n"]
        if existing:
            return 0
        owners = sorted({row["owner"] for row in rows})
        with db.cursor() as cursor:
            cursor.executemany("""INSERT INTO cf_user_capacity (owner, active)
                VALUES (%s, 0) ON CONFLICT DO NOTHING""", [(owner,) for owner in owners])
            cursor.executemany("""INSERT INTO cf_jobs
                (run_id, task_id, owner, kind, settings, state, ordinal,
                 claimed_at, finished_at, report_path, error, passed)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT DO NOTHING""", [
                (row["run_id"], row["task_id"], row["owner"], row["kind"],
                 Jsonb(json.loads(row["settings"])), row["state"], row["ordinal"],
                 datetime.fromtimestamp(row["claimed_at"], timezone.utc)
                 if row["claimed_at"] else None,
                 datetime.fromtimestamp(row["finished_at"], timezone.utc)
                 if row["finished_at"] else None,
                 row.get("report_path"), row["error"],
                 bool(row["passed"]) if row["passed"] is not None else None)
                for row in rows])
    return len(rows)
