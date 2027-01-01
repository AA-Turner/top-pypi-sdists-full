"""Output channel that streams agent responses to a voice call."""

from __future__ import annotations

import asyncio
import time
import uuid
from typing import (
    Any,
    AsyncIterator,
    Awaitable,
    Callable,
    Dict,
    List,
    Optional,
    Text,
    Tuple,
)

import structlog
import websockets.exceptions
from sanic import Websocket  # type: ignore
from sanic.exceptions import WebsocketClosed

from rasa.api.channels._response import ResponseWriter
from rasa.api.channels.v1.base import OutputChannel
from rasa.api.channels.v1.transfer import TransferError
from rasa.api.channels.v1.voice_stream.voice_channel._constants import (
    DEFAULT_MIN_DELAY_AFTER_FILLER_BOT_MESSAGES_SECONDS,
    DEFAULT_MIN_DELAY_BETWEEN_BOT_MESSAGES_SECONDS,
    RESUME_RESPONSE_DELIVERY_TIMEOUT_SECONDS,
)
from rasa.api.channels.v1.voice_stream.voice_channel.types import (
    MarkerInput,
    MarkerMessageOutput,
)
from rasa.api.voice.tts.v1.base.engine import TTSEngine
from rasa.api.voice.tts.v1.exceptions import TTSError
from rasa.api.voice.tts.v1.response import TTSResponse
from rasa.api.voice.tts.v1.types import StreamState, TTSWordTimestamps
from rasa.core.channels.conversation_queue.queue import ConversationQueue
from rasa.core.channels.voice_stream.audio_bytes import (
    AudioFormat,
    RasaAudioBytes,
)
from rasa.core.channels.voice_stream.background_audio import BackgroundAudioPlayer
from rasa.core.channels.voice_stream.call_recording.recording import (
    CallRecordingSession,
)
from rasa.core.channels.voice_stream.call_state import call_state
from rasa.core.channels.voice_stream.tts.tts_cache import TTSCache
from rasa.core.channels.voice_stream.tts.utterance_audio import UtteranceAudio
from rasa.core.channels.voice_stream.util import (
    chunk_audio,
    generate_silence,
)
from rasa.core.voice.event_composition.events.constants import (
    RESPONSE_EVENT_ID_METADATA_KEY,
)
from rasa.core.voice.event_composition.events.input_events import (
    HangupRequestedInputEvent,
    LocalPlaybackAudioSentInputEvent,
    LocalPlaybackUtteranceStartedInputEvent,
    LocalPlaybackWordTimestampsInputEvent,
    MarkerType,
    PlaybackDrainRequestedInputEvent,
    PlaybackMarkerSentInputEvent,
    VoiceInputEvent,
)
from rasa.shared.core.constants import (
    LANGUAGE_SLOT,
    SILENCE_TIMEOUT_SLOT,
)
from rasa.shared.core.playback_marker import PlaybackPosition, PlaybackPositionKind
from rasa.tracing import voice as voice_tracing

logger = structlog.get_logger(__name__)


class VoiceOutputChannel(OutputChannel):
    def __init__(
        self,
        voice_websocket: Websocket,
        tts_engine: Optional[TTSEngine],
        tts_cache: TTSCache,
        audio_format: AudioFormat,
        min_buffer_size: int = 0,
        min_delay_between_bot_messages_seconds: float = (
            DEFAULT_MIN_DELAY_BETWEEN_BOT_MESSAGES_SECONDS
        ),
        min_delay_after_filler_seconds: float = (
            DEFAULT_MIN_DELAY_AFTER_FILLER_BOT_MESSAGES_SECONDS
        ),
    ):
        super().__init__()
        self.voice_websocket = voice_websocket
        self._tts_engine = tts_engine
        self.tts_cache = tts_cache
        self.min_buffer_size = min_buffer_size
        self.audio_format = audio_format
        self.min_delay_between_bot_messages_seconds = (
            min_delay_between_bot_messages_seconds
        )
        self.min_delay_after_filler_seconds = min_delay_after_filler_seconds

        self.latest_message_id: Optional[str] = None

        self.input_queue: Optional[ConversationQueue[VoiceInputEvent]] = None

        # For streaming responses - background task that sends TTS audio
        self.audio_sender_task: Optional[asyncio.Task] = None
        self.tts_response: Optional[TTSResponse] = None

        # When the last bot message ended (streaming or non-streaming). Used to
        # enforce a minimum pacing gap before the next bot message.
        self._last_bot_message_end_time: Optional[float] = None

        # Set by ReAct agents after each streamed LLM reply (see OutputChannel hook).
        # Queued responses capture this when they are opened so later replies
        # cannot change the pacing decision before delivery starts.
        self._last_completed_bot_message_was_filler: bool = False

        self.stream_interrupted = False
        self._interrupt_playback: Optional[Callable[[], Awaitable[None]]] = None
        self.recording_session: Optional[CallRecordingSession] = None
        self.background_audio: Optional[BackgroundAudioPlayer] = None

        # Correlation id that ties logs across one utterance.
        self._utterance_id: Optional[str] = None
        # TODO (VO-941): Group current utterance state to avoid
        #            missed resets.
        #            https://rasahq.atlassian.net/browse/VO-941
        self._current_response_audio_duration_ms: Optional[int] = None
        # Full text of a non-streamed message; streamed ones use the text sent to
        # TTS so far instead (see `_current_bot_text`).
        self._current_response_text: Optional[str] = None
        self._current_response_event_id: Optional[str] = None
        self._pending_tts_word_timestamps: List[Tuple[str, TTSWordTimestamps]] = []

    @property
    def tts_engine(self) -> TTSEngine:
        """Return the TTS engine for cascaded output operations."""
        if self._tts_engine is None:
            raise RuntimeError("This output channel has no TTS engine.")
        return self._tts_engine

    @tts_engine.setter
    def tts_engine(self, value: Optional[TTSEngine]) -> None:
        self._tts_engine = value

    def note_last_streamed_bot_message_was_filler(self, was_filler: bool) -> None:
        """Store filler classification for the next inter-message pacing decision."""
        self._last_completed_bot_message_was_filler = was_filler

    def set_interrupt_playback(
        self, interrupt_playback: Callable[[], Awaitable[None]]
    ) -> None:
        """Configure the transport-specific callback that clears buffered audio."""
        self._interrupt_playback = interrupt_playback

    async def notify_session_active(self, session_id: str) -> None:
        """Tell the call recording which tracker session the call belongs to."""
        if self.recording_session is not None:
            self.recording_session.attach_session(session_id)

    async def interrupt_playback(self) -> None:
        """Clear audio already buffered by the voice transport."""
        if self._interrupt_playback is not None:
            await self._interrupt_playback()
            if self.background_audio is not None:
                self.background_audio.playback_cleared()

    async def interrupt_response(self) -> None:
        """Stop TTS generation, drop queued responses and clear buffered audio."""
        interruption = self.tts_engine.interrupt()
        self.interrupt_response_deliveries()
        if self.recording_session is not None:
            self.recording_session.mark_bot_playback_stopped()
        await self.interrupt_playback()
        await interruption

    async def resume_response(self) -> None:
        """Hand the floor back to the bot once the user's input is taken in.

        An accepted barge-in gives the user the floor, and responses are withheld
        while producers keep running. Interrupted deliveries settle first, so none
        of them resumes once responses are allowed again. The wait is capped, so a
        stuck delivery cannot hold the floor or the turn indefinitely.
        """
        if call_state.user_has_floor:
            try:
                await asyncio.wait_for(
                    self.wait_for_response_deliveries(),
                    timeout=RESUME_RESPONSE_DELIVERY_TIMEOUT_SECONDS,
                )
            except asyncio.TimeoutError:
                logger.warning(
                    "voice_channel.resume_response.delivery_wait_timed_out",
                    timeout_seconds=RESUME_RESPONSE_DELIVERY_TIMEOUT_SECONDS,
                )
        call_state.user_has_floor = False

    @property
    def supports_streaming(self) -> bool:
        """Whether this channel supports streaming responses."""
        return self.tts_engine.streaming_input

    @property
    def supports_response_writer(self) -> bool:
        """Deliver streamed responses independently of their LLM producer."""
        return True

    @property
    def is_response_interrupted(self) -> bool:
        """Whether new responses are withheld because the user has the floor."""
        return call_state.user_has_floor

    def open_response(self, recipient_id: Text, **kwargs: Any) -> ResponseWriter:
        """Queue a response with the pacing state from when it was generated."""
        kwargs["previous_response_was_filler"] = (
            self._last_completed_bot_message_was_filler
        )
        writer = super().open_response(recipient_id, **kwargs)
        if self.is_response_interrupted:
            writer.interrupt()
        return writer

    def rasa_audio_bytes_to_channel_bytes(
        self, rasa_audio_bytes: RasaAudioBytes
    ) -> bytes:
        """Turn rasa's audio byte format into the format for the channel."""
        raise NotImplementedError

    def channel_bytes_to_message(self, recipient_id: str, channel_bytes: bytes) -> str:
        """Wrap the bytes for the channel in the proper format."""
        raise NotImplementedError

    def create_marker_message(self, marker_input: MarkerInput) -> MarkerMessageOutput:
        """Create a marker message for a specific channel."""
        raise NotImplementedError

    async def send_marker_message(self, marker_input: MarkerInput) -> None:
        """Send a message that marks positions in the audio stream."""
        marker_message = self.create_marker_message(marker_input)
        await self._notify_marker_sent(marker_input, marker_message.message_id)
        await self._send_marker_message_via_websocket(
            marker_message.message_id, marker_message.message
        )

    async def _notify_marker_sent(
        self, marker_input: MarkerInput, marker_id: str
    ) -> None:
        """Put the sent playback marker onto the input queue.

        Every marker is emitted so the queue is a complete record; the playback
        tracking handler samples transport lag from the acknowledgements. Skipped
        before the input queue is wired up.
        """
        if self.input_queue is None:
            return
        await self.input_queue.put(
            PlaybackMarkerSentInputEvent(
                marker_id=marker_id,
                marker_type=marker_input.marker_type,
                response_event_id=self._current_response_event_id,
                total_audio_duration_ms=self._current_response_audio_duration_ms,
            )
        )

    def _current_bot_text(self) -> Optional[str]:
        """Return the text the user may be hearing, for barge-in detection.

        A streamed message has no full text while it plays, so this returns the
        text sent to TTS so far; audio is generated from that text, so it always
        covers what has been played.
        """
        if self._current_response_text is not None:
            return self._current_response_text
        return self._accumulated_streaming_text.strip() or None

    async def _send_marker_message_via_websocket(
        self, mark_id: str, marker_message: str
    ) -> None:
        try:
            await self.voice_websocket.send(marker_message)
        except WebsocketClosed:
            call_state.connection_failed = True
        self.latest_message_id = mark_id

    async def send_start_marker(self, marker_input: MarkerInput) -> None:
        """Send a marker message before the first audio chunk."""
        # Default implementation uses the generic marker message
        await self.send_marker_message(marker_input)

    async def send_end_marker(self, marker_input: MarkerInput) -> None:
        """Send a marker message after the last audio chunk."""
        await self.send_marker_message(marker_input)

    def update_silence_timeout(self) -> None:
        """Apply the tracker's ``silence_timeout`` slot to the call, if set.

        CALM: flows write the ``silence_timeout`` slot to change the timeout per
        step, and this method copies it into the call state. The origin stays the
        one resolved when the call started (channel, agent, or default).

        Mantle: trackers have no such slot, so this keeps the call's timeout
        resolved when the call started. Mantle's per-step timeouts are resolved by
        the processor instead.
        """
        if not self.tracker_state:
            return
        silence_timeout = self.tracker_state["slots"].get(SILENCE_TIMEOUT_SLOT)
        if silence_timeout is None:
            return
        call_state.silence_timeout = silence_timeout
        logger.debug(
            "voice_channel.silence_timeout_updated",
            silence_timeout=silence_timeout,
        )

    def get_current_language(self) -> Optional[str]:
        """Get the current language from the tracker state."""
        if self.tracker_state:
            return self.tracker_state["slots"].get(LANGUAGE_SLOT)
        return None

    async def send_text_with_buttons(
        self,
        recipient_id: str,
        text: str,
        buttons: List[Dict[str, Any]],
        **kwargs: Any,
    ) -> None:
        """Uses the concise button output format for voice channels."""
        await self.send_text_with_buttons_concise(recipient_id, text, buttons, **kwargs)

    async def send_image_url(
        self, recipient_id: str, image: str, **kwargs: Any
    ) -> None:
        logger.warning(
            "voice_channel.image_suppressed",
            reason="Images cannot be sent via voice channels.",
        )

    async def send_attachment(
        self, recipient_id: str, attachment: str, **kwargs: Any
    ) -> None:
        logger.warning(
            "voice_channel.attachment_suppressed",
            reason="Attachments cannot be sent via voice channels.",
        )

    async def send_custom_json(
        self, recipient_id: str, json_message: Dict[str, Any], **kwargs: Any
    ) -> None:
        """Suppress custom JSON on voice channels that cannot transport it.

        Concrete channels with a data-frame protocol can override this method.
        The voice default must not delegate to ``OutputChannel``, because that
        implementation serializes the payload as text and sends it to TTS.
        """
        logger.warning(
            "voice_channel.custom_json_suppressed",
            reason="Custom JSON cannot be sent via this voice channel.",
        )

    def _track_rasa_processing_latency(self) -> None:
        """Track Rasa processing latency for the current bot message.

        Only meaningful for the first bot message of a turn, where the window is opened
        on the final ASR transcript. Subsequent bot messages in the same turn produce no
        measurement.
        """
        if not call_state.rasa_processing_start_time:
            logger.debug(
                "voice_channel.rasa_processing_latency.skipped",
                reason="rasa_processing_start_time is not set",
            )
            return
        call_state.rasa_processing_latency_ms = (
            time.time() - call_state.rasa_processing_start_time
        ) * 1000
        logger.debug(
            "voice_channel.rasa_processing_latency",
            latency_ms=call_state.rasa_processing_latency_ms,
        )
        # Close the window; follow-up bot messages in the same turn will not have a
        # measurement since there is no reliable signal for when Rasa starts processing
        # the next action.
        call_state.rasa_processing_start_time = None
        logger.debug("voice_channel.rasa_processing_window.closed")

    def _reset_tts_timing(self) -> None:
        """Reset TTS timing so stale values from the previous response never leak."""
        call_state.tts_start_time = time.time()
        self._clear_tts_metrics()
        logger.debug(
            "voice_channel.tts_timing_reset",
            tts_start_time=call_state.tts_start_time,
        )

    def _clear_tts_metrics(self) -> None:
        """Clear the per-utterance TTS metric snapshot in ``call_state``."""
        call_state.tts_first_byte_latency_ms = None
        call_state.tts_complete_latency_ms = None

    def _track_tts_first_byte_latency(self) -> None:
        """Track and log TTS first byte latency."""
        if not call_state.tts_start_time:
            logger.debug(
                "voice_channel.tts_first_byte_latency.skipped",
                reason="tts_start_time is not set",
            )
            return
        call_state.tts_first_byte_latency_ms = (
            time.time() - call_state.tts_start_time
        ) * 1000
        # Track this message's TTS latency and the turn's first audible output.
        synthesis_recorder = voice_tracing.get_current_synthesize_speech_recorder()
        synthesis_recorder.record_first_audio()
        voice_tracing.record_turn_tts_first_byte(
            synthesis_recorder.tts_time_to_first_byte_ms,
            synthesis_recorder.cache_hit,
        )
        logger.debug(
            "voice_channel.tts_first_byte_latency",
            latency_ms=call_state.tts_first_byte_latency_ms,
        )

    def _track_tts_complete_latency(self) -> None:
        """Track and log TTS completion latency.

        No-op if already recorded (e.g. captured at barge-in time).
        """
        if (
            not call_state.tts_start_time
            or call_state.tts_complete_latency_ms is not None
        ):
            logger.debug(
                "voice_channel.tts_complete_latency.skipped",
                tts_start_time=call_state.tts_start_time,
                tts_complete_latency_ms=call_state.tts_complete_latency_ms,
            )
            return
        call_state.tts_complete_latency_ms = (
            time.time() - call_state.tts_start_time
        ) * 1000
        voice_tracing.get_current_synthesize_speech_recorder().record_complete()
        logger.debug(
            "voice_channel.tts_complete_latency",
            latency_ms=call_state.tts_complete_latency_ms,
        )

    async def _stream_tts(self, recipient_id: str, response: TTSResponse) -> None:
        """Background task: listens to TTS audio stream and sends to channel.

        This pulls audio from TTS and directly sends it to the channel. A
        provider failure ends this utterance without failing the response.
        """
        utterance_audio = UtteranceAudio(
            audio_stream=response,
            audio_format=self.audio_format,
            utterance_id=self._utterance_id,
        )
        await self._stream_audio_to_channel(recipient_id, utterance_audio.stream())

    async def _synthesize_and_stream_tts(
        self, recipient_id: str, text: str
    ) -> Optional[RasaAudioBytes]:
        """Use producer/consumer pattern to send TTS audio and collect for caching.

        A synthesis failure, whether raised up front or midway through the
        audio, costs only this utterance: the caller hears what was produced
        (or silence), the engine reconnects for the next one, and the call
        goes on.

        Returns:
            The collected audio bytes for caching, or ``None`` if synthesis
            failed, so partial audio or the silence fallback is never cached.
        """
        utterance_audio = UtteranceAudio(
            audio_stream=self.tts_engine.synthesize_utterance(
                text, on_word_timestamps=self._tts_word_timestamp_callback()
            ),
            audio_format=self.audio_format,
            utterance_id=self._utterance_id,
        )
        collected_audio = await self._stream_audio_to_channel(
            recipient_id, utterance_audio.stream()
        )
        return None if utterance_audio.failed else collected_audio

    async def _send_cached_audio(
        self, recipient_id: str, cached_audio: RasaAudioBytes
    ) -> None:
        """Send cached audio directly to websocket."""
        await self._stream_audio_to_channel(
            recipient_id, self.chunk_audio(cached_audio)
        )

    async def _stream_audio_to_channel(
        self,
        recipient_id: str,
        audio_stream: AsyncIterator[RasaAudioBytes],
        track_latency: bool = True,
    ) -> Optional[RasaAudioBytes]:
        """Send audio from an async iterator to the channel.

        Background audio, when configured, is mixed into every chunk and its
        idle sender resumes once the stream ends, is interrupted, or fails.
        See `_send_audio_stream` for how the audio is sent.
        """
        try:
            return await self._send_audio_stream(
                recipient_id, audio_stream, track_latency
            )
        finally:
            if self.background_audio is not None:
                self.background_audio.agent_finished_speaking()

    async def _send_audio_stream(
        self,
        recipient_id: str,
        audio_stream: AsyncIterator[RasaAudioBytes],
        track_latency: bool,
    ) -> Optional[RasaAudioBytes]:
        """Send audio from an async iterator to the channel.

        This function:

        - records TTS first-byte latency when ``track_latency`` is enabled,
        - records sent audio on the local playback timeline,
        - buffers audio into efficient send sizes,
        - retains TTS word positions for barge-in context,
        - preserves complete L16 samples, and
        - returns the collected audio for caching.

        First-byte latency is recorded from the first generated chunk, even
        when playback is interrupted.
        """
        collected_audio = RasaAudioBytes(b"", format=self.audio_format)
        last_sent_offset = 0
        first_byte_received = False
        leftover_byte: bytes = b""
        suppression_logged = False
        # Pacing silence advances the playout clock but belongs to no utterance.
        utterance_id = self._local_utterance_id if track_latency else None

        # A new utterance must play even if the caller is still mid-speech.
        # Barge-in drops remaining chunks mid-stream via TTSEngine.interrupt().
        self.tts_engine.stop_streaming_output_audio_chunks = False

        # Pacing silence is excluded from utterance timing and audio totals.
        synthesis_recorder = (
            voice_tracing.get_current_synthesize_speech_recorder()
            if track_latency
            else None
        )

        with voice_tracing.play_audio_span(enabled=track_latency) as playback_recorder:
            async for audio_chunk in audio_stream:
                collected_audio = collected_audio + audio_chunk
                if synthesis_recorder is not None:
                    synthesis_recorder.record_audio_chunk(len(audio_chunk))

                # Track first byte BEFORE the barge-in check so the metric
                # reflects when the TTS produced its first audio, even when we
                # drop the bytes.
                if track_latency and not first_byte_received:
                    self._track_tts_first_byte_latency()
                    first_byte_received = True

                if (
                    self.is_response_interrupted
                    or self.tts_engine.stop_streaming_output_audio_chunks
                ):
                    playback_recorder.record_interrupted()
                    if not suppression_logged:
                        # Capture partial duration at the moment we start
                        # dropping bytes
                        if track_latency:
                            self._track_tts_complete_latency()
                        self.stream_interrupted = True
                        logger.debug(
                            "voice_channel.audio_streaming_suppressed",
                            reason=(
                                "playback interrupted; TTS audio dropped but timings"
                                " still recorded for voice observability"
                            ),
                        )
                        suppression_logged = True
                    continue

                # Check if we have enough new bytes to send
                current_buffer_size = len(collected_audio) - last_sent_offset
                if current_buffer_size < self.min_buffer_size:
                    # Not enough new audio to send yet, continue accumulating
                    continue

                try:
                    # send only the new bytes since last sent offset
                    new_bytes = leftover_byte + collected_audio.data[last_sent_offset:]
                    leftover_byte = b""

                    # Ensure even byte length for L16 audio (2 bytes per sample)
                    if len(new_bytes) % 2 != 0:
                        leftover_byte = new_bytes[-1:]
                        new_bytes = new_bytes[:-1]

                    # Send if there are new bytes
                    if len(new_bytes) > 0:
                        audio_bytes = RasaAudioBytes(
                            new_bytes, format=self.audio_format
                        )
                        await self._send_agent_audio_bytes(recipient_id, audio_bytes)
                        voice_tracing.record_call_output_audio(len(new_bytes))
                        playback_recorder.record_chunk_sent(len(new_bytes))
                        await self._record_local_playout_audio(
                            audio_bytes.full_seconds(), utterance_id
                        )
                        last_sent_offset = len(collected_audio)
                    else:
                        last_sent_offset = len(collected_audio)
                except WebsocketClosed:
                    call_state.connection_failed = True
                    # Continue collecting for cache even if send fails

            # send any remaining bytes (including leftover)
            final_bytes_sent = await self._send_remaining_bytes(
                recipient_id, collected_audio, last_sent_offset, leftover_byte
            )
            if final_bytes_sent:
                await self._record_local_playout_audio(
                    final_bytes_sent / self.audio_format.bytes_per_second,
                    utterance_id,
                )
            # Providers often emit the last word timestamps after the last
            # audio chunk, so flush them even when no bytes were sent.
            await self._flush_tts_word_timestamps()

        return collected_audio

    @property
    def _local_utterance_id(self) -> Optional[str]:
        """Return the id that places this utterance on the local playout clock."""
        return self._current_response_event_id or self._utterance_id

    async def _record_local_playout_audio(
        self, duration_seconds: float, utterance_id: Optional[str]
    ) -> None:
        """Report sent audio to the playout clock, then any pending word timings."""
        if self.input_queue is None:
            return
        tracked = utterance_id is not None
        await self.input_queue.put(
            LocalPlaybackAudioSentInputEvent(
                utterance_id=utterance_id,
                duration_seconds=duration_seconds,
                text=self._current_bot_text() if tracked else None,
                response_event_id=self._current_response_event_id if tracked else None,
            )
        )
        await self._flush_tts_word_timestamps()

    async def _flush_tts_word_timestamps(self) -> None:
        """Forward word timings buffered by the synchronous TTS callback."""
        batches, self._pending_tts_word_timestamps = (
            self._pending_tts_word_timestamps,
            [],
        )
        if self.input_queue is None:
            return
        for utterance_id, batch in batches:
            if batch.timestamps:
                await self.input_queue.put(
                    LocalPlaybackWordTimestampsInputEvent(
                        utterance_id=utterance_id,
                        positions=[
                            PlaybackPosition(
                                kind=PlaybackPositionKind.WORD,
                                word=timestamp.word,
                                start_ms=round(timestamp.start_seconds * 1000),
                                offset_ms=round(timestamp.end_seconds * 1000),
                                timing_source="tts_word_timestamp",
                            )
                            for timestamp in batch.timestamps
                        ],
                    )
                )

    def _tts_word_timestamp_callback(
        self,
    ) -> Optional[Callable[[TTSWordTimestamps], None]]:
        """Return a callback that buffers word timings for the current utterance."""
        utterance_id = self._local_utterance_id
        if utterance_id is None:
            return None
        return lambda batch: self._pending_tts_word_timestamps.append(
            (utterance_id, batch)
        )

    async def _begin_local_playback_utterance(self, text: Optional[str]) -> None:
        utterance_id = self._local_utterance_id
        if self.input_queue is not None and utterance_id is not None:
            await self.input_queue.put(
                LocalPlaybackUtteranceStartedInputEvent(
                    utterance_id=utterance_id,
                    text=text,
                    response_event_id=self._current_response_event_id,
                )
            )

    async def apply_pacing_delay(self, recipient_id: str, seconds: float) -> None:
        """Apply pacing delay by sending silence as audio (generic, all channels).

        Sends N seconds of silence on the same audio path as TTS to enforce
        a natural gap between consecutive bot utterances. No server sleep.
        """
        if seconds <= 0:
            return
        silence = generate_silence(self.audio_format, length_in_seconds=seconds)
        # Silence is not TTS output, so don't let it pollute the first-byte latency
        # metric (would otherwise record the pacing wait as TTS latency).
        await self._stream_audio_to_channel(
            recipient_id, self.chunk_audio(silence), track_latency=False
        )

    async def _apply_min_delay_between_messages(
        self,
        recipient_id: str,
        previous_response_was_filler: Optional[bool] = None,
    ) -> None:
        """Enforce minimum delay between consecutive bot messages.

        Uses a longer gap after a filler message (see
        :meth:`note_last_streamed_bot_message_was_filler`) and a shorter gap
        between other consecutive utterances. Resets ``_last_bot_message_end_time``.
        """
        was_filler = (
            self._last_completed_bot_message_was_filler
            if previous_response_was_filler is None
            else previous_response_was_filler
        )
        min_gap_seconds = (
            self.min_delay_after_filler_seconds
            if was_filler
            else self.min_delay_between_bot_messages_seconds
        )
        if min_gap_seconds <= 0 or self._last_bot_message_end_time is None:
            self._last_bot_message_end_time = None
            return

        elapsed = time.monotonic() - self._last_bot_message_end_time
        wait_seconds = min_gap_seconds - elapsed
        if wait_seconds > 0:
            logger.debug(
                "voice_channel.apply_min_delay_between_messages",
                wait_seconds=wait_seconds,
                min_gap_seconds=min_gap_seconds,
                after_filler=was_filler,
            )
            await self.apply_pacing_delay(recipient_id, wait_seconds)
        self._last_bot_message_end_time = None

    async def _start_tts_message(
        self,
        recipient_id: str,
        previous_response_was_filler: Optional[bool] = None,
    ) -> None:
        """Prepare per-message TTS state at the start of a bot message.

        Records Rasa processing latency before pacing, applies any pacing
        delay, and initializes TTS timing, tracing, and interruption state for
        the utterance.

        Args:
            recipient_id: The recipient ID, forwarded to the pacing helper.
            previous_response_was_filler: Filler state captured when a queued
                response was opened. Non-queued sends use the latest state.
        """
        self._track_rasa_processing_latency()
        if previous_response_was_filler is None:
            await self._apply_min_delay_between_messages(recipient_id)
        else:
            await self._apply_min_delay_between_messages(
                recipient_id, previous_response_was_filler
            )
        # Initialize state after pacing so it covers only the spoken response.
        self._reset_tts_timing()
        voice_tracing.get_or_create_synthesize_speech_recorder(self.tts_engine)
        self.stream_interrupted = False
        self._current_response_audio_duration_ms = None
        self._current_response_text = None
        logger.debug("voice_channel.tts_message_started")

    async def _finish_tts_message(
        self,
        recipient_id: str,
    ) -> None:
        """Finalize per-message TTS state at the end of a bot message.

        Records TTS completion latency, sends the end marker, marks the end-of-message
        timestamp so the next message can pace correctly, and logs the per-message
        timing summary. Counterpart to `_start_tts_message`.

        Args:
            recipient_id: The recipient ID, used for the end marker and log entry.
        """
        self._track_tts_complete_latency()
        voice_tracing.get_current_synthesize_speech_recorder().end()
        await self.send_end_marker(
            MarkerInput(
                recipient_id=recipient_id,
                marker_type=MarkerType.END,
            )
        )
        self._last_bot_message_end_time = time.monotonic()
        logger.debug(
            "voice_channel.tts_message_ended",
            tts_first_byte_latency_ms=call_state.tts_first_byte_latency_ms,
            tts_complete_latency_ms=call_state.tts_complete_latency_ms,
            interrupted=self.stream_interrupted,
        )

    def _detach_audio_sender(self) -> Optional[asyncio.Task]:
        """Cancel the audio sender and hand it back, without awaiting it.

        Synchronous on purpose. The sender is a task of its own, so cancelling
        the turn never reaches it and this is the only place that stops it; on
        the interrupted path the caller may be killed at its next await, so the
        cancel must not sit behind one. Callers await the returned task
        separately, and losing that await only loses the confirmation.
        """
        task = self.audio_sender_task
        if task is None:
            return None
        self.audio_sender_task = None
        task.cancel()
        return task

    async def _send_remaining_bytes(
        self,
        recipient_id: str,
        collected_audio: RasaAudioBytes,
        last_sent_offset: int,
        leftover_byte: bytes,
    ) -> int:
        """Send remaining audio and return the number of bytes delivered."""
        if self.is_response_interrupted:
            return 0
        remaining_bytes = len(collected_audio) - last_sent_offset
        if remaining_bytes == 0 and len(leftover_byte) == 0:
            return 0

        try:
            new_bytes = leftover_byte + collected_audio.data[last_sent_offset:]
            # Pad with zero byte if odd length (final chunk)
            if len(new_bytes) % 2 != 0:
                new_bytes = new_bytes + b"\x00"
            if len(new_bytes) > 0:
                await self._send_agent_audio_bytes(
                    recipient_id,
                    RasaAudioBytes(new_bytes, format=self.audio_format),
                )
                voice_tracing.record_call_output_audio(len(new_bytes))
                voice_tracing.get_current_play_audio_recorder().record_chunk_sent(
                    len(new_bytes)
                )
                return len(new_bytes)
        except WebsocketClosed:
            # ignore sending error
            call_state.connection_failed = True
        return 0

    async def send_response_chunk_start(
        self, recipient_id: Text, **kwargs: Any
    ) -> None:
        """Start streaming response session.

        Starts background task (listens to TTS audio, sends to websocket).
        Enforces min delay since last bot message (pacing silence if needed).
        """
        await self._start_tts_message(
            recipient_id, kwargs.get("previous_response_was_filler")
        )
        self._current_response_event_id = kwargs.get(RESPONSE_EVENT_ID_METADATA_KEY)
        self._utterance_id = uuid.uuid4().hex[:8]
        await self._begin_local_playback_utterance(None)

        self.tts_engine.stream_state = StreamState.SENDING_RESPONSE_CHUNKS

        await super().send_response_chunk_start(recipient_id, **kwargs)

        if not self.tts_engine.streaming_input:
            return

        response = await self.tts_engine.start_response(
            streaming_config=kwargs.get("streaming_config")
        )

        if not self.tts_engine.streaming_input:
            await self.tts_engine.interrupt()
            return

        self.tts_response = response
        timestamp_callback = self._tts_word_timestamp_callback()
        if timestamp_callback is not None:
            response.set_word_timestamps_callback(timestamp_callback)

        await self.send_start_marker(
            MarkerInput(
                recipient_id=recipient_id,
                marker_type=MarkerType.START,
            )
        )

        self.audio_sender_task = asyncio.create_task(
            self._stream_tts(recipient_id, response)
        )
        logger.debug(
            "voice_channel.start_streaming_response",
            streaming_input=self.tts_engine.streaming_input,
        )

    async def send_response_chunk(
        self, recipient_id: str, chunk: str, **kwargs: Any
    ) -> None:
        """Send text chunk to TTS.

        The TTS engine will process this and the background consumer task
        will receive the audio and send it to the websocket.
        """
        if self.tts_engine.stream_state == StreamState.INTERRUPTED:
            self.stream_interrupted = True
            return

        if not self.tts_engine.streaming_input:
            return

        await super().send_response_chunk(recipient_id, chunk, **kwargs)
        voice_tracing.get_current_synthesize_speech_recorder().append_text(chunk)
        if self.tts_response is None:
            raise TTSError("No active TTS response")
        await self.tts_response.write(chunk)

    async def send_response_chunk_end(self, recipient_id: Text, **kwargs: Any) -> None:
        """End streaming response session.

        1. Flush TTS engine (process any remaining text) *or* interrupt it when
           the stream was aborted mid-utterance
        2. Wait for background task to finish sending all audio

        Args:
            recipient_id: The recipient ID.
            **kwargs: Additional arguments. Pass ``interrupted=True`` when the
                stream ended because of cancel/error so cleanup interrupts TTS
                instead of flushing a truncated fragment. Also treated as
                interrupted when ``tts_engine.stream_state`` is already
                ``INTERRUPTED`` (voice barge-in path).
        """
        await super().send_response_chunk_end(recipient_id, **kwargs)

        if not self.tts_engine.streaming_input:
            # fallback to non-streaming synthesis
            return

        interrupted = bool(kwargs.get("interrupted")) or (
            self.tts_engine.stream_state == StreamState.INTERRUPTED
        )
        response = self.tts_response
        self.tts_response = None
        if interrupted:
            self.stream_interrupted = True
            interruption = self.tts_engine.interrupt()
            sender = self._detach_audio_sender()
            await interruption
            if sender is not None:
                await asyncio.gather(sender, return_exceptions=True)
            self.tts_engine.stream_state = StreamState.NO_STREAMING
        else:
            if response is None:
                raise TTSError("No active TTS response")
            await response.finish()
            self.tts_engine.stream_state = StreamState.RESPONSE_CHUNKS_SENT

            if self.audio_sender_task:
                await self.audio_sender_task

            if self.tts_engine.stop_streaming_output_audio_chunks:
                self.stream_interrupted = True

            self.tts_engine.stream_state = StreamState.NO_STREAMING

        if self.stream_interrupted:
            logger.debug(
                "voice_channel.send_response_chunk_end.stream_interrupted",
            )

        await self._finish_tts_message(recipient_id)

    def send_text_message_awaits_playback(self) -> bool:
        """Wait for earlier audio, then synthesize and stream TTS.

        Subclasses inherit this. The intermediate send then uses a longer
        bound and leaves playback running if that bound is hit.
        """
        return True

    async def send_text_message(
        self, recipient_id: str, text: str, **kwargs: Any
    ) -> None:
        await self.wait_for_response_deliveries()
        if self.is_response_interrupted:
            return
        self._utterance_id = uuid.uuid4().hex[:8]
        logger.debug(
            "voice_channel.send_text_message",
            text=text,
            utterance_id=self._utterance_id,
        )

        await self._start_tts_message(recipient_id)
        self._current_response_event_id = kwargs.get(RESPONSE_EVENT_ID_METADATA_KEY)
        self.update_silence_timeout()

        # Check cache first
        cached_audio_bytes = self.tts_cache.get(text, self.audio_format)
        if isinstance(cached_audio_bytes, RasaAudioBytes):
            self._current_response_audio_duration_ms = int(
                cached_audio_bytes.full_seconds() * 1000
            )
        synthesis_recorder = voice_tracing.get_current_synthesize_speech_recorder()
        synthesis_recorder.record_text(text)
        logger.debug(
            "voice_channel.sending_audio",
            text=text,
            cached=bool(cached_audio_bytes),
            utterance_id=self._utterance_id,
        )

        self._current_response_text = text
        await self._begin_local_playback_utterance(text)
        # Send start marker
        await self.send_start_marker(
            MarkerInput(
                recipient_id=recipient_id,
                marker_type=MarkerType.START,
            )
        )

        # Is the response interruptible?
        allow_interruptions = kwargs.get("allow_interruptions", True)
        call_state.channel_data["allow_interruptions"] = allow_interruptions

        if cached_audio_bytes:
            synthesis_recorder.record_cache_hit(True)
            self.tts_engine._note_cache_hit(text)
            await self._send_cached_audio(recipient_id, cached_audio_bytes)
        else:
            synthesis_recorder.record_cache_hit(False)
            collected_audio = await self._synthesize_and_stream_tts(recipient_id, text)
            # None means synthesis failed, which UtteranceAudio already logged.
            if collected_audio:
                self.tts_cache.put(text, collected_audio)
            elif collected_audio is not None and not self.stream_interrupted:
                # Watchdog: the bot decided to speak, nothing prevented it, yet
                # TTS produced zero audio — the user heard silence. Self-report
                # instead of failing silently.
                logger.warning(
                    "voice_channel.audio_missing",
                    text=text,
                    utterance_id=self._utterance_id,
                    reason="tts_produced_no_audio_without_barge_in",
                )

        await self._finish_tts_message(recipient_id)

    async def send_audio_bytes(
        self, recipient_id: str, audio_bytes: RasaAudioBytes
    ) -> None:
        if self.is_response_interrupted:
            return
        if self.recording_session is not None:
            self.recording_session.record_bot_audio(audio_bytes)
        channel_bytes = self.rasa_audio_bytes_to_channel_bytes(audio_bytes)
        message = self.channel_bytes_to_message(recipient_id, channel_bytes)
        await self.voice_websocket.send(message)

    async def send_background_audio_bytes(
        self, recipient_id: str, audio_bytes: RasaAudioBytes
    ) -> None:
        """Send background audio played while the agent is silent."""
        try:
            await self.send_audio_bytes(recipient_id, audio_bytes)
        except (WebsocketClosed, websockets.exceptions.ConnectionClosed):
            call_state.connection_failed = True

    async def _send_agent_audio_bytes(
        self, recipient_id: str, audio_bytes: RasaAudioBytes
    ) -> None:
        """Send agent audio, with the background audio mixed in if configured."""
        if self.background_audio is not None:
            audio_bytes = self.background_audio.mix_into(audio_bytes)
        await self.send_audio_bytes(recipient_id, audio_bytes)

    async def chunk_audio(
        self, audio_bytes: RasaAudioBytes, chunk_size: int = 2048
    ) -> AsyncIterator[RasaAudioBytes]:
        """Generate chunks from cached audio bytes."""
        async for chunk in chunk_audio(audio_bytes, chunk_size):
            yield chunk

    async def hangup(self, recipient_id: str, **kwargs: Any) -> None:
        voice_tracing.get_current_call_root_span().record_hangup_requested()
        if self.input_queue is not None:
            await self.input_queue.put(HangupRequestedInputEvent())

    async def wait_for_transfer_playback(self) -> None:
        """Wait until response delivery and locally tracked playback finish."""
        try:
            async with asyncio.timeout(30):
                await self.wait_for_response_deliveries()
                if self.input_queue is None:
                    raise TransferError("Voice playback tracking is unavailable.")
                completion = asyncio.get_running_loop().create_future()
                await self.input_queue.put(
                    PlaybackDrainRequestedInputEvent(completion=completion)
                )
                await completion
        except TimeoutError as exc:
            raise TransferError(
                "Voice playback did not finish before transfer."
            ) from exc

    async def send_turn_end_marker(self, recipient_id: str) -> None:
        """Send a marker to indicate the bot has finished its turn.

        Used internally by Rasa during conversation simulations.
        This is called after all bot messages in a turn have been sent.
        """
        pass
