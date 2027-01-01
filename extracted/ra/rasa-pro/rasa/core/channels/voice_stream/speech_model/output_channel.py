"""Rasa output bridge for a speech model."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Optional, Text

import structlog

from rasa.api.channels._tracker_store_outage import (
    clear_tracker_store_outage,
    record_tracker_store_outage,
)
from rasa.api.voice.speech_model.v1.engine import SpeechModel
from rasa.core.channels.channel import OutputChannel
from rasa.core.channels.conversation_queue.queue import ConversationQueue
from rasa.core.channels.voice_stream.call_recording.recording import (
    CallRecordingSession,
)
from rasa.core.voice.event_composition.events.input_events import (
    HangupRequestedInputEvent,
    PlaybackObservationResetInputEvent,
    SpeechModelResponseContextInputEvent,
    VoiceInputEvent,
)

logger = structlog.get_logger(__name__)


class SpeechModelOutputChannel(OutputChannel):
    """Collect one Rasa turn and return it to a correlated model tool call."""

    def __init__(
        self,
        speech_model: SpeechModel,
        input_queue: ConversationQueue[VoiceInputEvent],
        recording_session: Optional[CallRecordingSession] = None,
        transport_output: Optional[OutputChannel] = None,
    ) -> None:
        """Initialize the turn collector and audio transport bridge.

        Args:
            speech_model: The model that speaks the collected Rasa replies.
            input_queue: Receives playback and hangup events for the call.
            recording_session: The recording of the call, when it is recorded.
            transport_output: The channel that plays audio to the caller. It
                is told when a turn fails on a tracker store outage, and
                when a later turn shows that the outage is over.
        """
        super().__init__()
        self._speech_model = speech_model
        self._input_queue = input_queue
        self._recording_session = recording_session
        self._transport_output = transport_output
        self._session_ready = asyncio.Event()
        self._background_lock = asyncio.Lock()
        self._active_call_id: Optional[str] = None
        self._completion: Optional[asyncio.Future[list[str]]] = None
        self._initial_response_parts: list[str] = []
        self._response_parts: list[str] = []

    def _record_tracker_store_outage(self, turn_executed: bool) -> bool:
        """Pass a tracker store outage on to the transport channel.

        The engine only sees this channel, while the transport channel is the
        one that reports the outage to the caller's client, as the Inspector
        does. A transport channel without the hook ignores it.
        """
        return record_tracker_store_outage(self._transport_output, turn_executed)

    def _clear_tracker_store_outage(self) -> None:
        """Pass on to the transport channel that the outage is over."""
        clear_tracker_store_outage(self._transport_output)

    async def notify_session_active(self, session_id: str) -> None:
        """Tell the call recording which tracker session the call belongs to."""
        if self._recording_session is not None:
            self._recording_session.attach_session(session_id)

    async def wait_until_session_ready(self) -> None:
        """Wait until Rasa finishes processing the voice session-start event."""
        await self._session_ready.wait()

    @asynccontextmanager
    async def collect_background_response(
        self, call_id: str
    ) -> AsyncIterator[asyncio.Future[list[str]]]:
        """Correlate Rasa output with one active speech-model delegation."""
        await self.wait_until_session_ready()
        async with self._background_lock:
            completion = asyncio.get_running_loop().create_future()
            self._active_call_id = call_id
            self._completion = completion
            self._response_parts = []
            await self._input_queue.put(
                SpeechModelResponseContextInputEvent(active=True)
            )
            try:
                yield completion
            finally:
                await self._input_queue.put(
                    SpeechModelResponseContextInputEvent(active=False)
                )
                self._active_call_id = None
                self._completion = None
                self._response_parts = []

    async def send_background_result(self, call_id: str, result: list[str]) -> None:
        """Return the collected Rasa response to the correlated speech-model call."""
        logger.debug(
            "voice_channel.speech_model.background_result_received",
            provider=self._speech_model.provider_name,
            call_id=call_id,
            response_part_count=len(result),
            result=result,
        )
        await self._input_queue.put(PlaybackObservationResetInputEvent())
        await self._speech_model.send_background_result(call_id, result)
        logger.debug(
            "voice_channel.speech_model.background_result_sent",
            provider=self._speech_model.provider_name,
            call_id=call_id,
            response_part_count=len(result),
            result=result,
        )

    async def send_text_message(
        self, recipient_id: Text, text: Text, **kwargs: Any
    ) -> None:
        """Collect text produced during the active delegated Rasa turn."""
        if self._active_call_id is None:
            if not self._session_ready.is_set() and text.strip():
                self._initial_response_parts.append(text.strip())
                return
            logger.debug(
                "voice_channel.speech_model.unscoped_background_text",
                recipient_id=recipient_id,
            )
            return
        if text.strip():
            self._response_parts.append(text.strip())

    async def notify_message_processing_completed(self) -> None:
        """Resolve the active delegation or mark session initialization complete."""
        completion = self._completion
        if self._active_call_id is None or completion is None:
            if not self._session_ready.is_set():
                await self._speech_model.send_initial_context(
                    self._initial_response_parts
                )
                self._initial_response_parts = []
            self._session_ready.set()
            return
        if completion.done():
            return
        completion.set_result(self._response_parts.copy())

    async def hangup(self, recipient_id: Text, **kwargs: Any) -> None:
        """End the voice session when requested by a Rasa action.

        During a delegated turn the hangup is deferred until the model has spoken
        the turn's result, so the caller hears the goodbye.
        """
        await self._input_queue.put(HangupRequestedInputEvent())
