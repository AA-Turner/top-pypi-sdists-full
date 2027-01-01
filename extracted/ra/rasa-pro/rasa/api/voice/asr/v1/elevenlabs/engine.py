"""ElevenLabs Scribe v2 Realtime ASR engine implementation."""

import base64
import json
from typing import Any, ClassVar, Dict, Mapping, Optional
from urllib.parse import urlencode

from rasa.api.voice.asr.v1.base import WebSocketASREngine
from rasa.api.voice.asr.v1.config import ASRLanguageMapEntry
from rasa.api.voice.asr.v1.elevenlabs.config import ElevenLabsASRConfig
from rasa.api.voice.asr.v1.elevenlabs.constants import DEFAULT_MODEL
from rasa.api.voice.asr.v1.events import (
    ASREvent,
    NewTranscript,
    UserIsSpeaking,
)
from rasa.api.voice.v1.audio import (
    L16_16KHZ,
    L16_24KHZ,
    L16_48KHZ,
    MULAW_8KHZ,
    AudioFormat,
)
from rasa.shared.constants import ELEVENLABS_API_KEY_ENV_VAR


class ElevenLabsASR(WebSocketASREngine[ElevenLabsASRConfig]):
    """Transcribe streamed caller audio with ElevenLabs Scribe v2 Realtime."""

    default_api_key_env_var = ELEVENLABS_API_KEY_ENV_VAR
    config_class = ElevenLabsASRConfig
    default_model = DEFAULT_MODEL
    minimum_audio_chunk_duration_ms = 100
    audio_encodings: ClassVar[Mapping[AudioFormat, str]] = {
        MULAW_8KHZ: "ulaw_8000",
        L16_16KHZ: "pcm_16000",
        L16_24KHZ: "pcm_24000",
        L16_48KHZ: "pcm_48000",
    }

    @classmethod
    def name(cls) -> str:
        """Return the name identifier for this ASR engine."""
        return "elevenlabs"

    @staticmethod
    def get_default_config(rasa_language: str) -> ElevenLabsASRConfig:
        """Return the default Scribe v2 Realtime config for a language."""
        return ElevenLabsASRConfig(
            language_map={
                rasa_language: ASRLanguageMapEntry(
                    language=rasa_language,
                    model=DEFAULT_MODEL,
                ),
            },
        )

    def get_websocket_url(self) -> str:
        """Return the realtime URL for the active model, language and format."""
        query_params: Dict[str, Any] = {
            "model_id": self.get_model(),
            "audio_format": self.get_audio_encoding(),
            "commit_strategy": self.config.commit_strategy,
            "include_timestamps": str(self.config.include_timestamps).lower(),
            "include_language_detection": str(
                self.config.include_language_detection
            ).lower(),
        }
        if (
            self.current_language_config.engine_language_key
            and not self.config.include_language_detection
        ):
            query_params["language_code"] = (
                self.current_language_config.engine_language_key
            )
        return f"{self.config.endpoint}?{urlencode(query_params)}"

    def get_request_headers(self) -> Dict[str, str]:
        """Return the ``xi-api-key`` header."""
        return {"xi-api-key": self.get_api_key()}

    def encode_audio_message(self, engine_bytes: bytes) -> str:
        """Encode audio bytes as an ElevenLabs streaming message."""
        message = {
            "message_type": "input_audio_chunk",
            "audio_base_64": base64.b64encode(engine_bytes).decode("ascii"),
            "sample_rate": self.audio_format.sample_rate,
        }
        return json.dumps(message)

    def get_audio_done_message(self) -> Optional[Dict[str, Any]]:
        """Return a ``commit`` in manual commit mode; VAD mode commits by itself."""
        if self.config.commit_strategy == "manual":
            return {"message_type": "commit"}
        return None

    def engine_event_to_asr_event(self, event: Any) -> Optional[ASREvent]:
        """Translate one ElevenLabs websocket message into an ASR event."""
        data = self.parse_json_message(event)
        if data is None:
            return None

        message_type = data.get("message_type")
        text = data.get("text")
        if not isinstance(text, str) or not text:
            return None
        if message_type == "partial_transcript":
            return UserIsSpeaking(text=text)
        if message_type in (
            "committed_transcript",
            "committed_transcript_with_timestamps",
        ):
            return NewTranscript(text=text)
        return None
