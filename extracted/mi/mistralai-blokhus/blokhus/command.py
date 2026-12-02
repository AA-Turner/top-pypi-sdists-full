import asyncio
from collections.abc import AsyncGenerator, AsyncIterator, Callable, Generator
from contextlib import aclosing
from typing import Any

import aiohttp
from blokhus_common.commands import (
    COMMAND_HEARTBEAT_SECONDS,
    CommandCompleted,
    CommandEvent,
    CommandFailed,
    CommandOutput,
    CommandSpec,
    CommandStatus,
)
from pydantic import TypeAdapter

from . import _transport, errors, models
from ._generated import sandboxes_api as api
from ._wire import Request

_EVENT: TypeAdapter[CommandEvent] = TypeAdapter(CommandEvent)
_STATUS: TypeAdapter[CommandStatus] = TypeAdapter(CommandStatus)
_TRUNCATION_MARKER = "\n...[command output truncated]...\n"
# A completed stream must reach EOF within this margin.
_EOF_MARGIN_S = 5.0


class Command:
    """A guest-owned execution. Disconnecting a reader never cancels its work."""

    def __init__(
        self, target: _transport.Target, command_id: str, spec: CommandSpec | None
    ) -> None:
        self._target = target
        self._config = target.config
        self._command_id = command_id
        self._spec = spec
        self._acknowledged = spec is None
        self._observe_only = spec is None
        self._recovery = _transport.Recovery(target.config)
        self._response: aiohttp.ClientResponse | None = None
        self._events: AsyncIterator[CommandEvent] | None = None
        self._first: CommandEvent | None = None
        self._status: CommandStatus | None = None
        self._complete = False
        self._offsets = {"stdout": 0, "stderr": 0}
        self._retained = {"stdout": bytearray(), "stderr": bytearray()}
        # The kept end of a stream past the output limit, after the dropped bytes.
        self._tails = {"stdout": bytearray(), "stderr": bytearray()}
        self._dropped = {"stdout": 0, "stderr": 0}
        self._truncated: set[str] = set()
        self._gapped: set[str] = set()
        self._lost = {"stdout": 0, "stderr": 0}
        self._reading = False
        self._stream_error: Exception | None = None

    @property
    def command_id(self) -> str:
        return self._command_id

    def __await__(self) -> Generator[Any, None, models.ExecResult]:
        return self.wait().__await__()

    def _error(self, status: int, message: str) -> errors.SandboxSDKError:
        return errors.api_error(status, message, command_id=self.command_id)

    async def _open(self) -> None:
        spec = None if self._observe_only else self._spec
        # Ambiguous delivery stays observe-only. Only pre-send failures may
        # restore submission; a failed observation must never re-arm a PUT.
        self._observe_only = True
        try:
            wire = self._target.route(
                api.observe_command if spec is None else api.begin_command,
                api.sidecar_observe_command
                if spec is None
                else api.sidecar_begin_command,
                command_id=self.command_id,
                stdout_offset=self._offsets["stdout"],
                stderr_offset=self._offsets["stderr"],
                **({} if spec is None else {"command_spec": spec}),
            )
            response = await _transport.request(
                self._target.client,
                wire,
                config=self._config,
                stream=True,
                timeout=_transport.timeout(
                    self._config.request_timeout_s,
                    connect=self._config.connect_timeout_s,
                    read=max(
                        2 * COMMAND_HEARTBEAT_SECONDS, self._config.read_timeout_s
                    ),
                ),
            )
        except (aiohttp.ClientConnectorError, aiohttp.ConnectionTimeoutError):
            self._observe_only = spec is None
            raise
        try:
            try:
                await _transport.raise_for_response(response)
            except errors.SandboxSDKError:
                self._observe_only = spec is None
                raise
            events = self._decode(response)
            async with asyncio.timeout(self._config.request_timeout_s):
                first = await anext(events, None)
            if first is None:
                raise TimeoutError("Command acknowledgement was not received")
        except BaseException:
            response.close()
            raise
        self._response, self._events, self._first = response, events, first
        self._acknowledged = True

    @staticmethod
    async def _decode(response: aiohttp.ClientResponse) -> AsyncIterator[CommandEvent]:
        async for line in response.content:
            if line.startswith(b"data:"):
                yield _EVENT.validate_json(line.removeprefix(b"data:").strip())

    def _recoverable(self, error: errors.SandboxSDKError) -> bool:
        # A lost PUT can leave the command unknown; starting it again is safe.
        match error.detail:
            case errors.ApiError(reason="command_not_found"):
                if self._spec is None or self._acknowledged:
                    return False
                self._observe_only = False
                return True
            case errors.ApiError(reason="command_conflict"):
                if self._spec is None or self._acknowledged:
                    return False
                self._observe_only = True
                return True
        return error.transient

    async def _connect(self) -> None:
        # Set while every attempt so far was a definite refusal: nothing ran.
        refused: errors.SandboxSDKError | None = None
        in_flight = False
        try:
            # Unconfirmed admission must not consume the rollout recovery budget.
            async with self._recovery.spend(
                None if self._acknowledged else self._config.request_timeout_s
            ):
                while True:
                    await self._recovery.pause()
                    in_flight = True
                    try:
                        await self._open()
                        self._recovery.reset()
                        return
                    except (
                        aiohttp.ClientConnectorCertificateError,
                        aiohttp.ClientConnectorSSLError,
                        aiohttp.ServerFingerprintMismatch,
                    ):
                        raise
                    except (
                        aiohttp.ClientConnectionError,
                        aiohttp.ClientPayloadError,
                        TimeoutError,
                    ):
                        refused = None
                    except errors.SandboxSDKError as error:
                        error.command_id = self.command_id
                        if not self._recoverable(error):
                            raise
                        match error.detail:
                            case errors.ApiError(reason="command_capacity_exceeded"):
                                refused = error
                            case errors.ApiError(reason="command_not_found"):
                                pass
                            case _:
                                refused = None
                    in_flight = False
                    self._recovery.back_off()
        except asyncio.CancelledError as error:
            error.add_note(
                f"Blokhus command {self.command_id} may be running. "
                "Recover this ID; do not rerun."
            )
            raise
        except TimeoutError as error:
            if refused is not None and not in_flight:
                raise refused from error
            raise self._error(
                504,
                f"Command {self.command_id} is unconfirmed. "
                "Recover this ID; do not rerun. Execution was not cancelled.",
            ) from error

    async def start(self) -> "Command":
        if self._reading:
            raise RuntimeError("A command supports one output reader at a time")
        self._reading = True
        try:
            if self._events is None and not self._complete:
                await self._connect()
            return self
        finally:
            self._reading = False
            await self.disconnect()

    async def _control(
        self, sandbox: Callable[..., Request], sidecar: Callable[..., Request]
    ) -> CommandStatus:
        try:
            payload = await self._target.send(
                self._target.route(sandbox, sidecar, command_id=self.command_id)
            )
        except errors.SandboxSDKError as error:
            error.command_id = self.command_id
            raise
        self._acknowledged = self._observe_only = True
        return _STATUS.validate_json(payload)

    async def status(self) -> CommandStatus:
        return await self._control(api.get_command, api.sidecar_get_command)

    async def cancel(self) -> CommandStatus:
        return await self._control(api.cancel_command, api.sidecar_cancel_command)

    async def _next_event(self, *, terminal: bool) -> CommandEvent | None:
        if self._first is not None:
            event, self._first = self._first, None
            return event
        assert self._events is not None, "Command observer is not open"
        async with asyncio.timeout(
            _EOF_MARGIN_S if terminal else self._config.stream_read_timeout_s
        ):
            return await anext(self._events, None)

    def _track_output(self, event: CommandOutput) -> None:
        expected = self._offsets[event.stream]
        if event.offset < expected or (
            event.offset != expected and not event.truncated
        ):
            raise self._error(
                410,
                f"Invalid command output offset for {event.stream}: expected "
                f"{expected}, received {event.offset} "
                f"(truncated={event.truncated}). Do not rerun.",
            )
        if event.offset != expected:
            self._gapped.add(event.stream)
            self._lost[event.stream] += event.offset - expected
        if event.truncated:
            self._truncated.add(event.stream)
        self._offsets[event.stream] = event.offset + len(event.data)

    async def stream(self) -> AsyncGenerator[CommandEvent]:
        """Read bytes and state changes, including declared output truncation."""
        if self._reading:
            raise RuntimeError("A command supports one output reader at a time")
        if self._stream_error is not None:
            raise self._stream_error
        self._reading = True
        try:
            while not self._complete:
                if self._events is None:
                    await self._connect()
                terminal = False
                try:
                    while (
                        event := await self._next_event(terminal=terminal)
                    ) is not None:
                        if terminal:
                            raise RuntimeError(
                                "Command stream sent data after completion"
                            )
                        if event.state == "output":
                            self._track_output(event)
                        else:
                            self._status = event
                            terminal = event.state in {"completed", "failed"}
                        yield event
                    self._complete = terminal
                except (
                    aiohttp.ClientConnectionError,
                    aiohttp.ClientPayloadError,
                ) as error:
                    if terminal:
                        raise self._error(
                            502, "Command stream failed after completion"
                        ) from error
                except TimeoutError as error:
                    if terminal:
                        raise self._error(
                            504, "Command stream did not reach EOF after completion"
                        ) from error
                await self.disconnect()
                if not self._complete:
                    self._recovery.back_off()
        except asyncio.CancelledError as error:
            error.add_note(
                f"Observation of Blokhus command {self.command_id} was cancelled. "
                "Execution may continue. Recover this ID; do not rerun."
            )
            raise
        except errors.SandboxSDKError as error:
            error.command_id = self.command_id
            self._stream_error = error
            raise
        except (ValueError, RuntimeError) as error:
            self._stream_error = error
            raise
        finally:
            self._reading = False
            await self.disconnect()

    async def wait(self) -> models.ExecResult:
        """Wait for completion; output past the client's output limit is truncated."""
        async with aclosing(self.stream()) as events:
            async for event in events:
                if event.state == "output" and event.stream not in self._gapped:
                    self._retain(event.stream, event.data)
        return self._result()

    def _retain(self, stream: str, data: bytes) -> None:
        limit = self._target.config.output_limit_bytes
        head, tail = self._retained[stream], self._tails[stream]
        if limit is None:
            head.extend(data)
            return
        truncation = self._target.config.output_truncation
        taken = max(
            0,
            min(len(data), _transport.output_head_bytes(limit, truncation) - len(head)),
        )
        head.extend(data[:taken])
        tail.extend(data[taken:])
        if (excess := len(head) + len(tail) - limit) > 0:
            self._dropped[stream] += excess
            del tail[:excess]

    def _text(self, stream: str) -> str:
        head = self._retained[stream].decode("utf-8", errors="replace")
        tail = self._tails[stream].decode("utf-8", errors="replace")
        if self._dropped[stream]:
            return head + _TRUNCATION_MARKER + tail
        return head + tail + (_TRUNCATION_MARKER if stream in self._truncated else "")

    def _result(self) -> models.ExecResult:
        stdout, stderr = self._text("stdout"), self._text("stderr")
        status = self._status
        if isinstance(status, CommandFailed):
            if (
                status.code == "timeout"
                and self._spec is not None
                and self._spec.timeout_ms is not None
            ):
                raise errors.SandboxSDKError(
                    errors.ExecTimeout(
                        cmd=self._spec.cmd,
                        timeout_ms=self._spec.timeout_ms,
                        stdout=stdout,
                        stderr=stderr,
                    ),
                    command_id=self.command_id,
                )
            raise errors.api_error(
                status.http_status,
                f"Command {self.command_id}: {status.code}: {status.message}",
                reason=status.reason,
                command_id=self.command_id,
            )
        assert isinstance(status, CommandCompleted), "Command has no terminal outcome"
        if self._gapped:
            raise errors.SandboxSDKError(
                errors.OutputLost(
                    cmd=self._spec.cmd if self._spec is not None else "",
                    exit_code=status.exit_code,
                    lost_bytes={stream: self._lost[stream] for stream in self._gapped},
                    stdout=stdout,
                    stderr=stderr,
                ),
                command_id=self.command_id,
            )
        return models.ExecResult(
            stdout=stdout,
            stderr=stderr,
            exit_code=status.exit_code,
            stdout_lost_bytes=self._dropped["stdout"],
            stderr_lost_bytes=self._dropped["stderr"],
            oom_killed=status.oom_killed,
        )

    async def disconnect(self) -> None:
        response, self._response = self._response, None
        self._events = None
        self._first = None
        if response is not None:
            response.close()
            await response.wait_for_close()
