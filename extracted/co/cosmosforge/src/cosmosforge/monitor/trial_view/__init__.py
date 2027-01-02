"""Resolve Harbor trials from authenticated monitor requests."""

from itertools import islice

from fastapi import HTTPException

from cosmosforge.core.internal_analysis import ANALYSES, summaries
from .. import artifacts, source
from .trace import evidence, page

PAGE_SIZE = 50


def jobs(dsn, run_id, *, job=None, after=""):
    import psycopg

    try:
        with source.queue(dsn) as db:
            if job is not None:
                return db.execute(
                    f"""SELECT {source.COLUMNS}, attempt_id, report_path, left(error, 8192) AS error
                        FROM cf_jobs WHERE run_id=%s AND task_id=%s""",
                    (run_id, job),
                ).fetchall()
            return db.execute(
                f"""SELECT {source.COLUMNS} FROM cf_jobs
                    WHERE run_id=%s AND task_id>%s ORDER BY task_id LIMIT %s""",
                (run_id, after, PAGE_SIZE + 1),
            ).fetchall()
    except psycopg.Error:
        raise HTTPException(503, "Run records unavailable") from None


def describe_job(row):
    return {**artifacts.dimensions(row), "job": row["task_id"], "state": row["state"],
            "index": row["trial_index"], "total": row["trial_total"]}


def run_jobs(dsn, run_id, after, root=None):
    rows = jobs(dsn, run_id, after=after)
    items = [describe_job(row) for row in rows[:PAGE_SIZE]]
    extra = {}
    if root is not None and rows and not after and rows[0].get("workload") in ANALYSES:
        scope = root / run_id
        if scope.resolve() == scope and scope.parent == root:
            with source.queue(dsn) as db:
                records = db.execute("""SELECT report_path, settings->'checks' AS checks
                    FROM cf_jobs WHERE run_id=%s ORDER BY task_id""", (run_id,)).fetchall()
            if records:
                reports = [artifacts.read_json(scope / row["report_path"], scope, 2 * 1024 * 1024)
                           for row in records if row["report_path"]]
                extra = summaries(records[0]["checks"], reports, len(records))
    return {**extra, "jobs": items, "next": items[-1]["job"] if len(rows) > PAGE_SIZE else None}


def trial_directories(root, row):
    task = artifacts.task_root(root, row)
    # Include both the ACK and local Harbor layouts, including retries.
    for result in artifacts.trial_paths(root, row):
        directory = result.parent
        try:
            if directory.is_relative_to(task) and directory.resolve() == directory:
                yield directory.relative_to(task).as_posix(), directory
        except (OSError, RuntimeError):
            continue


def trial_summary(key, directory, row):
    result = artifacts.read_json(directory / "result.json", directory, max_bytes=2 * 1024 * 1024)
    config = result.get("config") or artifacts.read_json(directory / "config.json", directory)
    if not result.get("trial_name") and not config.get("trial_name"):
        return None
    agent = config.get("agent") or {}
    stage = ("rollout" if row["kind"] == "rollout" else
             artifacts.review_stage(key.split("/")))
    return {
        "id": key, "name": result.get("trial_name") or config["trial_name"],
        "stage": stage, "harness": agent.get("name"), "model": agent.get("model_name"),
        "status": ("error" if result.get("exception_info") else "finished" if result.get("finished_at")
                   else "running" if row["state"] == "running" and key.split("/")[0] == row["attempt_id"]
                   else "incomplete"),
        "started": result.get("started_at"), "finished": result.get("finished_at"),
        "rewards": (result.get("verifier_result") or {}).get("rewards"),
    }


def job_trials(dsn, root, run_id, job, trial, offset):
    rows = jobs(dsn, run_id, job=job)
    if not rows:
        raise HTTPException(404, "Queue job not found")
    row = rows[0]
    scope = artifacts.task_root(root, row)
    if scope.resolve() != scope or not scope.is_relative_to(root):
        raise HTTPException(404, "Trial artifacts unavailable")
    paths = trial_directories(root, row)
    if trial is not None:
        for key, directory in paths:
            if key == trial:
                summary = trial_summary(key, directory, row)
                if not summary:
                    break
                return {"trial": summary, **evidence(directory, directory),
                        "trace": page(directory, directory, offset)}
        raise HTTPException(404, "Trial artifacts unavailable")
    items = [item for key, directory in paths if
             (item := trial_summary(key, directory, row))]
    chunk = list(islice(items, offset, offset + PAGE_SIZE + 1))
    extra = {}
    if row.get("report_path"):
        report = artifacts.read_json(root / run_id / row["report_path"], root / run_id, 2 * 1024 * 1024)
        for check in report.get("checks", []):
            for spec in ANALYSES.values():
                if analysis := (check.get("harbor_report") or {}).get(spec.report_key):
                    extra[spec.report_key] = analysis
    return {**extra, "job": describe_job(row), "trials": chunk[:PAGE_SIZE], "error": row["error"],
            "next": offset + PAGE_SIZE if len(chunk) > PAGE_SIZE else None}
