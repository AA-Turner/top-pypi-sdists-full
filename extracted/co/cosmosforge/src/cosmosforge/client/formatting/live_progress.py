"""Render activity from the run response."""

import json
import re
from datetime import datetime, timezone


_DESCRIPTION = re.compile(r'"description"\s*:\s*("(?:[^"\\\x00-\x1f]|\\(?:["\\/bfnrt]|u[0-9a-fA-F]{4}))*")')
_EXCEPTION = re.compile(r"\b[A-Za-z_]\w*(?:Error|Exception): [^\r\n\"\\]+")


def run_progress(data, elapsed):
    """Show terminal task counts and average completions since submission."""
    from rich.console import Group
    from rich.progress_bar import ProgressBar
    from rich.text import Text

    completed, total = data["completed"], data["total"]
    errors, cancelled = data.get("error", 0), data.get("cancelled", 0)
    downloading = min(data.get("downloading", 0), data["running"])
    rate = f"{60 * completed / elapsed:.1f}/min" if elapsed >= 1 and completed else "—"
    return Group(
        Text(f"{data['state']} · {completed}/{total} complete · {errors} errors · "
             f"{cancelled} cancelled · {rate}"),
        ProgressBar(total=total, completed=completed + errors + cancelled),
        Text(f"{data['running'] - downloading} running · {downloading} downloading · "
             f"{data['queued']} queued · {int(elapsed)}s elapsed", style="dim"),
    )


def log_excerpt(progress):
    """Pick one readable line from the server's bounded, possibly clipped tail."""
    lines = progress.get("log_lines") or []
    source = progress.get("log_source", "")
    if source.endswith("claude-code.txt"):
        for line in reversed(lines):
            match = _DESCRIPTION.search(line)
            if match and (description := _single_line(json.loads(match[1]))):
                return description
    for line in reversed(lines):
        if progress.get("stage") == "Agent" and (error := _EXCEPTION.search(line)):
            return _single_line(error[0])
        # An agent JSON line may already be clipped on the left by the API.
        if not source.endswith("claude-code.txt") and not any(
                marker in line for marker in ('":', '","', "{", "}")):
            if excerpt := _single_line(line):
                return excerpt
    return ""


def _single_line(text):
    return " ".join("".join(char for char in text if char.isprintable() or char.isspace()).split())[:160]


def describe(entry, *, include_path=True, include_age=True):
    stage = {
        "docker_build": "Docker build",
        "image_pull": "Pulling image",
        "harbor_trial": "Harbor trial",
        "waiting_for_output": "Waiting for check output",
    }.get(entry["stage"], entry["stage"])
    parts = [f'{entry["check"]} · {stage}']
    if include_path and entry.get("path") not in (None, "."):
        parts.insert(0, entry["path"])
    if entry.get("dockerfile_line"):
        parts.append(f'{entry["dockerfile"]}:{entry["dockerfile_line"]}')
    if entry.get("docker_step"):
        parts.append(f'[{entry["docker_step"]}] {entry["instruction"]}')
    if rate := entry.get("download_bytes_per_second"):
        parts.append(f"download {_size(rate)}/s")
        if entry.get("total_bytes"):
            parts.append(f'{_size(entry["downloaded_bytes"])} / {_size(entry["total_bytes"])}')
    if include_age and (age := output_age(entry)):
        parts.append(f"last output {age}")
    return " | ".join(parts)


def output_age(entry, now=None):
    if not (stamp := entry.get("updated_at")):
        return None
    try:
        elapsed = max(0, int(((now or datetime.now(timezone.utc)) -
                              datetime.fromisoformat(stamp.replace("Z", "+00:00"))).total_seconds()))
    except (TypeError, ValueError):
        return None
    return f"{elapsed}s ago" if elapsed < 60 else f"{elapsed // 60}m {elapsed % 60}s ago"


def _size(value):
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1000 or unit == "GB":
            return f"{value:.1f} {unit}"
        value /= 1000
