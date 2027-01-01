"""Deepgram Flux ASR engine using the ``/v2/listen`` API."""

from typing import Any, ClassVar, Dict, Mapping, Optional
from urllib.parse import urlencode

import structlog

from rasa.api.voice._deepgram_endpoint import (
    deepgram_default_endpoint,
    deepgram_listen_url,
)
from rasa.api.voice.asr.v1.base import WebSocketASREngine
from rasa.api.voice.asr.v1.config import ASRLanguageMapEntry
from rasa.api.voice.asr.v1.deepgram.constants import (
    AUDIO_ENCODINGS,
    DEEPGRAM_REQUEST_ID_HEADER,
)
from rasa.api.voice.asr.v1.deepgram_flux.config import DeepgramFluxASRConfig
from rasa.api.voice.asr.v1.deepgram_flux.constants import (
    DEEPGRAM_API_V2,
    DEFAULT_ENDPOINT,
    DEFAULT_MODEL,
)
from rasa.api.voice.asr.v1.events import (
    ASREvent,
    NewTranscript,
    UserIsSpeaking,
)
from rasa.api.voice.v1.audio import AudioFormat
from rasa.shared.constants import DEEPGRAM_API_KEY_ENV_VAR

structlogger = structlog.get_logger()


class DeepgramFluxASR(WebSocketASREngine[DeepgramFluxASRConfig]):
    """Deepgram Flux ASR engine using turn-based transcripts."""

    default_api_key_env_var = DEEPGRAM_API_KEY_ENV_VAR
    config_class = DeepgramFluxASRConfig
    default_model = DEFAULT_MODEL
    audio_encodings: ClassVar[Mapping[AudioFormat, str]] = AUDIO_ENCODINGS
    request_id_header = DEEPGRAM_REQUEST_ID_HEADER

    @classmethod
    def name(cls) -> str:
        return "deepgram_flux"

    @staticmethod
    def get_default_config(rasa_language: str) -> DeepgramFluxASRConfig:
        """Return the default Flux configuration."""
        return DeepgramFluxASRConfig(
            endpoint=deepgram_default_endpoint("/v2/listen", DEFAULT_ENDPOINT),
            language_map={
                rasa_language: ASRLanguageMapEntry(
                    model=DEFAULT_MODEL,
                ),
            },
        )

    def get_websocket_url(self) -> str:
        """Return the ``/v2/listen`` URL with the active model and language hint."""
        endpoint = deepgram_listen_url(
            self.config.endpoint or DEFAULT_ENDPOINT, DEEPGRAM_API_V2
        )
        return f"{endpoint}?{self._get_query_params()}"

    def get_request_headers(self) -> Dict[str, str]:
        """Return the ``Token`` authorization header."""
        return {"Authorization": f"Token {self.get_api_key()}"}

    def get_audio_done_message(self) -> Dict[str, Any]:
        """Return Deepgram's ``CloseStream`` message."""
        return {"type": "CloseStream"}

    def engine_event_to_asr_event(self, event: Any) -> Optional[ASREvent]:
        """Translate a v2 websocket message into a Rasa ASR event."""
        data = self.parse_json_message(event)
        if data is None:
            return None
        data_type = data.get("type")

        if data_type == "Error":
            structlogger.error(
                f"asr.{self.name()}.provider_error",
                error_code=data.get("code"),
                error_message=data.get("message"),
            )
            return None

        if data_type != "TurnInfo":
            return None

        event_type = data.get("event")
        transcript = data.get("transcript", "")

        if event_type == "StartOfTurn":
            return None

        if event_type == "Update":
            if not transcript:
                return None
            return UserIsSpeaking(text=transcript)

        if event_type == "EndOfTurn":
            return NewTranscript(text=transcript)

        return None

    def _get_query_params(self) -> str:
        params: Dict[str, Any] = {
            "encoding": self.get_audio_encoding(),
            "sample_rate": self.audio_format.sample_rate,
            "model": self.get_model(),
        }
        if self.current_language_config.engine_language_key:
            params["language_hint"] = self.current_language_config.engine_language_key
        if self.config.eot_threshold is not None:
            params["eot_threshold"] = self.config.eot_threshold
        if self.config.eot_timeout_ms is not None:
            params["eot_timeout_ms"] = self.config.eot_timeout_ms
        return urlencode(params)
