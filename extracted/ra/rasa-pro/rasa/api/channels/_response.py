"""Shared response streaming for every published channel version.

Each version's ``OutputChannel`` mixes this in so chunk delivery stays in one
place when a later version changes payload types. This module does not import
a published version.
"""

from __future__ import annotations

import asyncio
import contextlib
from typing import Any, Literal, NamedTuple, Optional

import structlog

structlogger = structlog.get_logger()


class _ResponseCommand(NamedTuple):
    operation: Literal["chunk", "finish"]
    text: Optional[str]
    kwargs: dict[str, Any]


class ResponseWriter:
    """Queue one streamed response for delivery outside its producer."""

    def __init__(
        self,
        channel: Any,
        recipient_id: str,
        start_kwargs: dict[str, Any],
    ) -> None:
        self._channel = channel
        self._recipient_id = recipient_id
        self._start_kwargs = start_kwargs
        self._commands: asyncio.Queue[_ResponseCommand] = asyncio.Queue()
        self._delivery_started = False
        self._end_started = False
        self._finished = False
        self._interrupted = False

    def write(self, text: str, **kwargs: Any) -> None:
        """Queue text without waiting for channel delivery."""
        if self._interrupted:
            return
        if self._finished:
            raise RuntimeError("Response writer is already finished")
        self._commands.put_nowait(_ResponseCommand("chunk", text, kwargs))

    def finish(self, **kwargs: Any) -> None:
        """Queue the response boundary without waiting for channel delivery."""
        if self._finished:
            return
        self._finished = True
        self._commands.put_nowait(_ResponseCommand("finish", None, kwargs))

    def interrupt(self) -> None:
        """Discard pending output and request interrupted delivery cleanup."""
        self._interrupted = True
        if self._end_started:
            return
        while not self._commands.empty():
            self._commands.get_nowait()
        self._finished = True
        self._commands.put_nowait(
            _ResponseCommand("finish", None, {"interrupted": True})
        )

    async def deliver(self) -> None:
        """Deliver queued commands."""
        try:
            if self._interrupted:
                return

            self._delivery_started = True
            await self._channel.send_response_chunk_start(
                self._recipient_id, **self._start_kwargs
            )
            if self._interrupted:
                await self._cleanup_interrupted_delivery()
                return
            await self._deliver_commands()
        except asyncio.CancelledError:
            await self._cleanup_interrupted_delivery()
            raise
        except Exception as error:
            structlogger.exception(
                "output_channel.response_delivery_failed",
                channel=type(self._channel).__name__,
                error_type=type(error).__name__,
            )
            await self._cleanup_interrupted_delivery()

    async def _deliver_commands(self) -> None:
        while True:
            command = await self._commands.get()
            if command.operation == "finish":
                self._end_started = True
                end_kwargs = dict(command.kwargs)
                end_kwargs["interrupted"] = self._interrupted or bool(
                    command.kwargs.get("interrupted")
                )
                await self._channel.send_response_chunk_end(
                    self._recipient_id,
                    **end_kwargs,
                )
                return
            await self._channel.send_response_chunk(
                self._recipient_id, command.text or "", **command.kwargs
            )

    async def _cleanup_interrupted_delivery(self) -> None:
        if not self._delivery_started or self._end_started:
            return
        self._end_started = True
        with contextlib.suppress(Exception):
            await self._channel.send_response_chunk_end(
                self._recipient_id, interrupted=True
            )


class ResponseDeliveryMixin:
    """Queue and deliver streamed responses for an output channel.

    The host implements ``send_response_chunk_start``,
    ``send_response_chunk``, and ``send_response_chunk_end``.
    """

    def __init__(self) -> None:
        self._accumulated_streaming_text: str = ""
        self._response_queue: asyncio.Queue[ResponseWriter] = asyncio.Queue()
        self._response_worker_task: Optional[asyncio.Task[None]] = None
        self._active_response_writer: Optional[ResponseWriter] = None

    def open_response(self, recipient_id: str, **kwargs: Any) -> ResponseWriter:
        """Open a serialized response whose delivery runs in the background."""
        writer = ResponseWriter(
            self,
            recipient_id,
            start_kwargs=kwargs,
        )
        self._response_queue.put_nowait(writer)
        self._ensure_response_worker()
        return writer

    def interrupt_response_deliveries(self) -> None:
        """Interrupt active and queued response writers without waiting."""
        if self._active_response_writer is not None:
            self._active_response_writer.interrupt()
        while not self._response_queue.empty():
            writer = self._response_queue.get_nowait()
            writer.interrupt()
            self._response_queue.task_done()

    async def wait_for_response_deliveries(self) -> None:
        """Wait until all currently queued response deliveries have settled."""
        await self._response_queue.join()

    async def shutdown_response_deliveries(self) -> None:
        """Cancel the response worker and wait for channel cleanup."""
        self.interrupt_response_deliveries()
        if self._response_worker_task is None:
            return
        self._response_worker_task.cancel()
        await asyncio.gather(self._response_worker_task, return_exceptions=True)
        self._response_worker_task = None

    def _ensure_response_worker(self) -> None:
        if self._response_worker_task is None or self._response_worker_task.done():
            self._response_worker_task = asyncio.create_task(
                self._deliver_queued_responses()
            )

    async def _deliver_queued_responses(self) -> None:
        while not self._response_queue.empty():
            writer = self._response_queue.get_nowait()
            self._active_response_writer = writer
            try:
                await writer.deliver()
            finally:
                self._active_response_writer = None
                self._response_queue.task_done()

    def _is_duplicate_of_last_streamed_response(self, text: str) -> bool:
        """Return True if *text* matches the last streamed response."""
        last = self._accumulated_streaming_text.strip()
        return bool(last) and text.strip() == last
