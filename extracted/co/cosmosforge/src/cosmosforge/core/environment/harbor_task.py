"""Adapt legacy local task names to Harbor's package schema."""

import errno
import os
import re
import shutil
import tomllib
from pathlib import Path

import tomli_w


def normalize_task_name(data: dict) -> bool:
    package = data.get("task")
    name = package.get("name") if isinstance(package, dict) else None
    if isinstance(name, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name) and ".." not in name:
        package["name"] = f"local/{name}"
        return True
    return False


def normalize_task_config(data: dict) -> bool:
    changed = normalize_task_name(data)
    environment = data.get("environment")
    verifier = data.get("verifier")
    if not isinstance(environment, dict) or not isinstance(verifier, dict):
        return changed
    verifier_env = verifier.get("environment")
    build_timeout = environment.get("build_timeout_sec")
    if (isinstance(verifier_env, dict) and "build_timeout_sec" not in verifier_env
            and type(build_timeout) in (int, float) and build_timeout > 600):
        verifier_env["build_timeout_sec"] = build_timeout
        changed = True
    if isinstance(verifier_env, dict):
        # Harbor treats a partial verifier table as a separate configuration,
        # not an overlay. Preserve explicit limits, but do not accidentally
        # turn a network-only override into an unlimited verifier container.
        for field in ("cpus", "memory_mb", "storage_mb"):
            value = environment.get(field)
            if field not in verifier_env and type(value) in (int, float) and value > 0:
                verifier_env[field] = value
                changed = True
    return changed


def load_task_config(task_dir: Path):
    from harbor.models.task.config import TaskConfig

    data = tomllib.loads((task_dir / "task.toml").read_text())
    normalize_task_config(data)
    return TaskConfig.model_validate(data)


def copy_task(task_dir: Path, destination: Path) -> None:
    def copy_file(source: str, target: str) -> str:
        try:
            os.link(source, target)
            return target
        except OSError as exc:
            if exc.errno != errno.EXDEV:
                raise
            return shutil.copy2(source, target)

    shutil.copytree(task_dir, destination, copy_function=copy_file, symlinks=True)


def write_task_config(path: Path, data: dict) -> None:
    source = tomli_w.dumps(data)
    # The staged config may be a hard link or symlink to the uploaded file.
    path.unlink()
    path.write_text(source)


def stage_harbor_task(task_dir: Path, destination: Path, *, transform=None) -> Path:
    path = task_dir / "task.toml"
    if not path.is_file():
        return task_dir
    data = tomllib.loads(path.read_text())
    changed = normalize_task_config(data)
    if transform is not None:
        changed = transform(data) or changed
    if not changed:
        return task_dir
    copy_task(task_dir, destination)
    write_task_config(destination / path.name, data)
    return destination
