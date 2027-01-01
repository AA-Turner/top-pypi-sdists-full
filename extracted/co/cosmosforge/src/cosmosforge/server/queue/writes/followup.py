"""Durable requests for an ordinary review after a rollout completes."""

import logging

from fastapi import HTTPException

from cosmosforge import config
from cosmosforge.server import store
from cosmosforge.server.queue import job_queue
from cosmosforge.server.storage import state


def register(run_id, owner, child, k8s, local):
    folder = config.SERVER_ROOT / "pending-audits"
    folder.mkdir(exist_ok=True, parents=True)
    store._write_json(folder / run_id, dict(owner=owner, child=child, k8s=k8s, local=local))


def reconcile():
    folder = config.SERVER_ROOT / "pending-audits"
    if not folder.exists():
        return
    status = job_queue.worker_status()
    if status and not status["claiming"]:
        return
    for request in folder.glob("run-*"):
        try:
            schedule(request)
        except Exception:
            logging.exception("Audit scheduling failed for %s, retrying", request.name)


def schedule(request):
    from cosmosforge.server.api import _submit

    parent = request.name
    params = store.read_optional_json(request)
    if not params:
        return
    owner, child = params["owner"], params["child"]
    snapshot = job_queue.snapshot(parent, include_report=False)
    if not snapshot or snapshot["state"] not in {"done", "cancelled", "error"}:
        return
    with state.lock(owner, timeout=5):
        if not request.exists():
            return
        meta = store.load_run_meta(parent)
        if meta["user"] != owner or meta.get("trace_audit_run_id") != child:
            raise ValueError("Unexpected rollout identity")
        if snapshot["state"] != "done" or snapshot.get("error"):
            store.update_run_meta(parent, trace_audit_error="Rollout cancelled or incomplete")
        elif not job_queue.snapshot(child, include_report=False):
            settings = {"checks": ["trace-audit"], "model": "deepseek-flash", "harness": "codex",
                        "mirrors": meta.get("mirrors", True), "traces": "auto"}
            if meta.get("concurrency"):
                settings["concurrency"] = meta["concurrency"]
            try:
                _submit(owner, parent, "eval", params["k8s"], params["local"], settings, reserved_id=child)
            except HTTPException as exc:
                if exc.status_code >= 500:
                    raise
                store.update_run_meta(parent, trace_audit_error=str(exc.detail))
        request.unlink(missing_ok=True)
