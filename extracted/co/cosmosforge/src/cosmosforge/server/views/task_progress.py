"""Read a bounded, structured progress snapshot from the current attempt."""

import os
import re
from concurrent.futures import ThreadPoolExecutor
from itertools import islice
from pathlib import Path
from stat import S_ISREG

from cosmosforge.core.internal_analysis import MODEL_CHECKS
from cosmosforge.server import store

BUILD_STAGES = {
    "build-remote.log": "Build",
    "build-upstream-acr.log": "Build",
    "build-mirrors.log": "Build",
    "build-mirrors-pypi-fallback.log": "Build",
    "build-overseas.log": "Build",
    "compose.log": "Compose build",
    "overlay.log": "Add runtime files",
    "pull-remote.log": "Pull base image",
    "pull-mirrors.log": "Pull base image",
    "pull-upstream.log": "Pull base image",
    "upstream-acr.log": "Prepare base image",
    "push.log": "Push to registry",
    "trial.log": "Harbor trial",
    "job.log": "Harbor job",
    "result.json": "Harbor job",
    "test-stdout.txt": "Verifier",
    "test-stderr.txt": "Verifier",
    "oracle.txt": "Oracle",
    "codex.txt": "Agent",
    "claude-code.txt": "Agent",
    "pi.txt": "Agent",
}
TRIAL_DIRS = ("cosmosforge-eval", "cosmosforge-rollout", "cosmosforge-rubrics")
STEP = re.compile(r"^(#\d+) (\[[\w ./:-]{1,64}\]) ([A-Za-z]+)(?:\s+(.*))?$")
TRANSFER = re.compile(r"^(#\d+) transferring (?:context|dockerfile|dockerfile contents): "
                      r"(\d+(?:\.\d+)?)(B|kB|MB|GB) (\d+(?:\.\d+)?)s(?: done)?$")
PACKAGE = re.compile(r"^(?:(?:python3? -m )?pip3? install|uv (?:pip )?install|"
                     r"(?:apt-get|apt) (?:install|update)|npm (?:install|ci)|apk add)\b")
UNITS = {"B": 1, "kB": 1000, "MB": 1000**2, "GB": 1000**3}
_OBSERVERS = ThreadPoolExecutor(max_workers=16, thread_name_prefix="task-progress")


def fill(run_id, tasks):
    from cosmosforge.server.views.resources.live_logs import ContainerInventory

    active = [task for task in tasks if task["state"] == "running"]
    inventory = ContainerInventory()
    observed = _OBSERVERS.map(lambda task: current(run_id, task, inventory=inventory), active)
    for task, progress in zip(active, observed):
        if progress:
            task["progress"] = progress


def _directories(path, limit):
    if path.is_symlink():
        return
    try:
        with os.scandir(path) as entries:
            for entry in islice(entries, limit):
                if entry.is_dir(follow_symlinks=False):
                    yield Path(entry.path)
    except OSError:
        return


def _candidates(root):
    bases = [root]
    for check in ("oracle-nop", *MODEL_CHECKS):
        bases.append(root / check)
        for retry in _directories(root / "retries" / check, 4):
            bases.extend((retry, retry / check))
    for base in bases:
        yield from _build_logs(base / "build")
        for role in ("agent", "verifier"):
            yield from _build_logs(base / "build" / role, role)
        for name in TRIAL_DIRS:
            job = base / name
            yield job / "job.log", None
            yield job / "result.json", None
            for trial in _directories(job, 24):
                yield trial / "trial.log", None
                for folder, names in (("verifier", ("test-stdout.txt", "test-stderr.txt")),
                                      ("agent", ("oracle.txt", "codex.txt", "claude-code.txt", "pi.txt"))):
                    for name in names:
                        yield trial / folder / name, None
                yield from _build_logs(trial / "build")


def _build_logs(path, role=None):
    if not path.is_dir() or path.is_symlink():
        return
    try:
        with os.scandir(path) as entries:
            for entry in islice(entries, 32):
                if entry.name in BUILD_STAGES and entry.is_file(follow_symlinks=False):
                    yield Path(entry.path), role
    except OSError:
        return


def _build_step(lines, data):
    steps, transfers = {}, {}
    current = None
    for line in lines:
        if match := STEP.fullmatch(line):
            vertex, label, instruction, args = match.groups()
            if instruction == "RUN" and (package := PACKAGE.match(args or "")):
                instruction += " " + package[0]
            steps[vertex] = f"{label} {instruction}"
            transfers.pop(vertex, None)
            current = vertex
        if match := TRANSFER.fullmatch(line):
            vertex, amount, unit, seconds = match.groups()
            steps.setdefault(vertex, "Transfer build context" if "context:" in line else "Transfer Dockerfile")
            transfers[vertex] = (*transfers.get(vertex, ())[-1:],
                                 (float(amount) * UNITS[unit], float(seconds)))
            current = vertex
        elif line.startswith("#") and (" DONE " in line or " CACHED" in line or " ERROR:" in line):
            transfers.pop(line.split()[0], None)
    if current in steps:
        data["step"] = steps[current]
    if current in transfers:
        samples = transfers[current]
        amount, seconds = samples[-1]
        data["transferred_bytes"] = int(amount)
        if len(samples) == 2:
            amount -= samples[0][0]
            seconds -= samples[0][1]
        if seconds > 0 and amount > 0:
            data["bytes_per_second"] = round(amount / seconds)


def _describe(path, lines, data):
    if path.name == "push.log":
        if any(re.fullmatch(r"[^ ]+: digest: sha256:[0-9a-f]{64} size: \d+", line) for line in lines):
            data["step"] = "Image published"
        elif any(line.startswith("Starting registry push") or line.endswith(": Pushed") for line in lines):
            data["step"] = "Uploading image layers"
            pushed = sum(line.endswith(": Pushed") for line in lines)
            if pushed:
                data["step"] = f"Uploading image layers ({pushed} pushed)"
        else:
            data["step"] = "Waiting for a registry push slot"
    elif path.name in {"trial.log", "job.log"}:
        for line in reversed(lines):
            if "Collecting main service artifacts" in line:
                data["step"] = "Last log: collecting main-container artifacts (current phase unconfirmed)"
                break
    else:
        _build_step(lines, data)


def current(run_id, task, *, inventory=None):
    job_key = task.get("job_key", task["task_id"])
    attempt_id = task.get("attempt_id")
    if not attempt_id:
        return None
    root = store.harbor_dir(run_id, job_key, attempt_id)
    try:
        root = root.resolve(strict=True)
        if not root.is_relative_to(store.harbor_dir(run_id, job_key).parent.absolute()):
            return None
    except (OSError, RuntimeError):
        return None
    latest = None
    for path, role in _candidates(root):
        try:
            # Resolve intermediate symlinks before inspecting a task artifact.
            parent = path.parent.resolve(strict=True)
            if not parent.is_relative_to(root):
                continue
            path = parent / path.name
            info = path.lstat()
        except (OSError, RuntimeError):
            continue
        if S_ISREG(info.st_mode) and (latest is None or info.st_mtime_ns > latest[0].st_mtime_ns):
            latest = info, path, role
    if latest is None:
        return None
    info, path, role = latest
    data = {"stage": BUILD_STAGES[path.name], "updated_at": info.st_mtime}
    if role:
        data["role"] = role
    if path.suffix in {".log", ".txt"}:
        try:
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(fd, "rb") as stream:
                info_now = os.fstat(stream.fileno())
                if S_ISREG(info_now.st_mode):
                    start = max(0, info_now.st_size - 16384)
                    stream.seek(start)
                    lines = stream.read(16384).decode(errors="replace").splitlines()
                    _describe(path, lines[bool(start):], data)
                    from cosmosforge.server.views.resources.live_logs import clean
                    data["log_lines"] = clean(lines[bool(start):])
                    data["log_source"] = str(path.relative_to(root))
        except OSError:
            pass
    if path.name in {"trial.log", "job.log", "result.json"} or path.suffix == ".txt":
        from cosmosforge.server.views.resources import progress
        trial = path.parent.parent if path.suffix == ".txt" else path.parent
        if path.name != "trial.log" and path.suffix != ".txt":
            trials = list(_directories(path.parent, 24))
            trials = [item for item in trials if not (item / "result.json").is_file()]
            if trials:
                trial = max(trials, key=lambda item: item.stat().st_mtime)
        from cosmosforge.server.views.resources.live_logs import ContainerInventory, sample
        if observed := sample(root, inventory if inventory is not None else ContainerInventory()):
            return observed
        if path.suffix == ".txt" and data.get("log_lines"):
            data["step"] = str(path.relative_to(trial))
            return data
        if detail := progress.artifacts(root, trial):
            return {**data, **detail}
        data["step"] = "Live log unavailable; last recorded event"
    return data
