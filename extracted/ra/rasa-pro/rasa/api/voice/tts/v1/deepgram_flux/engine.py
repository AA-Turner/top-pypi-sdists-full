"""Streaming Deepgram Flux text-to-speech integration.

Protocol reference: https://developers.deepgram.com/reference/text-to-speech/speak-flux
"""

from __future__ import annotations

from typing import AsyncIterator, ClassVar, Dict, Mapping, Optional
from urllib.parse import urlencode

import aiohttp
import structlog
from aiohttp import ClientTimeout

from rasa.api.voice._deepgram_endpoint import deepgram_default_endpoint
from rasa.api.voice._deepgram_refusal import deepgram_refusal_message
from rasa.api.voice.tts.v1.base.websocket_engine import WebSocketTTSEngine
from rasa.api.voice.tts.v1.config import TTSLanguageMapEntry
from rasa.api.voice.tts.v1.deepgram_flux.config import DeepgramFluxTTSConfig
from rasa.api.voice.tts.v1.deepgram_flux.constants import (
    DEFAULT_ENDPOINT,
    DEFAULT_MODEL,
)
from rasa.api.voice.tts.v1.exceptions import TTSError
from rasa.api.voice.tts.v1.types import TTSStreamEvent
from rasa.api.voice.v1.audio import (
    L16_16KHZ,
    L16_24KHZ,
    L16_48KHZ,
    MULAW_8KHZ,
    AudioFormat,
)
from rasa.shared.constants import DEEPGRAM_API_KEY_ENV_VAR

logger = structlog.get_logger(__name__)

# Flux ends a turn with one of these, depending on how the turn ended.
TURN_END_MESSAGE_TYPES = {"SpeechMetadata", "SpeechInterrupted", "SessionMetadata"}


class DeepgramFluxTTS(WebSocketTTSEngine[DeepgramFluxTTSConfig]):
    """Turn-based, streaming-input TTS engine for Deepgram Flux."""

    default_api_key_env_var = DEEPGRAM_API_KEY_ENV_VAR
    config_class = DeepgramFluxTTSConfig
    reconnect_on_language_change = True
    default_model = DEFAULT_MODEL
    audio_encodings: ClassVar[Mapping[AudioFormat, str]] = {
        L16_16KHZ: "linear16",
        L16_24KHZ: "linear16",
        L16_48KHZ: "linear16",
        MULAW_8KHZ: "mulaw",
    }
    heartbeat = 30.0

    @classmethod
    def name(cls) -> str:
        """Return the name identifier for this TTS engine."""
        return "deepgram_flux"

    @staticmethod
    def get_default_config(rasa_language: str) -> DeepgramFluxTTSConfig:
        return DeepgramFluxTTSConfig(
            endpoint=deepgram_default_endpoint("/v2/speak", DEFAULT_ENDPOINT),
            language_map={
                rasa_language: TTSLanguageMapEntry(model=DEFAULT_MODEL),
            },
        )

    def get_websocket_url(self) -> str:
        """Build the Flux URL from the audio format and voice settings."""
        query_params: Dict[str, object] = {
            "model": self.get_model(),
            "encoding": self.get_audio_encoding(),
            "sample_rate": self.audio_format.sample_rate,
            "expressivity": self.config.expressivity,
            "mip_opt_out": str(self.config.mip_opt_out).lower(),
        }
        if self.config.speed is not None:
            query_params["speed"] = f"{self.config.speed:.2f}"
        if self.config.tag is not None:
            query_params["tag"] = self.config.tag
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

    def get_session_timeout(self) -> ClientTimeout:
        """Bound only the TCP connect, so a long turn is never cut off."""
        return ClientTimeout(total=None, sock_connect=float(self.config.timeout))

    async def send_text_chunk(self, text: str) -> None:
        """Send text to Flux; the audio arrives through the reply reader."""
        await self.send_messages({"type": "Speak", "text": text})

    async def signal_text_done(self) -> None:
        """Ask Flux to synthesize any buffered text and end the turn."""
        await self.send_messages({"type": "Flush"})

    async def signal_interrupt(self) -> None:
        """Request interruption of the active Flux turn."""
        await self.send_messages({"type": "Interrupt"})
        logger.debug(f"tts.{self.name()}.interrupt")

    async def stream_audio_events(self) -> AsyncIterator[TTSStreamEvent]:
        """Yield audio until Flux reports the end of the turn."""
        async for message in self.read_messages():
            if isinstance(message, bytes):
                yield self.engine_bytes_to_rasa_audio_bytes(message)
                continue

            message_type = message.get("type")
            if message_type in TURN_END_MESSAGE_TYPES:
                logger.debug(
                    f"tts.{self.name()}.stream_ended",
                    message_type=message_type,
                )
                return
            if message_type == "Error":
                code = message.get("code", "unknown")
                description = message.get("description", "Unknown error")
                raise TTSError(f"{self.name()} TTS error {code}: {description}")
            if message_type in {"Warning", "ConfigureFailure"}:
                logger.warning(
                    f"tts.{self.name()}.provider_warning",
                    message_type=message_type,
                    code=message.get("code"),
                    description=message.get("description"),
                )
                if message.get("code") == "NO_AUDIO_GENERATED":
                    return
