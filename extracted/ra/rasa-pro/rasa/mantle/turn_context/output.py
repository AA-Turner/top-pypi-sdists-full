"""Deliver agent responses and record exactly what the user received.

:class:`ResponseDelivery` is the one seam for replies in a turn. It runs the
outgoing hooks, appends the ``BotUttered`` event, and sends the text to the
output channel, through any of the delivery modes a reply can take.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import (
    TYPE_CHECKING,
    Any,
    Callable,
    List,
    Mapping,
    Optional,
    cast,
)

import structlog

from rasa.core.brokers.broker_only_metadata import attach_broker_only_metadata
from rasa.core.constants import (
    BOT_UTTERANCE_AGENT_MESSAGE_TYPE_KEY,
    LLM_TIME_TO_FIRST_TOKEN_MS_KEY,
    LLM_TOTAL_TIME_MS_KEY,
)
from rasa.core.voice.event_composition.events.constants import (
    RESPONSE_EVENT_ID_METADATA_KEY,
    RESPONSE_UNHEARD_METADATA_KEY,
)
from rasa.mantle.content.responses import ResponseButton, copy_custom_object
from rasa.mantle.hooks.constants import DISCARDED_EVENT_METADATA_KEY
from rasa.mantle.hooks.outgoing_message import (
    OutgoingDelivery,
    OutgoingMessageDecision,
    OutgoingRejectionFallback,
    apply_outgoing_message_hooks,
    outgoing_delivery,
)
from rasa.mantle.hooks.payloads import ChannelInfo
from rasa.mantle.hooks.registry import HookRegistry
from rasa.mantle.hooks.utils import output_channel_name
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.mantle.turn_context.cancellation import TurnCancellation
from rasa.mantle.turn_context.latency import TurnLatency
from rasa.mantle.turn_context.response_metadata import (
    FILLER_MESSAGE_TYPE,
    RESPONSE_SOURCE_METADATA_KEY,
    UTTER_ACTION_METADATA_KEY,
    ResponseSource,
    resolve_response_source,
)
from rasa.mantle.turn_context.sentence_channel import (
    SentenceAssembler,
    SentenceChannel,
    SentenceSegmenter,
    open_response_sink,
    whole_reply_is_one_sentence,
)
from rasa.shared.core.event_identity import new_event_id
from rasa.shared.core.events import BotUttered
from rasa.tracing import turn as turn_tracing
from rasa.tracing import voice as voice_tracing

if TYPE_CHECKING:
    from rasa.core.channels.channel import OutputChannel

structlogger = structlog.get_logger()


@dataclass(frozen=True)
class _OutgoingOutcome:
    """What the outgoing hooks decided for one text.

    *released_text* is the part of a rejected reply that is still sent, ahead of
    the rejection fallback. *emitted* is ``True`` when the text the user is
    meant to get (the whole reply, or *released_text*) already reached the
    channel, sentence by sentence, while the reply was checked.
    """

    decision: OutgoingMessageDecision
    released_text: str = ""
    emitted: bool = False


def _sent_sentences_outcome(channel: SentenceChannel) -> _OutgoingOutcome:
    """Describe a reply whose sentences were checked and sent as they arrived."""
    sent = channel.sent_text
    rejection = channel.rejection
    if rejection is None:
        return _OutgoingOutcome(OutgoingMessageDecision(text=sent), emitted=True)
    return _OutgoingOutcome(
        OutgoingMessageDecision(
            text="", rejected=True, response_message=rejection.response_message
        ),
        released_text=sent,
        emitted=True,
    )


def _channel_response_message(
    text: str,
    *,
    wire_buttons: list[dict[str, str]],
    custom: Mapping[str, Any] | None,
    delivery_kwargs: Mapping[str, str],
) -> dict[str, object]:
    """Build the ``send_response`` payload for buttons and/or custom JSON.

    Button replies keep an explicit text key, including when it is empty, so
    existing button delivery is unchanged. Custom-only replies omit empty text
    so the channel does not speak or post a blank message. An empty ``custom``
    object is stored on the event by the caller and omitted here, matching
    ``OutputChannel.send_response``, which skips a falsy ``custom`` value.
    """
    message: dict[str, object] = dict(delivery_kwargs)
    if wire_buttons or text:
        message["text"] = text
    if wire_buttons:
        message["buttons"] = wire_buttons
    if custom:
        message["custom"] = custom
    return message


def _wire_buttons(buttons: tuple[ResponseButton, ...]) -> list[dict[str, str]]:
    """Serialize delivery-ready buttons to the CALM ``BotUttered`` / channel shape.

    Prefer buttons already passed through
    :func:`~rasa.mantle.orchestration.memory_utils.resolve_response_buttons`.
    A missing ``payload`` is filled from ``title`` so delivery still succeeds if a
    call site skips resolution.
    """
    wire: list[dict[str, str]] = []
    for button in buttons:
        payload = button.payload
        if payload is None:
            structlogger.warning(
                "turn_context.button_payload_defaulted_from_title",
            )
            payload = button.title
        wire.append({"title": button.title, "payload": payload})
    return wire


def _bot_uttered_metadata(
    *,
    variant_metadata: Mapping[str, Any] | None,
    is_filler: bool,
    response_name: Optional[str],
    response_source: Optional[ResponseSource],
    llm_total_time_ms: Optional[float] = None,
    llm_time_to_first_token_ms: Optional[float] = None,
) -> dict[str, object]:
    """Merge variant authoring metadata with engine delivery metadata.

    Variant keys are preserved; engine keys (``utter_action``,
    ``mantle_response_source``, timing, filler type) win on collision. The
    timing keys duplicate the turn's spans and stay until Studio reads the
    spans (ENG-3455).
    """
    metadata: dict[str, object] = dict(variant_metadata or {})
    metadata[RESPONSE_SOURCE_METADATA_KEY] = resolve_response_source(
        is_filler, response_name, response_source
    ).value
    if is_filler:
        metadata[BOT_UTTERANCE_AGENT_MESSAGE_TYPE_KEY] = FILLER_MESSAGE_TYPE
    if response_name is not None:
        metadata[UTTER_ACTION_METADATA_KEY] = response_name
    if llm_time_to_first_token_ms is not None:
        metadata[LLM_TIME_TO_FIRST_TOKEN_MS_KEY] = llm_time_to_first_token_ms
    if llm_total_time_ms is not None:
        metadata[LLM_TOTAL_TIME_MS_KEY] = llm_total_time_ms
    return metadata


class _HookBufferedOutputChannel:
    """Discard provider chunks until the completed utterance passes the hooks."""

    supports_response_writer = False

    async def send_response_chunk_start(self, recipient_id: str, **kwargs: Any) -> None:
        return None

    async def send_response_chunk(
        self, recipient_id: str, chunk: str, **kwargs: Any
    ) -> None:
        return None

    async def send_response_chunk_end(self, recipient_id: str, **kwargs: Any) -> None:
        return None


class ResponseDelivery:
    """Deliver the turn's agent responses and record what the user received.

    One instance per turn. :meth:`send` and :meth:`record_streamed_message`
    are the two ways a reply is delivered. Both record the reply exactly as
    the user got it: a rejected draft leaves only its fallback on the tracker,
    muted text is recorded as not heard, and a cancelled turn records nothing.
    Tool text that a channel already accepted is recorded, not sent again, by
    :meth:`record_delivered_tool_stream`.
    """

    def __init__(
        self,
        *,
        tracker_handle: TrackerHandle,
        output_channel: "OutputChannel",
        sender_id: str,
        hooks: HookRegistry,
        resolve_rejection_fallback: Optional[
            Callable[[Optional[str]], OutgoingRejectionFallback]
        ],
        sentence_segmenter: Optional[SentenceSegmenter],
        cancellation: TurnCancellation,
        latency: TurnLatency,
        is_voice: Callable[[], bool],
    ) -> None:
        self._tracker_handle = tracker_handle
        self._output_channel = output_channel
        self._sender_id = sender_id
        self._hooks = hooks
        self._resolve_rejection_fallback = resolve_rejection_fallback
        self._sentence_segmenter = sentence_segmenter or whole_reply_is_one_sentence
        self._cancellation = cancellation
        self._latency = latency
        # The turn can change when input arrives mid-turn, so read it lazily.
        self._is_voice = is_voice
        self._delivery = outgoing_delivery(hooks)
        self._hook_buffered_output_channel = _HookBufferedOutputChannel()
        self._sentence_channel: Optional[SentenceChannel] = None
        self._agent_messages: List[str] = []
        self._streamed_event_id: Optional[str] = None

    @property
    def agent_messages(self) -> List[str]:
        """Non-filler agent messages sent so far this turn, in order.

        Filler / "thinking" utterances are excluded so this reads as the
        substantive turn output (e.g. whether a collect question is still the
        last thing the user heard).
        """
        return list(self._agent_messages)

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

        This is the single seam for response delivery in a turn. It appends a
        ``BotUttered`` event (so the message appears in conversation history)
        and forwards the text to the output channel — via ``send_response`` when
        *buttons* or *custom* are present, otherwise ``send_text_message``.

        Muted responses are recorded without delivery. Cancelled turns drop
        the message entirely. Outgoing hooks run only after that check; if
        cancellation lands while a hook is in flight, the hook still finishes
        and the send is then dropped.

        Args:
            text: The message to send to the user.
            is_filler: ``True`` when *text* is a filler / "thinking" message
                emitted before tool calls. The event is tagged with the filler
                ``agent_message_type`` metadata, and the channel is notified
                after the send so voice can pace the gap before the next
                utterance.
            response_name: Name of the response template the text came from
                (``utter_*``), stamped onto the event metadata for
                observability. ``None`` for free-form LLM text.
            response_source: Explicit provenance label for
                ``mantle_response_source``. When omitted, inferred from
                *is_filler* and *response_name*.
            llm_total_time_ms: Total LLM generation time in milliseconds,
                recorded as turn latency when this is the turn's first
                message.
            buttons: Static buttons from the selected response variant. When
                non-empty, ``BotUttered.data["buttons"]`` is set and the channel
                receives ``send_response`` instead of ``send_text_message``.
            variant_metadata: Authoring metadata from the selected response
                variant, merged into ``BotUttered.metadata``.
            custom: JSON object from the selected response variant. When set,
                including an empty object, ``BotUttered.data["custom"]`` stores
                a copy. A non-empty object is delivered via ``send_response``,
                which calls ``send_custom_json``.
            discarded: When ``True``, stamp the stored ``BotUttered`` so LLM
                history omits it. Used for incoming-message rejection replies.
            broker_only_metadata: Metadata that only the live event broker
                publish of the ``BotUttered`` carries. Dropped when an outgoing
                hook rejects the text.

        Returns:
            ``True`` when an outgoing hook rejected *text*, so the rejection
            fallback was recorded instead of the draft. ``False`` otherwise,
            including when the turn was cancelled and nothing was sent.

        """
        if self._cancellation.is_cancelled:
            structlogger.debug("turn_context.send_skipped_cancelled")
            voice_tracing.get_current_voice_turn_recorder().record_response_dropped(
                text=text, is_filler=is_filler
            )
            return False
        outcome = await self._decide_outgoing(text)
        if self._cancellation.is_cancelled:
            structlogger.debug("turn_context.send_skipped_cancelled_after_hook")
            voice_tracing.get_current_voice_turn_recorder().record_response_dropped(
                text=text, is_filler=is_filler
            )
            return False
        await self._commit_outgoing_message(
            decision=outcome.decision,
            released_text=outcome.released_text,
            is_filler=is_filler,
            response_name=response_name,
            response_source=response_source,
            llm_total_time_ms=llm_total_time_ms,
            buttons=buttons,
            variant_metadata=variant_metadata,
            custom=custom,
            streamed=False,
            emit_streamed_text=False,
            discarded=discarded,
            broker_only_metadata=broker_only_metadata,
        )
        return outcome.decision.rejected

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

        Without an outgoing modifier to run, ``acompletion_with_streaming`` has
        already sent *text* via ``send_response_chunk``. With a modifier that runs
        by sentence, each sentence was hooked and sent as it arrived, so this
        method only saves what was sent, followed by the rejection fallback when
        a sentence was rejected. With a modifier that runs on the whole reply,
        provider chunks were discarded instead; this method hooks the assembled
        text and emits the accepted or fallback utterance. Observe-only hooks
        still run here and do not replay tokens.
        Non-streaming turns keep using :meth:`send`. Buttons are delivered via
        :meth:`OutputChannel.send_buttons` without repeating the text. A
        non-empty ``custom`` object follows as a custom-only ``send_response``.
        Muted responses remain in history, with buttons, custom, and buffered
        text withheld.

        Args:
            text: The streamed message to record. Ignored when sentences were
                sent as they arrived: the sentences the user received are
                recorded instead.
            llm_time_to_first_token_ms: Time to the first content token, in
                ms. Like *llm_total_time_ms*, recorded as turn latency when
                this is the turn's first message.
            llm_total_time_ms: Total LLM generation time in milliseconds.
            is_filler: ``True`` when *text* is a filler / "thinking" message.
            response_name: Name of the response template the text came from
                (``utter_*``). ``None`` for free-form LLM text.
            response_source: Explicit provenance label for
                ``mantle_response_source``. When omitted, inferred from
                *is_filler* and *response_name*.
            buttons: Static buttons from the selected response variant. Stamped
                on ``BotUttered.data`` so tracker-based clients (Inspector) match
                the authored options, and delivered via
                :meth:`OutputChannel.send_buttons` so live-streaming channels
                get a second, text-less emit after the streamed utterance.
            variant_metadata: Authoring metadata from the selected response
                variant, merged into ``BotUttered.metadata``.
            custom: JSON object from the selected response variant. Stored on
                ``BotUttered.data["custom"]``. After the streamed text and any
                buttons, a non-empty object is delivered via ``send_response``
                with no text, so ``send_custom_json`` runs without repeating
                the utterance.
            broker_only_metadata: Metadata that only the live event broker
                publish of the ``BotUttered`` carries. Dropped when an outgoing
                hook rejects the text.

        Returns:
            ``True`` when an outgoing hook rejected the reply, so the rejection
            fallback was recorded instead of the draft. ``False`` otherwise,
            including when the turn was cancelled and nothing was recorded.
        """
        if self._cancellation.is_cancelled:
            structlogger.debug("turn_context.record_streamed_message_skipped_cancelled")
            voice_tracing.get_current_voice_turn_recorder().record_response_dropped(
                text=text, is_filler=is_filler
            )
            return False
        buffered = self.holds_outgoing_text()
        sentence_channel, self._sentence_channel = self._sentence_channel, None
        if sentence_channel is not None and sentence_channel.received_text:
            # The provider ended the reply already. Ending it again only
            # matters when it stopped before the channel did.
            await sentence_channel.send_response_chunk_end(self._sender_id)
            outcome = _sent_sentences_outcome(sentence_channel)
        else:
            outcome = await self._decide_outgoing(text)
        if self._cancellation.is_cancelled:
            structlogger.debug(
                "turn_context.record_streamed_message_skipped_cancelled_after_hook"
            )
            voice_tracing.get_current_voice_turn_recorder().record_response_dropped(
                text=text, is_filler=is_filler
            )
            return False
        await self._commit_outgoing_message(
            decision=outcome.decision,
            released_text=outcome.released_text,
            is_filler=is_filler,
            response_name=response_name,
            response_source=response_source,
            llm_total_time_ms=llm_total_time_ms,
            llm_time_to_first_token_ms=llm_time_to_first_token_ms,
            buttons=buttons,
            variant_metadata=variant_metadata,
            custom=custom,
            streamed=True,
            emit_streamed_text=buffered,
            text_emitted=outcome.emitted,
            broker_only_metadata=broker_only_metadata,
        )
        return outcome.decision.rejected

    def holds_outgoing_text(self) -> bool:
        """Whether text waits for the outgoing hooks before it is sent."""
        return self._delivery is not OutgoingDelivery.BY_TOKEN

    async def _decide_outgoing(self, text: str) -> _OutgoingOutcome:
        """Run the outgoing hooks once on a completed text."""
        return _OutgoingOutcome(await self._run_outgoing_hooks(text))

    async def _run_outgoing_hooks(self, text: str) -> OutgoingMessageDecision:
        """Run the outgoing hooks on one text, a sentence or a whole reply."""
        return await apply_outgoing_message_hooks(
            self._hooks,
            text,
            sender_id=self._sender_id,
            channel=self._outgoing_channel(),
            is_voice=self._is_voice(),
        )

    def _outgoing_channel(self) -> ChannelInfo:
        return ChannelInfo(name=output_channel_name(self._output_channel))

    def _outgoing_rejection_fallback(
        self, response_message: Optional[str]
    ) -> Optional[OutgoingRejectionFallback]:
        """Resolve named fallback via the processor-owned SkillExecutor.

        Production always binds a resolver. When the binder is missing, log and
        drop the send so the blocked draft is never uttered.
        """
        if self._resolve_rejection_fallback is None:
            structlogger.warning(
                "mantle.turn_context.outgoing_rejection_fallback_unbound",
                response_message=response_message,
            )
            return None
        return self._resolve_rejection_fallback(response_message)

    async def _commit_outgoing_message(
        self,
        *,
        decision: OutgoingMessageDecision,
        is_filler: bool,
        response_name: Optional[str],
        response_source: Optional[ResponseSource],
        llm_total_time_ms: Optional[float],
        buttons: tuple[ResponseButton, ...],
        variant_metadata: Mapping[str, Any] | None,
        streamed: bool,
        emit_streamed_text: bool,
        llm_time_to_first_token_ms: Optional[float] = None,
        discarded: bool = False,
        custom: Mapping[str, Any] | None = None,
        broker_only_metadata: Mapping[str, Any] | None = None,
        released_text: str = "",
        text_emitted: bool = False,
    ) -> None:
        """Store and deliver post-hook text on the send or streaming path.

        A rejected draft was never uttered, so nothing but the text the user
        actually receives reaches the tracker. The fallback is the template the
        bot builder wrote for this rejection, so it is delivered as authored
        and is not passed through the outgoing-text hooks again. *released_text*,
        the part of a streamed reply that was sent before a rejection, is kept as
        its own message, without buttons or custom payload. *text_emitted* means
        that part, or the whole reply, was already sent sentence by sentence.
        """
        if released_text:
            await self._commit_outgoing_message(
                decision=OutgoingMessageDecision(text=released_text),
                is_filler=is_filler,
                response_name=response_name,
                response_source=response_source,
                llm_total_time_ms=llm_total_time_ms,
                llm_time_to_first_token_ms=llm_time_to_first_token_ms,
                buttons=(),
                variant_metadata=None,
                streamed=streamed,
                emit_streamed_text=emit_streamed_text and not text_emitted,
                discarded=discarded,
            )
        if decision.rejected:
            # The modifier blocked the draft. ``response_message`` is a
            # responses.yml name; resolve it to the text, buttons, and metadata
            # the user should see instead.
            fallback = self._outgoing_rejection_fallback(decision.response_message)
            if fallback is None:
                return
            # The user receives a template reply, not the blocked draft, so drop
            # the draft's filler flag, provenance, and LLM timings.
            text = fallback.text
            is_filler = False
            response_name = fallback.response_name
            response_source = None
            llm_total_time_ms = None
            llm_time_to_first_token_ms = None
            buttons = fallback.buttons
            variant_metadata = fallback.variant_metadata
            # The fallback template is what the user receives. Draft ``custom``
            # belongs to the blocked utterance; use the template's instead.
            custom = fallback.custom
            broker_only_metadata = None
        else:
            text = decision.text
            # text_emitted: the sentences the user already heard are not emitted
            # again. A rejected reply skips this gate, because its fallback was
            # never sent.
            emit_streamed_text = emit_streamed_text and not text_emitted
        metadata = _bot_uttered_metadata(
            variant_metadata=variant_metadata,
            is_filler=is_filler,
            response_name=response_name,
            response_source=response_source,
            llm_total_time_ms=llm_total_time_ms,
            llm_time_to_first_token_ms=llm_time_to_first_token_ms,
        )
        # Incoming-message rejection replies are stored but omitted from LLM
        # history, so the blocked user text and this reply stay out of the prompt.
        if discarded:
            metadata[DISCARDED_EVENT_METADATA_KEY] = True
        wire_buttons = _wire_buttons(buttons)
        data: dict[str, object] = {"buttons": wire_buttons} if wire_buttons else {}
        # Channels mutate custom payloads in place. Keep the tracker copy
        # separate from the copy handed to the channel.
        stored_custom = copy_custom_object(custom) if custom is not None else None
        channel_custom = (
            copy_custom_object(stored_custom) if stored_custom is not None else None
        )
        if stored_custom is not None:
            data["custom"] = stored_custom
        if self._cancellation.is_interrupted:
            metadata[RESPONSE_UNHEARD_METADATA_KEY] = True
        event = BotUttered(text=text, data=data, metadata=metadata)
        if broker_only_metadata:
            attach_broker_only_metadata(event, broker_only_metadata)
        if streamed:
            event.event_id = self._streamed_event_id
            self._streamed_event_id = None
        self._tracker_handle.apply_events([event])
        self._latency.record_first_agent_response(
            llm_time_to_first_token_ms, llm_total_time_ms
        )
        turn_tracing.record_turn_bot_message()
        delivery_kwargs: dict[str, str] = {}
        if self._is_voice() and event.event_id is not None:
            delivery_kwargs[RESPONSE_EVENT_ID_METADATA_KEY] = event.event_id
        if not self._cancellation.is_interrupted:
            if streamed:
                # Tokens already went to the channel unless a modifier forced
                # them to be held. Buttons and custom are separate, text-less
                # messages so the utterance is not spoken or posted again.
                if emit_streamed_text:
                    await self._emit_streamed_text(
                        text, **{RESPONSE_EVENT_ID_METADATA_KEY: event.event_id}
                    )
                if wire_buttons:
                    await self._output_channel.send_buttons(
                        self._sender_id, wire_buttons
                    )
                if channel_custom:
                    await self._output_channel.send_response(
                        self._sender_id,
                        _channel_response_message(
                            "",
                            wire_buttons=[],
                            custom=channel_custom,
                            delivery_kwargs=delivery_kwargs,
                        ),
                    )
            elif wire_buttons or stored_custom is not None:
                await self._output_channel.send_response(
                    self._sender_id,
                    _channel_response_message(
                        text,
                        wire_buttons=wire_buttons,
                        custom=channel_custom,
                        delivery_kwargs=delivery_kwargs,
                    ),
                )
            else:
                await self._output_channel.send_text_message(
                    self._sender_id, text, **delivery_kwargs
                )
            self._output_channel.note_last_streamed_bot_message_was_filler(is_filler)
        if is_filler and not self._cancellation.is_interrupted:
            voice_tracing.get_current_voice_turn_recorder().record_filler_sent(
                response_name=response_name, text=text
            )
        elif not is_filler:
            self._agent_messages.append(text)
        # Inspector redraws from after_action_executed; the turn-end hook fires
        # only once, so each committed response publishes its own update.
        await self._publish_incremental_response()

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

        Unlike :meth:`record_streamed_message`, this still records when the
        turn is cancelled. Text the channel already accepted stays on the
        tracker. On a voice response writer, accepted means queued for
        playback, which can be before the user hears it. An interrupted stream
        records that text only: no buttons and no second delivery of the text.
        A cancellation observed here, including one that lands while the
        channel is closing, is treated as an interrupt, so buttons and
        authoring metadata for a finished stream are dropped.

        Outgoing observers run once on the completed string. A rewrite or
        rejection is ignored, because the channel already accepted *text*.
        A cancellation that lands during that hook still stores *text*, and
        drops buttons and authoring metadata.

        Text withheld after a barge-in is recorded as not heard, with its
        buttons stored but not sent, as muted responses are on :meth:`send`.

        Args:
            text: Concatenation of pieces the channel already accepted.
            interrupted: ``True`` when the stream stopped before it finished.
            buttons: Buttons for a finished stream. Ignored when *interrupted*.
            variant_metadata: Authoring metadata merged into the event. Ignored
                when the stream is interrupted or the turn is already cancelled.
            response_event_id: Event id reserved when the stream opened, which its
                playback markers carry. ``None`` keeps a generated id.
        """
        if self._cancellation.is_cancelled:
            interrupted = True
        # The channel already accepted this text. Observers still see it.
        # A rewrite or rejection cannot replace what was queued. A cancel
        # during the await must not skip the record, and it drops buttons.
        hook_cancelled: BaseException | None = None
        try:
            await apply_outgoing_message_hooks(
                self._hooks,
                text,
                sender_id=self._sender_id,
                channel=ChannelInfo(name=output_channel_name(self._output_channel)),
                is_voice=self._is_voice(),
            )
        except asyncio.CancelledError as exc:
            hook_cancelled = exc
        if self._cancellation.is_cancelled or hook_cancelled is not None:
            interrupted = True
        delivered_buttons = () if interrupted else buttons
        if interrupted:
            variant_metadata = None
        metadata = _bot_uttered_metadata(
            variant_metadata=variant_metadata,
            is_filler=False,
            response_name=None,
            response_source=None,
        )
        muted = self._cancellation.is_interrupted
        if muted:
            metadata[RESPONSE_UNHEARD_METADATA_KEY] = True
        wire_buttons = _wire_buttons(delivered_buttons)
        data: dict[str, object] = {"buttons": wire_buttons} if wire_buttons else {}
        event = BotUttered(text=text, data=data, metadata=metadata)
        if response_event_id is not None:
            event.event_id = response_event_id
        self._tracker_handle.apply_events([event])
        self._latency.record_first_agent_response(None, None)
        turn_tracing.record_turn_bot_message()
        if not muted:
            if wire_buttons:
                await self._output_channel.send_buttons(self._sender_id, wire_buttons)
            self._output_channel.note_last_streamed_bot_message_was_filler(False)
        self._agent_messages.append(text)
        await self._publish_incremental_response()
        if hook_cancelled is not None:
            raise hook_cancelled

    async def _emit_streamed_text(self, text: str, **kwargs: Any) -> None:
        """Emit one whole post-hook utterance through the streaming protocol.

        Writer-capable channels (voice) enqueue through ``open_response`` so
        delivery uses the same serialized worker as live LLM streaming.
        """
        sink = await open_response_sink(
            self._output_channel, self._sender_id, kwargs, follow_kwargs=kwargs
        )
        try:
            await sink.write(text)
        finally:
            await sink.end()

    @property
    def llm_streaming_output_channel(self) -> "OutputChannel":
        """Channel used while assembling an LLM streaming response.

        Without a project ``modify_outgoing_message`` hook, tokens go straight
        to the channel; the shipped default changes nothing, so it never holds
        them. A project hook runs on the whole reply, so provider chunks are
        discarded and the accepted or fallback text is emitted once from
        :meth:`record_streamed_message`. A project hook that opted in with
        ``stream_by_sentence=True`` gets a sentence channel instead: each
        sentence is hooked once it is complete and sent right away. A new one
        starts when the previous one has finished. Observe-only hooks do not
        hold tokens. The two stand-in channels implement only the chunk methods
        the provider calls, which is why they are cast to :class:`OutputChannel`.
        """
        if self._delivery is OutgoingDelivery.BY_TOKEN:
            return self._output_channel
        if self._delivery is OutgoingDelivery.BY_REPLY:
            return cast("OutputChannel", self._hook_buffered_output_channel)
        if self._sentence_channel is None or self._sentence_channel.is_finished:
            self._sentence_channel = SentenceChannel(
                self._output_channel,
                SentenceAssembler(self._sentence_segmenter),
                self._run_outgoing_hooks,
                is_cancelled=lambda: self._cancellation.is_cancelled,
            )
        return cast("OutputChannel", self._sentence_channel)

    @property
    def ends_turn_on_rejected_outgoing_text(self) -> bool:
        """Whether a rejected filler drops the tool calls that came with it.

        Only a hook that opted in to sentence mode does this: part of the text
        may already have reached the user, so acting on the rest of the reply
        would not match what they received. Other hooks keep the earlier
        behavior, where the tool calls still run after the rejection response.
        """
        return self._delivery is OutgoingDelivery.BY_SENTENCE

    def begin_streamed_response(self) -> Optional[str]:
        """Reserve the event id of a streamed response before its first token.

        The channel names the response by this id while streaming, before the
        ``BotUttered`` exists; :meth:`record_streamed_message` then assigns it to
        that event. Voice stamps playback markers with it so a barge-in can name
        the response it cut off, and live subscribers use it to tell that
        streamed text is already committed.
        """
        self._streamed_event_id = new_event_id()
        return self._streamed_event_id

    async def _publish_incremental_response(self) -> None:
        """Push the just-committed response to live tracker subscribers.

        A Mantle turn commits several ``BotUttered`` events but only fires
        ``after_prediction_loop_end`` once, at turn end. Subscribers that render
        the conversation from tracker dumps (the Inspector) would therefore show
        every response of the turn at once. Firing ``after_action_executed`` per
        response makes them re-render as soon as each response is produced.

        Awaitables returned by hook implementations (e.g. the voice channel's
        language update) are gathered with ``return_exceptions=True`` and their
        errors logged — mirroring the processor's ``after_action_executed`` path.
        A failing callback must not propagate out of response delivery, since the
        message has already been committed and streamed; letting it escape would
        abort the rest of the turn and skip finalization.
        """
        import asyncio
        import inspect

        from rasa.plugin import plugin_manager

        results = plugin_manager().hook.after_action_executed(
            tracker=self._tracker_handle.tracker
        )
        awaitables = [result for result in results if inspect.isawaitable(result)]
        if not awaitables:
            return
        hook_errors = await asyncio.gather(*awaitables, return_exceptions=True)
        for index, hook_error in enumerate(hook_errors):
            if isinstance(hook_error, Exception):
                structlogger.exception(
                    "mantle.turn_context.after_action_executed.exception",
                    hook_result_index=index,
                    error=hook_error,
                )
