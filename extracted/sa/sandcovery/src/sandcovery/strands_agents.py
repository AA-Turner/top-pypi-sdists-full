from __future__ import annotations

import asyncio
import contextlib
import contextvars
import math
import sys
import threading
from collections.abc import AsyncGenerator, Iterator
from contextlib import asynccontextmanager
from typing import Any

from anyio import to_thread
from strands.sandbox import ExecutionResult, FileInfo, PosixShellSandbox, StreamChunk
from strands.sandbox.errors import (
    SandboxAbortError,
    SandboxPathNotFoundError,
    SandboxTimeoutError,
)
from strands.types.tools import AgentTool
from strands.vended_tools import make_edit, make_read, make_shell, make_write

from ._client import Sandcovery, SandcoveryError, named
from ._models import (
    ExecEvent,
    ExecEventError,
    ExecEventExit,
    ExecEventStderr,
    ExecEventStdout,
    NotFoundError,
)


def _next(events: Iterator[ExecEvent]) -> asyncio.Future[ExecEvent | None]:
    loop = asyncio.get_running_loop()
    read: asyncio.Future[ExecEvent | None] = loop.create_future()

    def settle(event: ExecEvent | None, error: BaseException | None) -> None:
        if read.done():
            return
        if error is None:
            read.set_result(event)
        else:
            read.set_exception(error)

    def run() -> None:
        event = None
        with contextlib.suppress(Exception):
            try:
                event = next(events, None)
            finally:
                loop.call_soon_threadsafe(settle, event, sys.exception())

    context = contextvars.copy_context()
    threading.Thread(target=context.run, args=(run,), daemon=True).start()
    return read


async def _pump(
    events: Iterator[ExecEvent],
    chunks: asyncio.Queue[StreamChunk | asyncio.Future[None] | None],
) -> ExecEvent | None:
    try:
        while isinstance(
            event := await _next(events), ExecEventStdout | ExecEventStderr
        ):
            chunks.put_nowait(StreamChunk(event.data, event.type))
        return event
    finally:
        chunks.put_nowait(None)


async def _set(signal: threading.Event) -> None:
    while not signal.is_set():
        await asyncio.sleep(0.05)


class SandcoverySandbox(PosixShellSandbox):
    def __init__(self, sandcovery: Sandcovery, sandbox_id: str) -> None:
        self.sandbox_id = sandbox_id
        self._sandboxes = named(sandcovery, "strands-agents").sandboxes

    @asynccontextmanager
    async def _found(self, path: str) -> AsyncGenerator[None]:
        try:
            yield
        except SandcoveryError as error:
            if (
                not isinstance(error.body, NotFoundError)
                or error.body.reason == "sandbox_not_found"
            ):
                raise
            raise SandboxPathNotFoundError(path) from error

    async def execute_streaming(
        self,
        command: str,
        *,
        timeout: float | None = None,
        cwd: str | None = None,
        env: dict[str, str] | None = None,
        cancel_signal: threading.Event | None = None,
        **kwargs: Any,
    ) -> AsyncGenerator[StreamChunk | ExecutionResult]:
        if cancel_signal is not None and cancel_signal.is_set():
            raise SandboxAbortError()
        output = {"stdout": "", "stderr": ""}
        chunks: asyncio.Queue[StreamChunk | asyncio.Future[None] | None] = (
            asyncio.Queue()
        )
        events = self._sandboxes.exec_stream(
            self.sandbox_id,
            command,
            cwd=cwd,
            env=env,
            timeout_seconds=None if timeout is None else max(1, math.ceil(timeout)),
        )
        reading = asyncio.ensure_future(_pump(events, chunks))
        del events
        stop = asyncio.ensure_future(_set(cancel_signal or threading.Event()))
        stop.add_done_callback(chunks.put_nowait)
        try:
            while isinstance(chunk := await chunks.get(), StreamChunk):
                output[chunk.stream_type] += chunk.data
                yield chunk
        finally:
            reading.cancel()
            stop.cancel()
            end, _ = await asyncio.gather(reading, stop, return_exceptions=True)
            del reading
        if chunk is stop:
            raise SandboxAbortError(**output)
        match end:
            case ExecEventExit(timed_out=True) if timeout is not None:
                raise SandboxTimeoutError(timeout, **output)
            case ExecEventExit(exit_code=exit_code):
                yield ExecutionResult(exit_code, output["stdout"], output["stderr"])
            case ExecEventError(message=message):
                raise OSError(message)
            case BaseException():
                raise end
            case _:
                raise OSError("Sandcovery ended the command stream before an exit.")

    async def read_file(self, path: str, **kwargs: Any) -> bytes:
        async with self._found(path):
            return await to_thread.run_sync(
                self._sandboxes.read_file, self.sandbox_id, path
            )

    async def write_file(self, path: str, content: bytes, **kwargs: Any) -> None:
        await to_thread.run_sync(
            self._sandboxes.write_file, self.sandbox_id, path, content
        )

    async def remove_file(self, path: str, **kwargs: Any) -> None:
        async with self._found(path):
            await to_thread.run_sync(self._sandboxes.delete_file, self.sandbox_id, path)

    async def list_files(self, path: str, **kwargs: Any) -> list[FileInfo]:
        async with self._found(path):
            listing = await to_thread.run_sync(
                self._sandboxes.list_files, self.sandbox_id, path
            )
        return [
            FileInfo(entry.name, entry.type == "directory", entry.size_bytes)
            for entry in listing.entries
        ]

    def get_tools(self) -> list[AgentTool]:
        return [
            make_shell(sandbox=self),
            make_read(sandbox=self),
            make_write(sandbox=self),
            make_edit(sandbox=self),
        ]
