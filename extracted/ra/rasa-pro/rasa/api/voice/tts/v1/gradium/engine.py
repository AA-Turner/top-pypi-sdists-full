"""Gradium TTS engine."""

import asyncio
from typing import Any, AsyncIterator, ClassVar, Dict, List, Mapping, Optional
from uuid import uuid4

import structlog

from rasa.api.voice.tts.v1.base.websocket_engine import WebSocketTTSEngine
from rasa.api.voice.tts.v1.config import (
    StreamingConfig,
    TTSLanguageMapEntry,
)
from rasa.api.voice.tts.v1.exceptions import TTSError
from rasa.api.voice.tts.v1.gradium.config import GradiumTTSConfig
from rasa.api.voice.tts.v1.gradium.constants import DEFAULT_VOICE
from rasa.api.voice.tts.v1.types import TTSStreamEvent, TTSWordTimestamps
from rasa.api.voice.v1.audio import (
    L16_16KHZ,
    L16_24KHZ,
    L16_48KHZ,
    MULAW_8KHZ,
    AudioFormat,
)
from rasa.shared.constants import GRADIUM_API_KEY_ENV_VAR

logger = structlog.get_logger(__name__)


class GradiumTTS(WebSocketTTSEngine[GradiumTTSConfig]):
    """Stream response text to Gradium and yield synthesized audio.

    One socket serves the replies one after another (``close_ws_on_eos`` is
    off). A barge-in closes it, because the API has no message to cancel a
    request; the next reply opens a new one.
    """

    default_api_key_env_var = GRADIUM_API_KEY_ENV_VAR
    config_class = GradiumTTSConfig
    reconnect_on_language_change = False
    audio_encodings: ClassVar[Mapping[AudioFormat, str]] = {
        L16_16KHZ: "pcm_16000",
        L16_24KHZ: "pcm_24000",
        L16_48KHZ: "pcm",
        MULAW_8KHZ: "ulaw_8000",
    }

    @classmethod
    def name(cls) -> str:
        """Return the configuration name for this engine."""
        return "gradium"

    def __init__(
        self,
        rasa_language: str,
        format: AudioFormat,
        config: Optional[GradiumTTSConfig] = None,
        additional_languages: Optional[List[str]] = None,
    ) -> None:
        super().__init__(rasa_language, format, config, additional_languages)
        self.client_req_id: Optional[str] = None

    @staticmethod
    def get_default_config(rasa_language: str) -> GradiumTTSConfig:
        """Return default settings for the requested Rasa language."""
        return GradiumTTSConfig(
            language_map={
                rasa_language: TTSLanguageMapEntry(voice=DEFAULT_VOICE),
            }
        )

    def get_model(self) -> Optional[str]:
        """Return the language map's model, or the configured ``model_name``."""
        return self.current_language_config.model or self.config.model_name

    def get_websocket_url(self) -> str:
        """Return the configured Gradium TTS websocket endpoint."""
        return self.config.endpoint

    def get_request_headers(self) -> Dict[str, str]:
        """Return the Gradium API key header."""
        return {"x-api-key": self.get_api_key()}

    async def ensure_connected(self) -> None:
        """Reopen the socket a barge-in closed; otherwise check it as usual."""
        if self._closed_by_us:
            await self.connect()
        else:
            await super().ensure_connected()

    async def prepare_response(
        self, streaming_config: Optional[StreamingConfig] = None
    ) -> None:
        """Start a sequential Gradium request and wait for setup confirmation."""
        if self.ws is None:
            raise TTSError(f"{self.name()} TTS websocket is not connected")

        voice_id = self.current_language_config.voice
        if not voice_id:
            raise TTSError(
                f"{self.name()} TTS has no voice for language "
                f"'{self.current_language_config.rasa_language_key}'; add 'voice' "
                "to its language_map entry"
            )

        self.client_req_id = uuid4().hex
        setup: Dict[str, Any] = {
            "type": "setup",
            "model_name": self.get_model(),
            "voice_id": voice_id,
            "output_format": self.get_audio_encoding(),
            "close_ws_on_eos": False,
            "client_req_id": self.client_req_id,
        }
        if self.config.pronunciation_id:
            setup["pronunciation_id"] = self.config.pronunciation_id
        if self.config.json_config:
            setup["json_config"] = self.config.json_config

        # Only the send holds the lock. Waiting for Gradium's "ready" can take up
        # to the timeout, and a barge-in needs the lock to close the socket.
        async with self.sending() as send:
            websocket = self.ws
            await send(setup)
        try:
            response = await websocket.receive_json(timeout=float(self.config.timeout))
        except asyncio.TimeoutError as error:
            raise TTSError(f"{self.name()} TTS setup timed out") from error
        if response.get("type") == "error":
            raise TTSError(
                f"{self.name()} TTS setup failed: "
                f"{response.get('message', 'unknown error')}"
            )
        if response.get("type") != "ready":
            raise TTSError(f"{self.name()} TTS did not confirm setup")

    async def send_text_chunk(self, text: str) -> None:
        """Send a text chunk for the active synthesis request."""
        if not self.client_req_id:
            raise TTSError(f"{self.name()} TTS response is not ready")
        await self.send_messages(
            {"type": "text", "text": text, "client_req_id": self.client_req_id}
        )

    async def signal_text_done(self) -> None:
        """End the active text stream and flush synthesized audio."""
        if not self.client_req_id:
            raise TTSError(f"{self.name()} TTS response is not ready")
        await self.send_messages(
            {"type": "end_of_stream", "client_req_id": self.client_req_id}
        )

    async def signal_interrupt(self) -> None:
        """Close the active session so interrupted audio cannot continue."""
        async with self.get_engine_lock():
            await self.close_connection()

    async def stream_audio_events(self) -> AsyncIterator[TTSStreamEvent]:
        """Read audio and timestamp messages until the active request finishes."""
        if not self.client_req_id:
            raise TTSError(f"{self.name()} TTS response is not ready")
        client_req_id = self.client_req_id
        async for data in self.read_json_messages():
            message_req_id = data.get("client_req_id")
            if message_req_id not in (None, client_req_id):
                continue
            message_type = data.get("type")
            if message_type == "audio":
                audio = data.get("audio")
                if isinstance(audio, str):
                    yield self.decode_base64_audio(audio)
            elif message_type == "text":
                timestamps = TTSWordTimestamps.parse(
                    [data.get("text")],
                    [data.get("start_s")],
                    [data.get("stop_s")],
                )
                if timestamps is None:
                    logger.warning(f"tts.{self.name()}.invalid_timestamps")
                    continue
                yield timestamps
            elif message_type == "end_of_stream":
                return
            elif message_type == "error":
                raise TTSError(
                    f"{self.name()} TTS error: {data.get('message', 'unknown error')}"
                )

    @property
    def _closed_by_us(self) -> bool:
        """Whether this engine closed the socket; ``close_connection`` clears ``ws``."""
        return self.ws is None
