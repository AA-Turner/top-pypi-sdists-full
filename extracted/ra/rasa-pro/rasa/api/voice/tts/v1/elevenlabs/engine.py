"""ElevenLabs TTS engine."""

from typing import Any, AsyncIterator, ClassVar, Dict, List, Mapping, Optional
from urllib.parse import urlencode

import aiohttp
import structlog

from rasa.api.voice.tts.v1.base.websocket_engine import WebSocketTTSEngine
from rasa.api.voice.tts.v1.config import StreamingConfig
from rasa.api.voice.tts.v1.elevenlabs.config import ElevenLabsTTSConfig
from rasa.api.voice.tts.v1.elevenlabs.constants import DIALOGUE_MODEL_PREFIXES
from rasa.api.voice.tts.v1.exceptions import TTSError
from rasa.api.voice.tts.v1.types import (
    TTSStreamEvent,
    TTSWordTimestamp,
    TTSWordTimestamps,
)
from rasa.api.voice.v1.audio import (
    L16_16KHZ,
    L16_24KHZ,
    L16_48KHZ,
    MULAW_8KHZ,
    AudioFormat,
    RasaAudioBytes,
)
from rasa.shared.constants import ELEVENLABS_API_KEY_ENV_VAR

structlogger = structlog.get_logger()


class ElevenLabsTTS(WebSocketTTSEngine[ElevenLabsTTSConfig]):
    """Stream text to ElevenLabs and yield audio with word-level timings.

    Uses the Text-to-Dialogue websocket, the one that supports the eleven_v3
    and eleven_v4 models. Each reply gets its own socket, ended with
    ``close_socket``: the API has no way to cancel audio, so a barge-in has to
    close the socket anyway, and an open socket would need keep-alives between
    replies to survive the 20-second idle timeout.
    """

    default_api_key_env_var = ELEVENLABS_API_KEY_ENV_VAR
    config_class = ElevenLabsTTSConfig
    reconnect_on_language_change = True
    audio_encodings: ClassVar[Mapping[AudioFormat, str]] = {
        L16_16KHZ: "pcm_16000",
        L16_24KHZ: "pcm_24000",
        L16_48KHZ: "pcm_48000",
        MULAW_8KHZ: "ulaw_8000",
    }
    keep_alive_interval = 10.0
    keep_alive_message: ClassVar[Dict[str, Any]] = {"keep_alive": True}

    @classmethod
    def name(cls) -> str:
        """Return the name identifier for this TTS engine."""
        return "elevenlabs"

    def __init__(
        self,
        rasa_language: str,
        format: AudioFormat,
        config: Optional[ElevenLabsTTSConfig] = None,
        additional_languages: Optional[List[str]] = None,
    ) -> None:
        super().__init__(rasa_language, format, config, additional_languages)
        self._text_done = False
        self._interrupted = False

    @staticmethod
    def get_default_config(rasa_language: str) -> ElevenLabsTTSConfig:
        return ElevenLabsTTSConfig()

    def get_model(self) -> Optional[str]:
        """Return the language map's model, or the configured ``model_id``."""
        return self.current_language_config.model or self.config.model_id

    def get_websocket_url(self) -> str:
        """Build the Text-to-Dialogue WebSocket URL."""
        model_id = self.get_model()
        if not model_id or not model_id.startswith(DIALOGUE_MODEL_PREFIXES):
            raise TTSError(
                f"{self.name()} TTS Text-to-Dialogue requires an eleven_v3 or "
                "eleven_v4 model"
            )

        query_params = {
            "model_id": model_id,
            "output_format": self.get_audio_encoding(),
            "sync_alignment": "true",
        }
        if self.current_language_config.engine_language_key:
            query_params["language_code"] = (
                self.current_language_config.engine_language_key
            )

        return f"{self._get_dialogue_endpoint()}?{urlencode(query_params)}"

    def get_request_headers(self) -> Dict[str, str]:
        """Return the ElevenLabs API key header."""
        return {"xi-api-key": self.get_api_key()}

    async def initialize_websocket(
        self, websocket: aiohttp.ClientWebSocketResponse
    ) -> None:
        """Send the init message that selects the voice for this socket."""
        voice_id = self.current_language_config.voice
        if not voice_id:
            raise TTSError(
                f"{self.name()} TTS has no voice for language "
                f"'{self.current_language_config.rasa_language_key}'; add 'voice' "
                "to its language_map entry"
            )

        initialization: Dict[str, object] = {"voices": [voice_id]}
        if self.config.stability is not None:
            initialization["voice_settings"] = {"stability": self.config.stability}
        if self.config.similarity_boost is not None:
            structlogger.warning(
                f"tts.{self.name()}.unsupported_voice_setting",
                setting="similarity_boost",
            )
        await websocket.send_json(initialization)

    async def ensure_connected(self) -> None:
        """Open the socket for the next reply; each reply closes its own."""
        if self._closed_by_us:
            await self.connect()
        else:
            await super().ensure_connected()

    async def prepare_response(
        self, streaming_config: Optional[StreamingConfig] = None
    ) -> None:
        """Reset the reply state for a new reply."""
        self._text_done = False
        self._interrupted = False

    async def send_text_chunk(self, text: str) -> None:
        """Send an incremental text segment for the configured voice."""
        if self._text_done or self._interrupted:
            raise TTSError(f"{self.name()} TTS response no longer accepts text")
        voice_id = self.current_language_config.voice
        if not voice_id:
            raise TTSError(
                f"{self.name()} TTS has no voice for language "
                f"'{self.current_language_config.rasa_language_key}'; add 'voice' "
                "to its language_map entry"
            )
        await self.send_messages({"inputs": [{"text": text, "voice_id": voice_id}]})

    async def signal_text_done(self) -> None:
        """Flush buffered dialogue text and close the provider WebSocket."""
        if self._text_done or self._interrupted:
            return
        await self.send_messages({"close_socket": True})
        self._text_done = True
        await self.stop_keep_alive()

    async def signal_interrupt(self) -> None:
        """Close the socket to discard provider audio buffered for this response."""
        async with self.get_engine_lock():
            self._interrupted = True
            await self.close_connection()

    async def stream_audio_events(self) -> AsyncIterator[TTSStreamEvent]:
        """Yield streamed audio and alignment until the dialogue turn is flushed."""
        websocket = self.ws
        received_bytes = 0
        async for data in self.read_json_messages():
            if data.get("error"):
                raise TTSError(f"{self.name()} TTS error {data.get('error')}")
            alignment = data.get("alignment")
            audio_base64 = data.get("audio")
            audio = b""
            if isinstance(audio_base64, str) and audio_base64:
                audio = self.decode_base64_audio(audio_base64).data
            bytes_per_second = self.audio_format.bytes_per_second
            received_audio_ms = (received_bytes * 1000) // bytes_per_second
            audio_end_ms = None
            if audio:
                audio_end_ms = (
                    (received_bytes + len(audio)) * 1000
                ) // bytes_per_second
            timestamps = _alignment_timestamps(
                alignment, received_audio_ms, audio_end_ms
            )
            if timestamps is not None and timestamps.timestamps:
                yield timestamps
            if audio:
                received_bytes += len(audio)
                yield RasaAudioBytes(audio, format=self.audio_format)
            if data.get("is_final") is True:
                # ElevenLabs takes one reply per socket; the next reply
                # opens a new one.
                if self.ws is websocket:
                    await self.close_connection()
                return

    def _get_dialogue_endpoint(self) -> str:
        """Return the Text-to-Dialogue endpoint for the configured base URL."""
        endpoint = self.config.endpoint.rstrip("/")
        if endpoint.endswith("/v1/text-to-dialogue/stream-input"):
            return endpoint
        if endpoint.endswith("/v1/text-to-speech"):
            endpoint = endpoint[: -len("/v1/text-to-speech")]
        elif endpoint.endswith("/v1"):
            endpoint = endpoint[: -len("/v1")]
        return f"{endpoint}/v1/text-to-dialogue/stream-input"

    @property
    def _closed_by_us(self) -> bool:
        """Whether this engine closed the socket; ``close_connection`` clears ``ws``."""
        return self.ws is None


def _alignment_timestamps(
    alignment: object,
    received_audio_ms: int,
    audio_end_ms: Optional[int],
) -> Optional[TTSWordTimestamps]:
    """Return one timestamp per alignment character, on the audio clock.

    Alignment times are milliseconds and each message starts at zero. A
    message's alignment can span more time than its own audio, while the next
    message's alignment starts again at zero. Times past this message's audio
    are moved to the end of that audio, so they do not overlap the next
    message. Such a character is kept, with a zero length if it starts after
    the audio ends: the provider does not send it again, and dropping it would
    lose whole words. The character text is passed through unchanged.
    """
    parsed = _character_offsets(alignment, received_audio_ms)
    if parsed is None:
        return None

    timestamps: List[TTSWordTimestamp] = []
    for character, start_ms, end_ms in parsed:
        if audio_end_ms is not None:
            start_ms = min(start_ms, audio_end_ms)
            end_ms = min(end_ms, audio_end_ms)
        try:
            timestamps.append(
                TTSWordTimestamp.from_provider_values(
                    character,
                    start_ms / 1000,
                    end_ms / 1000,
                )
            )
        except ValueError:
            return None
    return TTSWordTimestamps(timestamps=timestamps)


def _character_offsets(
    alignment: object, received_audio_ms: int
) -> Optional[List[tuple[str, int, int]]]:
    if not isinstance(alignment, dict):
        return None

    characters = alignment.get("chars")
    starts = alignment.get("char_start_times_ms")
    durations = alignment.get("char_durations_ms")
    if not (
        isinstance(characters, list)
        and isinstance(starts, list)
        and isinstance(durations, list)
        and len(characters) == len(starts) == len(durations)
    ):
        return None

    offsets: List[tuple[str, int, int]] = []
    for character, start, duration in zip(characters, starts, durations):
        start_ms = _whole_milliseconds(start)
        duration_ms = _whole_milliseconds(duration)
        if not isinstance(character, str) or start_ms is None or duration_ms is None:
            return None
        absolute_start_ms = received_audio_ms + start_ms
        offsets.append((character, absolute_start_ms, absolute_start_ms + duration_ms))
    return offsets


def _whole_milliseconds(value: object) -> Optional[int]:
    """Return one alignment time as a whole millisecond.

    A fractional millisecond is a valid alignment value. Rejecting it drops
    the whole message, so interruption handling receives no markers.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if isinstance(value, int):
        return value
    return round(value)
