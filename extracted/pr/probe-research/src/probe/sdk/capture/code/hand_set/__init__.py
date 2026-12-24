"""Git details somebody set by hand for a run's code. Front door: `capture_named_code` and what it takes."""

from __future__ import annotations

from .frozen_copy import check_repository
from .git_details import GitDetails, NamedCode, init_code
from .hand_set import HandSetSnapshot, capture_named_code
from .recorded_commit import RecordedCommitSnapshot
from .remote_commit import keep_remote_commits

__all__ = [
    "GitDetails", "HandSetSnapshot", "NamedCode", "RecordedCommitSnapshot", "capture_named_code", "check_repository",
    "init_code", "keep_remote_commits",
]  # fmt: skip
