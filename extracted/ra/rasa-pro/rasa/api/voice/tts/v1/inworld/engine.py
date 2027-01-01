"""Inworld WebSocket text-to-speech engine."""

from typing import Any, AsyncIterator, ClassVar, Dict, List, Mapping, Optional

import aiohttp
import structlog

from rasa.api.voice.tts.v1.base.websocket_engine import WebSocketTTSEngine
from rasa.api.voice.tts.v1.config import TTSLanguageMapEntry
from rasa.api.voice.tts.v1.exceptions import TTSError
from rasa.api.voice.tts.v1.inworld.config import InworldTTSConfig
from rasa.api.voice.tts.v1.inworld.constants import (
    DEFAULT_AUTO_MODE,
    DEFAULT_AUTO_MODE_STRATEGY,
    DEFAULT_ENDPOINT,
    DEFAULT_MODEL,
    DEFAULT_VOICE,
    MAX_TEXT_UNITS,
)
from rasa.api.voice.tts.v1.types import TTSStreamEvent
from rasa.api.voice.v1.audio import (
    L16_16KHZ,
    L16_24KHZ,
    L16_48KHZ,
    MULAW_8KHZ,
    AudioFormat,
    RasaAudioBytes,
)
from rasa.shared.constants import INWORLD_API_KEY_ENV_VAR

structlogger = structlog.get_logger()


class InworldTTS(WebSocketTTSEngine[InworldTTSConfig]):
    """Stream text to Inworld and return audio in the configured Rasa format."""

    default_api_key_env_var = INWORLD_API_KEY_ENV_VAR
    config_class = InworldTTSConfig
    reconnect_on_language_change = False
    audio_encodings: ClassVar[Mapping[AudioFormat, str]] = {
        L16_16KHZ: "PCM",
        L16_24KHZ: "PCM",
        L16_48KHZ: "PCM",
        MULAW_8KHZ: "MULAW",
    }

    @classmethod
    def name(cls) -> str:
        """Return the name identifier for this TTS engine."""
        return "inworld"

    def __init__(
        self,
        rasa_language: str,
        format: AudioFormat,
        config: Optional[InworldTTSConfig] = None,
        additional_languages: Optional[List[str]] = None,
    ) -> None:
        """Initialize the provider connection state and selected Rasa language."""
        super().__init__(rasa_language, format, config, additional_languages)
        self._context_id: Optional[str] = None
        self._closing_context_id: Optional[str] = None

    @staticmethod
    def get_default_config(rasa_language: str) -> InworldTTSConfig:
        """Return the default Inworld model and voice for a language."""
        return InworldTTSConfig(
            timeout=30,
            model_id=DEFAULT_MODEL,
            endpoint=DEFAULT_ENDPOINT,
            auto_mode=DEFAULT_AUTO_MODE,
            auto_mode_strategy=DEFAULT_AUTO_MODE_STRATEGY,
            language_map={
                rasa_language: TTSLanguageMapEntry(
                    voice=DEFAULT_VOICE,
                ),
            },
        )

    def get_model(self) -> Optional[str]:
        """Return the language map's model, or the configured ``model_id``."""
        return self.current_language_config.model or self.config.model_id

    def get_websocket_url(self) -> str:
        """Return the configured Inworld websocket endpoint."""
        return self.config.endpoint

    def get_request_headers(self) -> Dict[str, str]:
        """Build authentication headers for server-side Inworld requests."""
        return {
            "Authorization": f"Basic {self.get_api_key()}",
        }

    async def initialize_websocket(
        self, websocket: aiohttp.ClientWebSocketResponse
    ) -> None:
        """Forget the contexts of the previous socket; a new socket has none."""
        self._context_id = None
        self._closing_context_id = None

    async def send_text_chunk(self, text: str) -> None:
        """Send text fragments to the active Inworld synthesis context."""
        context_id = self.get_active_response_id()
        async with self.sending() as send:
            await send(
                *self._create_context_messages(context_id),
                *(
                    {"context_id": context_id, "send_text": {"text": text_part}}
                    for text_part in _split_text(text)
                ),
            )

    async def signal_text_done(self) -> None:
        """Close the context to synthesize any remaining buffered text."""
        await self._close_context()

    async def signal_interrupt(self) -> None:
        """Close the active context and let the reader drain discarded audio."""
        await self._close_context()

    async def stream_audio_events(self) -> AsyncIterator[TTSStreamEvent]:
        """Read audio until Inworld acknowledges that the context has closed."""
        response_context_id = self.get_active_response_id()
        async for data in self.read_json_messages():
            if data.get("error") is not None:
                raise TTSError(f"{self.name()} TTS returned an error")
            if data.get("done"):
                self._forget_context(response_context_id)
                return
            result = data.get("result")
            if not isinstance(result, dict):
                continue
            message_context_id = result.get("contextId", result.get("context_id"))
            if (
                message_context_id is not None
                and message_context_id != response_context_id
            ):
                continue
            self._raise_for_provider_status(result.get("status"))
            audio = self._decode_audio(result)
            if audio is not None:
                yield audio
            if "contextClosed" in result:
                context_closed = result.get("contextClosed")
                if isinstance(context_closed, dict):
                    self._raise_for_provider_status(context_closed.get("status"))
                self._forget_context(response_context_id)
                return

    def _create_context_payload(self) -> Dict[str, object]:
        """Build settings for one independent Inworld synthesis context."""
        voice_id = self.current_language_config.voice
        if not voice_id:
            raise TTSError(
                f"{self.name()} TTS has no voice for language "
                f"'{self.current_language_config.rasa_language_key}'; add 'voice' "
                "to its language_map entry"
            )

        payload: Dict[str, object] = {
            "voice_id": voice_id,
            "model_id": self.get_model(),
            "audio_config": {
                "audio_encoding": self.get_audio_encoding(),
                "sample_rate_hertz": self.audio_format.sample_rate,
            },
            "autoMode": self.config.auto_mode,
        }
        if self.config.auto_mode:
            payload["autoModeStrategy"] = self.config.auto_mode_strategy
        if self.current_language_config.engine_language_key:
            payload["language"] = self.current_language_config.engine_language_key
        return payload

    def _create_context_messages(self, context_id: str) -> List[Dict[str, Any]]:
        """Return the message that creates the reply's context, unless sent already."""
        if self._context_id == context_id:
            return []
        self._context_id = context_id
        return [{"context_id": context_id, "create": self._create_context_payload()}]

    async def _close_context(self) -> None:
        """Ask Inworld to finish the reply's context, once per reply."""
        context_id = self.get_active_response_id()
        async with self.sending() as send:
            if self._closing_context_id == context_id:
                return
            await send(
                *self._create_context_messages(context_id),
                {"context_id": context_id, "close_context": {}},
            )
            self._closing_context_id = context_id

    def _forget_context(self, context_id: str) -> None:
        """Forget the reply's context once Inworld reports it closed."""
        if self._context_id == context_id:
            self._context_id = None
            self._closing_context_id = None

    def _decode_audio(self, result: Dict[str, object]) -> Optional[RasaAudioBytes]:
        """Decode audio data when a result contains an audio chunk."""
        audio_chunk = result.get("audioChunk")
        if not isinstance(audio_chunk, dict):
            return None
        self._raise_for_provider_status(audio_chunk.get("status"))
        audio_content = audio_chunk.get("audioContent")
        if not isinstance(audio_content, str) or not audio_content:
            return None
        audio = self.decode_base64_audio(audio_content)
        return audio if audio.data else None

    @classmethod
    def _raise_for_provider_status(cls, status: object) -> None:
        """Turn a non-success provider status into a sanitized TTS error."""
        if not isinstance(status, dict):
            return
        code = status.get("code")
        if isinstance(code, int) and code != 0:
            raise TTSError(f"{cls.name()} TTS error {code}")


def _split_text(text: str) -> List[str]:
    """Split text without exceeding Inworld's UTF-16 message limit."""
    parts: List[str] = []
    current_part: List[str] = []
    current_units = 0

    for character in text:
        character_units = len(character.encode("utf-16-le")) // 2
        if current_units + character_units > MAX_TEXT_UNITS:
            parts.append("".join(current_part))
            current_part = []
            current_units = 0
        current_part.append(character)
        current_units += character_units

    if current_part:
        parts.append("".join(current_part))
    return parts
