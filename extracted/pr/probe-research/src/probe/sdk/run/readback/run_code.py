"""Rebuild the code of a run stored as a commit and its diffs: find and download the diffs, then `restore_commit`."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

from ....generated.code_state import DIFF_PATH_KEY, DIFFERS, MAX_CODE_DIFF_BYTES, NOT_CHECKED, SET_BY_HAND, make_agent_fix
from .commit_restore import DownloadedDiff, RestoreError, has_commit_and_diff, restore_commit

#: Nobody found these commits to hold the files that ran.
_UNPROVEN_STATES = (SET_BY_HAND, NOT_CHECKED, DIFFERS)


def restore_run_code(
    client: Any, run_id: str, dest: str, *, is_dry: bool = False, can_replace: bool = False
) -> dict[str, Any]:
    """`restore_commit` of a run's code with the diffs its server holds, both from one answer: a snapshot landing
    between two reads would give one's commit and the other's diffs. Raises `RestoreError` with what to do when the
    run's code was never one git can rebuild. `code_note`: the commit is not proven to be what ran."""
    record = client.run_reproduce(run_id)
    code = (record.get("execution_record") or {}).get("code") or {}
    if not code.get("base_commit"):
        raise RestoreError(_explain_no_commit((record.get("run") or {}).get("code_state")))
    diffs = [_download_diff(client, row) for row in record.get("code_diffs") or []]
    result = restore_commit(code, dest, diffs, is_dry=is_dry, can_replace=can_replace)
    state = (record.get("run") or {}).get("code_state") or {}
    if state.get("state") in _UNPROVEN_STATES:
        result |= {"code_note": state.get("text"), "tree_matches": False}
    return result


def _explain_no_commit(state: dict[str, Any] | None) -> str:
    if not state:
        return "this run has no commit on record, so its code cannot be rebuilt"
    fix = f" If its folder still holds the same code: {make_agent_fix(state['fix'])}." if state.get("fix") else ""
    return f"{state.get('text')}: this run's code was not stored and cannot be rebuilt.{fix}"


def _download_diff(client: Any, row: dict[str, Any]) -> DownloadedDiff:
    """One stored diff, its bytes checked against the hash its row names (the record names the same one)."""
    folder = str(row.get("apply_in") or ".")
    with tempfile.TemporaryDirectory(prefix="probe-restore-") as scratch:
        target = os.path.join(scratch, "diff.gz")
        got = client.download_artifact_to(row["id"], target, max_bytes=MAX_CODE_DIFF_BYTES)
        if got.get("sha256") != row.get("content_hash"):
            raise RestoreError(f"the stored diff {row.get('name')} is not the file that was uploaded")
        data = Path(target).read_bytes()
    path = (row.get("meta") or {}).get(DIFF_PATH_KEY)
    return DownloadedDiff(data, str(row["content_hash"]), "" if folder == "." else folder, path)


__all__ = ["RestoreError", "has_commit_and_diff", "restore_run_code"]
