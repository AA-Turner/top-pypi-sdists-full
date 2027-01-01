"""Dispatch individual trials while retaining the task-level report contract."""

from cosmosforge.core.rollouts.metrics import metrics
from cosmosforge import config
from cosmosforge.core.rollouts.retry import RETRY_LIMIT
from cosmosforge.server import store

WINDOW = 4


def dispatch(task_id, settings, kind, ordinal):
    if kind != "rollout" or settings.get("n", 1) <= 1:
        yield task_id, settings
        return
    for index in range(1, settings["n"] + 1):
        trial = {**settings, "n": 1, "trial_index": index, "trial_total": settings["n"],
                 "rollout_task_id": task_id,
                 "run_concurrency": settings.get("concurrency"), "concurrency": WINDOW}
        if settings.get("k8s"):
            trial["physical_fallback"] = trial.pop("capacity_fallback", None)
        yield f"@trial-{ordinal}-{index}", trial


def reserve_retry(run_id, job_key, attempt_id, task_id, limit, *, truncated=False, failover=False):
    from cosmosforge.server.queue.postgres_queue import _connect

    key = "trial_failovers" if failover else ("partial_retries_used" if truncated else "trial_retries")
    with _connect() as db:
        db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
                   (f"rollout-retry:{run_id}:{task_id}",))
        scope = "task_id" if failover else "COALESCE(settings->>'rollout_task_id', task_id)"
        used = db.execute(f"""SELECT COALESCE(SUM((settings->>%s)::integer), 0) AS n
            FROM cf_jobs WHERE run_id=%s AND {scope}=%s""",
                          (key, run_id, job_key if failover else task_id)).fetchone()["n"]
        if used >= limit:
            return False
        return bool(db.execute("""UPDATE cf_jobs SET settings=jsonb_set(settings, ARRAY[%s]::text[],
            to_jsonb(COALESCE((settings->>%s)::integer, 0) + 1))
            WHERE run_id=%s AND task_id=%s AND attempt_id=%s AND state='running'
            AND NOT cancel_requested""", (key, key, run_id, job_key, attempt_id)).rowcount)


def release_retry(run_id, job_key, attempt_id, task_id, *, truncated=False, failover=False):
    from cosmosforge.server.queue.postgres_queue import _connect

    key = "trial_failovers" if failover else ("partial_retries_used" if truncated else "trial_retries")
    with _connect() as db:
        db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
                   (f"rollout-retry:{run_id}:{task_id}",))
        return bool(db.execute("""UPDATE cf_jobs SET settings=jsonb_set(settings, ARRAY[%s]::text[],
            to_jsonb((settings->>%s)::integer - 1))
            WHERE run_id=%s AND task_id=%s AND attempt_id=%s AND state='running'
            AND (settings->>%s)::integer > 0""", (key, key, run_id, job_key, attempt_id, key)).rowcount)


def aggregate(run_id, rows):
    settings = rows[0]["settings"]
    trials, errors, rewards = [], [], []
    routes = {(row["settings"].get("requested_backend"), row["settings"].get("fallback_reason"))
              for row in rows}
    route = dict(zip(("requested_backend", "fallback_reason"), next(iter(routes)))) if len(routes) == 1 else {}
    if not all(route.values()):
        route = {}
    retries_used = sum(row["settings"].get("trial_retries", 0) for row in rows)
    for row in rows:
        index = row["settings"]["trial_index"]
        if row["state"] not in {"done", "error", "cancelled"}:
            continue
        report = {}
        if row["report_path"]:
            report = store.read_optional_json(config.run_dir(run_id) / row["report_path"],
                                              {"error": "persisted trial report missing"})
        trial = next(iter(report.get("trials", [])), {})
        error = row["error"] or report.get("error") or trial.get("error")
        if row["state"] == "cancelled":
            error = "Trial cancelled"
        if trial.get("reward") is None and not error:
            error = "Trial produced no reward"
        trials.append({"trace": None, "reward": None, **trial, "index": index, "error": error,
                       "backend": "k8s" if row["settings"].get("k8s") else "docker"})
        if error:
            errors.append(f"trial {index}: {error}")
        else:
            rewards.append(trial["reward"])
    complete = len(trials) == settings["trial_total"]
    scores = metrics(rewards, bool(rewards) and not (complete and errors))
    backends = {row["settings"].get("k8s", False) for row in rows}
    models = {t["model"] for t in trials if t.get("model")}
    model = ("mixed" if len(models) > 1 else next(iter(models), settings.get("model")))
    return {"task_id": settings["rollout_task_id"], "kind": "rollout",
            "backend": "mixed" if len(backends) > 1 else "k8s" if True in backends else "docker",
            **route, "retry_limit": RETRY_LIMIT, "retries_used": retries_used,
            "failovers_used": sum(row["settings"].get("trial_failovers", 0) for row in rows),
            "partial_retries_used": sum(row["settings"].get("partial_retries_used", 0) for row in rows),
            "harness": settings.get("harness"), "model": model,
            "n": settings["trial_total"], "trials": trials,
            **scores, "passed": bool(scores["pass_at_n"]) if complete else None,
            "error": "; ".join(errors) or None}
