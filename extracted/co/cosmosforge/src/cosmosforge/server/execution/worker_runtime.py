"""Run one Harbor task in a cancellable process group."""

from __future__ import annotations

import json
import logging
import os
import random
import signal
import subprocess
import sys
import threading
import time
from contextlib import suppress
from pathlib import Path

from cosmosforge.core.k8s.capacity_wait import CapacityWait, WAIT_REASONS
from cosmosforge.core.rollouts.trace import clean_attempt
from cosmosforge.server.execution import task_runner
from cosmosforge.server.store import harbor_dir as attempt_root

_logger = logging.getLogger(__name__)
_cleanup_slots = threading.BoundedSemaphore(4)


class UnfencedAttempt(RuntimeError):
    """Keep the queue slot until orphaned Harbor resources are confirmed stopped."""


def _attempt_process_groups(root: Path, attempt_id: str) -> set[int]:
    groups = set()
    marker = str(root).encode()
    for entry in os.scandir("/proc"):
        if not entry.name.isdigit() or int(entry.name) == os.getpid():
            continue
        try:
            command = (Path(entry.path) / "cmdline").read_bytes()[:32768]
            arguments = command.split(b"\0")
            executable = Path(arguments[0].decode(errors="replace")).name
            is_runner = False
            runner_module = next((name for name in (
                b"cosmosforge.server.execution.task_runner",
                b"cosmosforge.server.task_runner",  # Attempts started before the package move.
            ) if name in arguments), None)
            if runner_module is not None:
                index = arguments.index(runner_module)
                try:
                    spec = json.loads(arguments[index + 1])
                    is_runner = (spec.get("attempt_id") == attempt_id
                                 and attempt_root(spec["run_id"], spec["task_id"],
                                                  attempt_id) == root)
                except (IndexError, ValueError, KeyError, TypeError):
                    pass
            is_harbor_child = executable in {"harbor", "docker", "docker-compose"}
            is_push = executable == "timeout" and any(
                arg.startswith(b"COSMOSFORGE_PUSH_LOG=" + marker + b"/") for arg in arguments[1:]
            )
            if not is_runner and not is_push and not (is_harbor_child and marker in command):
                continue
            groups.add(os.getpgid(int(entry.name)))
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
    return groups


def _docker(*args: str, timeout: int) -> subprocess.CompletedProcess | None:
    try:
        return subprocess.run(["docker", *args], capture_output=True, text=True,
                              timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None


def _attempt_containers(root: Path) -> list[str] | None:
    if not root.exists():
        return []
    listed = _docker("ps", "-a", "--format", "{{.ID}}", timeout=10)
    if listed is None or listed.returncode:
        return None
    ids = listed.stdout.splitlines()
    if not ids:
        return []
    inspected = _docker("inspect", *ids, timeout=20)
    if inspected is None or inspected.returncode:
        return None
    try:
        containers = json.loads(inspected.stdout)
    except json.JSONDecodeError:
        return None
    trial_names = {path.parent.name.lower() for path in root.rglob("trial.log")}
    found = []
    for container in containers:
        labels = container.get("Config", {}).get("Labels") or {}
        compose_paths = " ".join(str(value) for key, value in labels.items()
                                 if key.startswith("com.docker.compose.project."))
        name = container.get("Name", "").lower()
        if str(root) in compose_paths or any(trial in name for trial in trial_names):
            found.append(container["Id"])
    return found


def active_resources(run_id: str, task_id: str, attempt_id: str) -> bool | None:
    root = attempt_root(run_id, task_id, attempt_id)
    if _attempt_process_groups(root, attempt_id):
        return True
    if (root / "k8s-attempt.json").is_file():
        from cosmosforge.core.k8s.cluster import attempt_resources
        return attempt_resources(root)
    containers = _attempt_containers(root)
    return None if containers is None else bool(containers)


def cleanup_networks(root: Path) -> bool:
    if not root.exists():
        return True
    from cosmosforge.server.execution.networks import cleanup

    return cleanup(root)


def stop_attempt(run_id: str, task_id: str, attempt_id: str, *, process=None) -> bool:
    with _cleanup_slots:
        if process is not None and process.poll() is None:
            for sig, timeout in ((signal.SIGTERM, 2), (signal.SIGKILL, 5)):
                with suppress(ProcessLookupError):
                    os.killpg(process.pid, sig)
                try:
                    process.wait(timeout=timeout)
                    break
                except subprocess.TimeoutExpired:
                    continue
        return _stop_attempt(run_id, task_id, attempt_id)


def _stop_attempt(run_id: str, task_id: str, attempt_id: str) -> bool:
    root = attempt_root(run_id, task_id, attempt_id)
    groups = _attempt_process_groups(root, attempt_id)
    for sig in (signal.SIGTERM, signal.SIGKILL):
        if not groups:
            break
        for group in groups:
            with suppress(ProcessLookupError):
                os.killpg(group, sig)
        for _ in range(10):
            groups = _attempt_process_groups(root, attempt_id)
            if not groups:
                break
            time.sleep(0.2)
    if groups:
        return False
    if (root / "k8s-attempt.json").is_file():
        from cosmosforge.core.k8s.cluster import attempt_resources
        if attempt_resources(root, delete=True) is None:
            return False
        for _ in range(20):
            if attempt_resources(root) is False:
                return True
            time.sleep(0.25)
        return False
    containers = _attempt_containers(root)
    if containers is None:
        return False
    if containers:
        removed = _docker("rm", "-f", *containers, timeout=30)
        if removed is None or removed.returncode:
            return False
    for _ in range(20):
        state = active_resources(run_id, task_id, attempt_id)
        if state is False:
            return cleanup_networks(root)
        if state is None:
            return False
        time.sleep(0.25)
    return False


def run_isolated(job: dict, settings: dict) -> tuple[dict | None, str | None]:
    from cosmosforge.server.queue import job_queue

    run_id, task_id, attempt_id = job["run_id"], job["task_id"], job["attempt_id"]
    root = attempt_root(run_id, task_id, attempt_id)
    spec = {"run_id": run_id, "task_id": task_id, "owner": job["owner"],
            "kind": job["kind"], "settings": settings, "attempt_id": attempt_id}
    result_path = task_runner.result_path(run_id, task_id, attempt_id)
    result_path.parent.mkdir(parents=True, exist_ok=True)
    with (result_path.parent / "worker.log").open("ab") as log:
        process = subprocess.Popen([sys.executable, "-m", "cosmosforge.server.execution.task_runner",
                                    json.dumps(spec)], stdout=log, stderr=subprocess.STDOUT,
                                   start_new_session=True)
        try:
            if not job_queue.attach_runner(run_id, task_id, attempt_id, process.pid):
                if not stop_attempt(run_id, task_id, attempt_id):
                    raise UnfencedAttempt(f"could not stop unclaimed attempt {attempt_id}")
                if job["kind"] == "rollout":
                    clean_attempt(root)
                return None, "attempt superseded before runner started"
            check_failed = False
            while process.poll() is None:
                try:
                    cancelled = job_queue.poll_cancellation(run_id, task_id, attempt_id)
                    check_failed = False
                except job_queue.connection_errors:
                    if not check_failed:
                        _logger.warning("queue cancellation check unavailable for %s/%s; "
                                        "runner will continue", run_id, task_id)
                    check_failed = True
                    cancelled = False
                if cancelled:
                    if not stop_attempt(run_id, task_id, attempt_id, process=process):
                        raise UnfencedAttempt(f"could not stop cancelled attempt {attempt_id}")
                    process.wait(timeout=5)
                    if job["kind"] == "rollout":
                        clean_attempt(root)
                    return None, "cancelled by user"
                time.sleep(random.uniform(4, 6))
            # finish() checks cancellation atomically when it saves the result.
            if active_resources(run_id, task_id, attempt_id) is not False:
                if not stop_attempt(run_id, task_id, attempt_id):
                    raise UnfencedAttempt(f"Harbor resources remain for attempt {attempt_id}")
            if job["kind"] == "rollout":
                clean_attempt(root)
            if not settings.get("k8s") and not cleanup_networks(root):
                raise UnfencedAttempt(f"networks remain for attempt {attempt_id}")
            if not result_path.is_file():
                return None, f"worker exited {process.returncode} without a result"
            data = json.loads(result_path.read_text())
            if data.get("capacity_wait") in WAIT_REASONS:
                raise CapacityWait(data["capacity_wait"])
            return data.get("report"), data.get("error")
        except (UnfencedAttempt, CapacityWait):
            raise
        except Exception:
            if not stop_attempt(run_id, task_id, attempt_id):
                raise UnfencedAttempt(f"could not fence attempt {attempt_id}")
            if job["kind"] == "rollout":
                clean_attempt(root)
            raise
