"""Read-only cross-owner summaries, gated by the configured priority list."""

import shutil
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import HTTPException

from cosmosforge import config
from cosmosforge.server import store
from cosmosforge.server.queue import limits
from cosmosforge.server.views import overview_queue, run_views


def authorize(user):
    if user not in limits.policy()["priority_users"]:
        raise HTTPException(status_code=403, detail="Overview requires a configured priority user")


def _cpu_ticks():
    with Path("/proc/stat").open() as stats:
        _, *fields = stats.readline().split()
    ticks = list(map(int, fields[:8]))
    return sum(ticks), ticks[3] + ticks[4]


def _local_resources():
    cpu = memory = None
    try:
        total, idle = _cpu_ticks()
        time.sleep(0.2)
        next_total, next_idle = _cpu_ticks()
        if next_total > total:
            cpu = round(100 * (1 - (next_idle - idle) / (next_total - total)), 1)
    except (OSError, ValueError, IndexError):
        pass
    try:
        fields = dict(line.split(":", 1) for line in Path("/proc/meminfo").read_text().splitlines())
        total, available = (int(fields[key].split()[0]) * 1024 for key in ("MemTotal", "MemAvailable"))
        memory = {"total_bytes": total, "available_bytes": available,
                  "used_percent": round(100 * (1 - available / total), 1)}
    except (OSError, ValueError, KeyError, IndexError, ZeroDivisionError):
        pass
    return {"cpu_percent": cpu, "memory": memory, "disk": _disk_usage(config.SERVER_ROOT),
            "disks": {path: _disk_usage(path, include_used=True) for path in ("/", "/data")}}


def _disk_usage(path, *, include_used=False):
    try:
        usage = shutil.disk_usage(path)
        output = {"path": str(path), "total_bytes": usage.total, "available_bytes": usage.free,
                  "used_percent": round(100 * usage.used / (usage.used + usage.free), 1)}
        if include_used:
            output["used_bytes"] = usage.used
        return output
    except (OSError, ZeroDivisionError):
        return None


def _target_matches(run_id, target):
    try:
        return store.load_run_meta(run_id).get("task_id") == target
    except (OSError, ValueError):
        return False


def _run_counts(runs, state=None):
    counts = Counter()
    for states in runs.values():
        active = "running" if states["running"] else "queued"
        if (not state or active == state
                or (state == "cancelling" and states["cancelling"])):
            counts[active] += 1
    return {"running": counts["running"], "pending": counts["queued"]}


def workload_summary(*, owner=None, state=None, kind=None, target=None, limit=20, offset=0):
    from cosmosforge.server.views.resources.kubernetes import snapshot as cluster_resources
    now = datetime.now(timezone.utc)
    since = now - timedelta(hours=1)
    capacity = limits.policy()["pools"]
    used = Counter()
    pools = defaultdict(lambda: defaultdict(Counter))
    users = defaultdict(lambda: defaultdict(Counter))
    completed = Counter()
    errors, targets = {}, {}
    state = "queued" if state == "pending" else state
    for row in overview_queue.workload(since, now):
        backend = "k8s" if row["k8s"] else "docker"
        run_kind = "rollout" if row["kind"] == "rollout" else "review"
        run_id, user, job_state = row["run_id"], row["owner"], row["state"]
        if job_state == "running":
            used[backend] += row["n"]
        if (owner and owner != user) or (kind and kind != run_kind):
            continue
        if target:
            if run_id not in targets:
                targets[run_id] = _target_matches(run_id, target)
            if not targets[run_id]:
                continue
        if job_state in ("queued", "running"):
            for counts in (pools[backend, run_kind][run_id], users[user][run_id]):
                counts[job_state] += row["n"]
                counts["cancelling"] += row["cancelling"]
        elif job_state == "done":
            if not state or state == "done":
                completed[user] += 1
        elif not state or state == "error":
            timestamp = row["finished_at"]
            if not isinstance(timestamp, datetime):
                timestamp = datetime.fromtimestamp(timestamp, timezone.utc)
            entry = errors.setdefault(run_id, {"run_id": run_id, "user": user, "kind": run_kind,
                                               "latest_error_at": timestamp, "failed_tasks": 0,
                                               "backends": set()})
            entry["latest_error_at"] = max(entry["latest_error_at"], timestamp)
            entry["failed_tasks"] += row["n"]
            entry["backends"].add(backend)

    user_counts = [{"user": user, **_run_counts(users.get(user, {}), state),
                    "completed_last_hour": completed[user]} for user in users.keys() | completed.keys()]
    user_counts = [row for row in user_counts if row["running"] or row["pending"] or row["completed_last_hour"]]
    user_counts.sort(key=lambda row: (-row["running"], -row["pending"], -row["completed_last_hour"], row["user"]))
    newest = sorted(errors.values(), key=lambda row: (row["latest_error_at"], row["run_id"]), reverse=True)
    page = newest[offset:offset + limit]
    for entry in page:
        entry["backends"] = sorted(entry["backends"])
        entry["latest_error_at"] = entry["latest_error_at"].isoformat()
    return {
        "generated_at": now.isoformat(), "local_resources": _local_resources(),
        "k8s_resources": cluster_resources(),
        "backends": {backend: {
            "runs": {kind: _run_counts(pools[backend, kind], state) for kind in ("review", "rollout")},
            "slots": {"used": used[backend], "limit": values["global"],
                      "free": max(0, values["global"] - used[backend])},
        } for backend, values in capacity.items()},
        "users": user_counts,
        "recent_errors": {"since": since.isoformat(), "total": len(errors), "runs": page,
                          "limit": limit, "offset": offset},
    }


def summary(*, owner=None, state=None, kind=None, target=None, limit=20, offset=0):
    snapshots = overview_queue.states()
    users = {p.name for p in config.USERS_DIR.iterdir() if p.is_dir()} if config.USERS_DIR.exists() else set()
    rows, warnings = [], []
    owned_states = defaultdict(Counter)
    for run_id in store.list_runs():
        try:
            meta = store.load_run_meta(run_id)
            user = meta["user"]
            if not isinstance(user, str):
                raise ValueError("Invalid owner")
            store.validate_name(user)
        except (OSError, ValueError, KeyError):
            warnings.append(run_id)
            continue
        users.add(user)
        snapshot = snapshots.get(run_id, {})
        run_state = snapshot.get("state", meta.get("state", "unknown"))
        owned_states[user][run_state] += 1
        rows.append({
            "run_id": run_id, "user": user, "target": meta.get("task_id"),
            "kind": "rollout" if meta.get("kind") == "rollout" else "review",
            "state": run_state,
            "passed": snapshot.get("passed", meta.get("passed")),
            "k8s": snapshot.get("backend", meta.get("backend")) == "k8s",
            "backend": snapshot.get("backend", meta.get("backend", "docker")),
            "started_at": meta.get("started_at"),
            "tasks": snapshot.get("total", len(meta.get("task_ids") or [meta.get("task_id")])),
            "completed": snapshot.get("completed", 0), "error": snapshot.get("error", 0),
            "running": snapshot.get("running", 0), "queued": snapshot.get("queued", 0),
        })
    counts = []
    for user in sorted(users):
        tasks = store.list_tasks(user)
        folders = Counter(t.rpartition("/")[0] or "(unfiled)" for t in tasks)
        states = owned_states[user]
        counts.append({"user": user, "tasks": len(tasks), "runs": states.total(),
                       "states": dict(states), "folders": dict(folders)})
    selected = [r for r in rows if (not owner or r["user"] == owner)
                and (not state or r["state"] == state) and (not kind or r["kind"] == kind)
                and (not target or r["target"] == target)]
    selected.sort(key=lambda r: (r["started_at"] or "", r["run_id"]), reverse=True)
    return {"generated_at": datetime.now(timezone.utc).isoformat(),
            "totals": {"users": len(users), "tasks": sum(u["tasks"] for u in counts),
                       "runs": len(rows), "states": dict(Counter(r["state"] for r in rows))},
            "users": counts, "runs": selected[offset:offset + limit],
            "matched_runs": len(selected), "offset": offset, "limit": limit,
            "unreadable_runs": warnings}


def result(run_id, *, include_activity=True, include_progress=False):
    try:
        meta = store.load_run_meta(run_id)
    except (OSError, ValueError):
        raise HTTPException(status_code=404, detail="run not found")
    return run_views.get_run(meta["user"], run_id,
                             include_activity=include_activity, include_progress=include_progress)
