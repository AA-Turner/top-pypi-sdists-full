"""The marks that say whether a run wrote a file: its last change against the run's start and end.

The server reads `written_during_run` (`app/projects/lineage/version_sql.py`): false draws no "produces" link."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any, Mapping

from .hashing import get_newest_times

#: Filesystem timestamp granularity.
START_SLACK_SECONDS = 1.0
#: A run writes its last files as it closes, and the end is Probe's clock while a file's time is this machine's.
END_SLACK_SECONDS = 60.0


def get_changed_at(path: str | os.PathLike, started_at: float | None = None) -> float | None:
    """When the file last changed (seconds since the epoch); None when it cannot be read here. A folder changed when
    its newest file did: its own time stays the same when a file in it is rewritten. ``started_at``, a run's start:
    when only a folder's time is after it, that one, since files copied or moved in keep their old times."""
    try:
        own = os.stat(path).st_mtime
    except OSError:
        return None
    if not os.path.isdir(path):
        return own
    newest_file, newest_folder, is_complete = get_newest_times(path)
    if newest_file is None or newest_folder is None:  # empty, or a folder this user may not list
        return own if newest_file is None else newest_file
    if not is_complete:  # too big to read whole: every sign of a change counts
        return max(newest_file, newest_folder)
    is_file_older = started_at is not None and not is_after_start(newest_file, started_at)
    return newest_folder if is_file_older and is_after_start(newest_folder, started_at) else newest_file


def to_timestamp(value: Any) -> float | None:
    """A run row's time as seconds since the epoch; None when it holds none."""
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp() if isinstance(value, str) else None
    except ValueError:
        return None


def make_write_marks(changed_at: float | None, is_written: bool) -> dict[str, Any]:
    marks: dict[str, Any] = {"written_during_run": is_written}
    if changed_at is not None:
        marks["written_at"] = datetime.fromtimestamp(changed_at, tz=timezone.utc).isoformat()
    return marks


def is_after_start(changed_at: float, started_at: float) -> bool:
    return changed_at >= started_at - START_SLACK_SECONDS


def is_before_end(changed_at: float, run: Mapping[str, Any]) -> bool:
    """Whether the file last changed before ``run`` (its row) ended; True while it has not."""
    ended_at = to_timestamp(run.get("ended_at"))
    return ended_at is None or changed_at <= ended_at + END_SLACK_SECONDS
