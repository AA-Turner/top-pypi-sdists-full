"""A job that joined its launcher's run records its own packages and machine (agent feedback D59): the launcher often
runs elsewhere, with another environment. Global rank 0, once per job, off the script's thread."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from probe.generated.code_state import CHANGES_NOT_READ, GIT_UNREADABLE, NOT_CHECKED, NOT_TRACKED, TRACKED

from ... import errors
from ...capture.code.diff import NO_ANSWER, CodeSnapshot, CodeState
from ...capture.code.diff.diff import OPEN_TIMEOUT_SECONDS
from .record_route import has_queued_record
from .saved_code import load_recorded_code
from .snapshot_queue import BackgroundCapture

#: Set to `<run>:<epoch>` once a job recorded itself: a worker or a second `probe.init()` of the same attempt inherits it.
RECORDED_ENV = "PROBE_JOB_RECORDED"
#: A run in one of these takes the job's own code when it has any.
_NO_CODE_STATES = (NOT_TRACKED, GIT_UNREADABLE)
#: A run is made once its launcher has read what it could, by a clock that may be another machine's.
_LAUNCH_SECONDS = OPEN_TIMEOUT_SECONDS + 5
_UNANSWERED = CodeState(NOT_CHECKED)

#: Set by a launcher for its command, to `<run>:<epoch>`, once it recorded a commit: that record may still be on its way.
LAUNCH_CODE_ENV = "PROBE_LAUNCH_CODE_RECORDED"


def build_attempt(run: Any) -> str:
    return f"{run.id}:{getattr(run, 'write_epoch', None) or ''}"


def start_job_record(run: Any, should_snapshot: bool | None, *, is_first_rank: bool) -> None:
    """``should_snapshot``: `probe.init(snapshot=)`. True records the code too; False, or `PROBE_AUTO_SNAPSHOT=0`, nothing."""
    is_wanted = should_snapshot if should_snapshot is not None else os.environ.get("PROBE_AUTO_SNAPSHOT", "1") != "0"
    attempt = build_attempt(run)
    if not is_wanted or not is_first_rank or os.environ.get(RECORDED_ENV) == attempt:
        return
    os.environ[RECORDED_ENV] = attempt
    run._job_record = JobRecord(run, is_code_forced=should_snapshot is True)
    run._job_record.start()


class JobRecord(BackgroundCapture):
    """Records the job's packages and machine; and its code when the script asked for it, or the run has none and this
    folder is a git checkout or somebody named its commit. A run nobody snapshotted gets this folder's code whatever it
    is, so one that git does not track is marked (D77)."""

    def __init__(self, run: Any, *, is_code_forced: bool) -> None:
        super().__init__()
        self._run_handle = run
        self._is_code_forced = is_code_forced

    def _capture_rest(self) -> None:
        run = self._run_handle
        if not run._is_taking_sections():
            return  # an older server would replace the launch's whole record with this
        state = self._read_code_state()
        if self._is_code_forced or state is _UNANSWERED or _is_code_missing(state):
            recorded = _load_unread_code(run) if _is_unread(state) and not self._is_code_forced else None
            captured = run._capture_snapshot(cwd=None, is_env_optional=True, timeout=OPEN_TIMEOUT_SECONDS,
                                             since=recorded.since if recorded is not None else None)  # fmt: skip
            if self._should_record_code(captured.code, state, recorded):
                if not self.queue(lambda: run._queue_snapshot(captured, None)):
                    captured.code.close()
                return
            captured.code.close()
            captured.code = None
        else:
            captured = run._capture_machine()
        if self.queue(lambda: run._queue_record(captured)) and not run._client.async_writes:
            run._send_queued_code(should_raise=False)

    def _should_record_code(self, code: CodeSnapshot, state: CodeState | None, recorded: _UnreadCode | None = None) -> bool:
        if state is _UNANSWERED and not (self._is_code_forced and code.repositories):
            code.mark_unanswered()
            return True
        # Only a commit read here beats the one a run has: a named one may hold other files than ran.
        if not _is_code_missing(state):
            return self._is_code_forced and not code.is_set_by_hand
        if _is_unread(state) and not self._is_code_forced:
            return recorded is not None and recorded.is_same(code)
        is_unmarked = state is None or state.reason == NO_ANSWER  # nobody has said yet that git does not have this code
        return is_unmarked or self._is_code_forced or bool(code.repositories) or code.is_set_by_hand

    def _read_code_state(self) -> CodeState | None:
        """What the run says of its code; None when nobody snapshotted it, `_UNANSWERED` when Probe did not say."""
        if os.environ.get(LAUNCH_CODE_ENV) == build_attempt(self._run_handle):
            return CodeState(TRACKED)
        client, run_id = self._run_handle._client, self._run_handle.id
        try:
            row = client.get_run(run_id)
            state = row.get("code_state")
            if state:
                return CodeState(state.get("state") or TRACKED, state.get("reason"))
            is_recorded = _has_code_record(client, row)
        except Exception:  # noqa: BLE001 -- Probe did not answer
            return _UNANSWERED
        # A launcher on this machine shares the outbox: its record is on its way.
        is_recorded = is_recorded or has_queued_record(client, run_id, should_scan_any_size=True)
        return CodeState(TRACKED) if is_recorded else None


def _has_code_record(client: Any, row: dict[str, Any]) -> bool:
    """Whether the run's record says something of its code, as an older launcher's does with no `code_state`. The hardware
    monitor's, which lands first when nobody took a snapshot, holds the machine alone."""
    if not row.get("env_ref"):
        return False
    try:
        record = client.transport.get(f"/v1/execution-records/{row['env_ref']}")
    except errors.NotFoundError:  # a run token reads no record: every snapshot also leaves how the run was launched
        launch = (row.get("metadata") or {}).get("launch")
        return isinstance(launch, dict) and bool(launch.get("process"))
    return bool((record or {}).get("code"))


@dataclass(frozen=True)
class _UnreadCode:
    """The code of a run whose launcher had no time to read its changes."""

    head: str
    #: Before the launcher began to read (nanoseconds since the epoch).
    since: int

    def is_same(self, code: CodeSnapshot) -> bool:
        """Whether ``code``, read here by a job, is what the launcher would have recorded: its commit, and every change
        known to be from before."""
        is_known = bool(code.repositories) and not code.has_unread_changes and not code.has_late_files
        return is_known and code.repositories[0].head == self.head


def _load_unread_code(run: Any) -> _UnreadCode | None:
    """None when Probe does not say it: then what is recorded stands."""
    try:
        head = load_recorded_code(run._client, run.id).get("head")
        created_at = datetime.fromisoformat(run._client.get_run(run.id)["created_at"].replace("Z", "+00:00"))
    except (errors.RosError, KeyError, ValueError, AttributeError):
        return None
    return _UnreadCode(head, int((created_at.timestamp() - _LAUNCH_SECONDS) * 1e9)) if head else None


def _is_code_missing(state: CodeState | None) -> bool:
    """Whether the job's own code is wanted: nobody recorded any, or an earlier attempt could not ask, or git had no time
    for the launcher's changes."""
    is_unanswered = state is not None and (state.state, state.reason) == (NOT_CHECKED, NO_ANSWER)
    return state is None or state.state in _NO_CODE_STATES or is_unanswered or _is_unread(state)


def _is_unread(state: CodeState | None) -> bool:
    return state is not None and CHANGES_NOT_READ in (state.reason or "")
