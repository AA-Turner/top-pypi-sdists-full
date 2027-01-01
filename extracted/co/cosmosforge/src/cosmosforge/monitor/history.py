"""Compact facts and trend projections in the monitor's own SQLite database."""

import json
import sqlite3
import time
from contextlib import closing
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

from . import artifacts, source
from .error_details import error_origin, queue_error_category
from .usage.pricing import PRICE_VERSION, cost
from .usage.supplier import SCHEMA as SUPPLIER_SCHEMA

DAY = 86400
HISTORY_DAYS = 90
HISTORY_SECONDS = HISTORY_DAYS * DAY
RETENTION_SECONDS = HISTORY_SECONDS + DAY


def extend_backfill(db, now, reset):
    # The old cursor can predate rows pruned by the 15-day retention policy.
    # Resume from the old window once, preserving newer in-progress cursors.
    if db.execute("PRAGMA user_version").fetchone()[0] == 0:
        db.execute(reset + " AND stamp < ? AND (SELECT user_version FROM pragma_user_version) = 0",
                   (now - 14 * DAY, now - 14 * DAY))
        db.execute("PRAGMA user_version = 1")


def completed_page(dsn, cursor, now, *, backwards, limit, results=False):
    """Read a page, replaying the last two minutes only at a forward time boundary."""
    cutoff = now - 20
    if backwards:
        # The results index reads an extra minute on its last backfill page.
        overlap = 60 if results else 0
        cutoff = now - (HISTORY_SECONDS + 120 + overlap)
        if cursor[0] <= cutoff + overlap:
            return None
    stamp, run, job = cursor
    # Catch late commits without replaying the first page forever.
    if not backwards and not run:
        stamp -= 120
    lower = datetime.fromtimestamp(stamp, timezone.utc), run, job
    rows = source.completed(dsn, lower, datetime.fromtimestamp(cutoff, timezone.utc),
                            backwards=backwards, limit=limit, **({"results": True} if results else {}))
    return cutoff, rows


class History:
    def __init__(self, path: Path):
        self.db = sqlite3.connect(path, timeout=3)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS collection (
                name TEXT PRIMARY KEY, stamp REAL NOT NULL, run TEXT, task TEXT
            );
            CREATE TABLE IF NOT EXISTS facts (
                id TEXT PRIMARY KEY, stamp REAL NOT NULL, workload TEXT NOT NULL,
                kind TEXT NOT NULL, outcome TEXT, error TEXT, input INTEGER,
                cached INTEGER, output INTEGER, cost REAL, run_id TEXT, task_id TEXT,
                owner TEXT, backend TEXT, model TEXT, harness TEXT, error_origin TEXT
            );
            CREATE TABLE IF NOT EXISTS queue_samples (
                stamp REAL PRIMARY KEY, counts TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS host_samples (
                stamp REAL PRIMARY KEY, cpu REAL, memory REAL,
                root_free INTEGER, root_total INTEGER, data_free INTEGER, data_total INTEGER,
                maintenance INTEGER NOT NULL DEFAULT 0
            );
            CREATE INDEX IF NOT EXISTS facts_stamp ON facts(stamp);
        """)
        self.db.executescript(SUPPLIER_SCHEMA)
        columns = {row[1] for row in self.db.execute("PRAGMA table_info(facts)")}
        if "error_origin" not in columns:
            self.db.execute("ALTER TABLE facts ADD COLUMN error_origin TEXT")
        uncategorized = self.db.execute(
            "SELECT id,error FROM facts WHERE kind='job' AND error IS NOT NULL AND error_origin IS NULL"
        ).fetchall()
        with self.db:
            self.db.executemany("UPDATE facts SET error_origin=? WHERE id=?",
                                [(error_origin(row["error"]), row["id"]) for row in uncategorized])

    def cursor(self, name):
        row = self.db.execute("SELECT stamp,run,task FROM collection WHERE name=?", (name,)).fetchone()
        return tuple(row) if row else None

    def save_cursor(self, name, value):
        self.db.execute("INSERT OR REPLACE INTO collection VALUES (?,?,?,?)", (name, *value))

    def initialize(self, now):
        with self.db:
            extend_backfill(self.db, now.timestamp(),
                            "UPDATE collection SET stamp=?,run='',task='' WHERE name='backfill'")
            if not self.cursor("tail"):
                boundary = now.timestamp() - 3600
                for name in ("tail", "backfill"):
                    self.db.execute("INSERT OR IGNORE INTO collection VALUES (?,?,?,?)",
                                    (name, boundary, "", ""))

    def collect(self, dsn, root, now, *, backwards=False):
        self.initialize(now)
        name = "backfill" if backwards else "tail"
        limit = 650 if backwards else 350
        page = completed_page(dsn, self.cursor(name), now.timestamp(), backwards=backwards, limit=limit)
        if page is None:
            return False
        cutoff, rows = page
        facts = []
        deadline = time.monotonic() + (2.5 if backwards else 3)
        last = None
        for row in rows:
            last = (row["finished_at"].timestamp(), row["run_id"], row["task_id"])
            identity = json.dumps(["job", row["run_id"], row["task_id"]])
            known = self.db.execute("SELECT stamp FROM facts WHERE id=?", (identity,)).fetchone()
            if not known or known["stamp"] < last[0]:
                facts.extend(self.job_facts(root, row, identity))
            if time.monotonic() >= deadline:
                break
        if last and (len(rows) == limit or time.monotonic() >= deadline):
            # A full replay page may end before the previous time boundary.
            # Keep its row key so the next poll can paginate past it instead
            # of replaying the same first page forever.
            next_cursor = last
        else:
            next_cursor = (cutoff, "", "")
        with self.db:
            self.db.executemany("""
                INSERT INTO facts VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(id) DO UPDATE SET
                    stamp=excluded.stamp, workload=excluded.workload, kind=excluded.kind,
                    outcome=excluded.outcome, error=excluded.error, input=excluded.input,
                    cached=excluded.cached, output=excluded.output, cost=excluded.cost,
                    run_id=excluded.run_id, task_id=excluded.task_id, owner=excluded.owner,
                    backend=excluded.backend, model=excluded.model, harness=excluded.harness,
                    error_origin=excluded.error_origin
                WHERE excluded.stamp >= facts.stamp
            """, facts)
            self.save_cursor(name, next_cursor)
        return bool(rows)

    def prune(self, now):
        with self.db:
            self.db.execute("DELETE FROM facts WHERE stamp < ?", (now - RETENTION_SECONDS,))

    @staticmethod
    def record_queue_sample(path, rows, stamp):
        counts = {}
        for row in rows:
            pair = counts.setdefault(row["owner"], {}).setdefault(row["workload"], [0, 0])
            pair[int(row["state"] == "running")] += row["count"]
        with closing(sqlite3.connect(path, timeout=3)) as db, db:
            db.execute("DELETE FROM queue_samples WHERE stamp < ?", (stamp - RETENTION_SECONDS,))
            db.execute("INSERT OR REPLACE INTO queue_samples VALUES (?,?)", (stamp, json.dumps(counts)))

    @staticmethod
    def record_host_sample(path, sample, stamp=None):
        stamp = time.time() if stamp is None else stamp
        disks = sample.get("disks") or {}
        root = disks.get("/") or {}
        data = disks.get("/data") or {}
        memory = (sample.get("memory") or {}).get("used_percent")
        with closing(sqlite3.connect(path, timeout=3)) as db, db:
            db.execute("DELETE FROM host_samples WHERE stamp < ?", (stamp - RETENTION_SECONDS,))
            db.execute("""INSERT OR REPLACE INTO host_samples
                (stamp, cpu, memory, root_free, root_total, data_free, data_total)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (stamp, sample.get("cpu_percent"), memory, root.get("available_bytes"),
                 root.get("total_bytes"), data.get("available_bytes"), data.get("total_bytes")))

    @staticmethod
    def job_facts(root, row, identity):
        stamp = row["finished_at"].timestamp()
        error = queue_error_category(root, row) if row["state"] == "error" else None
        dim = artifacts.dimensions(row)
        outcome = row["state"]
        if outcome == "done" and row["passed"] is not None:
            outcome = "passed" if row["passed"] else "not_passed"
        yield (identity, stamp, dim["workload"], "job", outcome, error,
               None, None, None, None, *History.labels(dim), error_origin(error))
        for trial in artifacts.trials(root, row):
            yield (f"trial:{trial['id']}", trial["finished_at"], trial["workload"],
                   trial["kind"], None, trial["error"], trial["input_tokens"],
                   trial["cached_input_tokens"], trial["output_tokens"], cost(trial),
                   *History.labels(trial), None)

    @staticmethod
    def labels(dim):
        return tuple(dim[field] for field in ("run_id", "task_id", "owner", "backend", "model", "harness"))

    def status(self):
        tail, backfill = self.cursor("tail"), self.cursor("backfill")
        return {"processed_through": tail[0] if tail else None,
                "coverage_start": backfill[0] if backfill else None,
                "price_version": PRICE_VERSION}


ERROR_FIELDS = """
    SELECT stamp, run_id, task_id, owner, workload, backend, model, error, error_origin,
           CASE WHEN json_valid(id) THEN json_extract(id, '$[2]') END AS job
    FROM facts
"""
RECENT = ERROR_FIELDS + " WHERE stamp >= ? AND stamp < ? AND kind = 'job' AND error IS NOT NULL"
ORDER = " ORDER BY stamp DESC, id DESC LIMIT 50"


def matching_errors(path, since, until, workload=None, origin=None, category=None, owner=None):
    """Apply the entire drilldown scope before taking the newest 50 jobs."""
    query, params = RECENT, [since, until]
    for column, value in (("owner", owner), ("workload", workload), ("error_origin", origin), ("error", category)):
        if value:
            query += f" AND {column} = ?"
            params.append(value)
    with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True, timeout=2)) as db:
        db.row_factory = sqlite3.Row
        return [dict(row) for row in db.execute(query + ORDER, params)]


def account_errors(path, since, until, owner, workload=None, origin=None, category=None, search=None, offset=0):
    """Keep category counts and the requested page in the same read transaction."""
    where = " WHERE stamp >= ? AND stamp < ? AND kind='job' AND error IS NOT NULL AND owner = ?"
    params = [since, until, owner]
    for column, value in (("workload", workload), ("error_origin", origin)):
        if value:
            where += f" AND {column} = ?"
            params.append(value)
    if search:
        where += " AND (instr(lower(run_id),lower(?)) OR instr(lower(task_id),lower(?)))"
        params.extend([search, search])
    with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True, timeout=2)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        categories = [dict(row) for row in db.execute(
            "SELECT error, count(*) AS count, count(DISTINCT run_id) AS runs, max(stamp) AS latest "
            "FROM facts" + where + " GROUP BY error ORDER BY count DESC, error", params)]
        if category:
            where += " AND error = ?"
            params.append(category)
        stats = dict(db.execute(
            "SELECT count(*) AS count, count(DISTINCT run_id) AS runs, max(stamp) AS latest FROM facts"
            + where, params).fetchone())
        rows = [dict(row) for row in db.execute(
            ERROR_FIELDS + where +
            " ORDER BY stamp DESC, id DESC LIMIT 25 OFFSET ?", (*params, offset))]
    return {**stats, "categories": categories, "rows": rows,
            "next": offset + 25 if stats["count"] > offset + 25 else None}


def queue_series(db, lower, now, step, owner):
    """Aggregate simultaneous counts before taking peaks. Imported totals have no breakdown."""
    bins = {}
    for stamp, raw in db.execute(
        "SELECT stamp, counts FROM queue_samples WHERE stamp >= ? AND stamp < ? ORDER BY stamp",
        (lower, now),
    ):
        counts = json.loads(raw)
        bucket = lower + int((stamp - lower) // step) * step
        if isinstance(counts, list):
            if owner:
                continue
            scopes = {"all": counts}
        else:
            scopes = {key: [0, 0] for key in ("review", "rollout", "tbs-analyze", "trace-audit")}
            for group in ([counts.get(owner, {})] if owner else counts.values()):
                for workload, pair in group.items():
                    scopes.setdefault(workload, [0, 0])[0] += pair[0]
                    scopes[workload][1] += pair[1]
            scopes["all"] = [sum(values) for values in zip(*scopes.values())]
        for scope, (pending, running) in scopes.items():
            row = bins.setdefault((bucket, scope), dict(bucket=bucket, scope=scope,
                                                         pending_peak=0, running_peak=0, samples=0))
            row.update(pending=pending, running=running, samples=row["samples"] + 1,
                       pending_peak=max(pending, row["pending_peak"]),
                       running_peak=max(running, row["running_peak"]))
    return list(bins.values())


@lru_cache(maxsize=32)
def trends(path: Path, hours, now, owner=None):
    # Cache bounded window results by server-side collection epoch. The web process
    # opens only its local SQLite cache and never reads production PostgreSQL.
    lower = now - hours * 3600
    step = 300 if hours <= 6 else 3600 if hours <= 48 else 14400 if hours <= 168 else 28800
    host_step = 300 if hours <= 24 else 1800 if hours <= 72 else 3600 if hours <= 168 else 7200
    if hours > 14 * 24:
        step = DAY
        host_step = 6 * 3600 if hours <= 30 * 24 else 12 * 3600
    with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True, timeout=2)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        cursors = {row["name"]: row["stamp"] for row in db.execute("SELECT name, stamp FROM collection")}
        owners = [dict(row) for row in db.execute("""
            SELECT owner, workload, count(*) AS finished, count(error) AS errors,
                   sum(outcome='cancelled') AS cancelled, max(stamp) AS latest,
                   sum(error_origin='cosmosforge') AS platform,
                   count(DISTINCT CASE WHEN error_origin='user' THEN run_id END) AS user_runs
            FROM facts WHERE stamp >= ? AND stamp < ? AND kind='job'
            GROUP BY owner, workload ORDER BY owner, workload
        """, (lower, now))]
        user_errors = [dict(row) for row in db.execute("""
            SELECT owner, workload, error, count(*) AS count
            FROM facts WHERE stamp >= ? AND stamp < ? AND kind='job' AND error_origin='user'
            GROUP BY owner, workload, error
        """, (lower, now))]
        params = {"step": step, "lower": lower, "now": now, "owner": owner}
        rows = [dict(row) for row in db.execute("""
            WITH usage AS (
                SELECT stamp, workload, kind, model, outcome, error, input, cached, output, cost,
                       'cosmosforge' AS usage_source
                FROM facts WHERE stamp >= :lower AND stamp < :now AND (:owner IS NULL OR owner=:owner)
                    AND NOT (kind='rollout' AND backend IS 'imported' AND EXISTS (
                        SELECT 1 FROM supplier_imports WHERE supplier_imports.run_id=facts.run_id
                    ))
                UNION ALL
                SELECT stamp, 'rollout', 'rollout', model, NULL, NULL, input, cached, output, cost, 'supplier'
                FROM supplier_rollouts WHERE :owner IS NULL AND stamp >= :lower AND stamp < :now
            )
            SELECT ((CAST(stamp AS INTEGER) + 28800) / :step) * :step - 28800 AS bucket,
                   workload, kind, usage_source, count(*) AS count,
                   CASE WHEN kind IN ('rollout','rubrics','tbs-analyze','trace-audit')
                        THEN coalesce(nullif(trim(model), ''), 'Unknown') END AS model_name,
                   sum(input) FILTER (WHERE cached BETWEEN 0 AND input AND input > 0) AS cache_input,
                   sum(cached) FILTER (WHERE cached BETWEEN 0 AND input AND input > 0) AS cache_hits,
                   sum(outcome = 'passed') AS passed, sum(outcome IN ('passed','not_passed')) AS evaluated,
                   sum(outcome = 'cancelled') AS cancelled, count(error) AS errors,
                   sum(input) AS input, sum(cached) AS cached, sum(output) AS output,
                   sum(input IS NOT NULL AND output IS NOT NULL AND cached IS NOT NULL) AS observed,
                   sum(cost) AS cost, count(cost) AS priced
            FROM usage
            GROUP BY 1, 2, 3, 4, model_name ORDER BY 1, 2, 3, 4, model_name
        """, params)]
        errors = [dict(row) for row in db.execute("""
            SELECT workload, error, count(*) AS count
            FROM facts WHERE stamp >= :lower AND stamp < :now AND (:owner IS NULL OR owner=:owner) AND kind = 'job' AND error IS NOT NULL
            GROUP BY 1, 2 ORDER BY 3 DESC, 2 LIMIT 20
        """, params)]
        error_series = [dict(row) for row in db.execute("""
            SELECT ((CAST(stamp AS INTEGER) + 28800) / :step) * :step - 28800 AS bucket,
                   workload, error, count(*) AS count
            FROM facts WHERE stamp >= :lower AND stamp < :now AND (:owner IS NULL OR owner=:owner)
                AND kind = 'job' AND error IS NOT NULL
            GROUP BY 1, 2, 3 ORDER BY 1, 2, 3
        """, params)]
        error_origin_series = [dict(row) for row in db.execute("""
            SELECT ((CAST(stamp AS INTEGER) + 28800) / :step) * :step - 28800 AS bucket,
                   workload, error, error_origin, count(*) AS count
            FROM facts WHERE stamp >= :lower AND stamp < :now AND (:owner IS NULL OR owner=:owner)
                AND kind = 'job' AND error_origin IS NOT NULL
            GROUP BY 1, 2, 3, 4 ORDER BY 1, 2, 3, 4
        """, params)]
        host_series = [dict(row) for row in db.execute("""
            SELECT ((CAST(stamp AS INTEGER) + 28800) / :step) * :step - 28800 AS bucket,
                   avg(cpu) AS cpu, avg(memory) AS memory,
                   min(root_free) AS root_free, max(root_total) AS root_total,
                   min(data_free) AS data_free, max(data_total) AS data_total,
                   count(root_free) AS root_free_samples, count(data_free) AS data_free_samples,
                   count(cpu) AS cpu_samples, count(memory) AS memory_samples,
                   sum(maintenance) AS maintenance_samples
            FROM host_samples WHERE stamp >= :lower AND stamp < :now
            GROUP BY 1 ORDER BY 1
        """, {"step": host_step, "lower": lower, "now": now})]
        queue_step = 60 if hours <= 6 else host_step
        queue = queue_series(db, lower, now, queue_step, owner)
        recent_query = RECENT + (" AND owner = ?" if owner else "")
        bounds = (lower, now, owner) if owner else (lower, now)
        recent = [dict(row) for row in db.execute(recent_query + ORDER, bounds)]
        recent_by_origin = {
            origin: [dict(row) for row in db.execute(
                recent_query + " AND error_origin = ?" + ORDER, (*bounds, origin)
            )]
            for origin in ("user", "cosmosforge", "unresolved")
        }
    return {"owner": owner, "owners": owners, "user_errors": user_errors,
            "bucket_seconds": step, "since": lower, "until": now, "series": rows,
            "errors": errors, "error_series": error_series,
            "error_origin_series": error_origin_series, "host_series": host_series,
            "host_bucket_seconds": host_step,
            "queue_bucket_seconds": queue_step, "queue_series": queue,
            "recent_errors": recent,
            "recent_errors_by_origin": recent_by_origin,
            "coverage_start": cursors.get("backfill"),
            "processed_through": cursors.get("tail"), "price_version": PRICE_VERSION}
