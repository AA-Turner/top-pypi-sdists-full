"""Session state for a builder ``@tool`` stream within one turn.

:class:`BuilderToolStreamSession` is the turn-internal half of builder streaming.
Builders talk to :class:`~rasa.mantle.tools.decorator.ToolStream`; the facade
forwards begin/write/close here. This class owns whether the session is open,
which channel writer or chunk session carries it, and the text the channel
accepted. Delivery and recording go through
:class:`~rasa.mantle.turn_context.output.ResponseDelivery`.
"""

from __future__ import annotations

import contextlib
from typing import TYPE_CHECKING, Any, List, Mapping, Optional

from rasa.core.channels.channel import caller_requested_streaming
from rasa.core.voice.event_composition.events.constants import (
    RESPONSE_EVENT_ID_METADATA_KEY,
)
from rasa.mantle.content.responses import ResponseButton
from rasa.mantle.turn_context.cancellation import TurnCancellation
from rasa.mantle.turn_context.output import ResponseDelivery
from rasa.shared.core.event_identity import new_event_id

if TYPE_CHECKING:
    from rasa.core.channels.channel import OutputChannel


class BuilderToolStreamSession:
    """Turn-internal session for text a builder ``@tool`` streams while it runs.

    Builders never import this class. They use
    :class:`rasa.mantle.tools.decorator.ToolStream` from ``ToolContext.stream()``;
    that wrapper drives this session through the facade's
    ``begin_tool_stream``, ``write_tool_stream`` and ``close_tool_stream``.
    This class owns the channel writer or chunk session and the text already
    accepted. A normal reply cannot be sent while it is open, so the two
    deliveries never share one voice session.
    """

    def __init__(
        self,
        *,
        output_channel: "OutputChannel",
        sender_id: str,
        responses: ResponseDelivery,
        cancellation: TurnCancellation,
    ) -> None:
        self._output_channel = output_channel
        self._sender_id = sender_id
        self._responses = responses
        self._cancellation = cancellation
        self._open = False
        self._parts: List[str] = []
        self._writer: Optional[Any] = None
        self._chunk_session = False
        self._event_id: Optional[str] = None

    @property
    def is_open(self) -> bool:
        """Whether a tool stream is currently open."""
        return self._open

    def begin(self) -> None:
        """Open the single tool-owned stream for this turn.

        Playback stays closed until the first non-empty chunk. A second open
        while this stream is still active is rejected so two streams cannot
        share one voice session. On voice, the event id of the message the
        stream records is reserved now, so playback markers can name it while
        it plays, before the message exists.

        Raises:
            RuntimeError: When a tool stream is already open.
        """
        if self._open:
            raise RuntimeError("Only one tool stream can be open.")
        self._open = True
        self._parts = []
        self._writer = None
        self._chunk_session = False
        self._event_id = new_event_id()

    async def write(self, chunk: str) -> None:
        """Deliver one text piece of the open tool stream.

        An empty string is ignored and does not open playback. A piece is
        also ignored once the turn is cancelled, so nothing further is sent.
        On a channel that streams, the first accepted piece opens the session
        and each piece is delivered immediately. The piece is kept for the
        recorded message only after that delivery returns. On a channel that
        does not stream, or while a project ``modify_outgoing_message`` hook is
        in effect, pieces are held until :meth:`close` so the hook
        can rewrite or reject the assembled utterance. On a streaming channel,
        the shipped default does not hold pieces.

        Raises:
            RuntimeError: When no tool stream is open.
        """
        if not self._open:
            raise RuntimeError("No tool stream is open.")
        if not chunk or self._cancellation.is_cancelled:
            return
        await self._deliver_chunk(chunk)
        self._parts.append(chunk)

    async def close(
        self,
        *,
        interrupted: bool = False,
        buttons: tuple[ResponseButton, ...] = (),
        variant_metadata: Mapping[str, Any] | None = None,
    ) -> None:
        """Finish the open tool stream and record what the user received.

        No accepted text records nothing. A streaming session that was opened
        and then accepted nothing is closed without a record. A finished
        streaming session is closed, then one ``BotUttered`` is recorded
        without sending the text again. A buffered session — non-streaming
        channel, or a ``modify_outgoing_message`` hook — delivers the full text
        through :meth:`ResponseDelivery.send`, which applies outgoing hooks
        before storage.

        An interrupted stream sends nothing further. Text already handed to a
        streaming channel is recorded. Text that was only buffered, because
        the channel does not stream or a modifier forced buffering, is
        discarded. A second close is a no-op.

        Args:
            interrupted: ``True`` when the tool raised or the turn was cancelled
                before the stream finished.
            buttons: Buttons for a finished stream. Ignored when *interrupted*.
            variant_metadata: Authoring metadata for a finished stream. Ignored
                when *interrupted*.
        """
        if not self._open:
            return
        text = "".join(self._parts)
        writer = self._writer
        chunk_session = self._chunk_session
        response_event_id = self._event_id
        self._clear()
        if not text:
            await self._abandon_undelivered(writer, chunk_session)
            return
        if writer is not None:
            await self._finish_writer(
                writer,
                text,
                interrupted,
                buttons=buttons,
                variant_metadata=variant_metadata,
                response_event_id=response_event_id,
            )
            return
        if chunk_session:
            await self._finish_chunk(
                text,
                interrupted,
                buttons=buttons,
                variant_metadata=variant_metadata,
                response_event_id=response_event_id,
            )
            return
        if interrupted:
            return
        await self._responses.send(
            text, buttons=buttons, variant_metadata=variant_metadata
        )

    async def _finish_writer(
        self,
        writer: Any,
        text: str,
        interrupted: bool,
        *,
        buttons: tuple[ResponseButton, ...],
        variant_metadata: Mapping[str, Any] | None,
        response_event_id: Optional[str],
    ) -> None:
        """Close a response-writer session and record the delivered text."""
        if interrupted:
            writer.interrupt()
        else:
            writer.finish()
        await self._record_closed(
            text,
            interrupted,
            buttons=buttons,
            variant_metadata=variant_metadata,
            response_event_id=response_event_id,
        )

    async def _finish_chunk(
        self,
        text: str,
        interrupted: bool,
        *,
        buttons: tuple[ResponseButton, ...],
        variant_metadata: Mapping[str, Any] | None,
        response_event_id: Optional[str],
    ) -> None:
        """Close a chunk session and record the delivered text.

        Text the channel already accepted must stay on the tracker even when
        end-of-stream cleanup fails. On an interrupt, that cleanup error is
        suppressed so it does not replace the error that stopped the tool.
        On a finished stream, the cleanup error is re-raised after the record.
        """
        close_error: BaseException | None = None
        try:
            if interrupted:
                with contextlib.suppress(BaseException):
                    await self._output_channel.send_response_chunk_end(
                        self._sender_id, interrupted=True
                    )
            else:
                try:
                    await self._output_channel.send_response_chunk_end(self._sender_id)
                except BaseException as exc:
                    close_error = exc
        finally:
            await self._record_closed(
                text,
                interrupted,
                buttons=buttons,
                variant_metadata=variant_metadata,
                response_event_id=response_event_id,
            )
        if close_error is not None:
            raise close_error

    async def _record_closed(
        self,
        text: str,
        interrupted: bool,
        *,
        buttons: tuple[ResponseButton, ...],
        variant_metadata: Mapping[str, Any] | None,
        response_event_id: Optional[str],
    ) -> None:
        """Record a closed stream, dropping buttons and metadata when interrupted."""
        await self._responses.record_delivered_tool_stream(
            text,
            interrupted=interrupted,
            buttons=() if interrupted else buttons,
            variant_metadata=None if interrupted else variant_metadata,
            response_event_id=response_event_id,
        )

    async def _abandon_undelivered(self, writer: Any, chunk_session: bool) -> None:
        """Close a session that accepted no text, without recording a message."""
        if writer is not None:
            writer.interrupt()
            return
        if not chunk_session:
            return
        with contextlib.suppress(BaseException):
            await self._output_channel.send_response_chunk_end(
                self._sender_id, interrupted=True
            )

    def _clear(self) -> None:
        """Drop tool-stream session state so a later message can open one."""
        self._open = False
        self._parts = []
        self._writer = None
        self._chunk_session = False
        self._event_id = None

    def _start_kwargs(self) -> dict[str, str]:
        """Delivery kwargs that let playback markers name the stream's message."""
        if self._event_id is None:
            return {}
        return {RESPONSE_EVENT_ID_METADATA_KEY: self._event_id}

    async def _deliver_chunk(self, chunk: str) -> None:
        """Send *chunk* now, or keep it buffered until close.

        Tool output is hooked as a completed utterance, so chunks are not sent
        while a project ``modify_outgoing_message`` hook is in effect. The same
        buffering applies when the channel cannot stream. The shipped default
        and observe-only hooks do not suppress live delivery.
        """
        if self._responses.holds_outgoing_text():
            return
        if self._writer is not None:
            self._writer.write(chunk)
            return
        if self._chunk_session:
            await self._output_channel.send_response_chunk(
                recipient_id=self._sender_id,
                chunk=chunk,
            )
            return
        if self._output_channel.supports_response_writer and caller_requested_streaming(
            self._output_channel
        ):
            self._writer = self._output_channel.open_response(
                self._sender_id, **self._start_kwargs()
            )
            self._writer.write(chunk)
            return
        if caller_requested_streaming(self._output_channel):
            self._chunk_session = True
            await self._output_channel.send_response_chunk_start(
                self._sender_id, **self._start_kwargs()
            )
            await self._output_channel.send_response_chunk(
                recipient_id=self._sender_id,
                chunk=chunk,
            )
