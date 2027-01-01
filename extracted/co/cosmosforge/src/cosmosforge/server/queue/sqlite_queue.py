"""SQLite-backed, task-level queue for the resident Harbor service."""

from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
from contextlib import contextmanager

from cosmosforge import config
from cosmosforge.core.providers.qwen import QWEN_MODEL
from cosmosforge.server import store
from cosmosforge.server.queue import limits, reads, writes
from cosmosforge.server.queue.reads import snapshots

_COUNTS_TOWARD_ROLLOUT_CAP = (
    f"kind='rollout' AND COALESCE(json_extract(settings, '$.model'), '')<>'{QWEN_MODEL}'"
)
_initialized: set[str] = set()
_init_lock = threading.Lock()


@contextmanager
def _connect():
    path = config.SERVER_ROOT / "queue.sqlite3"
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=30)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA busy_timeout=30000")
    with _init_lock:
        if str(path) not in _initialized:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("""CREATE TABLE IF NOT EXISTS jobs (
                run_id TEXT NOT NULL, task_id TEXT NOT NULL, owner TEXT NOT NULL,
                kind TEXT NOT NULL, settings TEXT NOT NULL, state TEXT NOT NULL,
                ordinal INTEGER NOT NULL, claimed_at REAL, finished_at REAL,
                worker_pid INTEGER, report TEXT, report_path TEXT,
                error TEXT, passed INTEGER,
                PRIMARY KEY (run_id, task_id))""")
            columns = {row[1] for row in db.execute("PRAGMA table_info(jobs)")}
            for name, dtype in (("passed", "INTEGER"), ("report_path", "TEXT")):
                if name not in columns:
                    db.execute(f"ALTER TABLE jobs ADD COLUMN {name} {dtype}")
            db.execute("CREATE INDEX IF NOT EXISTS jobs_dispatch ON jobs(state, owner, ordinal)")
            db.execute("""CREATE TABLE IF NOT EXISTS scheduler (
                id INTEGER PRIMARY KEY CHECK (id = 1), last_owner TEXT NOT NULL)""")
            db.execute("INSERT OR IGNORE INTO scheduler VALUES (1, '')")
            db.commit()
            _initialized.add(str(path))
    try:
        with db:
            yield db
    finally:
        db.close()


def prepare_submission(owner, task_ids, kind, settings):
    return [(task_id, limits.task_settings(settings, task_id)) for task_id in task_ids]


def submit_prepared(run_id, owner, kind, entries):
    with _connect() as db:
        writes.enqueue(db, "jobs", "?", json.dumps, run_id, owner, kind, entries)


def submit(run_id: str, owner: str, task_ids: list[str], kind: str, settings: dict) -> None:
    submit_prepared(run_id, owner, kind, prepare_submission(owner, task_ids, kind, settings))


def claim(global_limit: int | None = None, user_limit: int | None = None) -> dict | None:
    with _connect() as db:
        db.execute("BEGIN IMMEDIATE")
        policy = limits.policy(global_limit, user_limit)
        budgets = limits.pools(policy)
        usage = db.execute(f"""SELECT owner, {reads.SQLITE_K8S} AS k8s, COUNT(*) AS n,
            COUNT(*) FILTER (WHERE {_COUNTS_TOWARD_ROLLOUT_CAP}) AS rollout_n
            FROM jobs WHERE state='running' GROUP BY owner, k8s""").fetchall()
        rollout_free, rollout_by_owner = limits.rollout_slots(policy, usage)
        owners = [row["owner"] for row in db.execute(
            "SELECT DISTINCT owner FROM jobs WHERE state='queued' ORDER BY owner")]
        last = db.execute("SELECT last_owner FROM scheduler WHERE id=1").fetchone()[0]
        for owner, pools in limits.available_pools(policy, usage, owners, last, budgets):
            allow_rollout = rollout_free > 0 and rollout_by_owner[owner] < limits.rollout_budget(policy, owner)
            for k8s in pools:
                row = db.execute(f"""SELECT * FROM jobs WHERE state='queued' AND owner=?
                    AND COALESCE(json_extract(settings, '$.k8s'), 0)=?
                    AND (? OR NOT ({_COUNTS_TOWARD_ROLLOUT_CAP}))
                    AND (json_extract(settings, '$.concurrency') IS NULL OR
                         (SELECT COUNT(*) FROM jobs active
                          WHERE active.run_id=jobs.run_id AND active.state='running')
                         < json_extract(settings, '$.concurrency'))
                    ORDER BY rowid LIMIT 1""", (owner, k8s, allow_rollout)).fetchone()
                if row is None:
                    continue
                db.execute("""UPDATE jobs SET state='running', worker_pid=?, claimed_at=?
                    WHERE run_id=? AND task_id=?""",
                    (os.getpid(), time.time(), row["run_id"], row["task_id"]))
                db.execute("UPDATE scheduler SET last_owner=? WHERE id=1", (owner,))
                return dict(row) | {"state": "running"}
        return None


def finish(run_id: str, task_id: str, *, report: dict | None = None,
           error: str | None = None, attempt_id: str | None = None) -> None:
    with _connect() as db:
        row = db.execute("SELECT ordinal, state, worker_pid FROM jobs WHERE run_id=? AND task_id=?",
                         (run_id, task_id)).fetchone()
        if row is None:
            raise KeyError(f"job not found: {run_id}/{task_id}")
        if row["state"] != "running" or row["worker_pid"] != os.getpid():
            return
        report_path, error = writes.persist(run_id, row["ordinal"], report, error)
        db.execute("""UPDATE jobs SET state=?, report=NULL, report_path=?, error=?,
            passed=?, finished_at=?
            WHERE run_id=? AND task_id=? AND state='running' AND worker_pid=?""",
            ("error" if error else "done", report_path, error,
             int(bool(report.get("passed"))) if report is not None else None,
             time.time(), run_id, task_id, os.getpid()))


def cancel_run(run_id: str, owner: str) -> dict:
    with _connect() as db:
        db.execute("BEGIN IMMEDIATE")
        cancelled, _ = writes.cancellation(db, "jobs", "?", run_id, owner, postgres=False)
        db.execute("""UPDATE jobs SET state='cancelled', finished_at=?
            WHERE run_id=? AND owner=? AND state='queued'""",
            (time.time(), run_id, owner))
        return {"cancelled": cancelled, "stopping": 0}


def recover() -> None:
    """Never replay uncertain Harbor work after a process disappears."""
    with _connect() as db:
        rows = db.execute("SELECT DISTINCT worker_pid FROM jobs WHERE state='running'").fetchall()
        for row in rows:
            pid = row[0]
            if pid is not None:
                try:
                    os.kill(pid, 0)
                    continue
                except ProcessLookupError:
                    pass
            db.execute("""UPDATE jobs SET state='error', error=?, finished_at=?
                WHERE state='running' AND worker_pid IS ?""",
                ("worker exited before reporting; Harbor artifacts may need inspection",
                 time.time(), pid))


def write_inline_report(row):
    return store.save_task_report(row["run_id"], row["ordinal"], json.loads(row["report"]))


def migrate_reports() -> int:
    """Move reports written by the earlier queue implementation out of SQLite."""
    with _connect() as db:
        rows = db.execute("""SELECT run_id, task_id, ordinal, report FROM jobs
            WHERE report IS NOT NULL AND report_path IS NULL""").fetchall()
        for row in rows:
            relative = write_inline_report(row)
            db.execute("""UPDATE jobs SET report_path=?, report=NULL
                WHERE run_id=? AND task_id=? AND report_path IS NULL""",
                (relative, row["run_id"], row["task_id"]))
    return len(rows)


def snapshot(run_id: str, include_report: bool = True) -> dict | None:
    with _connect() as db:
        rows = db.execute("""SELECT task_id, state, error, passed, report, report_path
            FROM jobs WHERE run_id=? ORDER BY ordinal""", (run_id,)).fetchall()
    return snapshots.build(run_id, rows, include_report)


def catalog_snapshots(selected):
    with _connect() as db:
        rows = db.execute("""SELECT run_id, task_id, state, error, passed, report, report_path
            FROM jobs WHERE run_id IN (SELECT value FROM json_each(?))
            ORDER BY run_id, ordinal""", (json.dumps(list(selected)),)).fetchall()
    return snapshots.for_catalog(selected, rows)


def counts() -> tuple[int, int]:
    with _connect() as db:
        return reads.counts(db, "jobs")
