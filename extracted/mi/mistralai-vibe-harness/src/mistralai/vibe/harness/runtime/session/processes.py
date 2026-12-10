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

    A wait on the process server that fails in a way a quick retry does not fix, such as a
    bug in the process host, waits `retry_delay_seconds` before the next wait, and twice as
    long after each later such failure, up to `retry_delay_cap_seconds`, unless a state commit
    comes first. An idle Session so still learns of a process exit. With the defaults, the
    delays go 1 s, 2 s, 4 s and so on up to 256 s, then stay at 5 minutes: about 20 waits in
    the first hour of failures, then at most 12 an hour.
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
        targets: dict[str, ProcessDisposalTarget] = dict.fromkeys(commands, "running_record")
        for marker in abandoned_starts.values():
            if marker.process_id in targets:
                raise RuntimeError(
                    f"Background process {marker.process_id} is both a running record "
                    "and an abandoned start"
                )
            commands[marker.process_id] = marker.request.command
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
            _build_terminal_notification(record)
            for record in records.values()
            if record.is_terminal and not record.notification_submitted
        ]


def _build_terminal_notification(
    record: ProcessRecord,
) -> core_protocol.HarnessNotification:
    assert record.status != "running"
    level: Literal["info", "warning", "error"]
    if record.status in {"completed", "stopped"}:
        level = "info"
    elif record.status == "failed":
        level = "error"
    else:
        level = "warning"
    return core_protocol.HarnessNotification(
        id=f"background-process:{record.process_id}:terminal",
        source=core_protocol.BackgroundProcessNotificationSource(
            process_id=record.process_id,
            status=record.status,
            exit_code=record.exit_code,
        ),
        level=level,
        message=f"Background process {record.process_id} {record.status}",
        content=[],
    )


__all__ = ["BackgroundProcessSupervisor"]
