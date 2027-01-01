"""Validate the delivery contract and apply explicit descriptive overrides."""

import math
import tomllib
from pathlib import PurePosixPath

from pydantic import BaseModel, ConfigDict, Field

from cosmosforge.server.storage import state

REQUIRED_FILES = ("README.md", "instruction.md", "environment/Dockerfile", "solution/solve.sh",
                  "tests/Dockerfile", "tests/test.sh")


class Overrides(BaseModel):
    model_config = ConfigDict(extra="forbid")

    domain: str | None = None
    field: str | None = None
    subfield: str | None = None
    method: str | None = None
    datasource: str | None = None
    expert_time_estimate_hours: float | None = None
    tags: list[str] | None = None


class CheckRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    folder: str
    task: str
    destination: str | None = None
    metadata: Overrides = Field(default_factory=Overrides)


class CollectRequest(CheckRequest):
    destination: str
    train: bool


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def positive(value):
    return type(value) in (float, int) and math.isfinite(value) and value > 0


def artifact_path(value, *, absolute=True):
    if not nonempty(value):
        raise ValueError("Artifact paths must be nonempty strings")
    path = PurePosixPath(value)
    if ((absolute and not path.is_absolute()) or ".." in path.parts
            or len(path.parts) <= int(path.is_absolute()) or "\\" in value):
        raise ValueError(f"Invalid artifact path: {value!r}")
    return PurePosixPath(*path.parts[int(path.is_absolute()):])


def read_config(source):
    try:
        return tomllib.loads((source / "task.toml").read_text())
    except (OSError, ValueError) as exc:
        state.fail("invalid_task_config", f"Cannot read task.toml: {exc}", 422)

def artifact_declarations(data):
    artifacts = data.get("artifacts")
    if not isinstance(artifacts, list) or not artifacts:
        raise ValueError("Declare at least one artifact")
    for item in artifacts:
        artifact_path(item.get("source") if isinstance(item, dict) else item)
        if isinstance(item, dict) and item.get("destination") is not None:
            artifact_path(item["destination"], absolute=False)
    return artifacts


def validate(source, data, overrides):
    errors = [f"Missing required file: {name}" for name in REQUIRED_FILES
              if not (source / name).is_file()]
    task, meta, env, agent, verifier = (data.setdefault(key, {}) for key in
                                        ("task", "metadata", "environment", "agent", "verifier"))
    if not all(isinstance(section, dict) for section in (task, meta, env, agent, verifier)):
        state.fail("invalid_task_config", "Expected TOML tables for task, metadata, environment, agent and verifier", 422)
    meta.update(overrides)
    if "tags" in overrides:
        task["keywords"] = overrides["tags"]
    if not nonempty(task.get("description")):
        errors.append("task.description must be nonempty")
    if data.get("steps"):
        errors.append("Multi-step tasks are not supported by collect")
    verifier_env = verifier.get("environment")
    if (not isinstance(verifier_env, dict) or verifier_env.get("network_mode") != "no-network"
            or verifier.get("environment_mode") != "separate"
            or verifier.get("network_mode", "no-network") != "no-network"):
        errors.append("Use a separate verifier with no-network")
    if not positive(verifier.get("timeout_sec")):
        errors.append("verifier.timeout_sec must be positive")
    if agent.get("timeout_sec") not in (10800, 28800):
        errors.append("agent.timeout_sec must be 10800 or 28800")
    for key in ("cpus", "memory_mb", "storage_mb", "build_timeout_sec"):
        if not positive(env.get(key)):
            errors.append(f"environment.{key} must be positive")
    gpus = env.get("gpus")
    if type(gpus) is not int or gpus not in (0, 1):
        errors.append("environment.gpus must be 0 or 1")
    elif gpus == 0 and any(positive(env.get(k)) and env[k] > cap for k, cap in
                           (("cpus", 4), ("memory_mb", 8192))):
        errors.append("CPU tasks are limited to 4 CPUs and 8192 MB of memory")
    elif gpus == 1:
        types = env.get("gpu_types")
        if not isinstance(types, list) or not types or not all(map(nonempty, types)) or env.get("backend") != "hosted":
            errors.append("GPU tasks require gpu_types and environment.backend = hosted")
    try:
        artifact_declarations(data)
    except ValueError as exc:
        errors.append(str(exc))
    from harbor.models.task.config import TaskConfig
    from pydantic import ValidationError

    try:
        TaskConfig.model_validate(data)
    except ValidationError as exc:
        errors.extend(f"{'.'.join(map(str, issue['loc']))}: {issue['msg']}" for issue in exc.errors())
    if errors:
        state.fail("invalid_task_config", " | ".join(errors), 422)
    return data
