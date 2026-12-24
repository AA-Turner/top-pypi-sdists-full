"""The code a run already has on Probe, for a commit somebody names after the run (agent feedback D66 b, D67)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from probe.generated.code_state import FOLDER_ID_KEY, SNAPSHOT_ID_KEY

from ... import errors
from ...capture.code import SnapshotError
from ...capture.code.diff import CaptureOptions, CodeSnapshot
from ...capture.code.hand_set import GitDetails, HandSetSnapshot, RecordedCommitSnapshot
from ....foundation.safe_warn import safe_warn
from .record_route import has_queued_code, has_queued_record, load_queued_row_meta


def load_recorded_code(client: Any, run_id: str) -> dict[str, Any]:
    """The `code` section of the run's record. Raises when Probe does not answer: a commit is never compared with
    nothing."""
    return _read_code(_load_recorded_run(client, run_id))


@dataclass(frozen=True)
class RecordedCode:
    """A run's `code` section, and its `code_state` as a snapshot's row says it."""

    code: dict[str, Any]
    state: dict[str, Any]


def load_kept_code(client: Any, run_id: str, details: GitDetails) -> RecordedCode | None:
    """What the run recorded, when ``details`` may not replace it: only `probe.init()` or the machine named them, and
    files nobody compared may be others than ran. None when nothing would be lost. Raises when Probe does not answer."""
    found = _load_recorded_run(client, run_id)
    code = _read_code(found)
    base = str(code.get("base_commit") or "").lower()
    is_named_before = base == details.commit and bool(code.get(SNAPSHOT_ID_KEY)) and not has_own_commit(code)
    if not base or is_named_before:
        return None
    safe_warn.warn(
        f"probe: this run's code is already recorded as commit {base[:12]}, so {details.commit[:12]}, which "
        "probe.init() or PROBE_GIT_COMMIT names, does not replace it.", stacklevel=4)  # fmt: skip
    state = (found.get("run") or {}).get("code_state") or {}
    return RecordedCode(code, {key: state.get(key) for key in ("state", "reason", "checked")})


def _read_code(found: dict[str, Any]) -> dict[str, Any]:
    return (found.get("execution_record") or {}).get("code") or {}


def _load_recorded_run(client: Any, run_id: str) -> dict[str, Any]:
    """The run and its record, its writes still in the outbox sent first."""
    if getattr(client, "journal", None) is not None and _is_waiting(client, run_id):
        client.flush(run_ref=run_id)
        if _is_waiting(client, run_id):
            raise errors.TransportError("the run's own code record is still in the outbox; nothing was changed")
    return client.run_reproduce(run_id)


def _is_waiting(client: Any, run_id: str) -> bool:
    return has_queued_record(client, run_id, should_scan_any_size=True) or has_queued_code(
        client, run_id, should_count_held=False
    )


def has_own_commit(code: dict[str, Any]) -> bool:
    """Whether the run recorded a commit where its code was, with what differed: nothing named later replaces those
    unless it holds the same files. A commit set by hand is not one."""
    return bool(code.get(SNAPSHOT_ID_KEY) and code.get("tree_id"))


def check_same_files(code: dict[str, Any], captured: CodeSnapshot) -> None:
    """`SnapshotError` when a copy read now is not what a run with its own commit ran."""
    if has_own_commit(code) and captured.build_record_code().get("tree_id") != code["tree_id"]:
        base = str(code.get("base_commit") or "")[:12]
        raise SnapshotError(
            f"this run's code is recorded as commit {base} and its changes, and {captured.root} holds other files. "
            "Nothing was changed"
        )


def load_saved_code(
    client: Any, run_id: str, code: dict[str, Any], details: GitDetails, *, is_fenced: bool, launch: dict[str, Any] | None = None
) -> CodeSnapshot:
    """``code`` (`load_recorded_code`) with the named commit: the run's own commit and diff when it has them, else its
    saved file list, judged with the command in the run's ``launch`` block."""
    if code and not code.get(SNAPSHOT_ID_KEY):
        raise SnapshotError("an earlier Probe saved this run's code itself, so it needs no commit")
    options = CaptureOptions(is_fenced=is_fenced, argv=read_launch_command(launch) or ())
    row = _load_row_meta(client, run_id, code)
    if has_own_commit(code):
        return RecordedCommitSnapshot(options, details, code, row)
    files = [file for file in code.get("files") or [] if isinstance(file, dict) and file.get("path")]
    is_whole = code.get("is_file_list_whole") is not False
    held = [entry for entry in row.get("skipped") or [] if isinstance(entry, dict)]
    folder = str(_read_process(launch).get("cwd") or "")
    saved = HandSetSnapshot(folder, options, details, is_named_for_run=True, files=files, is_file_list_whole=is_whole, held=held)
    saved.folder_id = code.get(FOLDER_ID_KEY)  # the run's, not a folder of the same name on this machine
    return saved


def _read_process(launch: Any) -> dict[str, Any]:
    """The launch block's `process`; empty when either is not an object: a run's metadata is any client's text."""
    process = launch.get("process") if isinstance(launch, dict) else None
    return process if isinstance(process, dict) else {}


def read_launch_command(launch: Any) -> list[str] | None:
    """The command a run recorded at its start; None when it has none."""
    argv = _read_process(launch).get("argv")
    return [str(word) for word in argv] if isinstance(argv, list) and argv else None


def _load_row_meta(client: Any, run_id: str, code: dict[str, Any]) -> dict[str, Any]:
    """The snapshot's row, which waits in the outbox while its diffs do. Raises when it is nowhere to be read: written
    again without what it says, it would lose the held files."""
    snapshot_id = code.get(SNAPSHOT_ID_KEY)
    if not snapshot_id:
        return {}
    queued = load_queued_row_meta(client, run_id, snapshot_id)  # first: it may land meanwhile
    if queued is not None:
        return queued
    rows = client.list_run_artifacts(run_id, kind="code_snapshot") or []
    rows = rows.get("items", rows) if isinstance(rows, dict) else rows
    metas = [row.get("meta") or {} for row in rows]
    found = next((meta for meta in metas if meta.get(SNAPSHOT_ID_KEY) == snapshot_id), None)
    if found is None:
        raise errors.TransportError(
            "the run's code snapshot is still in the outbox of the computer it started on; nothing was changed")  # fmt: skip
    return found
