"""Silence event composition handler."""

from __future__ import annotations

import asyncio
import time
from typing import Callable, ClassVar, Optional, Sequence

import structlog

from rasa.core.channels.conversation_queue.queue import ConversationQueue
from rasa.core.channels.voice_stream.call_state import call_state
from rasa.core.voice.event_composition.events import (
    CompositeEvent,
    SilenceTimeoutInteractionEvent,
)
from rasa.core.voice.event_composition.events.input_events import (
    BotPlaybackStartedInputEvent,
    BotPlaybackStoppedInputEvent,
    DTMFKeypressInputEvent,
    FinalTranscriptInputEvent,
    InputEvent,
    PartialTranscriptInputEvent,
    PlaybackMarkerAcknowledgedInputEvent,
    PlaybackMarkerSentInputEvent,
    SessionEndedInputEvent,
)
from rasa.core.voice.event_composition.handlers.protocol import (
    RawEventTypes,
)
from rasa.core.voice.silence import SilenceTimeoutSource, StepSilenceTimeoutResolver
from rasa.tracing import voice as voice_tracing

structlogger = structlog.get_logger()

SilenceDetectedHook = Callable[[], None]


class SilenceHandler:
    """Owns silence monitoring.

    Arms when bot audio drains or a turn ends with nothing playing, and restarts on
    each partial transcript and DTMF keypress; disarms on final transcript, session
    end, and when a turn starts.
    """

    # Subscribe to native and marker playback events so silence monitoring
    # starts when bot audio ends on every channel.
    interested_in: ClassVar[RawEventTypes] = [
        PartialTranscriptInputEvent,
        FinalTranscriptInputEvent,
        SessionEndedInputEvent,
        DTMFKeypressInputEvent,
        PlaybackMarkerSentInputEvent,
        PlaybackMarkerAcknowledgedInputEvent,
        BotPlaybackStartedInputEvent,
        BotPlaybackStoppedInputEvent,
    ]

    def __init__(
        self,
        interaction_event_queue: ConversationQueue[CompositeEvent],
        sender_id: str,
        resolve_step_silence_timeout: StepSilenceTimeoutResolver,
        on_silence_detected: Sequence[SilenceDetectedHook] = (),
    ) -> None:
        """Create a silence handler.

        Args:
            interaction_event_queue: Queue that receives silence-timeout events.
            sender_id: Conversation id passed to the step timeout resolver.
            resolve_step_silence_timeout: Looks up the silence timeout of the
                step the caller is answering.
            on_silence_detected: Hooks run when the silence timeout elapses.
        """
        self._interaction_event_queue = interaction_event_queue
        self._sender_id = sender_id
        self._resolve_step_silence_timeout = resolve_step_silence_timeout
        self._watcher: Optional[asyncio.Task[None]] = None
        self._on_silence_detected = on_silence_detected
        self._session_ended = False
        self._step_silence_timeout: Optional[float] = None

    async def handle(self, event: InputEvent) -> None:
        """Handle silence-related raw input events."""
        if isinstance(event, SessionEndedInputEvent):
            self._session_ended = True
            self._disarm()
            return

        if isinstance(event, FinalTranscriptInputEvent):
            self._disarm()
            return

        if isinstance(event, (PartialTranscriptInputEvent, DTMFKeypressInputEvent)):
            # A partial transcript or DTMF entry may produce no turn, so restart the
            # countdown here.
            self._disarm()
            self.arm_if_idle()
            return

        if isinstance(
            event,
            (
                PlaybackMarkerSentInputEvent,
                PlaybackMarkerAcknowledgedInputEvent,
                BotPlaybackStartedInputEvent,
                BotPlaybackStoppedInputEvent,
            ),
        ):
            if call_state.is_idle_for_silence():
                self._arm()
            else:
                # New bot audio (pending or playing) must cancel a silence watcher
                # left over from the previous drain edge.
                self._disarm()
            return

        raise TypeError(f"Unexpected event type: {type(event).__name__}")

    def arm_if_idle(self) -> None:
        """Start or restart the silence timeout watcher if the call is idle.

        Covers a turn that ends with nothing left to play: it sent no audio
        (e.g. Mantle ``listen``), or its audio finished while Rasa was still
        processing. While bot audio still plays, this does nothing, and the
        playback-stopped event arms the watcher instead. After the session has
        ended it never arms, so no watcher outlives the call.
        """
        if not self._session_ended and call_state.is_idle_for_silence():
            self._arm()

    def disarm(self) -> None:
        """Cancel any in-flight silence timeout watcher."""
        self._disarm()

    async def refresh_step_silence_timeout(self) -> None:
        """Store the silence timeout of the step the caller is answering.

        Asks the resolver for it. When the step sets no timeout, or the lookup
        fails, the stored value is cleared and the call's timeout applies again.
        After the session has ended, nothing is looked up.
        """
        if self._session_ended:
            return
        try:
            self._step_silence_timeout = await self._resolve_step_silence_timeout(
                self._sender_id
            )
        # Silence timing runs inside live calls: a failed lookup must degrade to
        # the call's timeout rather than end the call. Tracker stores raise
        # driver-specific errors, so there is no narrower type to catch.
        except Exception as error:
            structlogger.warning(
                "silence_handler.step_silence_timeout_lookup_failed",
                error_type=type(error).__name__,
            )
            self._step_silence_timeout = None

    def _arm(self) -> None:
        """Start or restart the silence timeout watcher."""
        timeout = self._current_timeout
        if not timeout:
            return

        timeout_source = (
            SilenceTimeoutSource.STEP
            if self._step_silence_timeout is not None
            else call_state.silence_timeout_source
        )
        self._disarm()
        structlogger.debug(
            "silence_handler.arm",
            timeout=timeout,
            timeout_source=timeout_source.value if timeout_source else None,
        )
        self._watcher = asyncio.create_task(
            self._wait_then_enqueue(
                timeout,
                timeout_source,
                armed_at_monotonic=time.monotonic(),
            )
        )

    @property
    def _current_timeout(self) -> Optional[float]:
        """The step's silence timeout when set, else the call's."""
        if self._step_silence_timeout is not None:
            return self._step_silence_timeout
        return call_state.silence_timeout

    def _disarm(self) -> None:
        """Cancel any in-flight silence timeout watcher."""
        if self._watcher is None:
            return
        structlogger.debug(
            "silence_handler.disarm",
        )
        self._watcher.cancel()
        self._watcher = None

    async def _wait_then_enqueue(
        self,
        timeout: float,
        timeout_source: Optional[SilenceTimeoutSource],
        armed_at_monotonic: Optional[float] = None,
    ) -> None:
        """Sleep for the timeout and emit a silence raw event.

        Args:
            timeout: Seconds to wait before the event is emitted.
            timeout_source: Where the timeout came from, as captured when the
                watcher was armed. ``None`` when the call never recorded one.
            armed_at_monotonic: Monotonic time the watcher was armed. Defaults to
                now, so the reported wait equals the timeout.
        """
        if armed_at_monotonic is None:
            armed_at_monotonic = time.monotonic()
        await asyncio.sleep(timeout)
        waited_s = time.monotonic() - armed_at_monotonic
        structlogger.debug(
            "silence_handler.timeout_triggered",
            timeout=timeout,
        )
        with voice_tracing.handle_silence_span() as silence_span:
            await self._interaction_event_queue.put(
                SilenceTimeoutInteractionEvent(
                    timeout=timeout,
                    timeout_source=timeout_source,
                    turn_triggered_at_monotonic=time.monotonic(),
                )
            )
            silence_span.record_accepted(
                timeout_s=timeout,
                waited_s=waited_s,
                timeout_source=timeout_source,
            )
            for hook in self._on_silence_detected:
                structlogger.debug(
                    "silence_handler.silence_detected_hook_called",
                    hook=hook,
                )
                hook()
