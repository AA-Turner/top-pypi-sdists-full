"""Voice event composer."""

from __future__ import annotations

import asyncio
import time
from contextlib import asynccontextmanager
from contextvars import ContextVar
from typing import (
    AsyncGenerator,
    Awaitable,
    Callable,
    Dict,
    Optional,
    Sequence,
    Set,
)

import structlog

from rasa.core.channels.conversation_queue.queue import ConversationQueue
from rasa.core.channels.voice_stream.call_state import call_state
from rasa.core.channels.voice_stream.channel_controller.channel_controller import (
    ChannelController,
)
from rasa.core.voice.call_config import VoiceCallConfig
from rasa.core.voice.dtmf import ActiveDTMFCollectResolver
from rasa.core.voice.event_composition.composer.orchestrator import (
    Handler,
    HandlerOrchestrator,
)
from rasa.core.voice.event_composition.events.input_events import (
    FinalTranscriptInputEvent,
    InputEvent,
    LocalPlaybackAudioSentInputEvent,
    LocalPlaybackUtteranceStartedInputEvent,
    LocalPlaybackWordTimestampsInputEvent,
    SessionEndedInputEvent,
)
from rasa.core.voice.event_composition.handlers import (
    BargeInHandler,
    DTMFHandler,
    LifecycleHandler,
    PendingEventHandler,
    PlaybackTrackingHandler,
    SilenceHandler,
    TranscriptMergeHandler,
)
from rasa.core.voice.event_composition.queues import InteractionEventQueue
from rasa.core.voice.silence import StepSilenceTimeoutResolver
from rasa.tracing import voice as voice_tracing

structlogger = structlog.get_logger()

_turn_input_queue: ContextVar[Optional[InteractionEventQueue]] = ContextVar(
    "voice_turn_input_queue", default=None
)


def get_current_turn_input_queue() -> Optional[InteractionEventQueue]:
    """Return the interaction queue available to the current voice turn.

    Returns ``None`` outside an event-composer turn, for example on text
    channels.
    """
    return _turn_input_queue.get()


class EventComposer:
    """Move raw events through composition handlers into an interaction queue."""

    def __init__(
        self,
        *,
        sender_id: str,
        raw_event_queue: ConversationQueue[InputEvent],
        resolve_active_dtmf_collect: ActiveDTMFCollectResolver,
        resolve_step_silence_timeout: StepSilenceTimeoutResolver,
        call_config: VoiceCallConfig,
        interaction_event_queue: Optional[InteractionEventQueue] = None,
        channel_controller: Optional[ChannelController] = None,
        on_barge_in_accepted: Optional[Callable[[], Awaitable[None]]] = None,
        on_session_ended: Optional[Callable[[], object]] = None,
    ) -> None:
        """Create an event composer and its handler dependency graph.

        Args:
            sender_id: Conversation id used by handlers that address the caller.
            raw_event_queue: Raw voice events from the channel.
            resolve_active_dtmf_collect: Looks up an in-progress keypad collect.
            resolve_step_silence_timeout: Looks up the silence timeout of the
                step the caller is answering.
            interaction_event_queue: Queue of composed events. Created when omitted.
            channel_controller: Channel actions handlers may invoke, such as hangup.
            on_barge_in_accepted: Notifies the processor that a barge-in was accepted.
            on_session_ended: Called when the voice session ends.
            call_config: Voice settings configured for this call.
        """
        self.raw_event_queue = raw_event_queue
        self.interaction_event_queue = interaction_event_queue or InteractionEventQueue(
            conversation_id=raw_event_queue.conversation_id,
            input_channel=raw_event_queue.input_channel,
        )

        # Instantiate handlers
        playback_handler = PlaybackTrackingHandler(channel_controller)
        barge_in_handler = BargeInHandler(
            self.interaction_event_queue,
            on_barge_in_accepted,
            on_barge_in_detected=[playback_handler.freeze_playback_for_barge_in],
            barge_in_metadata_provider=playback_handler.get_barge_in_metadata,
            bot_text_provider=playback_handler.get_playing_bot_text,
            interruption_config=call_config.interruptions,
            on_barge_in_completed=[playback_handler.clear_playback_state],
        )
        playback_handler.add_playback_idle_hook(
            barge_in_handler.note_uninterrupted_playback_idle
        )
        self._barge_in_handler = barge_in_handler
        dtmf_handler = DTMFHandler(
            sender_id,
            resolve_active_dtmf_collect,
            self.interaction_event_queue,
        )
        silence_handler = SilenceHandler(
            self.interaction_event_queue,
            sender_id,
            resolve_step_silence_timeout,
            on_silence_detected=[dtmf_handler.handle_timeout],
        )
        playback_handler.add_playback_idle_hook(silence_handler.arm_if_idle)
        self._silence_handler = silence_handler
        lifecycle_handler = LifecycleHandler(
            self.interaction_event_queue, on_session_ended
        )
        transcript_handler = TranscriptMergeHandler(
            self.interaction_event_queue,
            interruption_config=call_config.interruptions,
        )

        # Create a dependency graph of handlers. Keys are handlers, values are sets of
        # handlers that must finish before the key starts.
        handler_dependencies: Dict[Handler, Set[Handler]] = {
            playback_handler: set(),
            barge_in_handler: {playback_handler},
            silence_handler: {playback_handler},
            dtmf_handler: set(),
            lifecycle_handler: {playback_handler},
            transcript_handler: {
                barge_in_handler,
                dtmf_handler,
                lifecycle_handler,
            },
        }
        self._handler_orchestrator = HandlerOrchestrator(handler_dependencies)

        # Pending handlers buffer events while one get_batch() result is processed
        # and emit them after that list has been handled.
        self._pending_handlers = [
            handler
            for handler in self._handler_orchestrator.handlers
            if isinstance(handler, PendingEventHandler)
        ]

        # Events that don't require a pending flush.
        self._events_without_pending_flush = (
            FinalTranscriptInputEvent,
            LocalPlaybackUtteranceStartedInputEvent,
            LocalPlaybackAudioSentInputEvent,
            LocalPlaybackWordTimestampsInputEvent,
        )

    async def compose(self, events: Sequence[InputEvent]) -> None:
        """Compose a raw input batch through immediate and pending handler work.

        Each event completes its dependency graph before continuing. Pending handlers
        are flushed at configured event boundaries and at the end of the batch.
        """
        for event in events:
            # Flush pending handlers unless this event allows continued buffering.
            if not isinstance(event, self._events_without_pending_flush):
                await self._flush_pending_events()

            # Timestamp used only when recording a dispatch failure.
            dispatch_started_ns = time.time_ns()
            try:
                # Complete this event's handler graph before continuing.
                await self._handler_orchestrator.dispatch(event)
            except Exception as error:
                structlogger.exception(
                    "event_composer.event_composition_failed",
                    conversation_id=self.interaction_event_queue.conversation_id,
                    event_type=type(event).__name__,
                    error_type=type(error).__name__,
                )
                voice_tracing.record_event_composition_failure(
                    error,
                    event_type=type(event).__name__,
                    start_time_ns=dispatch_started_ns,
                )
                raise

        await self._flush_pending_events()

    async def process_next_batch(self) -> bool:
        """Read one raw batch, compose it, and enqueue interaction events."""
        raw_events = await self.raw_event_queue.get_batch()
        await self.compose(raw_events)
        return any(isinstance(e, SessionEndedInputEvent) for e in raw_events)

    async def run(self) -> None:
        """Continuously compose raw events until the raw stream ends."""
        while True:
            session_ended = await self.process_next_batch()
            if session_ended:
                return

    @asynccontextmanager
    async def turn(self) -> AsyncGenerator[None, None]:
        """Mark the call as processing for the duration of one turn.

        Entering stops silence monitoring. Leaving normally refreshes the step
        silence timeout and arms the silence watcher when nothing is playing;
        while audio still plays, the playback-stopped event arms it instead.
        Leaving with an exception does neither.
        """
        turn_input_queue_token = _turn_input_queue.set(self.interaction_event_queue)
        try:
            call_state.is_rasa_processing = True
            self._silence_handler.disarm()
            yield
            # The turn may have moved the caller to a step with its own timeout;
            # pick it up before the watcher arms below.
            await self._silence_handler.refresh_step_silence_timeout()
        finally:
            call_state.is_rasa_processing = False
            self._barge_in_handler.release_response_window_after_turn()
            _turn_input_queue.reset(turn_input_queue_token)
        self._silence_handler.arm_if_idle()

    async def _flush_pending_events(self) -> None:
        """Ask buffering handlers to emit events pending at the batch boundary."""
        await asyncio.gather(
            *(handler.flush_pending_events() for handler in self._pending_handlers)
        )
