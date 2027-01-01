"""Persistence shared by the durable queue backends."""

from cosmosforge.core.report import execution_error
from cosmosforge.server import store


def enqueue(cursor, table, param, encode, run_id, owner, kind, entries):
    first = ", ".join([param] * 5)
    cursor.executemany(f"""INSERT INTO {table}
        (run_id, task_id, owner, kind, settings, state, ordinal)
        VALUES ({first}, 'queued', {param})""",
        [(run_id, task_id, owner, kind, encode(settings), ordinal)
         for ordinal, (task_id, settings) in enumerate(entries)])


def persist(run_id, ordinal, report, error):
    relative = None if report is None else store.save_task_report(run_id, ordinal, report)
    return relative, execution_error(report) if error is None else error


def cancellation(db, table, param, run_id, owner, *, postgres):
    rows = db.execute(f"SELECT state FROM {table} WHERE run_id={param} AND owner={param}"
                      + (" FOR UPDATE" if postgres else ""), (run_id, owner)).fetchall()
    if not rows:
        raise KeyError(run_id)
    queued = sum(row["state"] == "queued" for row in rows)
    running = sum(row["state"] == "running" for row in rows)
    if running and not postgres:
        raise RuntimeError("running cancellation requires PostgreSQL")
    return queued, running
