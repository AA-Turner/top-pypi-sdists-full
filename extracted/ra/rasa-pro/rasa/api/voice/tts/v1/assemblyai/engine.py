"""AssemblyAI streaming text-to-speech engine."""

import asyncio
import contextlib
import json
from typing import Any, AsyncIterator, ClassVar, Dict, List, Mapping, Optional
from urllib.parse import urlencode

import aiohttp
import structlog

from rasa.api.voice._websocket_client import WebSocketClosed, receive
from rasa.api.voice.tts.v1.assemblyai.config import AssemblyAITTSConfig
from rasa.api.voice.tts.v1.assemblyai.constants import (
    DEFAULT_ENDPOINT,
    DEFAULT_VOICE,
    KEEP_ALIVE_INTERVAL_SECONDS,
    LANGUAGE_NAMES,
    MAX_GENERATE_TEXT_LENGTH,
    WORD_BOUNDARIES_TIMEOUT_SECONDS,
)
from rasa.api.voice.tts.v1.base.websocket_engine import WebSocketTTSEngine
from rasa.api.voice.tts.v1.config import TTSLanguageMapEntry
from rasa.api.voice.tts.v1.exceptions import TTSError
from rasa.api.voice.tts.v1.types import TTSStreamEvent, TTSWordTimestamps
from rasa.api.voice.v1.audio import (
    L16_16KHZ,
    L16_24KHZ,
    L16_48KHZ,
    MULAW_8KHZ,
    AudioFormat,
    RasaAudioBytes,
)
from rasa.shared.constants import ASSEMBLYAI_API_KEY_ENV_VAR

structlogger = structlog.get_logger()


class AssemblyAITTS(WebSocketTTSEngine[AssemblyAITTSConfig]):
    """Synthesize text through AssemblyAI's long-lived TTS WebSocket."""

    default_api_key_env_var = ASSEMBLYAI_API_KEY_ENV_VAR
    config_class = AssemblyAITTSConfig
    reconnect_on_language_change = True
    keep_alive_interval: ClassVar[Optional[float]] = KEEP_ALIVE_INTERVAL_SECONDS
    keep_alive_message: ClassVar[Optional[Dict[str, Any]]] = {"type": "KeepAlive"}
    audio_encodings: ClassVar[Mapping[AudioFormat, str]] = {
        L16_16KHZ: "pcm_s16le",
        L16_24KHZ: "pcm_s16le",
        L16_48KHZ: "pcm_s16le",
        MULAW_8KHZ: "pcm_mulaw",
    }

    @classmethod
    def name(cls) -> str:
        """Return the name identifier for this TTS engine."""
        return "assemblyai"

    def __init__(
        self,
        rasa_language: str,
        format: AudioFormat,
        config: Optional[AssemblyAITTSConfig] = None,
        additional_languages: Optional[List[str]] = None,
    ) -> None:
        super().__init__(rasa_language, format, config, additional_languages)
        self._session_id: Optional[str] = None
        self._word_boundaries_enabled = False

    @staticmethod
    def get_default_config(rasa_language: str) -> AssemblyAITTSConfig:
        """Return the AssemblyAI TTS voice and language defaults."""
        language_code = rasa_language.replace("_", "-").split("-", 1)[0].lower()
        return AssemblyAITTSConfig(
            endpoint=DEFAULT_ENDPOINT,
            language_map={
                rasa_language: TTSLanguageMapEntry(
                    language=LANGUAGE_NAMES.get(language_code),
                    voice=DEFAULT_VOICE,
                ),
            },
        )

    def get_request_headers(self) -> Dict[str, str]:
        """Return the raw API key header required by AssemblyAI."""
        return {"Authorization": self.get_api_key()}

    def get_websocket_url(self) -> str:
        """Build the provider URL for the current voice, language and format."""
        params: Dict[str, object] = {
            "sample_rate": self.audio_format.sample_rate,
            "encoding": self.get_audio_encoding(),
            "word_boundaries": "true",
        }
        if self.current_language_config.voice:
            params["voice_id"] = self.current_language_config.voice
        if self.current_language_config.engine_language_key:
            params["language"] = self.current_language_config.engine_language_key
        if model := self.get_model():
            params["model_id"] = model
        return f"{self.config.endpoint}?{urlencode(params)}"

    async def initialize_websocket(
        self, websocket: aiohttp.ClientWebSocketResponse
    ) -> None:
        """Wait for AssemblyAI to begin the session and keep its ID.

        ``Begin`` also says whether the session sends word boundaries:
        AssemblyAI turns them off when it cannot supply them.

        Raises:
            TTSError: If AssemblyAI rejected the session, answered with
                anything but ``Begin``, or closed the session cleanly.
            aiohttp.ServerDisconnectedError: If the connection dropped before
                the answer; it is retried like any other failed connect.
        """
        self._session_id = None
        self._word_boundaries_enabled = False
        async with asyncio.timeout(float(self.config.timeout)):
            message = await receive(websocket)
        if isinstance(message, WebSocketClosed):
            if message.is_clean:
                raise TTSError(
                    f"{self.name()} TTS closed the session before it began "
                    f"(code {message.code}, reason {message.reason!r})"
                )
            raise aiohttp.ServerDisconnectedError(
                f"connection closed before the session began (code {message.code})"
            )
        data = self._parse_message(message)
        if data.get("type") == "Error":
            raise TTSError(
                f"{self.name()} TTS rejected the session: error "
                f"{data.get('error_code', 'unknown')}: "
                f"{data.get('error', 'unknown error')}"
            )
        if data.get("type") != "Begin":
            raise TTSError(f"{self.name()} TTS did not begin the session")
        session_id = data.get("id")
        self._session_id = session_id if isinstance(session_id, str) else None
        configuration = data.get("configuration")
        self._word_boundaries_enabled = (
            isinstance(configuration, dict)
            and configuration.get("word_boundaries") is True
        )

    async def close_connection(self) -> None:
        """Terminate the session, then close the websocket."""
        await self.stop_keep_alive()
        websocket = self.ws
        if websocket is not None and not websocket.closed:
            # Best effort: the socket closes either way.
            with contextlib.suppress(aiohttp.ClientError, RuntimeError):
                await websocket.send_json({"type": "Terminate"})
        self._session_id = None
        await super().close_connection()

    async def send_text_chunk(self, text: str) -> None:
        """Send text in provider-sized frames for continuous synthesis."""
        await self.send_messages(
            *(
                {
                    "type": "Generate",
                    "text": text[start : start + MAX_GENERATE_TEXT_LENGTH],
                }
                for start in range(0, len(text), MAX_GENERATE_TEXT_LENGTH)
            )
        )

    async def signal_text_done(self) -> None:
        """Flush all generated text and finish the current request."""
        await self.send_messages({"type": "Flush"})

    async def signal_interrupt(self) -> None:
        """Cancel the current synthesis while keeping the session open."""
        await self.send_messages({"type": "Cancel"})

    async def stream_audio(self) -> AsyncIterator[RasaAudioBytes]:
        """Yield audio chunks and omit any non-audio protocol events."""
        async for event in self.stream_audio_events():
            if isinstance(event, RasaAudioBytes):
                yield event

    async def stream_audio_events(self) -> AsyncIterator[TTSStreamEvent]:
        """Decode audio until the request is flushed, then read its word timings.

        AssemblyAI sends a request's word boundaries after its ``FlushDone``,
        so the read goes on briefly after the audio ends. A cancelled request
        gets no word boundaries.

        Raises:
            TTSError: If AssemblyAI reported an error, sent invalid audio, or
                closed the connection before the response finished.
        """
        flush_done: Optional[Dict[str, Any]] = None
        async for data in self.read_json_messages():
            event_type = data.get("type")
            if event_type == "Audio":
                audio_chunk = self._decode_audio_event(data)
                if audio_chunk.data:
                    yield audio_chunk
            elif event_type == "FlushDone":
                flush_done = data
                break
            elif event_type in ("Cancelled", "Termination"):
                return
            elif event_type == "Error":
                raise self._provider_error(data)

        if flush_done is not None and self._expects_word_boundaries(flush_done):
            timestamps = await self._receive_word_boundaries(flush_done["flush_id"])
            if timestamps is not None:
                yield timestamps

    def _decode_audio_event(self, data: Dict[str, Any]) -> RasaAudioBytes:
        audio = data.get("audio")
        if not isinstance(audio, str):
            raise TTSError(f"{self.name()} TTS returned invalid audio data")
        return self.decode_base64_audio(audio)

    def _provider_error(self, data: Dict[str, Any]) -> TTSError:
        return TTSError(
            f"{self.name()} TTS error "
            f"{data.get('error_code', 'unknown')}: "
            f"{data.get('error', 'unknown error')}"
        )

    def _expects_word_boundaries(self, flush_done: Dict[str, Any]) -> bool:
        """Whether AssemblyAI will send word boundaries for a flushed request.

        A request with no audio gets none.
        """
        flush_id = flush_done.get("flush_id")
        return (
            self._word_boundaries_enabled
            and isinstance(flush_id, int)
            and not isinstance(flush_id, bool)
            and flush_done.get("audio_duration_ms") != 0
        )

    async def _receive_word_boundaries(
        self, flush_id: int
    ) -> Optional[TTSWordTimestamps]:
        """Wait briefly for the word boundaries of the request ``flush_id``.

        Word boundaries are best effort: AssemblyAI skips them, for example,
        for speech longer than about 32 seconds. The wait is short, so a
        missing frame only delays the end of the response.

        Raises:
            TTSError: If AssemblyAI reported an error, or closed the
                connection while we waited.
        """
        try:
            async with asyncio.timeout(WORD_BOUNDARIES_TIMEOUT_SECONDS):
                async for data in self.read_json_messages():
                    event_type = data.get("type")
                    if (
                        event_type == "WordBoundaries"
                        and data.get("flush_id") == flush_id
                    ):
                        return self._word_boundaries_to_timestamps(data)
                    if event_type == "Termination":
                        return None
                    if event_type == "Error":
                        raise self._provider_error(data)
        except TimeoutError:
            structlogger.debug(
                f"tts.{self.name()}.word_boundaries_missing", flush_id=flush_id
            )
        return None

    def _word_boundaries_to_timestamps(
        self, data: Dict[str, Any]
    ) -> Optional[TTSWordTimestamps]:
        """Convert a ``WordBoundaries`` frame, logging one that is malformed."""
        timestamps = self._parse_word_boundaries(data)
        if timestamps is None:
            structlogger.warning(f"tts.{self.name()}.invalid_timestamps")
        return timestamps

    @classmethod
    def _parse_word_boundaries(
        cls, data: Dict[str, Any]
    ) -> Optional[TTSWordTimestamps]:
        """Convert a ``WordBoundaries`` frame to timestamps on the response clock.

        AssemblyAI measures ``start`` and ``end`` in milliseconds on the session
        clock, across all requests. Subtracting ``audio_start_ms``, where this
        request's audio began, counts them from the response start.

        Returns:
            The timestamps, or None if the frame is malformed.
        """
        audio_start_ms = data.get("audio_start_ms")
        words = data.get("words")
        if (
            not isinstance(audio_start_ms, int)
            or isinstance(audio_start_ms, bool)
            or not isinstance(words, list)
        ):
            return None
        if not all(isinstance(entry, dict) for entry in words):
            return None
        return TTSWordTimestamps.parse(
            [entry.get("word") for entry in words],
            [
                cls._request_seconds(entry.get("start"), audio_start_ms)
                for entry in words
            ],
            [cls._request_seconds(entry.get("end"), audio_start_ms) for entry in words],
        )

    @staticmethod
    def _request_seconds(session_ms: object, audio_start_ms: int) -> object:
        """Move a session-clock time to seconds from the request's audio start.

        A value that is not a number is passed on unchanged, so that
        ``TTSWordTimestamps.parse`` rejects it.
        """
        if isinstance(session_ms, bool) or not isinstance(session_ms, (int, float)):
            return session_ms
        return (session_ms - audio_start_ms) / 1000

    @classmethod
    def _parse_message(cls, message: Any) -> Dict[str, Any]:
        try:
            data = json.loads(message) if isinstance(message, (str, bytes)) else message
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise TTSError(f"{cls.name()} TTS sent an invalid message") from error
        if not isinstance(data, dict):
            raise TTSError(f"{cls.name()} TTS sent a message that is not a JSON object")
        return data
