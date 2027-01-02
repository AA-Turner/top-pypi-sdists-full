"""Select owner-scoped, same-upload evidence for one scientific review."""

import fcntl
import json
import shutil
import time
from contextlib import contextmanager

from fastapi import HTTPException

from cosmosforge import config
from cosmosforge.server import store
from cosmosforge.server.collect.evidence import report_for, report_reader


def sources(owner, tasks, traces, *, pinned=None):
    versions = {task: store.read_optional_json(config.task_dir(owner, task) / "upload.json", {})
                for task in tasks}
    found = {task: {"uploaded_at": v.get("uploaded_at"), "mode": traces} for task, v in versions.items()}
    records = [(pinned, "rollout", set(tasks))] if pinned else store.owner_run_records(owner)
    for run_id, kind, members in records:
        relevant = members.intersection(versions)
        if not relevant or (kind == "rollout" and traces == "off"):
            continue
        try:
            meta = store.load_run_meta(store.validate_name(run_id))
        except FileNotFoundError:
            continue
        if meta.get("user") != owner:
            continue
        if kind == "rollout":
            role = "rollout"
        elif "oracle-nop" in meta.get("checks", []):
            role = "baseline"
        else:
            continue
        for record in meta.get("task_provenance", []):
            task = record.get("task_id")
            if task not in relevant:
                continue
            upload = record.get("upload") or {}
            current = versions[task]
            if not current.get("uploaded_at") or current["uploaded_at"] != upload.get("uploaded_at"):
                continue
            if current.get("content_hash") and current["content_hash"] != upload.get("content_hash"):
                continue
            candidate = (meta.get("started_at") or "", run_id)
            if candidate > found[task].get(role, ("", "")):
                found[task][role] = candidate
    return found


def copy_trial(root, entry, destination):
    path = root / (entry.get("trace") or "")
    if path.name != "trajectory.json" or path.parent.name != "agent":
        raise ValueError("Missing retained trajectory")
    if not path.resolve().is_relative_to(root.resolve()) or path.is_symlink() or not path.is_file():
        raise ValueError("Invalid retained trajectory location")
    destination.mkdir()
    target = destination / path.name
    shutil.copyfile(path, target)
    steps = json.loads(target.read_bytes())["steps"]
    ids = [step["step_id"] for step in steps]
    if not ids or any(type(i) is not int for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("Invalid ATIF steps")
    images = path.parent / "images"
    if images.is_symlink():
        raise ValueError("Invalid trajectory images")
    if images.exists():
        if any(p.is_symlink() or not (p.is_file() or p.is_dir()) for p in images.rglob("*")):
            raise ValueError("Unsafe trajectory attachment")
        shutil.copytree(images, destination / "images")
    return {**{k: entry[k] for k in ("model", "harness", "source_run") if k in entry},
            "index": entry["index"], "reward": entry.get("reward"), "step_ids": ids,
            "file": f"{destination.name}/trajectory.json", "bytes": target.stat().st_size,
            "agent_steps": sum(step.get("source") == "agent" for step in steps)}


def audit_trial(root, entry, destination):
    from cosmosforge.core.agent_usage import PARTIAL_CLAUDE_LOG

    base = {k: entry[k] for k in ("index", "reward", "error", "harness", "model", "source_run") if k in entry}
    base.setdefault("reward", None)
    base["step_ids"] = []
    try:
        path = root / (entry.get("trace") or "")
        if path.name == PARTIAL_CLAUDE_LOG and path.parent.name == "agent":
            if path.resolve() != path or not path.is_relative_to(root) or ".." in path.parts or not path.is_file():
                raise ValueError("Invalid partial trace")
            destination.mkdir()
            shutil.copyfile(path, destination / path.name)
            return {**base, "state": "partial", "file": f"{destination.name}/{path.name}"}
        return {**base, **copy_trial(root, entry, destination), "state": "included"}
    except (ValueError, KeyError, TypeError, AttributeError, OSError):
        shutil.rmtree(destination, ignore_errors=True)
        return {**base, "state": "missing"}


def prepare(owner, task, source, destination, *, audit=False):
    destination.mkdir()
    upload = store.read_optional_json(config.task_dir(owner, task) / "upload.json", {})
    if upload.get("uploaded_at") != source["uploaded_at"]:
        raise ValueError("Task upload changed after analysis submission")
    read = report_reader(owner)
    manifest = {"uploaded_at": source["uploaded_at"], "mode": source["mode"], "trials": [], "baseline": {"status": "missing"},
                "trace_status": "disabled" if source["mode"] == "off" else "missing"}
    for role in ("baseline", "rollout"):
        if role not in source:
            continue
        run_id = source[role][1]
        manifest[role + "_run_id"] = run_id
        try:
            _, report, _ = report_for(read, task, run_id, role)
            if role == "baseline":
                check = next(c for c in report["checks"] if c["name"] == "oracle-nop")
                runs = report["runs"]
                rewards = {r["agent"]: r["reward"] for r in runs if not r.get("error")}
                good = check["status"] == "passed" and rewards == {"oracle": 1, "nop": 0}
                manifest["baseline"] = {"status": "passed" if good else "unverified", "rewards": rewards}
                continue
            trials = sorted(report["trials"], key=lambda item: item["index"])
            if not trials or [t["index"] for t in trials] != list(range(1, report["n"] + 1)):
                raise ValueError("Incomplete rollout trial inventory")
            root = config.run_dir(run_id)
            if audit:
                if any(type(t["index"]) is not int or not ((type(t.get("reward")) in (int, float)
                       and 0 <= t["reward"] <= 1) or (t.get("reward") is None and t.get("error"))) for t in trials):
                    raise ValueError("Audit requires a final reward for each trial")
                rows = [audit_trial(root.resolve(), t, destination / f"trial-{t['index']}") for t in trials]
                manifest.update(trials=rows, imported=bool(report.get("imported")), harness=report.get("harness"), model=report.get("model"),
                                trace_status="complete" if all(t["state"] == "included" for t in rows) else "partial")
                continue
            manifest["trials"] = [copy_trial(root, t, destination / f"trial-{t['index']}")
                                  for t in trials]
            manifest.update(trace_status="complete", imported=bool(report.get("imported")), harness=report.get("harness"), model=report.get("model"))
        except (HTTPException, ValueError, OSError, KeyError, TypeError, StopIteration) as exc:
            if audit and role == "rollout":
                raise ValueError(f"Trace audit needs a completed rollout for {task} ({run_id})") from exc
            if role == "rollout":
                for path in destination.glob("trial-*"):
                    shutil.rmtree(path)
                manifest["trace_status"] = "unavailable"
            manifest[role + "_gap"] = type(exc).__name__
    if audit and not manifest["trials"]:
        raise ValueError(f"No current rollout for {task}")
    if source["mode"] == "required" and manifest["trace_status"] != "complete":
        raise ValueError(f"No complete latest rollout for {task} ({manifest.get('rollout_run_id', 'none')})")
    (destination / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest


@contextmanager
def preparation_slot():
    """Bound concurrent evidence reads across processes on this worker host."""
    root = config.SERVER_ROOT / "tbs-preparation"
    root.mkdir(exist_ok=True)
    while True:
        for index in range(8):
            with (root / str(index)).open("a") as slot:
                try:
                    fcntl.flock(slot, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    continue
                yield
                return
        time.sleep(0.25)
