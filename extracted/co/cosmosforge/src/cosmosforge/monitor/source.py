"""Bounded reads of queue state and host resources."""

import json
import subprocess
import time
from contextlib import contextmanager

from cosmosforge.core.internal_analysis import EVIDENCE_CHECKS

ACTIVE_LIMIT = 150
HISTORY_LIMIT = 250
TERMINAL = "state IN ('done', 'error', 'cancelled')"
WORKLOADS = ("review", "rollout", *EVIDENCE_CHECKS)
WORKLOAD = "CASE WHEN kind = 'rollout' THEN 'rollout' " + " ".join(
    f"WHEN settings->'checks' ? '{name}' THEN '{name}'" for name in reversed(EVIDENCE_CHECKS)
) + " ELSE 'review' END"
COLUMNS = f"""
    run_id, task_id, owner, kind, state, {WORKLOAD} AS workload,
    settings->>'backend' AS backend, settings->>'k8s' AS k8s,
    settings->>'model' AS model, settings->>'harness' AS harness,
    settings->>'rollout_task_id' AS rollout_task_id,
    settings->>'trial_index' AS trial_index,
    COALESCE(settings->>'trial_total', settings->>'n') AS trial_total
"""


@contextmanager
def queue(dsn):
    import psycopg
    from psycopg.rows import dict_row

    with psycopg.connect(
        dsn, connect_timeout=2, row_factory=dict_row, autocommit=True,
        application_name="cosmosforge-monitor",
        options="-c default_transaction_read_only=on -c statement_timeout=750 "
                "-c lock_timeout=200 -c max_parallel_workers_per_gather=0",
    ) as db:
        yield db


def providers(dsn):
    from cosmosforge.server.queue.admission.providers import status

    with queue(dsn) as db:
        return status(db)


def backend(row):
    return row["backend"] or ("k8s" if row["k8s"] == "true" else "docker")


def active(dsn):
    with queue(dsn) as db:
        counts = db.execute("""
            SELECT state, settings->>'backend' AS backend, settings->>'k8s' AS k8s,
                   count(*) AS total, min(submitted_at) AS oldest
            FROM cf_jobs WHERE state IN ('queued', 'running') GROUP BY 1, 2, 3
        """).fetchall()
        rows = db.execute(f"""
            SELECT {COLUMNS}, attempt_id, claimed_at, submitted_at, cancel_requested
            FROM cf_jobs WHERE state = 'running'
            ORDER BY claimed_at NULLS LAST, run_id, task_id LIMIT %s
        """, (ACTIVE_LIMIT,)).fetchall()
        queued_age = db.execute("""
            SELECT CASE
                     WHEN submitted_at >= now() - interval '15 minutes' THEN 'under_15m'
                     WHEN submitted_at >= now() - interval '1 hour' THEN '15m_1h'
                     WHEN submitted_at >= now() - interval '2 hours' THEN '1h_2h'
                     WHEN submitted_at >= now() - interval '3 hours' THEN '2h_3h'
                     WHEN submitted_at >= now() - interval '4 hours' THEN '3h_4h'
                     WHEN submitted_at >= now() - interval '5 hours' THEN '4h_5h'
                     WHEN submitted_at >= now() - interval '6 hours' THEN '5h_6h'
                     ELSE 'over_6h'
                   END AS bucket, count(*) AS total
            FROM cf_jobs WHERE state = 'queued' GROUP BY 1
        """).fetchall()
        trial_counts = db.execute(f"""
            SELECT owner,
                   {WORKLOAD} AS workload,
                   state, count(*) AS total
            FROM cf_jobs WHERE state IN ('queued', 'running')
            GROUP BY owner, 2, state ORDER BY owner, workload, state
        """).fetchall()
        active_runs = db.execute(f"""
            SELECT owner, run_id, {WORKLOAD} AS workload,
                   count(*) FILTER (WHERE state='running') AS running,
                   count(*) FILTER (WHERE state='queued') AS queued,
                   min(submitted_at) FILTER (WHERE state='queued') AS waiting_since,
                   min(claimed_at) FILTER (WHERE state='running') AS running_since
            FROM cf_jobs WHERE state IN ('queued','running')
            GROUP BY 1, 2, 3 ORDER BY waiting_since NULLS LAST, running_since, run_id LIMIT 1001
        """).fetchall()
        runtime_distribution = db.execute(f"""
            SELECT {WORKLOAD} AS workload,
                   CASE
                     WHEN now() - claimed_at < interval '15 minutes' THEN 'under_15m'
                     WHEN now() - claimed_at < interval '30 minutes' THEN '15m_30m'
                     WHEN now() - claimed_at < interval '1 hour' THEN '30m_1h'
                     WHEN now() - claimed_at < interval '2 hours' THEN '1h_2h'
                     WHEN now() - claimed_at < interval '4 hours' THEN '2h_4h'
                     WHEN now() - claimed_at < interval '8 hours' THEN '4h_8h'
                     ELSE 'over_8h'
                   END AS bucket, count(*) AS total
            FROM cf_jobs WHERE state = 'running' AND claimed_at IS NOT NULL
            GROUP BY 1, 2 ORDER BY 1, 2
        """).fetchall()
    return counts, rows, queued_age, trial_counts, runtime_distribution, active_runs


def completed(dsn, cursor, cutoff, *, backwards=False, limit=HISTORY_LIMIT, results=False):
    operator, direction = ("<", "DESC") if backwards else (">", "ASC")
    boundary = ">=" if backwards else "<="
    extra = ", claimed_at, settings->'checks' ? 'rubrics' AS has_rubrics" if results else ""
    with queue(dsn) as db:
        return db.execute(f"""
            SELECT {COLUMNS}, finished_at, passed, attempt_id, report_path{extra},
                   left(error, 8192) AS error
            FROM cf_jobs
            WHERE {TERMINAL} AND (finished_at, run_id, task_id) {operator} (%s, %s, %s)
                AND finished_at {boundary} %s
            ORDER BY finished_at {direction}, run_id {direction}, task_id {direction} LIMIT %s
        """, (*cursor, cutoff, limit)).fetchall()


def host():
    from cosmosforge.server.views.overview import _local_resources

    return _local_resources()


def singapore(ssh_config):
    result = subprocess.run(
        ["/usr/bin/ssh", "-F", str(ssh_config), "-T", "-o", "BatchMode=yes",
         "-o", "ConnectTimeout=5", "cf-upstream-sg",
         "/usr/bin/python3 /usr/local/sbin/cosmosforge-builder-maintenance status"],
        check=True, capture_output=True, text=True, timeout=12,
    )
    return json.loads(result.stdout)


def epoch(value):
    return value.timestamp() if value is not None else None


def sampled(value):
    return {"sampled_at": time.time(), "data": value}
