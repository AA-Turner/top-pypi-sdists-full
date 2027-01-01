"""Read compact run state aggregates in one queue query."""

from cosmosforge.server.queue.reads import queue
from cosmosforge.server.queue.reads.snapshots import run_state


def states():
    with queue() as (db, postgres, table, _, k8s):
        cancelling = "SUM(CASE WHEN cancel_requested THEN 1 ELSE 0 END)" if postgres else "0"
        rows = db.execute(f"""SELECT run_id, COUNT(*) AS total,
            SUM(CASE WHEN state='queued' THEN 1 ELSE 0 END) AS queued,
            SUM(CASE WHEN state='running' THEN 1 ELSE 0 END) AS running,
            SUM(CASE WHEN state='done' THEN 1 ELSE 0 END) AS completed,
            SUM(CASE WHEN state='error' THEN 1 ELSE 0 END) AS error,
            SUM(CASE WHEN state='cancelled' THEN 1 ELSE 0 END) AS cancelled,
            SUM(CASE WHEN state='done' AND passed THEN 1 ELSE 0 END) AS passed_count,
            SUM(CASE WHEN {k8s} THEN 1 ELSE 0 END) AS remote, {cancelling} AS cancelling
            FROM {table} GROUP BY run_id""").fetchall()
    out = {}
    for row in rows:
        state = dict(row)
        run_id = state.pop("run_id")
        remote, passed, cancelling = (state.pop(key) for key in ("remote", "passed_count", "cancelling"))
        terminal = not state["queued"] and not state["running"]
        state.update(
            backend="k8s" if remote == state["total"] else "mixed" if remote else "docker",
            state=run_state(state, terminal, cancelling),
            passed=(not state["cancelled"] and not state["error"] and passed == state["completed"])
            if terminal else None,
        )
        out[run_id] = state
    return out


def workload(start, end):
    """Read live jobs, recent failures, and completed runs in one snapshot."""
    with queue() as (db, postgres, table, param, k8s):
        lower, upper = (start, end) if postgres else (start.timestamp(), end.timestamp())
        cancelling = "cancel_requested" if postgres else "false"
        return list(db.execute(f"""WITH recent AS (
            SELECT * FROM {table}
            WHERE state IN ('done', 'error') AND finished_at > {param} AND finished_at <= {param}
        ), candidates AS (
            SELECT DISTINCT run_id, owner, kind FROM recent WHERE state = 'done'
        )
            SELECT run_id, owner, kind, {k8s} AS k8s, state,
            COUNT(*) AS n, MAX(finished_at) AS finished_at,
            SUM(CASE WHEN {cancelling} THEN 1 ELSE 0 END) AS cancelling
            FROM {table}
            WHERE state IN ('queued', 'running')
            GROUP BY 1, 2, 3, 4, 5
            UNION ALL
            SELECT run_id, owner, kind, {k8s}, state, COUNT(*), MAX(finished_at), 0
            FROM recent WHERE state = 'error'
            GROUP BY 1, 2, 3, 4, 5
            UNION ALL
            SELECT run_id, owner, kind, false, 'done', 1, NULL, 0
            FROM candidates AS candidate
            WHERE NOT EXISTS (
                SELECT 1 FROM {table} AS job WHERE job.run_id = candidate.run_id
                    AND (job.state <> 'done' OR job.finished_at IS NULL OR job.finished_at > {param})
            )""", (lower, upper, upper)))
