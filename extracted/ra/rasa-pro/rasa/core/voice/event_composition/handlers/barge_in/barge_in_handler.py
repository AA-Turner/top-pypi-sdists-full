"""Barge-in event composition handler."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import (
    Any,
    Awaitable,
    Callable,
    ClassVar,
    Deque,
    Dict,
    Optional,
    Sequence,
)

import structlog

from rasa.core.channels.conversation_queue.queue import ConversationQueue
from rasa.core.channels.voice_stream.call_state import call_state
from rasa.core.voice.event_composition.events import (
    BargeInInteractionEvent,
    CompositeEvent,
    UserInputSuppressedInteractionEvent,
)
from rasa.core.voice.event_composition.events.input_events import (
    FinalTranscriptInputEvent,
    PartialTranscriptInputEvent,
    TranscriptInputEvent,
)
from rasa.core.voice.event_composition.handlers.barge_in.backchannel.detector import (
    BackchannelDetector,
)
from rasa.core.voice.event_composition.handlers.barge_in.backchannel.runtime import (
    loaded_classifier,
)
from rasa.core.voice.event_composition.handlers.barge_in.verdict import BargeInVerdict
from rasa.core.voice.event_composition.handlers.protocol import (
    RawEventTypes,
)
from rasa.core.voice.interruptions import (
    InterruptionConfig,
    InterruptionCooldown,
    InterruptionCooldownScope,
)
from rasa.shared.core.constants import (
    BARGE_IN_VERDICT_METADATA_KEY,
    INTERRUPTION_COOLDOWN_DESCRIPTION,
    INTERRUPTION_COOLDOWN_REASON,
    SUPPRESSION_REASON_METADATA_KEY,
)
from rasa.shared.core.event_identity import new_event_id
from rasa.tracing import turn as turn_tracing
from rasa.tracing import voice as voice_tracing

structlogger = structlog.get_logger()

# A callback run synchronously when a barge-in is accepted. The composer wires
# these to side effects other handlers expose (e.g. clearing playback state), so
# they take effect within the same raw batch as the accept.
BargeInDetectedHook = Callable[[], None]
BargeInAcceptedCallback = Callable[[], Awaitable[None]]
BargeInMetadataProvider = Callable[[], Optional[Dict[str, Any]]]
BotTextProvider = Callable[[], Optional[str]]


@dataclass
class InterruptionCooldownTracker:
    """Accepted interruption times and the cooldown deadline for one handler.

    One handler exists per call, so calls that share an ``InterruptionConfig``
    do not share this counter. Expiry is a deadline comparison, not a timer task.
    """

    accepted_at: Deque[float] = field(default_factory=deque)
    cooldown_until: Optional[float] = None

    def in_cooldown(self, now: float) -> bool:
        """Test whether ``now`` is still inside an engaged cooldown."""
        return self.cooldown_until is not None and now < self.cooldown_until

    def accepts_another(
        self, now: float, max_interruptions: int, window: float
    ) -> bool:
        """Test whether another accepted interruption at ``now`` stays allowed."""
        self._prune(now, window)
        return len(self.accepted_at) < max_interruptions

    def record_accepted(self, now: float, window: float) -> None:
        """Record an accepted interruption and drop times that have left the window."""
        self._prune(now, window)
        self.accepted_at.append(now)

    def engage_cooldown(self, now: float, duration: float) -> None:
        """Disable interruptions until ``now + duration`` and drop the burst.

        The timestamps that opened the cooldown must leave the window now. If
        they stayed, the next overlap after the deadline would still reach
        ``max_interruptions`` and start another cooldown.
        """
        self.cooldown_until = now + duration
        self.accepted_at.clear()

    def clear_window(self) -> None:
        """Drop the accepted-interruption count without ending an active cooldown."""
        self.accepted_at.clear()

    def _prune(self, now: float, window: float) -> None:
        cutoff = now - window
        while self.accepted_at and self.accepted_at[0] < cutoff:
            self.accepted_at.popleft()


class BargeInHandler:
    """Identify accepted barge-ins and publish them to the processor.

    Consumes partial and final transcripts while the bot is speaking an interruptable
    response, asks its detector whether the speech is a deliberate barge-in, and
    publishes accepted outcomes.

    Permission/state gating (active response, interruptions enabled and allowed) lives
    here; the detector is pure and only judges the transcript.
    """

    interested_in: ClassVar[RawEventTypes] = [
        PartialTranscriptInputEvent,
        FinalTranscriptInputEvent,
    ]

    def __init__(
        self,
        interaction_event_queue: ConversationQueue[CompositeEvent],
        on_barge_in_accepted: Optional[BargeInAcceptedCallback] = None,
        on_barge_in_detected: Sequence[BargeInDetectedHook] = (),
        barge_in_metadata_provider: Optional[BargeInMetadataProvider] = None,
        bot_text_provider: Optional[BotTextProvider] = None,
        *,
        interruption_config: InterruptionConfig,
        on_barge_in_completed: Sequence[BargeInDetectedHook] = (),
    ) -> None:
        """Create a barge-in handler.

        Args:
            interaction_event_queue: Turn queue the ``BargeInInteractionEvent`` is
                enqueued onto.
            on_barge_in_accepted: Callback that reports acceptance to the processor.
            on_barge_in_detected: Callbacks run synchronously when a barge-in is
                accepted, before the interaction event is enqueued.
            barge_in_metadata_provider: Provides playback context to persist with an
                accepted barge-in after playback interruption settles.
            bot_text_provider: Provides the text of the bot utterance currently
                playing, passed to the detector as context.
            interruption_config: Interruptions resolved for this call.
            on_barge_in_completed: Callbacks run after playback context is captured.
        """
        self._interaction_event_queue = interaction_event_queue
        self._on_barge_in_accepted = on_barge_in_accepted
        self._on_barge_in_detected = tuple(on_barge_in_detected)
        self._on_barge_in_completed = tuple(on_barge_in_completed)
        self._barge_in_metadata_provider = barge_in_metadata_provider
        self._bot_text_provider = bot_text_provider
        self._interruption_config = interruption_config
        self.cooldown_tracker = InterruptionCooldownTracker()
        # Playback can finish while the turn is still running. The count waits
        # until the turn exits so a turn that has not started playback yet does
        # not look like a completed response.
        self._clear_window_after_turn = False
        classifier = loaded_classifier()
        self._detector = BackchannelDetector(
            classifier,
            min_words=self._interruption_config.min_words,
            threshold=self._interruption_config.backchannel_threshold,
            backchannel_classifier=self._interruption_config.backchannel_classifier,
        )
        if (
            self._interruption_config.enabled
            and self._interruption_config.backchannel_classifier
            and classifier is None
        ):
            structlogger.warning(
                "barge_in_handler.classifier_not_loaded",
                conversation_id=interaction_event_queue.conversation_id,
                event_info=(
                    "Speech shorter than min_words will not interrupt the agent."
                ),
            )

    async def handle(self, event: TranscriptInputEvent) -> None:
        """Decide whether a transcript is a barge-in and act on it."""
        if call_state.user_has_floor:
            return
        # Barge-in remains valid while the response is processing, playing, or still
        # buffered for playback, including gaps between consecutive utterances.
        if not call_state.is_response_active():
            structlogger.debug(
                "barge_in_handler.skipped.no_active_response",
                conversation_id=self._interaction_event_queue.conversation_id,
                event_type=type(event).__name__,
                is_response_active=call_state.is_response_active(),
                is_bot_audio_active=call_state.is_bot_audio_active,
                is_rasa_processing=call_state.is_rasa_processing,
            )
            return
        if not self._can_interrupt():
            structlogger.debug(
                "barge_in_handler.skipped.not_interruptable",
                conversation_id=self._interaction_event_queue.conversation_id,
                event_type=type(event).__name__,
                interruption_enabled=self._interruption_config.enabled,
                allow_interruptions=call_state.response_allows_interruptions(),
                is_response_active=call_state.is_response_active(),
                is_bot_audio_active=call_state.is_bot_audio_active,
                is_rasa_processing=call_state.is_rasa_processing,
            )
            return

        # Capture playback state before accept clears it so the decision log records
        # the gate state that allowed classification.
        audio_was_active = call_state.is_bot_audio_active
        with voice_tracing.handle_barge_in_span(transcript=event.text) as barge_in_span:
            cooldown_verdict = self._cooldown_verdict(event)
            if cooldown_verdict is not None:
                await self._ignore_barge_in(
                    event, cooldown_verdict, audio_was_active, barge_in_span
                )
                return

            barge_in_verdict = await self._classify_barge_in(event)
            if barge_in_verdict.accepted:
                limit_verdict = self._limit_verdict(event)
                if limit_verdict is not None:
                    await self._ignore_barge_in(
                        event, limit_verdict, audio_was_active, barge_in_span
                    )
                    return
                await self._accept_barge_in(event, barge_in_verdict)
                barge_in_span.record_accepted(
                    reason=barge_in_verdict.reason,
                    transcript=event.text,
                    audio_was_active=audio_was_active,
                )
                # No transcript here: user text must stay out of INFO-level
                # logs; the DEBUG log below and content-gated span carry it.
                structlogger.info(
                    "barge_in_handler.accepted",
                    conversation_id=self._interaction_event_queue.conversation_id,
                    event_type=type(event).__name__,
                    reason=barge_in_verdict.reason,
                    verdict_metadata=barge_in_verdict.metadata,
                    audio_was_active=audio_was_active,
                )
                structlogger.debug(
                    "barge_in_handler.accepted_transcript",
                    conversation_id=self._interaction_event_queue.conversation_id,
                    transcript=event.text,
                )
            else:
                await self._ignore_barge_in(
                    event, barge_in_verdict, audio_was_active, barge_in_span
                )

    def _cooldown_verdict(
        self, event: TranscriptInputEvent
    ) -> Optional[BargeInVerdict]:
        """Return a cooldown rejection when interruptions are temporarily off."""
        tracker = self._cooldown_tracker()
        if tracker is None or not tracker.in_cooldown(event.created_at_monotonic):
            return None
        return self._cooldown_rejection()

    def _limit_verdict(self, event: TranscriptInputEvent) -> Optional[BargeInVerdict]:
        """Suppress the interruption that would exceed ``max_interruptions``.

        The candidate itself is not counted. Later speech stays suppressed until
        the cooldown deadline, which is compared lazily on the next transcript.
        """
        settings = self._cooldown_settings()
        tracker = self._cooldown_tracker()
        if settings is None or tracker is None:
            return None
        now = event.created_at_monotonic
        if tracker.accepts_another(now, settings.max_interruptions, settings.window):
            return None
        accepted_interruption_count = len(tracker.accepted_at)
        tracker.engage_cooldown(now, settings.duration)
        structlogger.info(
            "barge_in_handler.interruption_cooldown_engaged",
            conversation_id=self._interaction_event_queue.conversation_id,
            accepted_interruption_count=accepted_interruption_count,
            max_interruptions=settings.max_interruptions,
            window_seconds=settings.window,
            duration_seconds=settings.duration,
            scope=settings.scope.value,
        )
        return self._cooldown_rejection()

    def note_uninterrupted_playback_idle(self) -> None:
        """Clear a response-scoped count when playback ends without a barge-in.

        While the engine is still in the turn, the clear waits until the turn
        exits. Audio often is not marked active until after the turn returns,
        so clearing at that moment would drop the count before the response plays.
        """
        if not self._response_scope():
            return
        if call_state.user_has_floor or call_state.is_bot_audio_active:
            self._clear_window_after_turn = False
            return
        if call_state.is_rasa_processing:
            self._clear_window_after_turn = True
            return
        self.cooldown_tracker.clear_window()
        self._clear_window_after_turn = False

    def release_response_window_after_turn(self) -> None:
        """Apply a response-scope clear that playback deferred until the turn ended."""
        pending = self._clear_window_after_turn
        self._clear_window_after_turn = False
        if not pending or not self._response_scope():
            return
        if call_state.user_has_floor or call_state.is_bot_audio_active:
            return
        self.cooldown_tracker.clear_window()

    def _cooldown_settings(self) -> Optional[InterruptionCooldown]:
        return self._interruption_config.cooldown

    def _response_scope(self) -> bool:
        settings = self._cooldown_settings()
        return (
            settings is not None
            and settings.scope == InterruptionCooldownScope.RESPONSE
        )

    def _cooldown_tracker(self) -> Optional[InterruptionCooldownTracker]:
        if self._cooldown_settings() is None:
            return None
        return self.cooldown_tracker

    def _record_accepted_barge_in(self, transcript: TranscriptInputEvent) -> None:
        """Count this acceptance before any await in the accept path.

        A transport failure after the floor is taken must still count, or a
        burst during a flaky interrupt never reaches the limit.
        """
        settings = self._cooldown_settings()
        tracker = self._cooldown_tracker()
        if settings is None or tracker is None:
            return
        tracker.record_accepted(transcript.created_at_monotonic, settings.window)

    @staticmethod
    def _cooldown_rejection() -> BargeInVerdict:
        return BargeInVerdict(
            accepted=False,
            reason=INTERRUPTION_COOLDOWN_REASON,
            description=INTERRUPTION_COOLDOWN_DESCRIPTION,
        )

    async def _ignore_barge_in(
        self,
        event: TranscriptInputEvent,
        verdict: BargeInVerdict,
        audio_was_active: bool,
        barge_in_span: Any,
    ) -> None:
        """Record a rejected barge-in and keep a final from becoming a turn."""
        barge_in_span.record_ignored(
            reason=verdict.reason,
            transcript=event.text,
            audio_was_active=audio_was_active,
        )
        structlogger.debug(
            "barge_in_handler.ignored",
            conversation_id=self._interaction_event_queue.conversation_id,
            transcript=event.text,
            event_type=type(event).__name__,
            reason=verdict.reason,
            verdict_metadata=verdict.metadata,
            audio_was_active=audio_was_active,
        )
        # The transcript merge drops a rejected final only over playing
        # audio; without audio the final still becomes turn input.
        if isinstance(event, FinalTranscriptInputEvent) and audio_was_active:
            metadata = dict(event.metadata or {})
            metadata[BARGE_IN_VERDICT_METADATA_KEY] = verdict.model_dump()
            metadata[SUPPRESSION_REASON_METADATA_KEY] = (
                verdict.description or verdict.reason
            )
            await self._interaction_event_queue.put(
                UserInputSuppressedInteractionEvent(
                    text=event.text,
                    modality="audio",
                    reason=verdict.reason,
                    metadata=metadata,
                )
            )

    def _can_interrupt(self) -> bool:
        """Return whether this call and the current response allow a barge-in."""
        return (
            self._interruption_config.enabled
            and call_state.response_allows_interruptions()
        )

    async def _classify_barge_in(
        self, transcript: TranscriptInputEvent
    ) -> BargeInVerdict:
        """Classify whether a transcript is a barge-in."""
        bot_text = (
            self._bot_text_provider() if self._bot_text_provider is not None else None
        )
        return await self._detector.detect(transcript.text, bot_text)

    async def _accept_barge_in(
        self, transcript: TranscriptInputEvent, verdict: BargeInVerdict
    ) -> None:
        """Publish the accepted barge-in outcome and enqueue its tracker signal.

        The `UserBargeIn` id is minted here and recorded on the active turn
        before the accept callback cancels it, so the interrupted turn's span
        lists the event that interrupted it (the event itself is appended
        after the turn ended).
        """
        barge_in_event_id = new_event_id()
        turn_tracing.record_turn_interrupted_by(barge_in_event_id)
        # Set before awaiting so later events in this raw batch see the floor taken:
        # bot output is withheld and this utterance's finals are delivered as input.
        # The floor flag is set first so clearing playback cannot look like an
        # uninterrupted response and reset the cooldown window.
        call_state.user_has_floor = True
        # Clear active response state so remaining events in this raw batch cannot
        # accept another barge-in.
        call_state.is_bot_audio_active = False
        self._record_accepted_barge_in(transcript)

        # Freeze playback synchronously so stale markers cannot restart audio while
        # the channel stops TTS and any late word timings are collected.
        for hook in self._on_barge_in_detected:
            structlogger.debug(
                "barge_in_handler.hook.invoking",
                conversation_id=self._interaction_event_queue.conversation_id,
                hook_name=getattr(hook, "__name__", repr(hook)),
            )
            hook()

        try:
            if self._on_barge_in_accepted is not None:
                await self._on_barge_in_accepted()
            playback_metadata = (
                self._barge_in_metadata_provider()
                if self._barge_in_metadata_provider is not None
                else None
            )
        finally:
            for hook in self._on_barge_in_completed:
                hook()

        # Enqueue the barge-in interaction event so the corresponding final transcript
        # is delivered as a turn.
        metadata = dict(transcript.metadata or {})
        metadata[BARGE_IN_VERDICT_METADATA_KEY] = verdict.model_dump()
        if playback_metadata is not None:
            metadata.update(playback_metadata)
        await self._interaction_event_queue.put(
            BargeInInteractionEvent(metadata=metadata, event_id=barge_in_event_id)
        )
        structlogger.debug(
            "barge_in_handler.interaction_event.enqueued",
            conversation_id=self._interaction_event_queue.conversation_id,
            event_type=BargeInInteractionEvent.__name__,
            transcript=transcript.text,
            reason=verdict.reason,
        )
