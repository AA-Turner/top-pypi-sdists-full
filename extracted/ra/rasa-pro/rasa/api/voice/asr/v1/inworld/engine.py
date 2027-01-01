"""Inworld WebSocket speech-to-text engine implementation."""

import json
from typing import Any, ClassVar, Dict, Mapping, Optional

import aiohttp
import structlog

from rasa.api.voice.asr.v1.base import WebSocketASREngine
from rasa.api.voice.asr.v1.config import ASRLanguageMapEntry
from rasa.api.voice.asr.v1.events import (
    ASREvent,
    NewTranscript,
    UserIsSpeaking,
)
from rasa.api.voice.asr.v1.inworld.config import InworldASRConfig
from rasa.api.voice.asr.v1.inworld.constants import AUDIO_ENCODING, DEFAULT_MODEL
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


class InworldASR(WebSocketASREngine[InworldASRConfig]):
    """Stream caller audio to Inworld and emit interim and final transcripts."""

    default_api_key_env_var = INWORLD_API_KEY_ENV_VAR
    config_class = InworldASRConfig
    default_model = DEFAULT_MODEL
    minimum_audio_chunk_duration_ms = 20
    # Audio is converted to 16-bit PCM before it is sent, whatever the format.
    audio_encodings: ClassVar[Mapping[AudioFormat, str]] = {
        MULAW_8KHZ: AUDIO_ENCODING,
        L16_16KHZ: AUDIO_ENCODING,
        L16_24KHZ: AUDIO_ENCODING,
        L16_48KHZ: AUDIO_ENCODING,
    }

    @classmethod
    def name(cls) -> str:
        """Return the name identifier for this ASR engine."""
        return "inworld"

    @staticmethod
    def get_default_config(rasa_language: str) -> InworldASRConfig:
        """Return the Inworld STT-1 model and language for a Rasa language."""
        return InworldASRConfig(
            language_map={
                rasa_language: ASRLanguageMapEntry(
                    language=rasa_language,
                    model=DEFAULT_MODEL,
                ),
            },
        )

    def get_websocket_url(self) -> str:
        """Return the configured Inworld streaming endpoint."""
        return self.config.endpoint

    def get_request_headers(self) -> Dict[str, str]:
        """Return the ``Basic`` authorization header."""
        return {"Authorization": f"Basic {self.get_api_key()}"}

    async def initialize_websocket(
        self, websocket: aiohttp.ClientWebSocketResponse
    ) -> None:
        """Configure a binary PCM transcription stream on the new connection."""
        await websocket.send_str(json.dumps(self._get_stream_config()))

    def rasa_audio_bytes_to_engine_bytes(self, chunk: RasaAudioBytes) -> bytes:
        """Convert audio chunks to the LINEAR16 encoding required for streaming."""
        return chunk.to_pcm16()

    def get_audio_done_message(self) -> Dict[str, Any]:
        """Return the ``closeStream`` message that finalizes pending audio."""
        return {"closeStream": {}}

    def engine_event_to_asr_event(self, event: Any) -> Optional[ASREvent]:
        """Translate one Inworld streaming response into a Rasa ASR event."""
        data = self.parse_json_message(event)
        if data is None:
            return None

        error = data.get("error")
        if isinstance(error, dict):
            structlogger.error(
                f"asr.{self.name()}.provider_error",
                error_code=error.get("code"),
                error_message=error.get("message"),
            )
            return None

        result = data.get("result")
        if not isinstance(result, dict):
            return None
        transcription = result.get("transcription")
        if not isinstance(transcription, dict):
            return None

        transcript = transcription.get("transcript")
        if not isinstance(transcript, str) or not transcript:
            return None
        if transcription.get("isFinal") is True:
            return NewTranscript(text=transcript)
        if transcription.get("isFinal") is False:
            return UserIsSpeaking(text=transcript)
        return None

    def _get_stream_config(self) -> Dict[str, Any]:
        transcribe_config: Dict[str, Any] = {
            "modelId": self.get_model(),
            "audioEncoding": self.get_audio_encoding(),
            "sampleRateHertz": self.audio_format.sample_rate,
            "numberOfChannels": self.audio_format.channels,
        }
        if self.current_language_config.engine_language_key:
            transcribe_config["language"] = (
                self.current_language_config.engine_language_key
            )
        return {"transcribeConfig": transcribe_config, "audioProtocol": "BINARY"}
