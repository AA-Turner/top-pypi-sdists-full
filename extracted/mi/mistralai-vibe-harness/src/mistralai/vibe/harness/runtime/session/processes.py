"""Polling, reconciliation, notification, and disposal for Session processes."""

from dataclasses import dataclass
from typing import Literal

from pydantic import ValidationError

from ...core import protocol as core_protocol
from ..processes import (
    BACKGROUND_PROCESS_CHANGE_WAIT_MS,
    AbandonedProcessStart,
    BackgroundProcessGateway,
    BackgroundProcessOperationError,
    ProcessDisposalTarget,
    ProcessDisposeRequest,
    ProcessListRequest,
    ProcessRecord,
    ProcessStateUpdate,
    ProcessWaitRequest,
    orphan,
    reconcile_process_records,
)


@dataclass(frozen=True, slots=True)
class BackgroundNotificationPolicy:
    """Operator-owned retry limit for background process notifications (ADR 0044).

    Fixed per Runtime instance. An internal Harness setting for now: the Agents SDK does
    not export it, and the Session API does not carry it.
    """

    max_attempts: int = 5
    """How many times the Runtime tries to commit one notification after transient failures.

    5 by default. A transient failure is a full notification queue or a journal that refused
    the save; the Runtime waits 1 second before the second attempt, then twice as long each
    time, up to 30 seconds. After the last attempt, the notification stays pending: the next
    state commit schedules it again, and until then it does not keep the Session from being
    idle, so a Host may release the Session and a reopened Runtime tries again. A permanent
    failure, such as a notification Core rejects as invalid, is logged once and not retried by
    this Runtime instance, not even when it disposes the Session.
    """

    def __post_init__(self) -> None:
        if self.max_attempts < 1:
            raise ValueError("Background notification attempts must be positive")


DEFAULT_BACKGROUND_NOTIFICATION_POLICY = BackgroundNotificationPolicy()


@dataclass(frozen=True, slots=True)
class ProcessWatcherPolicy:
    """Operator-owned backoff of the process watcher after a failed wait (ADR 0044).

    Fixed per Runtime instance. An internal Harness setting for now: the Agents SDK does
    not export it, and the Session API does not carry it.

    A failed or cancelled wait on the process server (other than an invalid cursor or a lost or
    unavailable sandbox, which reconcile immediately) waits `retry_delay_seconds` before the
    next wait, and twice as long after each consecutive failure, up to
    `retry_delay_cap_seconds`, unless a state commit comes first. Brief blips still retry
    quickly while sustained outages slow down, and an idle Session still learns of a process
    exit once the sandbox recovers. With the defaults, the delays go 1 s, 2 s, 4 s and so on
    up to 256 s, then stay at 5 minutes: about 20 waits in the first hour of failures, then at
    most 12 an hour.
    """

    retry_delay_seconds: float = 1.0
    """The wait after the first failure in a row. 1 second by default."""

    retry_delay_cap_seconds: float = 300.0
    """The longest wait between two waits. 5 minutes by default."""

    def __post_init__(self) -> None:
        if self.retry_delay_seconds <= 0:
            raise ValueError("The process watcher's retry delay must be positive")
        if self.retry_delay_cap_seconds < self.retry_delay_seconds:
            raise ValueError("The process watcher's retry delay cap must not be below its delay")

    def retry_delay(self, failed_waits: int) -> float:
        """The wait before the next wait, after this many failed waits in a row."""

        # Bounded, as a power past the cap can grow too large for a float.
        doublings = min(failed_waits - 1, 64)
        return min(self.retry_delay_seconds * 2**doublings, self.retry_delay_cap_seconds)


DEFAULT_PROCESS_WATCHER_POLICY = ProcessWatcherPolicy()


class BackgroundProcessSupervisor:
    """Observe one Session process server and derive durable Runtime updates."""

    def __init__(self, gateway: BackgroundProcessGateway, *, limit: int) -> None:
        self._gateway = gateway
        self._limit = limit

    @staticmethod
    def needs_polling(
        records: dict[str, ProcessRecord],
        abandoned_starts: dict[str, AbandonedProcessStart],
    ) -> bool:
        return bool(abandoned_starts) or any(
            record.status == "running" for record in records.values()
        )

    async def wait_and_reconcile(
        self,
        *,
        session_id: str,
        records: dict[str, ProcessRecord],
        abandoned_starts: dict[str, AbandonedProcessStart],
        change_cursor: int,
        non_quiescent_action_ids: frozenset[str],
    ) -> ProcessStateUpdate:
        changed = await self._gateway.wait_changes(
            ProcessWaitRequest(
                session_id=session_id,
                after_cursor=change_cursor,
                wait_ms=BACKGROUND_PROCESS_CHANGE_WAIT_MS,
                limit=self._limit,
            )
        )
        listed = await self._gateway.list(
            ProcessListRequest(
                session_id=session_id,
                start_intent_process_ids=sorted(
                    marker.process_id for marker in abandoned_starts.values()
                ),
                limit=self._limit,
            )
        )
        unresolved_start_process_ids = set(listed.unresolved_start_process_ids)
        requested_start_process_ids = {marker.process_id for marker in abandoned_starts.values()}
        if (
            len(unresolved_start_process_ids) != len(listed.unresolved_start_process_ids)
            or not unresolved_start_process_ids <= requested_start_process_ids
        ):
            raise BackgroundProcessOperationError(
                "invalid_process_server_response",
                "process list returned an unexpected or duplicate unresolved start intent",
            )
        update = reconcile_process_records(
            records=records,
            abandoned_starts=abandoned_starts,
            observed=listed.processes,
            resolve_missing_starts=True,
            unresolved_start_process_ids=unresolved_start_process_ids,
            non_quiescent_action_ids=non_quiescent_action_ids,
        )
        update.change_cursor = changed.change_cursor
        return update

    async def dispose(
        self,
        *,
        session_id: str,
        records: dict[str, ProcessRecord],
        abandoned_starts: dict[str, AbandonedProcessStart],
    ) -> ProcessStateUpdate:
        commands = {
            record.process_id: record.command
            for record in records.values()
            if record.status == "running"
        }
        descriptions = {
            record.process_id: record.description
            for record in records.values()
            if record.status == "running"
        }
        targets: dict[str, ProcessDisposalTarget] = dict.fromkeys(commands, "running_record")
        for marker in abandoned_starts.values():
            if marker.process_id in targets:
                raise RuntimeError(
                    f"Background process {marker.process_id} is both a running record "
                    "and an abandoned start"
                )
            commands[marker.process_id] = marker.request.command
            descriptions[marker.process_id] = marker.description
            targets[marker.process_id] = "abandoned_start"
        targets = dict(sorted(targets.items()))
        try:
            result = await self._gateway.dispose_session(
                ProcessDisposeRequest(
                    session_id=session_id,
                    targets=targets,
                    limit=self._limit,
                )
            )
        except BackgroundProcessOperationError as error:
            if error.code not in {"sandbox_lost", "sandbox_unavailable"} or error.retryable:
                raise
            # A root may dispose the shared Sandbox before its surviving children close.
            return self.orphaned_update(records, abandoned_starts)
        observed: dict[str, ProcessRecord] = {}
        for projection in result.processes:
            if projection.process_id not in commands or projection.process_id in observed:
                raise BackgroundProcessOperationError(
                    "invalid_process_server_response",
                    "process disposal returned an unexpected or duplicate process ID",
                )
            try:
                record = ProcessRecord(
                    process_id=projection.process_id,
                    command=commands[projection.process_id],
                    status=projection.status,
                    exit_code=projection.exit_code,
                    description=descriptions[projection.process_id],
                )
                if record.status == "running":
                    record = record.model_copy(
                        update={
                            "status": "stopped" if result.shutdown_confirmed else "orphaned",
                            "exit_code": None,
                        }
                    )
                observed[projection.process_id] = record
            except ValidationError as error:
                raise BackgroundProcessOperationError(
                    "invalid_process_server_response",
                    "process disposal returned an invalid final status",
                ) from error
        if observed.keys() != targets.keys():
            raise BackgroundProcessOperationError(
                "invalid_process_server_response",
                "process disposal omitted one or more requested process IDs",
            )

        return ProcessStateUpdate(
            records=[observed[process_id] for process_id in targets],
            resolved_start_action_ids=list(abandoned_starts),
        )

    @staticmethod
    def orphaned_update(
        records: dict[str, ProcessRecord],
        abandoned_starts: dict[str, AbandonedProcessStart],
    ) -> ProcessStateUpdate:
        updates = [orphan(record) for record in records.values() if record.status == "running"]
        known_ids = {record.process_id for record in records.values()}
        updates.extend(
            ProcessRecord(
                process_id=marker.process_id,
                command=marker.request.command,
                status="orphaned",
                description=marker.description,
            )
            for marker in abandoned_starts.values()
            if marker.process_id not in known_ids
        )
        return ProcessStateUpdate(
            records=updates,
            resolved_start_action_ids=list(abandoned_starts),
        )

    @staticmethod
    def pending_notifications(
        records: dict[str, ProcessRecord],
    ) -> list[core_protocol.HarnessNotification]:
        return [
            build_terminal_notification(record)
            for record in records.values()
            if record.is_terminal and not record.notification_submitted
        ]


type TerminalProcessStatus = Literal["completed", "failed", "stopped", "orphaned"]


def _terminal_notification_level(
    status: TerminalProcessStatus,
) -> Literal["info", "warning", "error"]:
    if status in {"completed", "stopped"}:
        return "info"
    if status == "failed":
        return "error"
    return "warning"


def _build_process_notification(
    process_id: str,
    *,
    notification_id: str,
    status: TerminalProcessStatus,
    exit_code: int | None,
    message: str,
) -> core_protocol.HarnessNotification:
    return core_protocol.HarnessNotification(
        id=notification_id,
        source=core_protocol.BackgroundProcessNotificationSource(
            process_id=process_id,
            status=status,
            exit_code=exit_code,
        ),
        level=_terminal_notification_level(status),
        message=message,
        content=[],
    )


def build_terminal_notification(
    record: ProcessRecord,
) -> core_protocol.HarnessNotification:
    assert record.status != "running"
    return _build_process_notification(
        record.process_id,
        notification_id=f"background-process:{record.process_id}:terminal",
        status=record.status,
        exit_code=record.exit_code,
        message=f"Background process {record.process_id} {record.status}",
    )


def build_stopped_background_process_notification(
    process_id: str,
    *,
    exit_code: int | None = None,
) -> core_protocol.HarnessNotification:
    """Build the model-facing notification for a process stopped by ``stop_background_processes``.

    Uses its own ``:stopped`` ID rather than ``:terminal`` or ``:rewind`` because the runtime
    stopped the process directly outside a rewind, while keeping the process source and level so
    Core tracks delivery under the same bounded record budget.
    """
    return _build_process_notification(
        process_id,
        notification_id=f"background-process:{process_id}:stopped",
        status="stopped",
        exit_code=exit_code,
        message=(
            f"Background process {process_id} was stopped by the runtime. "
            "Start it again if you still need it."
        ),
    )


def build_rewind_background_process_notification(
    process_id: str,
    *,
    status: TerminalProcessStatus,
    exit_code: int | None,
    stopped_by_rewind: bool,
) -> core_protocol.HarnessNotification:
    """Build the model-facing notification for a finished process whose start survived a rewind.

    Uses its own ``:rewind`` ID because its wording can differ from the terminal notification's,
    while keeping the process source and terminal notice level so Core tracks delivery under the
    same bounded record budget.
    """
    if status == "completed":
        message = f"Background process {process_id} completed."
    elif status == "failed":
        message = f"Background process {process_id} failed."
    elif status == "stopped":
        message = (
            f"Background process {process_id} was stopped when the conversation was rewound. "
            "Start it again if you still need it."
            if stopped_by_rewind
            else f"Background process {process_id} stopped."
        )
    else:
        message = (
            f"The App Server can no longer manage background process {process_id} or confirm "
            "whether it is running, for example after it restarted, and its output is unavailable. "
            "If you still need it, check whether it is running before you start it again."
        )
    return _build_process_notification(
        process_id,
        notification_id=f"background-process:{process_id}:rewind",
        status=status,
        exit_code=exit_code,
        message=message,
    )


__all__ = [
    "BackgroundProcessSupervisor",
    "build_rewind_background_process_notification",
    "build_stopped_background_process_notification",
    "build_terminal_notification",
]
