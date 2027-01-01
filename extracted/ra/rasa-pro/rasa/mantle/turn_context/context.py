"""Per-message turn context for one engine turn.

Established once at the start of each engine turn and exposed through a
:class:`contextvars.ContextVar` so that any code running within the turn's
async call stack — the orchestrator, the skill executor, builder ``@tool``
functions — can emit agent responses and read turn state without threading
parameters through every method signature.

What the context provides
-------------------------
- **Ambient access**: :func:`current_turn_context` from anywhere in the turn.
- **One way to reply**: :meth:`MessageTurnContext.send` and
  :meth:`MessageTurnContext.record_streamed_message`. Each records exactly what
  the user received.
- **Turn state**: the current input, the messages sent, skipped collects,
  latency, and whether a transfer was sent.
- **Stop signals**: cancelled (stop working), interrupted (stay quiet while
  working), and new input (restart the turn with it).

The context is a thin facade. The work lives in collaborators it creates:
:class:`~rasa.mantle.turn_context.output.ResponseDelivery` delivers replies,
:class:`~rasa.mantle.turn_context.builder_tool_stream_session.BuilderToolStreamSession`
owns the open tool stream,
:class:`~rasa.mantle.turn_context.cancellation.TurnCancellation` reads the stop
signals, and :class:`~rasa.mantle.turn_context.latency.TurnLatency` times the
first output.

Why a context var (and what it deliberately does *not* carry)
-------------------------------------------------------------
Response emission targets *downward* from the turn coroutine into the output
channel, so an ambient ``ContextVar`` set at turn start is visible everywhere
it needs to be (including the audio-sender task spawned inside
``send_text_message`` for streaming voice).

Cancellation crosses task boundaries through a shared token: it stops
execution. A voice barge-in only mutes the output channel while the engine keeps
working. User input that arrives during the turn is taken in by the turn itself
(:meth:`MessageTurnContext.take_pending_input`) at the orchestrator's restart
points.
"""

from __future__ import annotations

import time
from contextvars import ContextVar, Token
from typing import (
    TYPE_CHECKING,
    Any,
    Awaitable,
    Callable,
    List,
    Mapping,
    Optional,
    TypeVar,
)

import structlog

from rasa.api.channels.v1.transfer import TransferError, TransferRequest
from rasa.core.turn_latency import AgentResponseLatency
from rasa.mantle.content.responses import ResponseButton
from rasa.mantle.hooks.outgoing_message import OutgoingRejectionFallback
from rasa.mantle.hooks.registry import HookRegistry
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.mantle.state.turn import IncomingTurn, turn_id_for
from rasa.mantle.turn_context.builder_tool_stream_session import (
    BuilderToolStreamSession,
)
from rasa.mantle.turn_context.cancellation import TurnCancellation
from rasa.mantle.turn_context.latency import TurnLatency
from rasa.mantle.turn_context.output import ResponseDelivery
from rasa.mantle.turn_context.pending_input import (
    ConsumePendingInput,
    next_pending_turn,
)
from rasa.mantle.turn_context.response_metadata import ResponseSource
from rasa.mantle.turn_context.sentence_channel import SentenceSegmenter
from rasa.mantle.turn_context.skipped_collects import SkippedCollectView
from rasa.tracing import turn as turn_tracing

if TYPE_CHECKING:
    from rasa.agents.core.cancellation import CancellationToken
    from rasa.core.channels.channel import OutputChannel

T = TypeVar("T")

structlogger = structlog.get_logger()

_current_turn_ctx: ContextVar["MessageTurnContext"] = ContextVar("message_turn_ctx")


class MessageTurnContext:
    """Ambient context for the message the agent is currently handling.

    One instance per engine turn. Use it as an async context manager so the
    context var is set on entry and reset on exit::

        async with MessageTurnContext(
            handle, turn, channel, sender_id, token, turn_id=turn_id_for(turn)
        ):
            await orchestrator.run_turn(handle, turn)

    Inside that block any code can reach the live context via
    :func:`current_turn_context` and emit a response with
    :meth:`send` — no parameter threading required.
    """

    def __init__(
        self,
        tracker_handle: TrackerHandle,
        turn: IncomingTurn,
        output_channel: "OutputChannel",
        sender_id: str,
        cancellation: Optional["CancellationToken"] = None,
        consume_pending_input: Optional[ConsumePendingInput] = None,
        hooks: Optional[HookRegistry] = None,
        resolve_rejection_fallback: Optional[
            Callable[[Optional[str]], OutgoingRejectionFallback]
        ] = None,
        sentence_segmenter: Optional[SentenceSegmenter] = None,
        *,
        turn_id: Optional[str] = None,
    ) -> None:
        self._tracker_handle = tracker_handle
        self._turn = turn
        self._output_channel = output_channel
        self._sender_id = sender_id
        self._consume_pending_input = consume_pending_input
        self._turn_id = turn_id if turn_id is not None else turn_id_for(turn)
        self._reset_token: Optional[Token] = None
        self._turn_start_time: Optional[float] = None
        self._skipped_collects: List[SkippedCollectView] = []
        self._transfer_sent = False

        self._cancellation = TurnCancellation(cancellation, output_channel)
        self._latency = TurnLatency()
        self._responses = ResponseDelivery(
            tracker_handle=tracker_handle,
            output_channel=output_channel,
            sender_id=sender_id,
            hooks=hooks if hooks is not None else HookRegistry.empty(),
            resolve_rejection_fallback=resolve_rejection_fallback,
            sentence_segmenter=sentence_segmenter,
            cancellation=self._cancellation,
            latency=self._latency,
            is_voice=lambda: self._turn.is_voice,
        )
        self._builder_tool_stream = BuilderToolStreamSession(
            output_channel=output_channel,
            sender_id=sender_id,
            responses=self._responses,
            cancellation=self._cancellation,
        )

    # -- Turn identity and plain state ----------------------------------------

    @property
    def tracker_handle(self) -> TrackerHandle:
        """Live tracker wrapper for the current turn."""
        return self._tracker_handle

    @property
    def turn(self) -> IncomingTurn:
        """The incoming user turn being handled."""
        return self._turn

    @property
    def turn_id(self) -> str:
        """Observability id of this turn (``rasa.turn.id`` on its spans).

        Resolved once per turn by :func:`rasa.mantle.state.turn.turn_id_for`:
        the triggering ``UserUttered.message_id`` for user-message turns, a
        fresh uuid otherwise. The processor passes the id it resolved so the
        ``rasa.turn`` span and this context agree; a context created without
        one resolves it itself.
        """
        return self._turn_id

    @property
    def output_channel(self) -> "OutputChannel":
        """Output channel for the current turn (text or streaming delivery)."""
        return self._output_channel

    @property
    def sender_id(self) -> str:
        """Conversation id passed to the output channel."""
        return self._sender_id

    @property
    def turn_start_time(self) -> Optional[float]:
        """Per-turn start time, or ``None`` before the context is entered."""
        return self._turn_start_time

    @property
    def agent_messages(self) -> List[str]:
        """Non-filler agent messages sent so far this turn, in order.

        Filler / "thinking" utterances are excluded so this reads as the
        substantive turn output (e.g. whether a collect question is still the
        last thing the user heard).
        """
        return self._responses.agent_messages

    # -- Stop signals ---------------------------------------------------------

    @property
    def is_cancelled(self) -> bool:
        """Whether execution has been cancelled, such as on call teardown.

        The token is created per turn by the caller, so a set token always
        reflects an interrupt of *this* turn.
        """
        return self._cancellation.is_cancelled

    @property
    def is_interrupted(self) -> bool:
        """Whether output is suppressed while execution continues."""
        return self._cancellation.is_interrupted

    async def run_cancellable(self, awaitable: Awaitable[T]) -> T:
        """Await *awaitable*, aborting immediately when this turn is cancelled.

        Races the work against the per-turn cancellation token so an in-flight
        LLM call, tool call, or skill step does not block call teardown. Raises
        :exc:`~rasa.agents.core.cancellation.OperationCancelled` when cancel
        wins. Without a token, behaves as a plain ``await``.
        """
        return await self._cancellation.run_cancellable(awaitable)

    async def take_pending_input(self) -> bool:
        """Take in user input that arrived while this turn was running.

        Appends the input to the live tracker and makes the latest user input the
        current :attr:`turn`. Output produced for the previous input is stopped,
        and the floor is handed back so replies to the new input are heard.

        Returns:
            Whether new user input was taken in; the caller then restarts the turn
            with it.
        """
        turn = await next_pending_turn(
            self._consume_pending_input, self._tracker_handle, self._turn
        )
        if turn is None:
            return False
        self._turn = turn
        self._skipped_collects.clear()
        if not self.is_interrupted:
            await self._output_channel.interrupt_response()
        await self._output_channel.resume_response()
        return True

    # -- Replies --------------------------------------------------------------

    async def send(
        self,
        text: str,
        *,
        is_filler: bool = False,
        response_name: Optional[str] = None,
        response_source: Optional[ResponseSource] = None,
        llm_total_time_ms: Optional[float] = None,
        buttons: tuple[ResponseButton, ...] = (),
        variant_metadata: Mapping[str, Any] | None = None,
        custom: Mapping[str, Any] | None = None,
        discarded: bool = False,
        broker_only_metadata: Mapping[str, Any] | None = None,
    ) -> bool:
        """Emit one agent response: record it on the tracker and deliver it.

        This is the single seam for response delivery in a turn. See
        :meth:`ResponseDelivery.send` for the arguments and the delivery rules.
        A send while a tool stream is open is rejected so the two deliveries
        cannot share one voice session.

        Returns:
            ``True`` when an outgoing hook rejected *text*, so the rejection
            fallback was recorded instead of the draft. ``False`` otherwise,
            including when the turn was cancelled and nothing was sent.

        Raises:
            RuntimeError: When a tool stream is still open.
        """
        if self._builder_tool_stream.is_open:
            raise RuntimeError("Cannot send while a tool stream is open.")
        return await self._responses.send(
            text,
            is_filler=is_filler,
            response_name=response_name,
            response_source=response_source,
            llm_total_time_ms=llm_total_time_ms,
            buttons=buttons,
            variant_metadata=variant_metadata,
            custom=custom,
            discarded=discarded,
            broker_only_metadata=broker_only_metadata,
        )

    async def record_streamed_message(
        self,
        text: str,
        *,
        llm_time_to_first_token_ms: Optional[float] = None,
        llm_total_time_ms: Optional[float] = None,
        is_filler: bool = False,
        response_name: Optional[str] = None,
        response_source: Optional[ResponseSource] = None,
        buttons: tuple[ResponseButton, ...] = (),
        variant_metadata: Mapping[str, Any] | None = None,
        custom: Mapping[str, Any] | None = None,
        broker_only_metadata: Mapping[str, Any] | None = None,
    ) -> bool:
        """Record completed LLM text and finish its streaming delivery.

        See :meth:`ResponseDelivery.record_streamed_message` for the arguments
        and how each outgoing-hook mode is handled.

        Returns:
            ``True`` when an outgoing hook rejected the reply, so the rejection
            fallback was recorded instead of the draft. ``False`` otherwise,
            including when the turn was cancelled and nothing was recorded.
        """
        return await self._responses.record_streamed_message(
            text,
            llm_time_to_first_token_ms=llm_time_to_first_token_ms,
            llm_total_time_ms=llm_total_time_ms,
            is_filler=is_filler,
            response_name=response_name,
            response_source=response_source,
            buttons=buttons,
            variant_metadata=variant_metadata,
            custom=custom,
            broker_only_metadata=broker_only_metadata,
        )

    def begin_streamed_response(self) -> Optional[str]:
        """Reserve the event id of a streamed response before its first token.

        The channel names the response by this id while streaming, before the
        ``BotUttered`` exists; :meth:`record_streamed_message` then assigns it to
        that event. Voice stamps playback markers with it so a barge-in can name
        the response it cut off, and live subscribers use it to tell that
        streamed text is already committed.
        """
        return self._responses.begin_streamed_response()

    @property
    def llm_streaming_output_channel(self) -> "OutputChannel":
        """Channel used while assembling an LLM streaming response.

        Without a project ``modify_outgoing_message`` hook, tokens go straight
        to the channel. A hook that runs on the whole reply holds them, and a
        hook that opted in to ``stream_by_sentence=True`` gets a sentence
        channel. See :attr:`ResponseDelivery.llm_streaming_output_channel`.
        """
        return self._responses.llm_streaming_output_channel

    @property
    def ends_turn_on_rejected_outgoing_text(self) -> bool:
        """Whether a rejected filler drops the tool calls that came with it.

        Only a hook that opted in to sentence mode does this: part of the text
        may already have reached the user, so acting on the rest of the reply
        would not match what they received. Other hooks keep the earlier
        behavior, where the tool calls still run after the rejection response.
        """
        return self._responses.ends_turn_on_rejected_outgoing_text

    def record_agent_message_appended(self) -> None:
        """Count an agent message another component appended to the tracker.

        For ``BotUttered`` events that bypass :meth:`send` (e.g. a skill's
        unmet-precondition notice), so the turn's first-output latency and
        the turn metrics see them like any other agent message.
        """
        self._latency.record_first_agent_response(None, None)
        turn_tracing.record_turn_bot_message()

    # -- Tool streams ---------------------------------------------------------

    def begin_tool_stream(self) -> None:
        """Open the single tool-owned stream for this turn.

        Raises:
            RuntimeError: When a tool stream is already open.
        """
        self._builder_tool_stream.begin()

    async def write_tool_stream(self, chunk: str) -> None:
        """Deliver one text piece of the open tool stream.

        Raises:
            RuntimeError: When no tool stream is open.
        """
        await self._builder_tool_stream.write(chunk)

    async def close_tool_stream(
        self,
        *,
        interrupted: bool = False,
        buttons: tuple[ResponseButton, ...] = (),
        variant_metadata: Mapping[str, Any] | None = None,
    ) -> None:
        """Finish the open tool stream and record what the user received.

        See :meth:`BuilderToolStreamSession.close`. A second close is a no-op.
        """
        await self._builder_tool_stream.close(
            interrupted=interrupted,
            buttons=buttons,
            variant_metadata=variant_metadata,
        )

    async def record_delivered_tool_stream(
        self,
        text: str,
        *,
        interrupted: bool,
        buttons: tuple[ResponseButton, ...] = (),
        variant_metadata: Mapping[str, Any] | None = None,
        response_event_id: Optional[str] = None,
    ) -> None:
        """Record text a tool stream already handed to the channel.

        See :meth:`ResponseDelivery.record_delivered_tool_stream`.
        """
        await self._responses.record_delivered_tool_stream(
            text,
            interrupted=interrupted,
            buttons=buttons,
            variant_metadata=variant_metadata,
            response_event_id=response_event_id,
        )

    # -- Transfer -------------------------------------------------------------

    @property
    def transfer_sent(self) -> bool:
        """Whether this turn sent a transfer request to the channel."""
        return self._transfer_sent

    async def send_transfer(self, request: TransferRequest) -> None:
        """Send a staged transfer after the local playback estimate ends."""
        await self._output_channel.wait_for_transfer_playback()
        if self.is_cancelled or self.is_interrupted:
            raise TransferError("The turn was interrupted before transfer.")
        await self._output_channel.transfer(
            self._sender_id,
            target=request.target,
            context=request.context,
        )
        self._transfer_sent = True

    # -- Skipped collects -----------------------------------------------------

    @property
    def skipped_collects(self) -> tuple[SkippedCollectView, ...]:
        """Collects skipped this user turn because the value was already set."""
        return tuple(self._skipped_collects)

    def record_skipped_collect(self, field_name: str, display_value: str) -> None:
        """Remember a skipped collect for this turn's mixed-control prompt.

        Duplicate field names keep the first recorded display value.
        """
        for existing in self._skipped_collects:
            if existing.field_name == field_name:
                return
        self._skipped_collects.append(
            SkippedCollectView(field_name=field_name, display_value=display_value)
        )

    # -- Latency --------------------------------------------------------------

    @property
    def first_agent_response(self) -> Optional[AgentResponseLatency]:
        """LLM timing of the turn's first agent message, ``None`` before it."""
        return self._latency.first_agent_response

    @property
    def llm_generation_before_first_output_ms(self) -> Optional[float]:
        """Time spent in LLM calls that finished before the first agent message.

        Excludes the call that produced the first message when it came from
        the LLM, so its duration is not counted twice with its TTFT. ``None``
        when no such call ran or no agent message was sent yet.
        """
        return self._latency.llm_generation_before_first_output_ms

    def record_llm_call_latency(self, latency_ms: Optional[float]) -> None:
        """Remember the duration of an engine LLM call completed in this turn.

        Feeds :attr:`llm_generation_before_first_output_ms`; calls completed
        after the first agent message do not change it.

        Args:
            latency_ms: Provider call duration (``LLMResponse.latency_ms``).
        """
        self._latency.record_llm_call(latency_ms)

    # -- Lifetime -------------------------------------------------------------

    async def __aenter__(self) -> "MessageTurnContext":
        """Bind this context as the ambient turn context."""
        self._turn_start_time = time.time()
        structlogger.debug(
            "mantle.turn_context.output_channel",
            channel=type(self._output_channel).__name__,
            supports_streaming=self._output_channel.supports_streaming,
        )
        self._reset_token = _current_turn_ctx.set(self)
        return self

    async def __aexit__(self, *exc_info: object) -> None:
        """Restore the previous ambient turn context."""
        if self._reset_token is not None:
            _current_turn_ctx.reset(self._reset_token)
            self._reset_token = None


def current_turn_context() -> MessageTurnContext:
    """Return the ambient :class:`MessageTurnContext` for the active turn.

    Raises:
        LookupError: when called outside an established turn context.
    """
    return _current_turn_ctx.get()


def skipped_collects_for_current_turn() -> tuple[SkippedCollectView, ...]:
    """Skip facts recorded this user turn, or empty outside a turn context."""
    try:
        return current_turn_context().skipped_collects
    except LookupError:
        return ()
