"""Assess a task's eligibility without staging a package or contacting storage."""

from fastapi import HTTPException

from cosmosforge import config
from cosmosforge.server import store
from cosmosforge.server.storage import state

from . import bundle, destination, evidence, metadata


def task_id_for(owner, folder, name):
    task_id = f"{state.valid(folder)}/{state.valid(name)}"
    if folder == "default" and not config.task_dir(owner, task_id).exists():
        if config.task_dir(owner, name).is_dir():
            return name
    return task_id


class Assessment:
    def __init__(self, task_id, *, fail_fast=False):
        self.details = {"task_id": task_id, "checks": {}}
        self.fail_fast = fail_fast
        self.source = self.task_config = self.review = self.rollout = self.trials = None
        self.target = self.connection = None

    def gate(self, name, check, *args):
        try:
            value = check(*args)
        except HTTPException as exc:
            if self.fail_fast:
                raise
            detail = exc.detail if isinstance(exc.detail, dict) else {"message": str(exc.detail)}
            self.details["checks"][name] = {**detail, "status": "blocked"}
            return None
        self.details["checks"][name] = {"status": "pass"}
        return value

    def blocked(self):
        return any(check["status"] == "blocked" for check in self.details["checks"].values())

    def result(self):
        checks = self.details["checks"]
        blockers = [{"check": name, **detail} for name, detail in checks.items() if detail["status"] == "blocked"]
        return {**self.details, "status": "BLOCKED" if blockers else "READY", "blockers": blockers}


def assess(owner, task_id, rows, overrides, target_name=None, *, read_report, listing=False, for_upload=False, pending_snapshot=None):
    result = Assessment(task_id, fail_fast=for_upload)
    folder, _, name = task_id.rpartition("/")
    if target_name is not None:
        connection = result.gate("destination", destination.resolve, owner, target_name)
        if connection:
            result.target, result.connection = connection
            result.details.update(destination=target_name,
                                  storage_host=result.connection["host"],
                                  path=f"/mnt/oss-datasets/{owner}/{result.target}/{name}")

    result.source = result.gate("task", find_source, owner, task_id, folder or None, pending_snapshot)
    if result.source is None:
        return result
    upload = store.read_optional_json(config.task_dir(owner, task_id) / "upload.json", {})
    result.details["uploaded_at"] = upload.get("uploaded_at")
    raw = result.gate("metadata", metadata.read_config, result.source)
    if raw is not None:
        result.task_config = result.gate("metadata", metadata.validate, result.source, raw, overrides)

    review_id = result.gate("ladder", evidence.latest, task_id, upload, rows, "review")
    if review_id:
        result.details["review_run_id"] = review_id
        result.review = result.gate("ladder", evidence.review, read_report, task_id, review_id)

    rollout_id = result.gate("rollout", evidence.latest, task_id, upload, rows, "rollout")
    if rollout_id:
        result.details["rollout_run_id"] = rollout_id
        completed = result.gate("rollout", evidence.rollout, read_report, task_id, rollout_id)
        if completed:
            result.rollout, result.trials, mean, storage = completed
            result.details.update(n=len(result.trials), mean_at_n=mean,
                                  rewards=[trial["reward"] for trial in result.trials])
            result.gate("rollout", evidence.require_mixed_rewards, rollout_id, len(result.trials), mean)
    if for_upload and result.task_config is not None:
        result.gate("source_files", bundle.check_source, result.source)
    if not for_upload:
        result.details["checks"].setdefault("artifacts", {"status": "not_checked"})
    return result


def find_source(owner, task_id, folder, pending_snapshot=None):
    state.assert_available(owner, folder=folder, task_ids=[task_id], pending_snapshot=pending_snapshot)
    try:
        return store.find_task_payload(owner, task_id)
    except FileNotFoundError:
        state.fail("task_not_found", f"Task not found: {task_id}", 404)

