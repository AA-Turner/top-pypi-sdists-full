import asyncio
import json
import logging
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Annotated, Literal, Self
from uuid import uuid4

from blokhus_common.wire import LegacyName, WireModel
from pydantic import BaseModel, Field, TypeAdapter
from websockets.asyncio.client import ClientConnection
from websockets.exceptions import ConnectionClosed
from websockets.protocol import State

from . import _transport
from ._generated import sandboxes_api as api, wire_models as wire
from .errors import (
    ApiError,
    SandboxNotFound,
    SandboxSDKError,
    TerminalConnectionError,
    TerminalExitedError,
)

logger = logging.getLogger(__name__)

if TYPE_CHECKING:
    from types import TracebackType

# An exited shell must close its stream within this margin.
_EOF_MARGIN_S = 5.0
# The API rejects larger scripts, which would leave the action unconfirmed.
_SCRIPT_MAX_BYTES = 2 * 1024 * 1024
# As in the Go and TypeScript SDKs; other closes, such as 1008 or 1009, are final.
_RETRYABLE_CLOSE_CODES = frozenset({1000, 1001, 1006, 1011, 1012, 1013})
_NOT_STARTED_CODES = frozenset({"script_disk_full", "script_stage_failed"})


class _Opened(WireModel):
    type: Literal["opened"]
    session_id: Annotated[str, LegacyName("sessionId")]
    pid: int
    output_offset: Annotated[int, LegacyName("outputOffset")]
    holds_paused: bool = False


class _Exited(WireModel):
    type: Literal["exit"]
    exit_code: Annotated[int, LegacyName("exitCode")]
    output_offset: Annotated[int, LegacyName("outputOffset")]


class _ScriptCompleted(WireModel):
    type: Literal["script_completed"]
    action_id: Annotated[int, LegacyName("actionId")] = Field(gt=0, strict=True)
    output_offset: Annotated[int, LegacyName("outputOffset")] = Field(ge=0, strict=True)
    outcome: Literal["exit", "syntax_error", "timed_out"]
    exit_code: Annotated[int, LegacyName("exitCode")] = Field(strict=True)
    shell_ready: Annotated[bool, LegacyName("shellReady")] = Field(strict=True)


class _Error(BaseModel):
    type: Literal["error"]
    code: str
    message: str
    retryable: bool
    # Older servers omit the status.
    status: int = 502


class _Truncated(BaseModel):
    type: Literal["truncated"]
    offset: int


_FRAME: TypeAdapter[_Opened | _Exited | _ScriptCompleted | _Error | _Truncated] = (
    TypeAdapter(
        Annotated[
            _Opened | _Exited | _ScriptCompleted | _Error | _Truncated,
            Field(discriminator="type"),
        ]
    )
)


@dataclass(frozen=True)
class _PendingAction:
    action_id: int
    payload: str
    completion: asyncio.Future[_ScriptCompleted]


@dataclass(frozen=True)
class TerminalScriptResult:
    output: bytes
    outcome: Literal["exit", "syntax_error", "timed_out"]
    exit_code: int
    shell_ready: bool
    # Output the guest no longer retained when a cut connection resumed; `output`
    # holds what was received before and after the gap.
    lost_bytes: int = 0

    @property
    def output_complete(self) -> bool:
        return self.lost_bytes == 0


class TerminalScriptError(SandboxSDKError):
    """Completion is unconfirmed; output is partial and input must not be replayed.

    A `terminal_code` of `script_disk_full` or `script_stage_failed` means the
    script did not start.
    """

    def __init__(
        self, detail: ApiError, *, output: bytes, terminal_code: str | None = None
    ) -> None:
        super().__init__(detail, terminal_code=terminal_code)
        self.output = output


class _TerminalEOFError(SandboxSDKError):
    """The shell exited; transport failure does not invalidate completed actions."""


def _failure(
    message: str,
    *,
    retryable: bool = False,
    status: int = 502,
    terminal_code: str | None = None,
) -> SandboxSDKError:
    error_type = TerminalConnectionError if retryable else SandboxSDKError
    return error_type(
        ApiError(status=status, message=message), terminal_code=terminal_code
    )


def _json(frame: BaseModel) -> str:
    return json.dumps(
        frame.model_dump(mode="json", exclude_unset=True, warnings=False),
        ensure_ascii=False,
    )


class TerminalConnection:
    """Async PTY with resumable output and non-replayable raw input.

    Use one output consumer. Disconnecting leaves the shell running. Managed
    scripts recover automatically using ordered guest-deduplicated actions;
    receive and send reattach at the output offset after a retryable
    disconnect; input that was written is never replayed. Unread output beyond
    `ClientConfig.output_limit_bytes` is dropped and counted as lost.
    process_id is a Blokhus handle, not a Linux PID.
    """

    def __init__(
        self,
        target: _transport.Target,
        *,
        rows: int,
        cols: int,
        hold_paused: bool = False,
        user: str | None = None,
    ) -> None:
        self._target = target
        self._config = target.config
        self._hold_paused = hold_paused
        self._user = user
        self.holds_paused = False
        self._rows = rows
        self._cols = cols
        self._connection: ClientConnection | None = None
        self._reader: asyncio.Task[None] | None = None
        self._attachment: asyncio.Task[None] | None = None
        self._recovering: asyncio.Task[None] | None = None
        self._write_lock = asyncio.Lock()
        self._output = bytearray()
        self._output_ready = asyncio.Event()
        self._receive_error: Exception | None = None
        self._recovery = _transport.Recovery(target.config)
        self._output_offset = 0
        self._received_offset = 0
        self._read_offset = 0
        # A pending script's output from before a gap, starting at `_gap_start`.
        self._gap_output = bytearray()
        self._gap_start: int | None = None
        self._lost_bytes = 0
        # Whether the gap includes output dropped at the output limit.
        self._limit_dropped = False
        self._action_id = 0
        self._pending_action: _PendingAction | None = None
        self.session_id = str(uuid4())
        self.process_id: int | None = None
        self.exit_code: int | None = None
        self.closed = True

    @classmethod
    async def _open(
        cls,
        target: _transport.Target,
        *,
        rows: int,
        cols: int,
        hold_paused: bool = False,
        user: str | None = None,
    ) -> Self:
        terminal = cls(target, rows=rows, cols=cols, hold_paused=hold_paused, user=user)
        await terminal._connect(resume_only=False)
        return terminal

    @property
    def _stream(self) -> ClientConnection:
        if self._connection is None:
            raise _failure("Terminal disconnected")
        return self._connection

    async def _attach(self, *, resume_only: bool) -> None:
        try:
            connection = await self._target.open_terminal_socket(
                hold_paused=self._hold_paused
            )
        except SandboxSDKError as error:
            if error.transient:
                raise TerminalConnectionError(error.detail) from error
            raise
        except (OSError, TimeoutError) as error:
            raise _failure("Terminal connection failed", retryable=True) from error
        open_frame = wire.TerminalOpen.model_construct(
            type="open",
            session_id=self.session_id,  # type: ignore[arg-type]  # Preserve the existing string wire value without validation.
            resume_only=resume_only,
            rows=self._rows,
            cols=self._cols,
            last_output_offset=self._received_offset,
        )
        if resume_only and self.process_id is None:
            # Retrying a first open whose acknowledgement was lost: this session
            # may never have existed.
            open_frame.fresh_if_missing = True
        if self._user is not None:
            open_frame.user = self._user
        try:
            try:
                await connection.send(_json(open_frame))
                async with asyncio.timeout(self._config.request_timeout_s):
                    message = await connection.recv()
            except (OSError, ConnectionClosed, TimeoutError) as error:
                raise _failure("Terminal connection failed", retryable=True) from error
            assert isinstance(message, str), "Expected a terminal opened frame"
            frame = _FRAME.validate_json(message)
            if isinstance(frame, _Error):
                raise self._error(frame)
            assert isinstance(frame, _Opened), f"Expected opened, got {frame.type}"
            assert frame.session_id == self.session_id, (
                "Terminal session identity changed"
            )
            assert self.process_id is None or frame.pid == self.process_id, (
                "Reattachment changed the terminal process"
            )
            if frame.output_offset != self._received_offset and not self._skip_gap(
                frame.output_offset
            ):
                raise _failure(
                    f"Terminal output gap: expected {self._received_offset}, "
                    f"resumed at {frame.output_offset}"
                )
        except BaseException:
            await connection.close()
            raise
        self._connection = connection
        self.holds_paused = frame.holds_paused
        self.process_id = frame.pid
        self.closed = False
        self._receive_error = None
        self._read_offset = max(self._output_offset, frame.output_offset)
        if not self._output:
            self._output_ready.clear()

    async def _connect(self, *, resume_only: bool) -> None:
        assert self._attachment is None, "Terminal attachment already in progress"
        attachment = self._attachment = asyncio.create_task(
            self._connect_with_recovery(resume_only=resume_only),
            name="blokhus-terminal-attachment",
        )
        try:
            await attachment
            if self._attachment is not attachment:
                raise _failure("Terminal detached during attachment")
            # Let the awaiting caller reserve its action before cached frames run.
            self._reader = asyncio.create_task(
                self._read_output(self._stream), name="blokhus-terminal-reader"
            )
        except BaseException:
            if self._attachment is attachment:
                await self._disconnect_stream()
            raise
        finally:
            if self._attachment is attachment:
                self._attachment = None

    async def _connect_with_recovery(self, *, resume_only: bool) -> None:
        # Own cleanup too, so an explicit detach cannot miss a future attachment.
        await self._disconnect_stream()
        try:
            async with self._recovery.spend():
                while True:
                    await self._recovery.pause()
                    try:
                        await self._attach(resume_only=resume_only)
                        self._recovery.reset()
                        return
                    except TerminalConnectionError:
                        # Never create another shell after a lost acknowledgement.
                        resume_only = True
                        self._recovery.back_off()
        except TimeoutError as error:
            raise _failure(
                "Terminal recovery budget exhausted; shell was not terminated",
                retryable=True,
                status=504,
            ) from error
        except asyncio.CancelledError as error:
            error.add_note(
                f"Terminal session {self.session_id} may still be running; "
                "do not replay input."
            )
            raise

    async def _read_output(self, connection: ClientConnection) -> None:
        exit_code = None
        try:
            while True:
                try:
                    async with asyncio.timeout(
                        None if exit_code is None else _EOF_MARGIN_S
                    ):
                        message = await connection.recv()
                except ConnectionClosed as error:
                    if (
                        exit_code is not None
                        and error.rcvd is not None
                        and error.rcvd.code == 1000
                    ):
                        self.exit_code = exit_code
                        return
                    error_type = (
                        _TerminalEOFError
                        if exit_code is not None
                        else TerminalConnectionError
                        if error.rcvd is None
                        or error.rcvd.code in _RETRYABLE_CLOSE_CODES
                        else SandboxSDKError
                    )
                    raise error_type(
                        ApiError(
                            status=502,
                            message="Terminal disconnected before clean exit",
                        )
                    ) from error
                if exit_code is not None:
                    raise _failure("Terminal sent data after exit")
                match message:
                    case bytes():
                        self._append_output(message)
                    case str():
                        frame = _FRAME.validate_json(message)
                        if frame.type == "exit":
                            if frame.output_offset != self._read_offset:
                                raise _failure("Terminal exited with an output gap")
                            exit_code = frame.exit_code
                            continue
                        self._receive_frame(frame)
                self._output_ready.set()
        except TimeoutError:
            self._receive_error = _TerminalEOFError(
                ApiError(status=504, message="Terminal did not reach EOF after exit")
            )
        except Exception as error:
            self._receive_error = error
        finally:
            self.closed = True
            self._output_ready.set()
            await connection.close()

    async def reconnect(self) -> None:
        """Reattach within one cumulative recovery budget; never start a shell."""
        if self._receive_error is not None and not isinstance(
            self._receive_error, TerminalConnectionError
        ):
            raise self._receive_error
        if self.exit_code is not None:
            raise TerminalExitedError(
                ApiError(status=409, message="Terminal has exited")
            )
        if self._recovering is not None and not self._recovering.done():
            await asyncio.shield(self._recovering)
            return
        await self._resume()

    async def _resume(self) -> None:
        self._recovery.back_off()
        await self._connect(resume_only=True)

    async def _await_recovery(self) -> bool:
        if self._recovering is None or self._recovering.done():
            match self._receive_error:
                case TerminalConnectionError() if (
                    self._connection is not None
                    and self._attachment is None
                    and self._pending_action is None
                ):
                    self._recovering = asyncio.create_task(
                        self._resume(), name="blokhus-terminal-recovery"
                    )
                    self._recovering.add_done_callback(
                        lambda task: task.cancelled() or task.exception()
                    )
                case _:
                    return False
        await asyncio.shield(self._recovering)
        return True

    async def send(self, data: bytes) -> None:
        for offset in range(0, len(data), _transport.FRAME_BYTES):
            frame = data[offset : offset + _transport.FRAME_BYTES]
            await self._await_recovery()
            if not await self._send_frame(frame, only_if_open=True):
                await self._closed_stream_read()
                await self._await_recovery()
                if not await self._send_frame(frame, only_if_open=True):
                    raise _failure(
                        "Terminal disconnected; input was not sent", retryable=True
                    )
            await asyncio.sleep(0)

    async def _closed_stream_read(self) -> None:
        reader = self._reader
        if reader is None:
            return
        try:
            async with asyncio.timeout(self._config.request_timeout_s):
                await asyncio.shield(reader)
        except TimeoutError as error:
            raise _failure(
                "Terminal disconnected; input was not sent", retryable=True
            ) from error

    async def _prepare_script(
        self, script: str, timeout_ms: int | None
    ) -> _PendingAction:
        size = len(script.encode())
        if not script or size > _SCRIPT_MAX_BYTES:
            raise ValueError(
                f"Terminal scripts take 1 to {_SCRIPT_MAX_BYTES} UTF-8 bytes, "
                f"got {size}"
            )
        if timeout_ms is not None and (
            type(timeout_ms) is not int or not 0 < timeout_ms < 1 << 64
        ):
            raise ValueError(
                f"Terminal script timeouts take 1 to {(1 << 64) - 1} ms, "
                f"got {timeout_ms}"
            )
        # Recover the idle observer before reserving an action. A failed
        # attachment must not turn unsent input into an unconfirmed action.
        async with self._write_lock:
            pending = self._pending_action
            if pending is not None and pending.completion.done():
                # A script whose caller left without its result has since
                # completed: its output belongs to it, and the shell is free.
                self._take_script_output(pending.completion.result().output_offset)
                self._pending_action = None
            elif pending is not None:
                raise ValueError("A terminal script is already awaiting completion")
            if self._receive_error is not None or self.exit_code is not None:
                await self.reconnect()
            self._action_id += 1
            self._pending_action = _PendingAction(
                self._action_id,
                _json(
                    wire.TerminalScript.model_construct(
                        type="script",
                        action_id=self._action_id,
                        script=script,
                        timeout_ms=timeout_ms,
                    )
                ),
                asyncio.get_running_loop().create_future(),
            )
            return self._pending_action

    async def run_script(
        self, script: str, *, timeout_ms: int | None
    ) -> TerminalScriptResult:
        """Run a deduplicated Bash action.

        Cancellation leaves the action pending: another script is refused until
        the guest reports the first one completed, which then frees the shell.
        """
        action = await self._prepare_script(script, timeout_ms)
        try:
            while True:
                try:
                    async with self._recovery.spend():
                        await self._send_frame(action.payload)
                except (TerminalConnectionError, _TerminalEOFError):
                    pass  # The reader and validated completion decide recovery below.
                if self._reader is not None:
                    # wait does not cancel either future when the caller is lost.
                    await asyncio.wait(
                        (action.completion, self._reader),
                        return_when=asyncio.FIRST_COMPLETED,
                    )
                if self._receive_error is not None and not isinstance(
                    self._receive_error, (TerminalConnectionError, _TerminalEOFError)
                ):
                    raise self._receive_error
                if action.completion.done():
                    break
                if self._reader is None:
                    raise _failure("Terminal closed before script result")
                await self.reconnect()
            result = action.completion.result()
            output, lost = self._take_script_output(result.output_offset)
            self._pending_action = None
            if lost:
                logger.warning(
                    "Terminal %s action %d completed, but %d bytes of its output were "
                    "lost while the connection was cut; output is incomplete",
                    self.session_id,
                    action.action_id,
                    lost,
                )
            if not self._output and self.exit_code is None and not self.closed:
                self._output_ready.clear()
            return TerminalScriptResult(
                output, result.outcome, result.exit_code, result.shell_ready, lost
            )
        except asyncio.CancelledError as error:
            error.add_note(
                f"Terminal session {self.session_id} action {action.action_id} "
                "is unconfirmed. Execution was not cancelled; do not rerun."
            )
            raise
        except Exception as error:
            terminal_code = None
            match error:
                case (
                    TerminalExitedError()
                    | SandboxSDKError(detail=SandboxNotFound() | ApiError(status=404))
                ):
                    raise
                case SandboxSDKError(detail=ApiError() as detail):
                    terminal_code = error.terminal_code
                case _:
                    detail = ApiError(status=502, message=str(error))
            message = (
                detail.message
                if terminal_code in _NOT_STARTED_CODES
                else f"Terminal script result unconfirmed: {detail.message}"
            )
            raise TerminalScriptError(
                detail.model_copy(update={"message": message}),
                output=bytes(self._output),
                terminal_code=terminal_code,
            ) from error

    async def _send_frame(
        self, message: str | bytes, *, only_if_open: bool = False
    ) -> bool:
        async with self._write_lock:
            stream = self._stream
            if self._receive_error is not None:
                raise self._receive_error
            if only_if_open and stream.state is not State.OPEN:
                return False
            try:
                async with asyncio.timeout(self._config.request_timeout_s):
                    await stream.send(message)
            except (
                ConnectionClosed,
                OSError,
                TimeoutError,
                asyncio.CancelledError,
            ) as error:
                # Keep the reader attached; only explicit detach stops recovery.
                await stream.close()
                if isinstance(error, asyncio.CancelledError):
                    error.add_note(
                        "Terminal input delivery is uncertain; do not replay raw input."
                    )
                    raise
                raise _failure(
                    "Terminal input delivery is uncertain. Do not replay it.",
                    retryable=True,
                ) from error
            return True

    async def receive(self, *, timeout: float | None = None) -> bytes | None:
        async with asyncio.timeout(timeout):
            while True:
                await self._output_ready.wait()
                if self._gap_start is not None and self._pending_action is None:
                    if self._gap_output:
                        # The kept start comes first; the next read reports the drop.
                        data = bytes(self._gap_output)
                        self._gap_start += len(data)
                        self._gap_output.clear()
                        return data
                    lost, self._lost_bytes = self._lost_bytes, 0
                    self._gap_start = None
                    self._limit_dropped = False
                    raise _failure(
                        f"Terminal unread output exceeded the output limit; {lost} "
                        "bytes were dropped",
                        status=413,
                    )
                if self._output:
                    data = bytes(self._output)
                    self._output.clear()
                    self._output_offset += len(data)
                    if (
                        self._receive_error is None
                        and self.exit_code is None
                        and not self.closed
                    ):
                        self._output_ready.clear()
                    return data
                if (
                    not self.closed
                    and self._receive_error is None
                    and self.exit_code is None
                ):
                    # A control frame, such as a script completion, woke this
                    # read; the attachment is live, so keep waiting, as Go does.
                    self._output_ready.clear()
                    continue
                if not await self._await_recovery():
                    break
        if self._receive_error is not None:
            raise self._receive_error
        if self.exit_code is not None:
            return None
        raise _failure("Terminal disconnected")

    def _receive_frame(
        self, frame: _Opened | _ScriptCompleted | _Error | _Truncated
    ) -> None:
        match frame:
            case _ScriptCompleted():
                action = self._pending_action
                if frame.action_id > self._action_id:
                    detail = f"Unexpected terminal script action ID {frame.action_id}"
                elif action is None or frame.action_id < action.action_id:
                    return  # The guest retains the previous result until admission.
                elif frame.output_offset != self._read_offset and not (
                    self._gap_start is not None
                    and self._gap_start <= frame.output_offset < self._read_offset
                ):
                    detail = "Terminal script completed with an output gap"
                elif (
                    frame.output_offset < self._output_offset
                    and self._gap_start is None
                ):
                    detail = "Terminal script completion precedes consumed output"
                elif action.completion.done() and frame != action.completion.result():
                    detail = "Terminal script completion changed during reattachment"
                else:
                    if not action.completion.done():
                        action.completion.set_result(frame)
                    return
            case _Error():
                raise self._error(frame)
            case _Truncated(offset=offset):
                if offset >= self._read_offset and self._skip_gap(offset):
                    return
                detail = (
                    f"Terminal output gap: expected {self._read_offset}, "
                    f"resumed at {offset}"
                )
            case _Opened():
                detail = "Terminal sent a duplicate opened frame"
        raise _failure(detail)

    def _error(self, frame: _Error) -> SandboxSDKError:
        if frame.code == "sandbox_not_found":
            return SandboxSDKError(SandboxNotFound(sandbox_id=self._target.sandbox_id))
        if frame.code == "terminal_exited":
            return TerminalExitedError(
                ApiError(status=frame.status, message=frame.message)
            )
        return _failure(
            f"{frame.code}: {frame.message}",
            retryable=frame.retryable,
            status=frame.status,
            terminal_code=frame.code,
        )

    def _skip_gap(self, resumed: int) -> bool:
        """Accept a resume past retained output while a script is pending.

        The guest still holds the script's completion, so its result stays
        confirmed; received output is kept and the unretained bytes are counted.
        Raw receive() has no such result and keeps treating a gap as fatal.
        """
        if self._pending_action is None or resumed < self._output_offset:
            return False
        if resumed > self._received_offset:
            if self._gap_start is None:
                self._gap_start = self._output_offset
            if self._limit_dropped:
                # Past a limit drop the kept tail adjoins the lost range; extend it.
                self._lost_bytes += len(self._output)
            else:
                self._gap_output += self._output
            self._lost_bytes += resumed - self._received_offset
            self._output.clear()
            self._output_offset = self._received_offset = resumed
        self._read_offset = resumed
        return True

    def _drop_beyond(self, limit: int, data: bytes) -> bytes:
        """Keep `limit` bytes of unread output, counting the rest as lost.

        Like output the guest no longer retained, the dropped bytes are a gap that
        a script's confirmed result reports in `lost_bytes`.
        """
        if self._gap_start is None:
            self._gap_start = self._output_offset
        head = _transport.output_head_bytes(limit, self._config.output_truncation)
        if self._lost_bytes == 0 and len(self._gap_output) < head:
            # Nothing dropped yet: the kept start grows from unread output, then data.
            taken = min(head - len(self._gap_output), len(self._output))
            self._gap_output += self._output[:taken]
            del self._output[:taken]
            self._output_offset += taken
            if not self._output:
                taken = min(head - len(self._gap_output), len(data))
                self._gap_output += data[:taken]
                self._output_offset += taken
                data = data[taken:]
        keep = max(0, limit - len(self._gap_output))
        drop = max(0, len(self._output) + len(data) - keep)
        from_output = min(drop, len(self._output))
        del self._output[:from_output]
        self._output_offset += drop
        self._lost_bytes += drop
        self._limit_dropped = self._limit_dropped or drop > 0
        return data[drop - from_output :]

    def _take_script_output(self, end: int) -> tuple[bytes, int]:
        """Pending-script output up to absolute offset `end`, and its lost bytes."""
        if self._gap_start is None:
            # receive() may already have delivered a released script's output.
            size = max(0, end - self._output_offset)
            assert size <= len(self._output), (
                "Script boundary is outside buffered output"
            )
            output = bytes(self._output[:size])
            del self._output[:size]
            self._output_offset += size
            return output, 0
        kept_end = self._gap_start + len(self._gap_output)
        lost_end = kept_end + self._lost_bytes
        if end >= self._output_offset:
            size = end - self._output_offset
            assert size <= len(self._output), (
                "Script boundary is outside buffered output"
            )
            output = bytes(self._gap_output) + bytes(self._output[:size])
            del self._output[:size]
            self._output_offset = end
            lost = self._lost_bytes
        else:
            # The script ended inside the gap; later bytes belong to the shell.
            output = bytes(self._gap_output[: max(0, end - self._gap_start)])
            lost = max(0, min(end, lost_end) - kept_end)
        self._gap_output.clear()
        self._gap_start = None
        self._lost_bytes = 0
        self._limit_dropped = False
        return output, lost

    def _append_output(self, data: bytes) -> None:
        if not 1 <= len(data) <= _transport.FRAME_BYTES:
            raise _failure("Invalid terminal output size")
        offset = self._read_offset
        self._read_offset += len(data)
        # Retain unread bytes through failed reattachments; compare/skip their
        # replay before appending new output. Readers may consume during replay.
        start = max(0, self._output_offset - offset)
        end = min(len(data), self._received_offset - offset)
        base = offset - self._output_offset
        if start < end and self._output[base + start : base + end] != data[start:end]:
            raise _failure("Terminal output changed during replay")
        data = data[max(0, self._received_offset - offset) :]
        self._received_offset += len(data)
        limit = self._config.output_limit_bytes
        if limit is not None and (
            len(self._gap_output) + len(self._output) + len(data) > limit
        ):
            data = self._drop_beyond(limit, data)
        self._output.extend(data)

    async def resize(self, *, rows: int, cols: int) -> None:
        await self._send_frame(
            _json(
                wire.TerminalResize.model_construct(type="resize", rows=rows, cols=cols)
            )
        )
        self._rows, self._cols = rows, cols

    async def disconnect(self) -> None:
        recovering, self._recovering = self._recovering, None
        attachment, self._attachment = self._attachment, None
        for task in (recovering, attachment):
            if task is not None:
                task.cancel()
        try:
            await self._disconnect_stream()
        finally:
            await asyncio.gather(
                *(task for task in (recovering, attachment) if task is not None),
                return_exceptions=True,
            )

    async def _disconnect_stream(self) -> None:
        reader, self._reader = self._reader, None
        connection, self._connection = self._connection, None
        self.closed = True
        self._output_ready.set()
        try:
            if connection is not None:
                # Drain incoming frames until close completes, or receive backpressure
                # can prevent the peer's close frame from reaching the protocol.
                await connection.close()
        finally:
            if reader is not None:
                reader.cancel()
                await asyncio.gather(reader, return_exceptions=True)

    async def interrupt(self) -> None:
        """Signal the shell and foreground job without replay."""
        if self.closed or self.process_id is None:
            raise _failure("Terminal must be connected to interrupt", status=409)
        await self._signal("SIGINT")

    async def _signal(self, signal: str) -> None:
        wire = self._target.route(
            api.signal_process,
            api.sidecar_signal_process,
            pid=self.process_id,
            sandbox_process_signal_request={"signal": signal},
        )
        if signal == "SIGKILL":
            wire = replace(
                wire, headers=(*wire.headers, ("Idempotency-Key", uuid4().hex))
            )
        await self._target.send(wire)

    async def terminate_foreground(self) -> None:
        """Abort the current foreground job without replay or shell replacement."""
        if self.process_id is None:
            raise _failure("Terminal is not open", status=409)
        await self._target.send(
            self._target.route(
                api.terminate_foreground,
                api.sidecar_terminate_foreground,
                pid=self.process_id,
            )
        )

    async def close(self) -> None:
        try:
            if self.process_id is not None and self.exit_code is None:
                await self._signal("SIGKILL")
        except SandboxSDKError as error:
            if not isinstance(error.detail, ApiError) or error.detail.status != 404:
                raise
        finally:
            await self.disconnect()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: "TracebackType | None",
    ) -> None:
        await self.close()
