"""Deepgram TTS engine implementation.

Docs: https://developers.deepgram.com/reference/text-to-speech/speak-streaming
Media Input Settings: https://developers.deepgram.com/docs/tts-media-output-settings#audio-format-combinations
"""

from typing import AsyncIterator, ClassVar, Dict, Mapping, Optional
from urllib.parse import urlencode

import aiohttp
import structlog

from rasa.api.voice._deepgram_endpoint import deepgram_default_endpoint
from rasa.api.voice._deepgram_refusal import deepgram_refusal_message
from rasa.api.voice.tts.v1.base.websocket_engine import WebSocketTTSEngine
from rasa.api.voice.tts.v1.config import TTSLanguageMapEntry
from rasa.api.voice.tts.v1.deepgram.config import DeepgramTTSConfig
from rasa.api.voice.tts.v1.deepgram.constants import DEFAULT_ENDPOINT, DEFAULT_MODEL
from rasa.api.voice.tts.v1.types import TTSStreamEvent
from rasa.api.voice.v1.audio import (
    L16_16KHZ,
    L16_24KHZ,
    L16_48KHZ,
    MULAW_8KHZ,
    AudioFormat,
)
from rasa.shared.constants import DEEPGRAM_API_KEY_ENV_VAR

structlogger = structlog.get_logger()


class DeepgramTTS(WebSocketTTSEngine[DeepgramTTSConfig]):
    default_api_key_env_var = DEEPGRAM_API_KEY_ENV_VAR
    config_class = DeepgramTTSConfig
    reconnect_on_language_change = True
    default_model = DEFAULT_MODEL
    audio_encodings: ClassVar[Mapping[AudioFormat, str]] = {
        L16_16KHZ: "linear16",
        L16_24KHZ: "linear16",
        L16_48KHZ: "linear16",
        MULAW_8KHZ: "mulaw",
    }

    @classmethod
    def name(cls) -> str:
        """Return the name identifier for this TTS engine."""
        return "deepgram"

    @staticmethod
    def get_default_config(rasa_language: str) -> DeepgramTTSConfig:
        return DeepgramTTSConfig(
            endpoint=deepgram_default_endpoint("/v1/speak", DEFAULT_ENDPOINT),
            timeout=30,
            language_map={
                rasa_language: TTSLanguageMapEntry(
                    model=DEFAULT_MODEL,
                ),
            },
        )

    def get_websocket_url(self) -> str:
        """Build WebSocket URL with query parameters."""
        query_params = {
            "model": self.get_model(),
            "encoding": self.get_audio_encoding(),
            "sample_rate": self.audio_format.sample_rate,
        }
        return f"{self.config.endpoint}?{urlencode(query_params)}"

    def get_request_headers(self) -> Dict[str, str]:
        """Return the Deepgram authorization header."""
        return {
            "Authorization": f"Token {self.get_api_key()}",
        }

    def _refused_connection_message(
        self, error: aiohttp.WSServerHandshakeError
    ) -> Optional[str]:
        """Report Deepgram's own reason for refusing the connection."""
        return deepgram_refusal_message(f"{self.name()} TTS", self.get_model(), error)

    async def send_text_chunk(self, text: str) -> None:
        """Send text to Deepgram; the audio arrives through the reply reader."""
        await self.send_messages({"type": "Speak", "text": text})

    async def signal_text_done(self) -> None:
        """Ask Deepgram to synthesize any buffered text and finish the reply."""
        await self.send_messages({"type": "Flush"})

    async def signal_interrupt(self) -> None:
        """Clear the TTS engine buffer."""
        await self.send_messages({"type": "Clear"})
        structlogger.debug(f"tts.{self.name()}.interrupt")

    async def stream_audio_events(self) -> AsyncIterator[TTSStreamEvent]:
        """Yield audio until Deepgram reports the reply flushed or cleared."""
        async for message in self.read_messages():
            if isinstance(message, bytes):
                yield self.engine_bytes_to_rasa_audio_bytes(message)
            elif message.get("type") in ("Flushed", "Cleared", "Close"):
                structlogger.debug(
                    f"tts.{self.name()}.stream_ended", message_type=message["type"]
                )
                return
