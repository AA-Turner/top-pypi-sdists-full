"""Owner-scoped task metadata, run counts, and folder quality checks."""

from collections import defaultdict
from math import fsum

from cosmosforge import config
from cosmosforge.client.ladder import add_ladder_checks
from cosmosforge.core.internal_analysis import EVIDENCE_CHECKS
from cosmosforge.server import store
from cosmosforge.server.queue import job_queue


def tasks(user: str, folder: str | None = None, *, count_runs: bool = True,
          cache_sizes: bool = True, include_checks: bool = True) -> list[dict]:
    ids = store.folder_tasks(user, folder) if folder else store.list_tasks(user)
    rows, uploads = [], {}
    for task_id in ids:
        path = config.task_dir(user, task_id) / "upload.json"
        meta = store.read_optional_json(path, {})
        uploads[task_id] = meta
        size = meta.get("size_bytes")
        if size is None:
            size = store.payload_size(config.task_payload_dir(user, task_id))
            # Historical snapshots need a size scan only once.
            if meta and cache_sizes:
                store._write_json(path, {**meta, "size_bytes": size})
        parent, _, name = task_id.rpartition("/")
        rows.append({"task_id": task_id, "folder": parent or None,
                     "name": name, "uploaded_at": meta.get("uploaded_at"),
                     "size_bytes": size, "review_count": 0, "rollout_count": 0})
    by_id = {row["task_id"]: row for row in rows}
    runs = []
    checks = folder is not None and include_checks
    for run_id, kind, members in (associations(user) if count_runs else []):
        relevant = members & by_id.keys()
        for task_id in relevant:
            by_id[task_id][kind] += 1
        if checks and relevant:
            runs.append((run_id, kind, relevant))
    if checks:
        _folder_checks(user, by_id, uploads, runs)
    return rows


def _folder_checks(user, tasks, uploads, runs):
    latest, rollout_ids, metadata = {}, defaultdict(list), {}
    for run_id, kind, members in runs:
        meta = store.read_optional_json(config.run_dir(run_id) / "meta.json", {})
        if meta.get("user") != user:
            continue
        if set(meta.get("checks", [])).intersection(EVIDENCE_CHECKS) and "rubrics" not in meta["checks"]:
            continue
        for entry in meta.get("task_provenance", []):
            task_id = entry.get("task_id")
            if task_id not in members:
                continue
            uploaded = uploads[task_id].get("uploaded_at")
            if not uploaded or entry.get("upload", {}).get("uploaded_at") != uploaded:
                continue
            metadata[run_id] = meta
            order = meta.get("started_at") or "", run_id
            if kind == "rollout_count":
                rollout_ids[task_id].append(order)
            elif order > latest.get(task_id, ("", "")):
                latest[task_id] = order

    selected = defaultdict(set)
    for task_id, (_, run_id) in latest.items():
        selected[run_id].add(task_id)
    for task_id, orders in rollout_ids.items():
        for _, run_id in orders:
            selected[run_id].add(task_id)
    live = {run_id: members for run_id, members in selected.items()
            if metadata[run_id].get("storage_state") != "archived"}
    snapshots = job_queue.catalog_snapshots(live) if live else {}
    reports = {run_id: _completed_reports(run_id, metadata[run_id], snapshots.get(run_id))
               for run_id in selected}

    for task_id, row in tasks.items():
        review_id = latest.get(task_id, ("", None))[1]
        review = reports.get(review_id, {}).get(task_id)
        ladder = None
        if review:
            add_ladder_checks(review)
            ladder = next((check["ladder_check"].get("passed") for check in review.get("checks", [])
                           if check.get("ladder_check")), None)
        ids, rewards = [], []
        for _, run_id in sorted(rollout_ids[task_id], reverse=True):
            report = reports[run_id].get(task_id, {})
            trials = report.get("trials") or []
            n = report.get("n")
            if (type(n) is not int or n < 1 or len(trials) != n
                    or {trial.get("index") for trial in trials} != set(range(1, n + 1))
                    or report.get("error") or report.get("partial")
                    or any(type(trial.get("reward")) not in (int, float) or trial.get("error")
                           or (trial.get("agent_usage") or {}).get("partial") for trial in trials)):
                continue
            ids.append(run_id)
            rewards.extend(trial["reward"] for trial in trials)
        row.update(ladder_check=ladder, ladder_run_id=review_id,
                   rollout_check=0 < fsum(rewards) / len(rewards) < 1 if rewards else None,
                   rollout_run_ids=ids)


def _completed_reports(run_id, meta, snapshot):
    root = config.run_dir(run_id)
    if meta.get("storage_state") == "archived":
        snapshot = store.read_optional_json(root / "core/snapshot.json", {})
    snapshot = snapshot or {}
    report = snapshot.get("report")
    if report is None and meta.get("storage_state") != "archived":
        report = store.read_optional_json(root / "report.json")
    if isinstance(report, dict):
        report = report.get("tasks", [report])
    incomplete = {task["task_id"] for task in snapshot.get("tasks", []) if task["state"] != "done"}
    if not snapshot.get("tasks") and snapshot.get("state", meta.get("state", "done")) not in {"done", "unknown"}:
        return {}
    return {task.get("task_id"): task for task in (report or []) if task.get("task_id") not in incomplete}


def associations(user: str):
    for run_id, kind, members in store.owner_run_records(user):
        if kind not in {"eval", "review", "rollout"}:
            continue
        yield run_id, "rollout_count" if kind == "rollout" else "review_count", members


def folders(user: str, *, cache_sizes: bool = True, limit: int | None = None,
            sort: str = "uploaded") -> list[dict]:
    rows = {name: {"name": name, "task_count": 0, "size_bytes": 0,
                   "latest_uploaded_at": None, "review_count": 0, "rollout_count": 0}
            for name in store.list_folders(user)}
    membership = {}
    for task in tasks(user, count_runs=False, cache_sizes=cache_sizes):
        name = task["folder"]
        if name not in rows:
            continue  # Legacy unfiled IDs remain visible in the task list.
        membership[task["task_id"]] = name
        row = rows[name]
        row["task_count"] += 1
        row["size_bytes"] += task["size_bytes"]
        uploaded = task["uploaded_at"]
        if uploaded and (not row["latest_uploaded_at"] or uploaded > row["latest_uploaded_at"]):
            row["latest_uploaded_at"] = uploaded
    if limit is not None:
        ordered = sorted(rows.values(), key=lambda row: row["name"])
        if sort == "uploaded":
            ordered.sort(key=lambda row: row["latest_uploaded_at"] or "", reverse=True)
        rows = {row["name"]: row for row in ordered[:limit]}
        membership = {task_id: name for task_id, name in membership.items() if name in rows}
    for _, kind, members in associations(user):
        for name in {membership[t] for t in members if t in membership}:
            rows[name][kind] += 1
    return list(rows.values())
