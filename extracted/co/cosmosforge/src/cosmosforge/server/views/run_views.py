"""Owner-scoped run listing and report lookup."""

import json
from pathlib import Path

from fastapi import HTTPException

from cosmosforge.core.rollouts.metrics import metrics
from cosmosforge import config
from cosmosforge.server.errors import translate
from cosmosforge.core.agent_usage import PARTIAL_CLAUDE_LOG, USAGE_VERSION, rubric_trials, usage_fields
from cosmosforge.server.views import agent_activity
from cosmosforge.server.queue import job_queue
from cosmosforge.server import store
from cosmosforge.server.views.download_activity import downloading_tasks


def _report_value(value: object) -> dict | list:
    if isinstance(value, (dict, list)):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return {"content": value}
        if isinstance(parsed, (dict, list)):
            return parsed
    return {"content": str(value)}


def _add_historical_usage(report: dict, root: Path) -> None:
    for task in report.get("tasks", [report]):
        if task.get("kind") == "rollout":
            for trial in task.get("trials", []):
                trace = trial.get("trace")
                if trial.get("agent_usage_version") != USAGE_VERSION and trace:
                    path = Path(trace)
                    if path.name in {"trajectory.json", PARTIAL_CLAUDE_LOG} and path.parent.name == "agent":
                        fields = usage_fields(path.parent.parent / "result.json", root=root)
                        if fields["agent_usage"] or "agent_usage" not in trial:
                            trial.update(fields)
        for check in task.get("checks", []):
            if check.get("name") not in {"rubrics", "tbs-analyze", "trace-audit"}:
                continue
            for attempt in check.get("attempts") or [check]:
                trials = attempt.get("trials")
                if attempt.get("artifacts") and (trials is None or any(
                    trial.get("agent_usage_version") != USAGE_VERSION for trial in trials
                )):
                    updated = rubric_trials(Path(attempt["artifacts"]), root=root)
                    if trials is None:
                        attempt["trials"] = updated
                    elif len(updated) == len(trials):
                        for old, new in zip(trials, updated):
                            if (old.get("agent_usage_version") != USAGE_VERSION
                                    and old["index"] == new["index"] and new["agent_usage"]):
                                old.update(new)


def _live_rollout_report(run_id: str, meta: dict, tasks: list[dict]) -> dict | None:
    """Expose finished Harbor trials while the outer task is still running."""
    if meta.get("kind") != "rollout":
        return None
    partial = []
    for task in tasks:
        if task.get("trial_index") or task.get("state") != "running" or not task.get("attempt_id"):
            continue
        root = store.harbor_dir(run_id, task["task_id"], str(task["attempt_id"])) / "cosmosforge-rollout"
        progress = store.read_optional_json(root.parent / "rollout-progress.json")
        if isinstance(progress, dict) and progress.get("task_id") == task["task_id"]:
            partial.append(progress)
            continue
        trials = []
        for path in sorted(root.glob("*/result.json")):
            value = store.read_optional_json(path, {})
            if not value.get("finished_at"):
                continue
            index = len(trials) + 1
            rewards = ((value.get("verifier_result") or {}).get("rewards") or {})
            reward = rewards.get("reward")
            try:
                reward = float(reward) if reward is not None else None
            except (TypeError, ValueError):
                reward = None
            trials.append({"index": index, "reward": reward, "error": None,
                           "trace": str(path.parent / "agent" / "trajectory.json")
                           if (path.parent / "agent" / "trajectory.json").is_file() else None})
        if trials:
            rewards = [trial["reward"] for trial in trials
                       if trial["reward"] is not None]
            partial.append({"task_id": task["task_id"], "kind": "rollout",
                            "harness": meta.get("harness", "claude-code"),
                            "model": meta.get("model"), "n": meta.get("n"),
                            "trials": trials,
                            **metrics(rewards, bool(rewards)),
                            "passed": None})
    return {"tasks": partial, "passed": None, "errors": []} if partial else None


def owned_run_meta(user: str, run_id: str) -> dict:
    with translate((FileNotFoundError, ValueError), status=404, detail='run not found'):
        store.validate_name(run_id)
        meta = store.load_run_meta(run_id)
    if meta.get("user") != user:
        raise HTTPException(status_code=404, detail="run not found")
    return meta


def get_run(user: str, run_id: str, include_report: bool = True,
            *, include_activity: bool = True, include_progress: bool = False,
            enrich_report: bool = True) -> dict:
    return _run_details(run_id, owned_run_meta(user, run_id), include_report,
                        include_activity=include_activity, include_progress=include_progress,
                        enrich_report=enrich_report)


def _run_details(run_id: str, meta: dict, include_report: bool,
                 *, include_activity: bool = True, include_progress: bool = False,
                 enrich_report: bool = True) -> dict:
    if meta.get('storage_state') == 'archived':
        from cosmosforge.server.storage import state, core
        snapshot = state.read(config.run_dir(run_id) / 'core/snapshot.json')
        if snapshot is None:
            raise HTTPException(500, 'Archived core record is missing')
        out = core.archived(snapshot)
        out['meta'] = {**out['meta'], **meta, 'state': out['state']}
        out['storage_state'] = 'archived'
        if not include_report:
            out.pop('report', None)
        return out
    report_path = config.report_path(run_id)
    state = job_queue.snapshot(run_id, include_report=include_report) or {
        "state": meta.get("state", "unknown"), "passed": meta.get("passed"),
    }
    out = {**state, "meta": meta}
    if state.get("report") is not None:
        out["report"] = _report_value(state["report"])
    elif include_report and report_path.is_file():
        out["report"] = _report_value(report_path.read_text())
        if out["state"] == "unknown":
            out["state"] = "done"
            if isinstance(out["report"], dict):
                out["passed"] = out["report"].get("passed")
    report = out.get("report")
    live_report = _live_rollout_report(run_id, meta, out.get("tasks", [])) if include_report and enrich_report else None
    if live_report:
        if isinstance(report, dict):
            report = {**report, "tasks": report.get("tasks", []) + live_report["tasks"]}
        else:
            report = live_report
        out["report"] = report
    if include_report and enrich_report and isinstance(report, (dict, list)):
        _add_historical_usage(report if isinstance(report, dict) else {"tasks": report},
                              config.run_dir(run_id).resolve())
    if isinstance(report, dict) and "tasks" in report and "tbs-analyze" in meta.get("checks", []):
        from cosmosforge.core.internal_analysis.summary import summarize
        report["tbs_summary"] = summarize(report["tasks"])
    if isinstance(report, dict) and "tasks" in report and "trace-audit" in meta.get("checks", []):
        from cosmosforge.core.internal_analysis.audit import summarize as audit_summary
        report["trace_audit_summary"] = audit_summary(report["tasks"])
    out["meta"] = {**meta, "state": out["state"]}
    if out.get("tasks"):
        out["tasks"] = [{**meta.get("task_backends", {}).get(task["task_id"], {}), **task}
                        for task in out["tasks"]]
    actual = {task.get("backend") for task in out.get("tasks", [])} - {None}
    if actual:
        out["meta"]["backend"] = next(iter(actual)) if len(actual) == 1 else "mixed"
    if include_progress and out["state"] in {"running", "cancelling"}:
        from cosmosforge.server.views import task_progress

        task_progress.fill(run_id, out.get("tasks", []))
    if not include_activity:
        return out
    out["downloading"] = 0
    if out["state"] in {"running", "cancelling"} and state.get("tasks"):
        active_tasks = [{**task, "task_id": task.get("job_key", task["task_id"])}
                        for task in state["tasks"] if task["state"] == "running"]
        if meta.get("source_path"):
            from cosmosforge.server.local.activity import review_activity

            progress = []
            for task in active_tasks:
                if not task.get("attempt_id"):
                    continue
                root = store.harbor_dir(run_id, task["task_id"], task["attempt_id"])
                if entry := review_activity(root):
                    progress.append({**entry, "task_id": task["task_id"],
                                     "path": meta.get("source_tasks", {}).get(task["task_id"])})
            if progress:
                out["live_progress"] = sorted(progress, key=lambda item: item["updated_at"], reverse=True)
        out["last_agent_active_at"] = agent_activity.last_active_at(run_id, active_tasks)
        downloading = downloading_tasks(run_id, active_tasks)
        out["downloading"] = len(downloading)
        out["tasks"] = [{**task, "phase": "downloading" if task.get("job_key", task["task_id"]) in downloading
                         else task["state"]} for task in out["tasks"]]
    return out


def list_runs(user: str, *, kind: str | None = None,
              limit: int | None = None, include_archived: bool = False) -> dict:
    matching = []
    for run_id, meta in store.owner_runs(user, validate=True):
        if not include_archived and meta.get("storage_state") == "archived":
            continue
        run_kind = meta.get("kind")
        if kind == "review" and run_kind not in {None, "eval", "review"}:
            continue
        if kind == "rollout" and run_kind != "rollout":
            continue
        matching.append((run_id, meta))
    matching.sort(key=lambda item: (item[1].get("started_at") or "", item[0]), reverse=True)
    found = {}
    for run_id, meta in matching[:limit]:
        run = _run_details(run_id, meta, False, include_activity=bool(meta.get("source_path")))
        found[run_id] = {key: value for key, value in run.items() if key not in {"report", "tasks"}}
    return found
