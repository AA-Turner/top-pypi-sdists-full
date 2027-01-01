"""Owner-scoped run counts, capacity and active task progress."""

import json
from collections import Counter, defaultdict

from cosmosforge.server import store
from cosmosforge.server.queue import limits
from cosmosforge.server.queue.reads import queue
from cosmosforge.server.queue.reads.snapshots import run_state


RUN_STATES = ("queued", "running", "cancelling", "done", "error", "cancelled")


def _queue_snapshot(owner):
    with queue() as (db, postgres, table, param, k8s):
        cancelling = "cancel_requested" if postgres else "false"
        attempt = "attempt_id" if postgres else "NULL AS attempt_id"
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY" if postgres else "BEGIN")
        usage = list(db.execute(f"""SELECT {k8s} AS k8s, COUNT(*) AS used,
            SUM(CASE WHEN owner={param} THEN 1 ELSE 0 END) AS own
            FROM {table} WHERE state='running' GROUP BY 1""", (owner,)))
        groups = list(db.execute(f"""SELECT run_id, {k8s} AS k8s, state, COUNT(*) AS n,
            SUM(CASE WHEN {cancelling} THEN 1 ELSE 0 END) AS cancelling
            FROM {table} WHERE owner={param} GROUP BY 1,2,3""", (owner,)))
        tasks = list(db.execute(f"""SELECT run_id, task_id, kind, settings, state, {attempt},
            {cancelling} AS cancelling, {k8s} AS k8s
            FROM {table} WHERE owner={param} AND run_id IN (
                SELECT run_id FROM {table} WHERE owner={param} AND state IN ('running','queued'))
            ORDER BY run_id, ordinal""", (owner, owner)))
    return usage, groups, tasks


def _review_progress(root, checks, state):
    snapshot = store.read_optional_json(root / "review-progress.json")
    if isinstance(snapshot, dict) and {"completed", "current", "attempt"} <= snapshot.keys():
        completed = snapshot["completed"]
        current = snapshot["current"]
        attempt = snapshot["attempt"]
    else:
        completed = {}
        current, attempt = [], None
        for check in checks:
            journal = store.read_optional_json(root / f"{check}-attempts.json")
            result = store.read_optional_json(root / f"{check}-attempt.json") if not journal else None
            if isinstance(journal, list) and journal and (
                    journal[-1]["status"] != "error" or state in {"done", "error"}):
                completed[check] = journal[-1]["status"]
            elif not journal and result:
                completed[check] = result["check"]["status"]
    return {"completed": completed, "current": current if state == "running" else [],
            "attempt": attempt if state == "running" else None}


def _task(row):
    state = row["state"]
    result = {"task_id": row["task_id"], "backend": "k8s" if row["k8s"] else "docker",
              "state": "cancelling" if state == "running" and row["cancelling"] else state}
    settings = row["settings"]
    if isinstance(settings, str):
        settings = json.loads(settings)
    if settings.get("trial_index"):
        result.update(task_id=settings["rollout_task_id"], trial_index=settings["trial_index"],
                      trial_total=settings["trial_total"])
        return result
    if state == "queued":
        return result
    attempt = str(row["attempt_id"]) if row["attempt_id"] else None
    if row["kind"] == "eval" and attempt is None:
        attempt = "local"
    root = store.harbor_dir(row["run_id"], row["task_id"], attempt)
    import os
    if os.environ.get("COSMOSFORGE_LOCAL_SERVICE") == "1":
        from cosmosforge.server.local.activity import latest_step
        result["latest_step"] = latest_step(root)
    if row["kind"] == "eval":
        result["review"] = _review_progress(root, settings.get("checks", []), state)
    else:
        n = settings["n"]
        trials = [data for path in (root / "cosmosforge-rollout").glob("*/result.json")
                  if isinstance(data := store.read_optional_json(path), dict) and data.get("finished_at")][:n]
        finished = min(n, len(trials))
        result["rollout"] = {"finished": finished, "total": n,
                             "errors": sum(bool(t.get("exception_info")) for t in trials),
                             "next": finished + 1 if state == "running" and finished < n else None}
        progress = store.read_optional_json(root / "rollout-progress.json")
        if isinstance(progress, dict):
            result["rollout"].update(
                retries_used=progress.get("retries_used", 0),
                retry_limit=progress.get("retry_limit", 2),
                retrying_trial=progress.get("retrying_trial") if state == "running" else None,
                errors=sum(bool(t.get("error")) or t.get("reward") is None
                           for t in progress.get("trials", [])))
    return result


def _k8s_capabilities(owner: str) -> dict:
    """Describe whether a K8s slot can actually execute this user's jobs."""
    try:
        from cosmosforge.core.k8s.cluster import settings
        config = settings()
    except (OSError, ValueError, KeyError):
        return {"images_registered": False, "build_enabled": False,
                "e2e_available": False, "reason": "K8s is not configured"}
    registered = bool(config.get("images", {}).get(owner))
    build_enabled = bool(config.get("build")) and owner in config.get("registry", {}).get("owners", {})
    review_ready = bool(config.get("review_image"))
    rubric = config.get("rubric_images") or {}
    rubric_ready = bool(rubric.get("agent") and rubric.get("verifier"))
    ready = review_ready and rubric_ready and (registered or build_enabled)
    reason = None if ready else "user images are neither registered nor buildable"
    return {"images_registered": registered, "build_enabled": build_enabled,
            "e2e_available": ready, "reason": reason,
            "docker_fallback": bool(config.get("docker_fallback", False))}


def status(owner):
    usage, groups, rows = _queue_snapshot(owner)
    policy = limits.policy()
    per_run = defaultdict(Counter)
    for row in groups:
        counts = per_run[row["run_id"], bool(row["k8s"])]
        counts["completed" if row["state"] == "done" else row["state"]] += row["n"]
        counts["cancelling"] += row["cancelling"]

    pools = {}
    k8s_capabilities = _k8s_capabilities(owner)
    for k8s, capacity in limits.pools(policy).items():
        running = next((row for row in usage if bool(row["k8s"]) == k8s), None)
        used, own = (running["used"], running["own"]) if running else (0, 0)
        limit = limits.user_budget(policy, owner, k8s)
        runs = Counter(run_state(counts, fail_on_error=True) for (_, backend), counts in per_run.items() if backend == k8s)
        pool = {
            "runs": {state: runs[state] for state in RUN_STATES},
            "slots": {"used": own, "limit": limit, "global_used": used,
                      "global_limit": capacity, "global_free": max(0, capacity - used),
                      "available": max(0, min(limit - own, capacity - used))},
        }
        if k8s:
            pool["capabilities"] = k8s_capabilities
            pool["slots"]["e2e_available"] = pool["slots"]["available"] if k8s_capabilities["e2e_available"] else 0
        pools["k8s" if k8s else "docker"] = pool

    active = {}
    for row in rows:
        run_id = row["run_id"]
        if run_id not in active:
            try:
                meta = store.load_run_meta(run_id)
            except (OSError, ValueError):
                meta = {}
            counts = per_run.get((run_id, False), Counter()) + per_run.get((run_id, True), Counter())
            active[run_id] = {"run_id": run_id, "target": meta.get("source_path") or meta.get("task_id") or row["task_id"],
                              "source_tasks": meta.get("source_tasks", {}),
                              "kind": "rollout" if row["kind"] == "rollout" else "review",
                              "state": run_state(counts, fail_on_error=True), "tasks": []}
        task = _task(row)
        relative = active[run_id]["source_tasks"].get(task["task_id"])
        if relative is not None:
            from pathlib import Path
            task["source_path"] = str(Path(active[run_id]["target"]) / relative)
        active[run_id]["tasks"].append(task)
    return {"user": owner, "backends": pools, "active_runs": list(active.values())}
