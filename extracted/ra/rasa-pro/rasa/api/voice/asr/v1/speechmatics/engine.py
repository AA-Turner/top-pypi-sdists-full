"""Speechmatics Agent STT engine implementation."""

import audioop
import json
from typing import Any, ClassVar, Dict, List, Mapping, Optional

import aiohttp
import structlog

from rasa.api.voice.asr.v1.base import WebSocketASREngine
from rasa.api.voice.asr.v1.config import ASRLanguageMapEntry
from rasa.api.voice.asr.v1.events import (
    ASREvent,
    NewTranscript,
    UserIsSpeaking,
)
from rasa.api.voice.asr.v1.exceptions import ASRError
from rasa.api.voice.asr.v1.speechmatics.config import SpeechmaticsASRConfig
from rasa.api.voice.asr.v1.speechmatics.constants import (
    AUDIO_ENCODING,
    DEFAULT_LANGUAGE,
    DEFAULT_MODEL,
    L16_8KHZ,
    NARROWBAND_SAMPLE_RATE,
    SPEECHMATICS_REGIONS,
    WIDEBAND_SAMPLE_RATE,
)
from rasa.api.voice.v1.audio import (
    L16_16KHZ,
    L16_24KHZ,
    L16_48KHZ,
    MULAW_8KHZ,
    AudioFormat,
    RasaAudioBytes,
)
from rasa.shared.constants import SPEECHMATICS_API_KEY_ENV_VAR

logger = structlog.get_logger(__name__)


class SpeechmaticsASR(WebSocketASREngine[SpeechmaticsASRConfig]):
    """Speechmatics Agent STT over its turn-based WebSocket API."""

    default_api_key_env_var = SPEECHMATICS_API_KEY_ENV_VAR
    config_class = SpeechmaticsASRConfig
    default_model = DEFAULT_MODEL
    # Audio is converted to 16-bit PCM before it is sent, whatever the format.
    audio_encodings: ClassVar[Mapping[AudioFormat, str]] = {
        MULAW_8KHZ: AUDIO_ENCODING,
        L16_8KHZ: AUDIO_ENCODING,
        L16_16KHZ: AUDIO_ENCODING,
        L16_24KHZ: AUDIO_ENCODING,
        L16_48KHZ: AUDIO_ENCODING,
    }

    @classmethod
    def name(cls) -> str:
        return "speechmatics"

    def __init__(
        self,
        rasa_language: str,
        format: AudioFormat,
        config: Optional[SpeechmaticsASRConfig] = None,
        additional_languages: Optional[List[str]] = None,
    ) -> None:
        super().__init__(rasa_language, format, config, additional_languages)
        self._resample_state: Optional[tuple] = None
        self._transcript_segments: List[str] = []
        # The rate Speechmatics receives; other rates are resampled to it.
        self._sample_rate = (
            NARROWBAND_SAMPLE_RATE
            if format.sample_rate == NARROWBAND_SAMPLE_RATE
            else WIDEBAND_SAMPLE_RATE
        )

    @staticmethod
    def get_default_config(rasa_language: str) -> SpeechmaticsASRConfig:
        """Return English defaults for the requested Rasa language."""
        return SpeechmaticsASRConfig(
            language_map={
                rasa_language: ASRLanguageMapEntry(
                    language=DEFAULT_LANGUAGE,
                    model=DEFAULT_MODEL,
                ),
            }
        )

    def get_websocket_url(self) -> str:
        """Return the configured endpoint, or the Agent STT URL of the region."""
        if self.config.endpoint:
            return self.config.endpoint
        return f"wss://{SPEECHMATICS_REGIONS[self.config.region]}/v2/agent"

    def get_request_headers(self) -> Dict[str, str]:
        """Return the ``Bearer`` authorization header."""
        return {"Authorization": f"Bearer {self.get_api_key()}"}

    async def initialize_websocket(
        self, websocket: aiohttp.ClientWebSocketResponse
    ) -> None:
        """Start a recognition session and wait for Speechmatics to accept it.

        Raises:
            ASRError: If Speechmatics rejected the session or did not
                acknowledge it.
        """
        self._resample_state = None
        self._transcript_segments = []
        await websocket.send_str(json.dumps(self._start_recognition_message()))
        # Speechmatics may send informational messages (e.g. session usage)
        # before acknowledging the recognition session.
        response = json.loads(await self.receive_handshake_message(websocket))
        while response.get("message") == "Info":
            response = json.loads(await self.receive_handshake_message(websocket))

        message_type = response.get("message")
        if message_type == "Error":
            error_type = response.get("type", "unknown")
            raise ASRError(f"{self.name()} ASR setup failed: {error_type}")
        if message_type != "RecognitionStarted":
            raise ASRError(f"{self.name()} ASR did not confirm setup")

    def rasa_audio_bytes_to_engine_bytes(self, chunk: RasaAudioBytes) -> bytes:
        """Convert Rasa audio to Speechmatics' raw signed 16-bit PCM format."""
        if chunk.format != self.audio_format:
            raise ValueError(
                f"{self.name()} ASR expected audio format {self.audio_format}, "
                f"received {chunk.format}"
            )

        pcm16 = chunk.to_pcm16()
        if self.audio_format.sample_rate == self._sample_rate:
            return pcm16

        converted_audio, self._resample_state = audioop.ratecv(
            pcm16,
            2,
            1,
            self.audio_format.sample_rate,
            self._sample_rate,
            self._resample_state,
        )
        return converted_audio

    def get_audio_done_message(self) -> Dict[str, Any]:
        """Return ``EndOfStream`` with the number of audio messages sent."""
        return {"message": "EndOfStream", "last_seq_no": self.audio_messages_sent}

    def engine_event_to_asr_event(self, event: Any) -> Optional[ASREvent]:
        """Translate Speechmatics segment and turn messages to Rasa events."""
        data = self.parse_json_message(event)
        if data is None:
            return None
        message_type = data.get("message")

        if message_type == "AddPartialSegment":
            segment = data.get("segment", {})
            transcript = segment.get("transcript", "")
            return UserIsSpeaking(transcript) if transcript else None

        if message_type == "StartOfTurn":
            self._transcript_segments = []
            return None

        if message_type == "AddSegment":
            segment = data.get("segment", {})
            transcript = segment.get("transcript", "").strip()
            if transcript:
                self._transcript_segments.append(transcript)
            return None

        if message_type == "EndOfTurn":
            transcript = " ".join(self._transcript_segments).strip()
            self._transcript_segments = []
            return NewTranscript(transcript) if transcript else None

        if message_type == "Error":
            logger.error(
                f"asr.{self.name()}.provider_error",
                error_code=data.get("type", "unknown"),
                error_message=data.get("reason"),
            )

        return None

    def drain_unfinalized_events(self) -> List[ASREvent]:
        """Return segments Speechmatics finalized but never closed with a turn end.

        The replacement session will not send the ``EndOfTurn`` that would have
        released them, so they would otherwise be lost.
        """
        unfinalized_transcript = " ".join(self._transcript_segments).strip()
        self._transcript_segments = []
        return [NewTranscript(unfinalized_transcript)] if unfinalized_transcript else []

    def _start_recognition_message(self) -> Dict[str, Any]:
        transcription_config: Dict[str, Any] = {
            "language": self.current_language_config.engine_language_key,
            "model": self.get_model(),
            "enable_partials": self.config.enable_partials,
            "diarization": self.config.diarization,
            "emit_sentences": self.config.emit_sentences,
        }
        if self.config.domain:
            transcription_config["domain"] = self.config.domain

        return {
            "message": "StartRecognition",
            "audio_format": {
                "type": "raw",
                "encoding": self.get_audio_encoding(),
                "sample_rate": self._sample_rate,
            },
            "transcription_config": transcription_config,
        }
