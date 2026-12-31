"""A Session's background processes as clients see them through the Session API."""

from collections.abc import AsyncIterator, Awaitable, Callable

from ...app_server.session import (
    BackgroundProcess,
    BackgroundProcessesUpdatedEvent,
    BackgroundProcessOutputChunk,
)
from ...app_server.session.transport import BackgroundProcessErrorCode
from ..processes import (
    LOST_PROCESS_CODES,
    BackgroundProcessGateway,
    BackgroundProcessOperationError,
    ProcessOutputRequest,
    ProcessOutputResult,
    ProcessRecord,
    ProcessStopRequest,
    orphan,
    validate_process_output_page,
)
from .events.state import SessionEventBatch
from .state import RuntimeSessionState

_CLIENT_OUTPUT_CHUNK_BYTES = 64_000  # The process server's largest page.
# Short, so a closing Runtime ends a quiet stream soon.
_CLIENT_OUTPUT_WAIT_MS = 5_000


class ProcessControlError(RuntimeError):
    """A client's stop or output read failed; hosts raise their own error with this `code`."""

    def __init__(self, code: BackgroundProcessErrorCode, message: str, *, process_id: str) -> None:
        super().__init__(message)
        self.code: BackgroundProcessErrorCode = code
        self.process_id = process_id


class ProcessOutputInterruptedError(RuntimeError):
    """The Runtime closed while a client followed a process's output, before the output ended."""


def public_background_processes(state: RuntimeSessionState) -> list[BackgroundProcess]:
    """The processes this run tracks, as clients see them, oldest start first.

    The list comes from the run's process records, not from the sandbox. A revived run starts
    with no records, so it lists none of the processes an earlier run left running.
    """
    processes = [
        public_background_process(state, record) for record in state.process_records.values()
    ]
    return sorted(processes, key=lambda process: (process.started_at, process.process_id))


def public_background_process(
    state: RuntimeSessionState, record: ProcessRecord
) -> BackgroundProcess:
    """One record as clients see it; one saved before start times reads as started with the
    Session."""
    started_at = record.started_at_unix_ms
    return BackgroundProcess(
        process_id=record.process_id,
        command=record.command,
        description=record.description,
        status=record.status,
        exit_code=record.exit_code,
        started_at=state.event_producer.session_created_at if started_at is None else started_at,
    )


def append_background_processes_update(
    draft: RuntimeSessionState, *, previous: list[BackgroundProcess], emitted_at: int
) -> None:
    """Queue `background_processes_updated` in `draft` if its list differs from `previous`."""
    processes = public_background_processes(draft)
    if processes == previous:
        return
    producer = draft.event_producer
    draft.event_outbox.append(
        SessionEventBatch(
            batch_id=(
                f"{draft.session_id}:batch:{producer.counted_id_part(producer.next_batch_sequence)}"
            ),
            emitted_at=emitted_at,
            events=[BackgroundProcessesUpdatedEvent(processes=processes)],
        )
    )
    producer.next_batch_sequence += 1


class BackgroundProcessControl:
    """Stop one Session's processes and follow their output for clients.

    `gateway` is `None` when the Session has background processes turned off.
    """

    def __init__(
        self,
        *,
        gateway: BackgroundProcessGateway | None,
        limit: int,
        state: Callable[[], RuntimeSessionState],
        commit: Callable[[ProcessRecord], Awaitable[None]],
        closing: Callable[[], bool],
    ) -> None:
        self._gateway = gateway
        self._limit = limit
        self._state = state
        self._commit = commit
        self._closing = closing

    async def stop(self, process_id: str, *, request_key: str) -> BackgroundProcess:
        """Stop a process and return it once it has ended; an ended process is returned as is.

        A retry with the same ``request_key`` gets the first result. A failure that leaves the
        process as it was, such as a timeout, fails as ``process_unavailable``.
        """
        self._ensure_open()
        record = self._require(process_id)
        if record.is_terminal:
            return public_background_process(self._state(), record)
        if self._gateway is None:
            raise _unreachable(process_id, "background processes are turned off")
        # A client stop has no tool call to take its process-server identity from.
        stop_id = f"client-stop:{process_id}:{request_key}"
        try:
            result = await self._gateway.stop(
                ProcessStopRequest(
                    session_id=self._state().session_id,
                    action_id=stop_id,
                    call_id=stop_id,
                    process_id=process_id,
                    limit=self._limit,
                )
            )
        except BackgroundProcessOperationError as error:
            # As for the model's stop: after an indeterminate stop, nobody knows how it ended.
            if error.code in LOST_PROCESS_CODES | {"indeterminate_process_operation"}:
                await self._commit(orphan(record))
            raise _unreachable(process_id, str(error)) from error
        if result.process_id != process_id:
            raise _unreachable(process_id, "process stop returned an unexpected process ID")
        stopped = record.model_copy(update={"status": result.status, "exit_code": result.exit_code})
        await self._commit(stopped)
        state = self._state()
        return public_background_process(state, state.process_records.get(process_id, stopped))

    async def follow_output(
        self,
        process_id: str,
        *,
        after_cursor: str | None,
        stopped: Callable[[], bool] = lambda: False,
    ) -> AsyncIterator[BackgroundProcessOutputChunk]:
        """Yield a process's output written so far, then new output, until the chunk whose
        ``ended`` is true. Raises ``ProcessOutputInterruptedError`` if the Runtime closes or
        ``stopped`` turns true first; both are checked between reads."""
        self._ensure_open()
        record = self._require(process_id)
        if self._gateway is None or record.status == "orphaned":
            raise _output_unavailable(process_id)
        offset = _decode_cursor(after_cursor, process_id)
        while not self._closing() and not stopped():
            request = ProcessOutputRequest(
                session_id=self._state().session_id,
                process_id=process_id,
                cursor=offset,
                wait_ms=_CLIENT_OUTPUT_WAIT_MS,
                max_bytes=_CLIENT_OUTPUT_CHUNK_BYTES,
                limit=self._limit,
            )
            try:
                result = await self._gateway.output(request)
                validate_process_output_page(request, result)
            except BackgroundProcessOperationError as error:
                if error.code == "invalid_cursor":
                    raise ProcessControlError(
                        "invalid_cursor", str(error), process_id=process_id
                    ) from error
                if error.code not in LOST_PROCESS_CODES:
                    raise _unreachable(process_id, str(error)) from error
                # Re-read: supervision may have recorded how the process ended meanwhile.
                current = self._require(process_id)
                if not current.is_terminal:
                    await self._commit(orphan(current))
                raise _output_unavailable(process_id) from error
            ended = result.status != "running" and result.next_cursor >= result.bytes_available
            if result.next_cursor > offset or ended:
                yield _chunk(result, ended=ended)
            if ended:
                return
            offset = result.next_cursor
        raise ProcessOutputInterruptedError(
            f"The stream closed while following background process {process_id!r}"
        )

    def _ensure_open(self) -> None:
        if self._closing():
            raise RuntimeError("Session Runtime is closed")

    def _require(self, process_id: str) -> ProcessRecord:
        record = self._state().process_records.get(process_id)
        if record is None:
            raise ProcessControlError(
                "process_not_found",
                f"The Session has no background process {process_id!r}",
                process_id=process_id,
            )
        return record


def _unreachable(process_id: str, reason: str) -> ProcessControlError:
    return ProcessControlError(
        "process_unavailable",
        f"Background process {process_id!r} cannot be reached: {reason}",
        process_id=process_id,
    )


def _output_unavailable(process_id: str) -> ProcessControlError:
    return ProcessControlError(
        "process_output_unavailable",
        f"The output of background process {process_id!r} is no longer available",
        process_id=process_id,
    )


def _decode_cursor(cursor: str | None, process_id: str) -> int:
    if cursor is None:
        return 0
    if not cursor.isascii() or not cursor.isdecimal():
        raise ProcessControlError(
            "invalid_cursor",
            f"The cursor is not a valid cursor for the output of background process {process_id!r}",
            process_id=process_id,
        )
    return int(cursor)


def _chunk(result: ProcessOutputResult, *, ended: bool) -> BackgroundProcessOutputChunk:
    # A process server started from an older helper bundle sends only decoded text, which
    # cannot give back the raw bytes the cursor counts.
    if result.output_base64 is None:
        raise _output_unavailable(result.process_id)
    return BackgroundProcessOutputChunk(
        output_base64=result.output_base64,
        cursor=str(result.next_cursor),
        truncated_before=result.truncated_before,
        ended=ended,
    )
