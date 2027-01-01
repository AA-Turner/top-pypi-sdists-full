"""Keep a rollout's Harbor trajectory or its available partial checkpoint."""

import json
import logging
import shutil
from pathlib import Path
from stat import S_ISREG
from tempfile import NamedTemporaryFile

from cosmosforge.core.agent_usage import PARTIAL_CLAUDE_LOG, PARTIAL_CLAUDE_LOG_MAX_BYTES

TRAJECTORY = "trajectory.json"
_log = logging.getLogger(__name__)


def _has_content(path: Path, *, max_bytes: int | None = None) -> bool:
    try:
        info = path.lstat()
    except OSError:
        return False
    return (S_ISREG(info.st_mode) and info.st_size > 0
            and (max_bytes is None or info.st_size <= max_bytes))


def _existing(path):
    if not _has_content(path):
        return None
    try:
        data = json.loads(path.read_bytes())
        if (not isinstance(data, dict) or not isinstance(data.get("steps"), list)
                or not any(isinstance(step, dict) and step.get("source") == "agent" for step in data["steps"])):
            return None
        if data.get("schema_version"):
            from harbor.models.trajectories.trajectory import Trajectory
            Trajectory.model_validate(data)
        return data
    except (ValueError, OSError, TypeError, RecursionError):
        return None


def _recover(stream, trace, task_dir, previous=None):
    from harbor.models.task.task import strip_canary
    from .claude_trace import convert

    prompt = Path(task_dir) / "instruction.md" if task_dir else None
    instruction = strip_canary(prompt.read_text()) if prompt and _has_content(prompt) else ""
    data = convert(stream, instruction)
    if previous and _partial(data) and len(data["steps"]) <= len(previous["steps"]):
        return previous
    out = NamedTemporaryFile("w", dir=trace.parent, delete=False)
    tmp = Path(out.name)
    try:
        with out:
            json.dump(data, out, ensure_ascii=False, allow_nan=False)
        if _existing(tmp) != data:
            raise ValueError("ATIF round trip failed")
        tmp.replace(trace)
    finally:
        tmp.unlink(missing_ok=True)
    return data


def _partial(data):
    metrics = data.get("final_metrics")
    extra = metrics.get("extra") if isinstance(metrics, dict) else None
    return isinstance(extra, dict) and extra.get("partial") is True


def retain_trajectory(trial_dir: Path, *, task_dir=None) -> dict:
    """Prefer native Harbor ATIF. Keep a raw checkpoint only if recovery fails."""
    agent = trial_dir / "agent"
    fields = {"trace": None}
    if trial_dir.is_symlink() or agent.is_symlink() or not agent.is_dir():
        return fields
    trace = agent / TRAJECTORY
    keep = {TRAJECTORY, "images"}
    streams = [agent / name for name in (PARTIAL_CLAUDE_LOG, "claude-code.txt")
               if _has_content(agent / name, max_bytes=PARTIAL_CLAUDE_LOG_MAX_BYTES)]
    data = _existing(trace)
    if streams:
        if not data:
            # ACK checkpoints can outlive an interrupted download. Docker uses stdout.
            for stream in streams:
                try:
                    data = _recover(stream, trace, task_dir, data)
                    if not _partial(data):
                        break
                except Exception as exc:
                    _log.warning("Claude ATIF recovery failed for %s (%s)", stream, type(exc).__name__)
        if not data:
            fields["partial_trace"] = str(streams[0])
            keep.add(streams[0].name)
    if data and _partial(data):
        fields["partial_trace"] = str(trace)
    elif data or (not streams and _has_content(trace)):
        fields["trace"] = str(trace)
    try:
        for path in agent.iterdir():
            # Harbor's Codex and Pi traces can reference files in images/.
            if path.name in keep:
                continue
            if path.is_dir() and not path.is_symlink():
                shutil.rmtree(path)
            else:
                path.unlink(missing_ok=True)
    except OSError:
        _log.exception("Could not remove temporary agent logs for %s", trial_dir)
    return fields


def clean_attempt(root: Path) -> None:
    """Clean remaining logs after a worker has fenced the entire attempt."""
    for job in root.glob("cosmosforge-rollout*"):
        if not job.is_symlink() and job.is_dir():
            for trial in job.iterdir():
                retain_trajectory(trial)
