"""Build the public run snapshot from ordered queue rows."""

import json
from collections import defaultdict

from cosmosforge import config
from cosmosforge.server.queue import rollout_trials

TERMINAL = ("done", "error", "cancelled")
ROUTING = ("requested_backend", "fallback_reason", "capacity_wait")
_EMPTY_SETTINGS = {}


def for_catalog(selected, rows, *, postgres=False):
    groups = defaultdict(list)
    for row in rows:
        run_id = row["run_id"]
        settings = row["settings"] if postgres else _EMPTY_SETTINGS
        if settings.get("rollout_task_id", row["task_id"]) in selected[run_id]:
            groups[run_id].append(row)
    return {run_id: build(run_id, group, True, postgres=postgres)
            for run_id, group in groups.items()}


def run_state(counts, terminal=None, cancelling=None, *, fail_on_error=False):
    if terminal is None:
        terminal = not counts["running"] and not counts["queued"]
    if terminal:
        return "cancelled" if counts["cancelled"] else "error" if fail_on_error and counts["error"] else "done"
    if (cancelling if cancelling is not None else counts["cancelling"]):
        return "cancelling"
    return "running" if counts["running"] or counts["completed"] or counts["error"] else "queued"


def build(run_id, rows, include_report, *, postgres=False):
    if not rows:
        return None
    counts = dict.fromkeys((*TERMINAL, "queued", "running"), 0)
    ordinary_passed = True
    root = None
    tasks, reports, errors, groups = [], [], [], {}
    for row in rows:
        counts[row["state"]] = counts.get(row["state"], 0) + 1
        error = row["error"]
        settings = row["settings"] if postgres else _EMPTY_SETTINGS
        task_id = settings.get("rollout_task_id", row["task_id"])
        if settings.get("rollout_task_id"):
            groups.setdefault(task_id, []).append(row)
        else:
            if include_report:
                if relative := row["report_path"]:
                    if root is None:
                        root = config.run_dir(run_id)
                    path = root / relative
                    if path.is_file():
                        reports.append(json.loads(path.read_text()))
                    else:
                        error = f"persisted report missing: {relative}"
                elif not postgres and row["report"]:
                    reports.append(json.loads(row["report"]))
            if ordinary_passed:
                ordinary_passed = (row["passed"] is True if postgres else row["passed"] == 1) and not error
        task = {"task_id": task_id, "error": error}
        if "trial_index" in settings:
            task["trial_index"] = settings["trial_index"]
        if include_report and error:
            errors.append(task.copy())
        task["state"] = row["state"]
        if postgres:
            attempt = row["attempt_id"]
            task["attempt_id"] = str(attempt) if attempt else None
            task["backend"] = ("imported" if settings.get("imported") else
                               "k8s" if settings.get("k8s") else "docker")
            if "trial_index" in settings:
                task["job_key"] = row["task_id"]
            for key in ROUTING:
                if key in settings:
                    task[key] = settings[key]
        tasks.append(task)
    terminal = counts["done"] + counts["error"] + counts["cancelled"] == len(rows)
    successful = terminal and not counts["error"] and not counts["cancelled"]
    passed = None if not terminal else successful and ordinary_passed
    if passed and groups:
        passed = all(any(row["passed"] is True for row in group) for group in groups.values())
    report = None
    if include_report:
        if groups:
            reports.extend(rollout_trials.aggregate(run_id, group) for group in groups.values()
                           if any(row["state"] in TERMINAL for row in group))
        if terminal or reports or errors:
            report = {"tasks": reports, "passed": passed, "errors": errors}
            single_task = len(rows) == 1 or (len(groups) == 1 and len(next(iter(groups.values()))) == len(rows))
            if successful and single_task and len(reports) == 1:
                report = reports[0]
    counts["completed"] = counts["done"]
    cancelling = postgres and not terminal and any(row["cancel_requested"] for row in rows)
    waiting = sum(t["state"] == "queued" and t.get("capacity_wait") == "waiting_for_provider" for t in tasks)
    return {**({"waiting_for_provider": waiting} if waiting else {}),
            "state": run_state(counts, terminal, cancelling), "passed": passed, "total": len(rows),
            "queued": counts["queued"], "running": counts["running"], "completed": counts["done"],
            "error": counts["error"], "cancelled": counts["cancelled"], "tasks": tasks, "report": report}
