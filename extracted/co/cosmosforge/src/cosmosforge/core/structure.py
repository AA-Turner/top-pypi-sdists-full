"""Harbor task structure validation."""

from __future__ import annotations

from pathlib import Path
import tomllib


def check_structure(task_dir: Path) -> list[str]:
    if not task_dir.is_dir():
        return [f"not a directory: {task_dir}"]
    config_path = task_dir / "task.toml"
    if not config_path.is_file():
        return ["missing required file: task.toml"]
    try:
        config = tomllib.loads(config_path.read_text())
    except (OSError, ValueError) as exc:
        return [f"invalid task.toml: {exc}"]
    errors = []
    if not config.get("steps") and not (task_dir / "instruction.md").is_file():
        errors.append("missing required file: instruction.md")
    if not (task_dir / "environment").is_dir() and not config.get("environment", {}).get("docker_image"):
        errors.append("missing environment directory or environment.docker_image")
    return errors


MULTI_STAGE_ERROR = "Format error: multi-stage tasks (nonempty task.toml steps) are not supported by format, oracle-nop, or rollout."


def multi_stage_error(task_dir: Path) -> str | None:
    try:
        data = tomllib.loads((task_dir / "task.toml").read_text())
    except (OSError, ValueError):
        return None
    return MULTI_STAGE_ERROR if data.get("steps") else None


def require_single_stage(task_dir: Path) -> None:
    if error := multi_stage_error(task_dir):
        raise ValueError(error)
