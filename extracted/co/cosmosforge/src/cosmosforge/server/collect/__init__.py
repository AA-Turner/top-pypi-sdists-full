"""Collect and query qualified Harbor training task packages."""

import tempfile
from pathlib import Path

from cosmosforge import config
from cosmosforge.server import store
from cosmosforge.server.storage import state

from . import bundle, destination, eligibility, evidence


def collect(owner, request):
    with tempfile.TemporaryDirectory(prefix="cf-collect-", dir=destination.staging_dir()) as scratch:
        with state.lock(owner, timeout=5):
            task_id = eligibility.task_id_for(owner, request.folder, request.task)
            overrides = request.metadata.model_dump(exclude_none=True)
            rows = evidence.candidates(owner, {task_id}).get(task_id, ())
            checked = eligibility.assess(owner, task_id, rows, overrides, request.destination,
                                         read_report=evidence.report_reader(owner, for_upload=True), for_upload=True)
            details = checked.details
            receipt = {key: details[key] for key in ("task_id", "uploaded_at", "review_run_id",
                                                      "rollout_run_id", "destination", "n", "mean_at_n")}
            receipt["metadata_overrides"] = overrides
            package = Path(scratch) / request.task
            bundle.build(package, checked.source, checked.task_config, checked.review, checked.rollout,
                         checked.trials, config.run_dir(details["rollout_run_id"]), receipt)
            bundle.write_json(package / "collect-manifest.json", receipt)
        operation = destination.publish(package, checked.target, checked.connection, scratch, receipt)
        return {**receipt, "path": details["path"], "storage_host": details["storage_host"],
                "operation_id": operation}


def check(owner, request):
    task_id = eligibility.task_id_for(owner, request.folder, request.task)
    rows = evidence.candidates(owner, {task_id}).get(task_id, ())
    return eligibility.assess(owner, task_id, rows, request.metadata.model_dump(exclude_none=True),
                              request.destination, read_report=evidence.report_reader(owner)).result()


def list_eligibility(owner, folder, show):
    if folder is not None:
        state.valid(folder)
        if folder not in store.list_folders(owner):
            state.fail("folder_not_found", f"Folder not found: {folder}", 404)
    task_ids = store.list_tasks(owner)
    # A filed default task takes precedence over the legacy unfiled ID.
    visible = set(task_ids)
    task_ids = [task_id for task_id in task_ids
                if ("/" in task_id or f"default/{task_id}" not in visible)
                and (folder is None or (task_id.rpartition("/")[0] or "default") == folder)]
    candidates = evidence.candidates(owner, set(task_ids))
    read_report = evidence.report_reader(owner)
    pending_snapshot = state.pending_targets(owner)
    items = []
    for task_id in task_ids:
        item = eligibility.assess(owner, task_id, candidates.get(task_id, ()), {}, read_report=read_report, listing=True,
                                  pending_snapshot=pending_snapshot).result()
        if show == "all" or item["status"].lower() == show:
            items.append(item)
    return {"items": items}
