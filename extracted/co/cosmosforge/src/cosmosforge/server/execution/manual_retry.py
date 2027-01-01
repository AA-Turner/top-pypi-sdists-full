"""Queue a single operator-requested rollout trial with provenance."""

import json

from cosmosforge import config
from cosmosforge.server import store
from cosmosforge.server.storage import admission, state


def _source_trial(rows, task_id, index, root):
    for row in rows:
        settings = row["settings"]
        if settings.get("rollout_task_id", row["task_id"]) != task_id:
            continue
        if "trial_index" in settings and settings["trial_index"] != index:
            continue
        if row["state"] != "error" or not row["report_path"]:
            break
        report = store.read_optional_json(root / row["report_path"], {})
        report_index = 1 if "trial_index" in settings else index
        for trial in report.get("trials", []):
            if trial.get("index") == report_index and (trial.get("error") or trial.get("reward") is None):
                return settings
        break
    raise ValueError("The selected trial must have a retained failed execution report")


def retry_trial(run_id, task_id, index):
    from cosmosforge.server.api import _submit
    from cosmosforge.server.queue.postgres_queue import _connect

    if index < 1:
        raise ValueError("Trial index must be positive")
    root = config.run_dir(store.validate_name(run_id))
    meta = store.read_optional_json(root / "meta.json", {})
    if meta.get("kind") != "rollout":
        raise ValueError("Rollout run not found")
    owner = meta["user"]
    link = {"run_id": run_id, "task_id": task_id, "trial_index": index}
    with state.lock(owner):
        with _connect() as db:
            existing = db.execute(
                """SELECT run_id, state, settings FROM cf_jobs WHERE owner=%s
                   AND settings->'manual_retry_of' = %s::jsonb LIMIT 1""",
                (owner, json.dumps(link)),
            ).fetchone()
            if existing:
                return {"run_id": existing["run_id"], "state": existing["state"],
                        "backend": "k8s" if existing["settings"].get("k8s") else "docker"}
            rows = db.execute(
                """SELECT task_id, settings, state, report_path FROM cf_jobs
                   WHERE run_id=%s AND owner=%s AND kind='rollout'""",
                (run_id, owner),
            ).fetchall()
        settings = _source_trial(rows, task_id, index, root)
        original = next((record for record in meta.get("task_provenance", [])
                         if record["task_id"] == task_id), None)
        if original is None or admission.provenance(owner, [task_id]) != [original]:
            raise ValueError("The current task upload must match the original submission")
        options = {
            "model": settings.get("model") or meta.get("model") or "kimi-k3.1-pro",
            "harness": settings.get("harness") or meta.get("harness") or "claude-code",
            "mirrors": settings.get("mirrors", meta.get("mirrors", True)),
        }
        k8s = bool(settings.get("k8s"))
        backend = "k8s" if k8s else "docker"
        response = _submit(owner, task_id, "rollout", k8s, False,
                           {**options, "n": 1, "manual_retry_of": link},
                           expected_backend=backend)
        return {**json.loads(response.body), "backend": backend}
