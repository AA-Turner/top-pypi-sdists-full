"""Cartesia TTS engine implementation.

Docs: https://docs.cartesia.ai/api-reference/tts/websocket
Audio Format: https://docs.cartesia.ai/build-with-cartesia/capability-guides/choosing-tts-parameters#reference
"""

from typing import Any, AsyncIterator, ClassVar, Dict, Mapping, Optional

import structlog

from rasa.api.voice.tts.v1.base.websocket_engine import WebSocketTTSEngine
from rasa.api.voice.tts.v1.cartesia.config import CartesiaTTSConfig
from rasa.api.voice.tts.v1.cartesia.constants import (
    DEFAULT_API_VERSION,
    DEFAULT_ENDPOINT,
    DEFAULT_LANGUAGE,
    DEFAULT_MODEL,
    DEFAULT_VOICE,
)
from rasa.api.voice.tts.v1.config import TTSLanguageMapEntry
from rasa.api.voice.tts.v1.exceptions import TTSConfigError, TTSError
from rasa.api.voice.tts.v1.types import TTSStreamEvent, TTSWordTimestamps
from rasa.api.voice.v1.audio import (
    L16_16KHZ,
    L16_24KHZ,
    L16_48KHZ,
    MULAW_8KHZ,
    AudioFormat,
)
from rasa.shared.constants import CARTESIA_API_KEY_ENV_VAR

structlogger = structlog.get_logger()


class CartesiaTTS(WebSocketTTSEngine[CartesiaTTSConfig]):
    default_api_key_env_var = CARTESIA_API_KEY_ENV_VAR
    config_class = CartesiaTTSConfig
    reconnect_on_language_change = False
    audio_encodings: ClassVar[Mapping[AudioFormat, str]] = {
        L16_16KHZ: "pcm_s16le",
        L16_24KHZ: "pcm_s16le",
        L16_48KHZ: "pcm_s16le",
        MULAW_8KHZ: "pcm_mulaw",
    }

    @classmethod
    def name(cls) -> str:
        """Return the name identifier for this TTS engine."""
        return "cartesia"

    @staticmethod
    def get_default_config(rasa_language: str) -> CartesiaTTSConfig:
        return CartesiaTTSConfig(
            timeout=30,
            model_id=DEFAULT_MODEL,
            version=DEFAULT_API_VERSION,
            endpoint=DEFAULT_ENDPOINT,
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
        """Return the configured Cartesia websocket endpoint."""
        if not self.config.endpoint:
            raise TTSConfigError(f"{self.name()} TTS has no endpoint configured")
        return self.config.endpoint

    def get_request_headers(self) -> Dict[str, str]:
        """Get headers for WebSocket connection."""
        return {
            "Cartesia-Version": str(self.config.version),
            "X-API-Key": self.get_api_key(),
        }

    async def send_text_chunk(self, text: str) -> None:
        """Send text to Cartesia; the audio arrives through the reply reader."""
        await self._send_tts_request(text, flush=False, cancel=False)

    async def signal_text_done(self) -> None:
        """Tell Cartesia that all text has been sent and to finish processing."""
        await self._send_tts_request("", flush=True, cancel=False)

    async def signal_interrupt(self) -> None:
        """Cancel the text Cartesia has not synthesized yet."""
        await self._send_tts_request("", flush=False, cancel=True)
        structlogger.debug(f"tts.{self.name()}.interrupt")

    async def stream_audio_events(self) -> AsyncIterator[TTSStreamEvent]:
        """Yield audio and word timestamps until Cartesia reports ``done``.

        Raises:
            TTSError: If Cartesia reports an error, or the connection closes
                before the response finished.
        """
        async for data in self.read_json_messages():
            message_context_id = data.get("context_id")
            if (
                message_context_id is not None
                and message_context_id != self.get_active_response_id()
            ):
                continue

            msg_type = data.get("type")
            if msg_type == "chunk":
                base64_audio = data.get("data")
                if base64_audio:
                    yield self.decode_base64_audio(base64_audio)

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
                if timestamps is None:
                    structlogger.warning(f"tts.{self.name()}.invalid_timestamps")
                    continue
                yield timestamps

            elif msg_type == "done":
                structlogger.debug(
                    f"tts.{self.name()}.stream_ended", message_type=msg_type
                )
                return

            elif msg_type == "error":
                raise TTSError(self._provider_error_message(data))

    def _provider_error_message(self, data: Mapping[str, Any]) -> str:
        """Return the error message for an error Cartesia sent mid-stream.

        Cartesia puts its reason in ``message`` (with a short ``title``) and a
        code in ``error_code``. ``error`` is read as a fallback.
        """
        reason = (
            data.get("message") or data.get("title") or data.get("error")
        ) or "Unknown error"
        error_code = data.get("error_code")
        if error_code:
            return f"{self.name()} TTS error {error_code}: {reason}"
        return f"{self.name()} TTS error: {reason}"

    async def _send_tts_request(self, text: str, flush: bool, cancel: bool) -> None:
        """Send TTS request to Cartesia via WebSocket."""
        message: Dict[str, object] = {
            "model_id": self.get_model(),
            "voice": {
                "mode": "id",
                "id": self.current_language_config.voice,
            },
            "language": self.current_language_config.engine_language_key,
            "output_format": {
                "container": "raw",
                "encoding": self.get_audio_encoding(),
                "sample_rate": self.audio_format.sample_rate,
            },
            "context_id": self.get_active_response_id(),
        }

        if flush:
            message["flush"] = True
        elif cancel:
            message["cancel"] = True
        else:
            message["transcript"] = text
            message["continue"] = True
            message["add_timestamps"] = True

        await self.send_messages(message)
