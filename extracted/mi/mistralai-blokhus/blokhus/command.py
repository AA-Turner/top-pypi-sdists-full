import asyncio
from collections.abc import AsyncGenerator, Generator
from typing import TYPE_CHECKING, Any

from blokhus_common.commands import CommandEvent, CommandOutput, CommandStatus
from pydantic import TypeAdapter

from . import _core, models

if TYPE_CHECKING:
    import blokhus_core as core

_EVENT: TypeAdapter[CommandEvent] = TypeAdapter(CommandEvent)
_STATUS: TypeAdapter[CommandStatus] = TypeAdapter(CommandStatus)


class Command:
    """A guest-owned execution. Disconnecting a reader never cancels its work."""

    def __init__(self, native: "core.Command") -> None:
        self._native = native
        self._reading = False

    @property
    def command_id(self) -> str:
        return self._native.id

    def __await__(self) -> Generator[Any, None, models.ExecResult]:
        return self.wait().__await__()

    def _note(self, error: asyncio.CancelledError, what: str) -> None:
        error.add_note(
            f"{what} of Blokhus command {self.command_id} was cancelled. "
            "Execution may continue. Recover this ID; do not rerun."
        )

    def _claim(self) -> None:
        if self._reading:
            raise RuntimeError("A command supports one output reader at a time")
        self._reading = True

    async def start(self) -> "Command":
        self._claim()
        try:
            await self._native.start(_core.headers())
        except asyncio.CancelledError as error:
            self._note(error, "The start")
            raise
        finally:
            self._reading = False
        return self

    async def status(self) -> CommandStatus:
        return _STATUS.validate_json(await self._native.status(_core.headers()))

    async def cancel(self) -> CommandStatus:
        return _STATUS.validate_json(await self._native.cancel(_core.headers()))

    async def stream(self) -> AsyncGenerator[CommandEvent]:
        """Read bytes and state changes, including declared output truncation."""
        self._claim()
        cancelled = False
        try:
            while (event := await self._native.peek_event(_core.headers())) is not None:
                self._native.commit_event()
                match event:
                    case bytes():
                        yield _EVENT.validate_json(event)
                    case (stream, offset, data, truncated):
                        yield CommandOutput.model_construct(
                            state="output",
                            stream=stream,
                            offset=offset,
                            data=data,
                            truncated=truncated,
                        )
        except asyncio.CancelledError as error:
            cancelled = True
            self._note(error, "Observation")
            raise
        finally:
            self._reading = False
            if not cancelled:
                self._native.disconnect()

    async def wait(self) -> models.ExecResult:
        """Wait for completion; output past the client's output limit is truncated."""
        self._claim()
        try:
            return models.ExecResult.model_construct(
                **await self._native.wait(_core.headers())
            )
        except asyncio.CancelledError as error:
            self._note(error, "The wait")
            raise
        finally:
            self._reading = False

    async def disconnect(self) -> None:
        self._native.disconnect()
