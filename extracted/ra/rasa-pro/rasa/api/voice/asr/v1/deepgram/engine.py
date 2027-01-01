"""Deepgram Nova ASR engine."""

from typing import Any, ClassVar, Dict, List, Mapping, Optional
from urllib.parse import urlencode

from rasa.api.voice._deepgram_endpoint import (
    deepgram_default_endpoint,
    deepgram_listen_url,
)
from rasa.api.voice.asr.v1.base import WebSocketASREngine
from rasa.api.voice.asr.v1.config import ASRLanguageMapEntry
from rasa.api.voice.asr.v1.deepgram.config import DeepgramASRConfig
from rasa.api.voice.asr.v1.deepgram.constants import (
    AUDIO_ENCODINGS,
    DEEPGRAM_API_V1,
    DEEPGRAM_REQUEST_ID_HEADER,
    DEFAULT_ENDPOINT,
    DEFAULT_ENDPOINTING,
    DEFAULT_NOVA_MODEL,
    DEFAULT_SMART_FORMAT,
    DEFAULT_UTTERANCE_END_MS,
)
from rasa.api.voice.asr.v1.events import (
    ASREvent,
    NewTranscript,
    UserIsSpeaking,
)
from rasa.api.voice.v1.audio import AudioFormat
from rasa.shared.constants import DEEPGRAM_API_KEY_ENV_VAR


def _extract_transcript(data: Dict[str, Any]) -> Optional[str]:
    """Return the first transcript from a v1 ``Results`` frame, if present."""
    channel = data.get("channel")
    if not isinstance(channel, dict):
        return None

    alternatives = channel.get("alternatives")
    if not isinstance(alternatives, list) or not alternatives:
        return None

    first_alternative = alternatives[0]
    if not isinstance(first_alternative, dict):
        return None

    transcript = first_alternative.get("transcript")
    if not transcript:
        return None

    return str(transcript)


class DeepgramASR(WebSocketASREngine[DeepgramASRConfig]):
    """Deepgram Nova ASR engine using the ``/v1/listen`` API."""

    default_api_key_env_var = DEEPGRAM_API_KEY_ENV_VAR
    config_class = DeepgramASRConfig
    default_model = DEFAULT_NOVA_MODEL
    audio_encodings: ClassVar[Mapping[AudioFormat, str]] = AUDIO_ENCODINGS
    keep_alive_message: ClassVar[Dict[str, Any]] = {"type": "KeepAlive"}
    request_id_header = DEEPGRAM_REQUEST_ID_HEADER

    @classmethod
    def name(cls) -> str:
        return "deepgram"

    def __init__(
        self,
        rasa_language: str,
        format: AudioFormat,
        config: Optional[DeepgramASRConfig] = None,
        additional_languages: Optional[List[str]] = None,
    ) -> None:
        super().__init__(rasa_language, format, config, additional_languages)
        self._accumulated_transcript = ""

    @staticmethod
    def get_default_config(rasa_language: str) -> DeepgramASRConfig:
        """Return the default Nova configuration."""
        return DeepgramASRConfig(
            endpoint=deepgram_default_endpoint("/v1/listen", DEFAULT_ENDPOINT),
            endpointing=DEFAULT_ENDPOINTING,
            smart_format=DEFAULT_SMART_FORMAT,
            utterance_end_ms=DEFAULT_UTTERANCE_END_MS,
            language_map={
                rasa_language: ASRLanguageMapEntry(
                    language="en",
                    model=DEFAULT_NOVA_MODEL,
                ),
            },
        )

    def get_websocket_url(self) -> str:
        """Return the ``/v1/listen`` URL with the active language and model."""
        endpoint = deepgram_listen_url(
            self.config.endpoint or DEFAULT_ENDPOINT, DEEPGRAM_API_V1
        )
        return f"{endpoint}?{self._get_query_params()}"

    def get_request_headers(self) -> Dict[str, str]:
        """Return the ``Token`` authorization header."""
        return {"Authorization": f"Token {self.get_api_key()}"}

    def get_audio_done_message(self) -> Dict[str, Any]:
        """Return Deepgram's ``CloseStream`` message."""
        return {"type": "CloseStream"}

    def engine_event_to_asr_event(self, event: Any) -> Optional[ASREvent]:
        """Translate a v1 websocket message into a Rasa ASR event."""
        data = self.parse_json_message(event)
        if data is None:
            return None
        data_type = data.get("type")

        if data_type == "Results":
            transcript = _extract_transcript(data)

            if data.get("is_final"):
                transcript_text = transcript or ""
                if data.get("speech_final"):
                    full_transcript = (
                        self._accumulated_transcript.strip()
                        + " "
                        + transcript_text.strip()
                    ).strip()
                    self._accumulated_transcript = ""
                    if full_transcript:
                        return NewTranscript(full_transcript)
                else:
                    self._accumulated_transcript = (
                        self._accumulated_transcript.strip()
                        + " "
                        + transcript_text.strip()
                    ).strip()
            elif transcript:
                return UserIsSpeaking(transcript)

        elif data_type == "UtteranceEnd" and self._accumulated_transcript:
            transcript = self._accumulated_transcript
            self._accumulated_transcript = ""
            return NewTranscript(transcript)

        return None

    def drain_unfinalized_events(self) -> List[ASREvent]:
        """Return words Deepgram finalized but never closed with ``speech_final``.

        The replacement session will not send the ``speech_final`` or
        ``UtteranceEnd`` that would have released them, so they would
        otherwise be lost.
        """
        unfinalized_transcript = self._accumulated_transcript.strip()
        self._accumulated_transcript = ""
        return [NewTranscript(unfinalized_transcript)] if unfinalized_transcript else []

    def _get_query_params(self) -> str:
        params: Dict[str, Any] = {
            "encoding": self.get_audio_encoding(),
            "sample_rate": self.audio_format.sample_rate,
            "endpointing": self.config.endpointing,
            "vad_events": "true",
            "language": self.current_language_config.engine_language_key,
            "interim_results": "true",
            "model": self.get_model(),
            "smart_format": str(self.config.smart_format).lower(),
        }
        if self.config.utterance_end_ms and self.config.utterance_end_ms > 0:
            params["utterance_end_ms"] = self.config.utterance_end_ms
        return urlencode(params)
