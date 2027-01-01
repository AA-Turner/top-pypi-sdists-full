"""AssemblyAI realtime speech-to-text engine."""

from typing import Any, ClassVar, Dict, Mapping, Optional
from urllib.parse import urlencode

from rasa.api.voice.asr.v1.assemblyai.config import AssemblyAIASRConfig
from rasa.api.voice.asr.v1.assemblyai.constants import (
    AUDIO_BATCH_DURATION_MS,
    DEFAULT_ENDPOINT,
    DEFAULT_MODEL,
    MIN_AUDIO_CHUNK_DURATION_MS,
)
from rasa.api.voice.asr.v1.base import (
    WebSocketASREngine,
)
from rasa.api.voice.asr.v1.config import ASRLanguageMapEntry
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
from rasa.shared.constants import ASSEMBLYAI_API_KEY_ENV_VAR


class AssemblyAIASR(WebSocketASREngine[AssemblyAIASRConfig]):
    """Transcribe streamed caller audio with AssemblyAI's v3 WebSocket API."""

    default_api_key_env_var = ASSEMBLYAI_API_KEY_ENV_VAR
    config_class = AssemblyAIASRConfig
    default_model = DEFAULT_MODEL
    minimum_audio_chunk_duration_ms = MIN_AUDIO_CHUNK_DURATION_MS
    audio_batch_duration_ms = AUDIO_BATCH_DURATION_MS
    keep_alive_message: ClassVar[Dict[str, Any]] = {"type": "KeepAlive"}
    audio_encodings: ClassVar[Mapping[AudioFormat, str]] = {
        MULAW_8KHZ: "pcm_mulaw",
        L16_16KHZ: "pcm_s16le",
        L16_24KHZ: "pcm_s16le",
        L16_48KHZ: "pcm_s16le",
    }

    @classmethod
    def name(cls) -> str:
        """Return the name identifier for this ASR engine."""
        return "assemblyai"

    @staticmethod
    def get_default_config(rasa_language: str) -> AssemblyAIASRConfig:
        """Return the multilingual Universal-3.6 Pro default configuration."""
        return AssemblyAIASRConfig(
            endpoint=DEFAULT_ENDPOINT,
            format_turns=True,
            language_map={
                rasa_language: ASRLanguageMapEntry(model=DEFAULT_MODEL),
            },
        )

    def get_websocket_url(self) -> str:
        """Return the realtime URL for the active model, language and format."""
        query_params: Dict[str, Any] = {
            "speech_model": self.get_model(),
            "encoding": self.get_audio_encoding(),
            "sample_rate": self.audio_format.sample_rate,
            "format_turns": str(self.config.format_turns).lower(),
        }
        if self.current_language_config.engine_language_key:
            query_params["language_code"] = (
                self.current_language_config.engine_language_key
            )
        return f"{self.config.endpoint}?{urlencode(query_params)}"

    def get_request_headers(self) -> Dict[str, str]:
        """Return the raw API key ``Authorization`` header AssemblyAI expects."""
        return {"Authorization": self.get_api_key()}

    def get_audio_done_message(self) -> Dict[str, Any]:
        """Return the ``Terminate`` message that ends the AssemblyAI session."""
        return {"type": "Terminate"}

    def engine_event_to_asr_event(self, event: Any) -> Optional[ASREvent]:
        """Translate an AssemblyAI server frame into a Rasa ASR event."""
        data = self.parse_json_message(event)
        if data is None:
            return None

        event_type = data.get("type")
        if event_type == "Begin":
            session_id = data.get("id")
            self.request_id = session_id if isinstance(session_id, str) else None
            return None

        if event_type != "Turn":
            return None

        transcript = data.get("transcript")
        if not isinstance(transcript, str) or not transcript:
            return None
        if data.get("end_of_turn") is True:
            return NewTranscript(text=transcript)
        return UserIsSpeaking(text=transcript)
