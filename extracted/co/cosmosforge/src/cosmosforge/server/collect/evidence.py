"""Find the current upload's latest evidence and enforce the quality gates."""

from collections import defaultdict
from functools import lru_cache

from cosmosforge.client.ladder import add_ladder_checks
from cosmosforge.server import store
from cosmosforge.server.storage import state
from cosmosforge.server.views import run_views


def candidates(owner, task_ids):
    """Read each relevant run record once, even for a whole folder."""
    found = defaultdict(list)
    for run_id, kind, members in store.owner_run_records(owner):
        relevant = members & task_ids
        if not relevant or kind not in {"eval", "review", "rollout"}:
            continue
        try:
            meta = store.load_run_meta(store.validate_name(run_id))
        except (FileNotFoundError, ValueError):
            continue
        if meta.get("user") != owner:
            continue
        if kind != "rollout" and meta.get("checks") and "rubrics" not in meta["checks"]:
            continue
        provenance = {record.get("task_id"): record.get("upload", {})
                      for record in meta.get("task_provenance", [])}
        for task_id in relevant:
            found[task_id].append((meta.get("started_at") or "", run_id,
                                   "rollout" if kind == "rollout" else "review", provenance.get(task_id, {})))
    for rows in found.values():
        rows.sort(reverse=True, key=lambda row: row[:2])
    return found


def latest(task_id, upload, rows, kind):
    version = upload.get("uploaded_at")
    if not version:
        state.fail("missing_task_version", "Reupload the task before running review and rollout")
    for started, run_id, run_kind, recorded in rows:
        if run_kind != kind:
            continue
        if recorded.get("uploaded_at"):
            if recorded["uploaded_at"] != version:
                continue
            if upload.get("content_hash") and recorded.get("content_hash") != upload["content_hash"]:
                state.fail("run_version_unknown", f"Cannot verify the upload version for {kind} {run_id}")
        elif started and started < version:
            continue
        else:
            state.fail("run_version_unknown", f"Cannot verify the upload version for {kind} {run_id}")
        return run_id
    state.fail("missing_evidence", f"No current-version {kind} for {task_id}")


def report_reader(owner, *, for_upload=False):
    def read(run_id):
        return run_views.get_run(owner, run_id, include_activity=False, enrich_report=for_upload)

    # Batch runs commonly supply evidence for several tasks in the same listing.
    return read if for_upload else lru_cache(maxsize=8)(read)


def report_for(read, task_id, run_id, kind):
    run = read(run_id)
    report = run.get("report")
    reports = report.get("tasks", [report]) if isinstance(report, dict) else report or []
    matches = [row for row in reports if row.get("task_id") == task_id]
    tasks = [row for row in run.get("tasks", []) if row.get("task_id") == task_id]
    complete = all(row.get("state") == "done" for row in tasks) if tasks else run.get("state") == "done"
    if len(matches) != 1 or not complete:
        state.fail(f"{kind}_incomplete", f"Latest {kind} {run_id} is incomplete for {task_id}")
    return run, matches[0], tasks


def review(read, task_id, run_id):
    run, report, tasks = report_for(read, task_id, run_id, "review")
    add_ladder_checks(report)
    rubric = next((check for check in report.get("checks", []) if check.get("name") == "rubrics"), {})
    if (rubric.get("ladder_check") or {}).get("passed") is not True:
        state.fail("ladder_not_passed", f"Latest Ladder Check {run_id} must be PASS")
    # Preserve the poll format while excluding results and provenance for other batch tasks.
    meta = {key: value for key, value in run["meta"].items() if key not in {"task_provenance", "task_backends"}}
    meta.update(task_id=task_id, task_ids=[task_id], state="done",
                task_provenance=[item for item in run["meta"].get("task_provenance", [])
                                 if item.get("task_id") == task_id])
    return {"state": "done", "passed": report.get("passed"), "total": 1, "completed": 1,
            "queued": 0, "running": 0, "error": 0, "cancelled": 0,
            "tasks": tasks, "report": report, "meta": meta}


def rollout(read, task_id, run_id):
    run, report, _ = report_for(read, task_id, run_id, "rollout")
    trials = report.get("trials") or []
    n = report.get("n")
    if (type(n) is not int or n < 1 or len(trials) != n
            or any(type(trial.get("index")) is not int or type(trial.get("reward")) not in (int, float)
                   or trial["reward"] not in (0, 1) for trial in trials)
            or {trial["index"] for trial in trials} != set(range(1, n + 1))):
        state.fail("rollout_incomplete", f"Latest rollout {run_id} needs all {n} binary rewards")
    mean = sum(trial["reward"] for trial in trials) / n
    return report, sorted(trials, key=lambda trial: trial["index"]), mean, run.get("storage_state")


def require_mixed_rewards(run_id, n, mean):
    if not 0 < mean < 1:
        state.fail("rollout_mean_out_of_range", f"Latest rollout {run_id} has mean@{n} = {mean}. Require 0 < mean@N < 1.")
