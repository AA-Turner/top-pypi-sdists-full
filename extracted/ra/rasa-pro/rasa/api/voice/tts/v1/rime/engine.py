"""Rime TTS engine implementation.

Docs: https://docs.rime.ai/api-reference/endpoint/websockets-json#variable-parameters
"""

import audioop
from typing import Any, AsyncIterator, ClassVar, Dict, List, Mapping, Optional
from urllib.parse import urlencode

import structlog

from rasa.api.voice.tts.v1.base.websocket_engine import WebSocketTTSEngine
from rasa.api.voice.tts.v1.config import (
    StreamingConfig,
    TTSLanguageMapEntry,
)
from rasa.api.voice.tts.v1.exceptions import TTSError
from rasa.api.voice.tts.v1.rime.config import RimeTTSConfig
from rasa.api.voice.tts.v1.rime.constants import (
    DEFAULT_ENDPOINT,
    DEFAULT_LANGUAGE,
    DEFAULT_MODEL,
    DEFAULT_NO_TEXT_NORMALIZATION,
    DEFAULT_SEGMENT,
    DEFAULT_SPEED_ALPHA,
    DEFAULT_VOICE,
    MAX_SAMPLE_RATE,
)
from rasa.api.voice.tts.v1.types import TTSStreamEvent, TTSWordTimestamps
from rasa.api.voice.v1.audio import (
    L16_16KHZ,
    L16_24KHZ,
    L16_48KHZ,
    MULAW_8KHZ,
    AudioFormat,
    RasaAudioBytes,
)
from rasa.shared.constants import RIME_API_KEY_ENV_VAR

structlogger = structlog.get_logger()


class RimeTTS(WebSocketTTSEngine[RimeTTSConfig]):
    default_api_key_env_var = RIME_API_KEY_ENV_VAR
    config_class = RimeTTSConfig
    reconnect_on_language_change = True
    audio_encodings: ClassVar[Mapping[AudioFormat, str]] = {
        L16_16KHZ: "pcm",
        L16_24KHZ: "pcm",
        L16_48KHZ: "pcm",
        MULAW_8KHZ: "mulaw",
    }

    @classmethod
    def name(cls) -> str:
        """Return the name identifier for this TTS engine."""
        return "rime"

    def __init__(
        self,
        rasa_language: str,
        format: AudioFormat,
        config: Optional[RimeTTSConfig] = None,
        additional_languages: Optional[List[str]] = None,
    ):
        if format == L16_48KHZ:
            structlogger.warning(
                f"tts.{self.name()}.audio_resampled",
                provider_sample_rate=MAX_SAMPLE_RATE,
                sample_rate=format.sample_rate,
            )

        super().__init__(rasa_language, format, config, additional_languages or [])
        self._resample_remainder = b""
        self._resample_state: Any = None

    @staticmethod
    def get_default_config(rasa_language: str) -> RimeTTSConfig:
        return RimeTTSConfig(
            model_id=DEFAULT_MODEL,
            timeout=30,
            endpoint=DEFAULT_ENDPOINT,
            speed_alpha=DEFAULT_SPEED_ALPHA,
            segment=DEFAULT_SEGMENT,
            no_text_normalization=DEFAULT_NO_TEXT_NORMALIZATION,
            language_map={
                rasa_language: TTSLanguageMapEntry(
                    language=DEFAULT_LANGUAGE,
                    voice=DEFAULT_VOICE,
                ),
            },
        )

    def get_model(self) -> Optional[str]:
        """Return the language map's model, or the configured ``model_id``."""
        return self.current_language_config.model or self.config.model_id

    def get_websocket_url(self) -> str:
        """Build WebSocket URL with query parameters for Rime TTS."""
        base_url = self.config.endpoint

        # Higher channel rates are resampled up by _resample_audio.
        sample_rate = min(self.audio_format.sample_rate, MAX_SAMPLE_RATE)

        query_params = {
            "speaker": self.current_language_config.voice,
            "modelId": self.get_model(),
            "lang": self.current_language_config.engine_language_key,
            "audioFormat": self.get_audio_encoding(),
            "samplingRate": sample_rate,
        }

        # Add optional parameters
        if self.config.speed_alpha is not None:
            query_params["speedAlpha"] = str(self.config.speed_alpha)

        if self.config.segment is not None:
            query_params["segment"] = self.config.segment

        if self.config.no_text_normalization:
            query_params["noTextNormalization"] = "true"

        url = f"{base_url}?{urlencode(query_params)}"
        return url

    def get_request_headers(self) -> Dict[str, str]:
        """Get headers for WebSocket connection."""
        return {
            "Authorization": f"Bearer {self.get_api_key()}",
        }

    async def prepare_response(
        self, streaming_config: Optional[StreamingConfig] = None
    ) -> None:
        """Reset per-response resampling state before streaming audio."""
        self._reset_resampler()

    async def send_text_chunk(self, text: str) -> None:
        """Send text to TTS engine for continuous streaming.

        Rime accepts text messages as JSON objects with a "text" field.
        The API buffers inputs up to punctuation characters (., ?, !).
        """
        await self.send_messages(
            {"text": text, "contextId": self.get_active_response_id()}
        )

    async def signal_text_done(self) -> None:
        """Signal TTS engine to process any remaining buffered text.

        Rime uses the "eos" (end of stream) operation to flush remaining
        buffer and close the connection gracefully.
        """
        await self.send_messages({"operation": "flush"})

    async def signal_interrupt(self) -> None:
        """Clear the TTS engine buffer."""
        await self.send_messages({"operation": "clear"})
        structlogger.debug(f"tts.{self.name()}.interrupt")

    async def stream_audio_events(self) -> AsyncIterator[TTSStreamEvent]:
        """Stream audio output from the TTS engine.

        Rime returns JSON messages with different types:
        - "chunk": Contains base64-encoded audio data
        - "timestamps": Contains word-level timing information
        - "error": Error messages

        Raises:
            TTSError: If Rime reports an error, or the connection closes before
                the response finished.
        """
        received_audio_seconds = 0.0
        run_offset_seconds = 0.0
        previous_raw_end: Optional[float] = None
        async for data in self.read_json_messages():
            msg_type = data.get("type")
            message_context_id = data.get("contextId")
            if (
                message_context_id is not None
                and message_context_id != self.get_active_response_id()
            ):
                continue

            if msg_type == "chunk":
                # Audio data chunk - decode base64 and yield
                base64_audio = data.get("data")
                if base64_audio:
                    audio = self.decode_base64_audio(base64_audio)
                    received_audio_seconds += audio.full_seconds()
                    yield audio

            elif msg_type == "done":
                # All audio has been sent, stop streaming
                return

            elif msg_type == "error":
                # Error occurred
                error_msg = data.get("message", "Unknown error")
                raise TTSError(f"{self.name()} TTS error: {error_msg}")

            elif msg_type == "timestamps":
                word_timestamps = data.get("word_timestamps")
                timestamps = (
                    TTSWordTimestamps.parse(
                        word_timestamps.get("words"),
                        word_timestamps.get("start"),
                        word_timestamps.get("end"),
                    )
                    if isinstance(word_timestamps, dict)
                    else None
                )
                if timestamps is None or not timestamps.timestamps:
                    continue
                raw_start = min(
                    timestamp.start_seconds for timestamp in timestamps.timestamps
                )
                raw_end = max(
                    timestamp.end_seconds for timestamp in timestamps.timestamps
                )
                # Each synthesis measures from its own audio start, so a new
                # run is placed after the audio already received.
                # https://docs.rime.ai/api-reference/coda/websockets-json
                if previous_raw_end is not None and raw_start < previous_raw_end:
                    run_offset_seconds = received_audio_seconds
                previous_raw_end = raw_end
                yield timestamps.shifted(run_offset_seconds)

            else:
                structlogger.warning(f"tts.{self.name()}.unknown_message", message=data)

    def engine_bytes_to_rasa_audio_bytes(self, chunk: bytes) -> RasaAudioBytes:
        """Wrap Rime's audio, resampled to the channel rate."""
        audio_bytes = self._resample_audio(chunk)
        return RasaAudioBytes(audio_bytes, format=self.audio_format)

    def _resample_audio(self, audio_bytes: bytes) -> bytes:
        """Resample Rime's 24 kHz audio to the channel rate, if higher."""
        if self.audio_format.sample_rate <= MAX_SAMPLE_RATE:
            return audio_bytes

        # 16-bit audio
        input_sample_width = self.audio_format.bit_depth // 8
        # Mono
        input_channels = self.audio_format.channels
        frame_width = input_sample_width * input_channels
        pending_audio = self._resample_remainder + audio_bytes
        complete_frame_bytes = len(pending_audio) - (len(pending_audio) % frame_width)

        if complete_frame_bytes == 0:
            self._resample_remainder = pending_audio
            return b""

        audio_to_resample = pending_audio[:complete_frame_bytes]
        self._resample_remainder = pending_audio[complete_frame_bytes:]
        converted_audio, self._resample_state = audioop.ratecv(
            audio_to_resample,
            input_sample_width,
            input_channels,
            MAX_SAMPLE_RATE,
            self.audio_format.sample_rate,
            self._resample_state,
        )

        return converted_audio

    def _reset_resampler(self) -> None:
        """Drop resampling state left over from the previous reply."""
        self._resample_remainder = b""
        self._resample_state = None
