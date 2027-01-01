import base64
import json
from typing import Any, ClassVar, Dict, List, Mapping, Optional

import aiohttp
import structlog

from rasa.api.voice.asr.v1.base import WebSocketASREngine
from rasa.api.voice.asr.v1.events import (
    ASREvent,
    NewTranscript,
    UserIsSpeaking,
)
from rasa.api.voice.asr.v1.exceptions import ASRError
from rasa.api.voice.asr.v1.gradium.config import GradiumASRConfig
from rasa.api.voice.asr.v1.gradium.constants import (
    VAD_CONSECUTIVE_STEPS,
    VAD_INACTIVITY_THRESHOLD,
)
from rasa.api.voice.v1.audio import (
    L16_16KHZ,
    L16_24KHZ,
    L16_48KHZ,
    MULAW_8KHZ,
    AudioFormat,
)
from rasa.shared.constants import GRADIUM_API_KEY_ENV_VAR

structlogger = structlog.get_logger()


class GradiumASR(WebSocketASREngine[GradiumASRConfig]):
    """Stream audio to Gradium and emit partial and final transcripts."""

    default_api_key_env_var = GRADIUM_API_KEY_ENV_VAR
    config_class = GradiumASRConfig
    audio_encodings: ClassVar[Mapping[AudioFormat, str]] = {
        MULAW_8KHZ: "ulaw_8000",
        L16_16KHZ: "pcm_16000",
        L16_24KHZ: "pcm_24000",
        L16_48KHZ: "pcm_48000",
    }

    @classmethod
    def name(cls) -> str:
        """Return the configuration name for this engine."""
        return "gradium"

    def __init__(
        self,
        rasa_language: str,
        format: AudioFormat,
        config: Optional[GradiumASRConfig] = None,
        additional_languages: Optional[List[str]] = None,
    ) -> None:
        super().__init__(rasa_language, format, config, additional_languages)
        self._transcript = ""
        self._current_text: Dict[str, str] = {}
        self._high_vad_steps = 0
        self._flush_pending = False
        self._flush_due = False

    @staticmethod
    def get_default_config(rasa_language: str) -> GradiumASRConfig:
        """Return defaults for the requested Rasa language."""
        return GradiumASRConfig.get_default(rasa_language)

    def get_model(self) -> str:
        """Return the language map's model, or the configured ``model_name``."""
        return self.current_language_config.model or self.config.model_name

    def get_websocket_url(self) -> str:
        """Return the Gradium ASR endpoint."""
        return self.config.endpoint

    def get_request_headers(self) -> Dict[str, str]:
        """Return the ``x-api-key`` header."""
        return {"x-api-key": self.get_api_key()}

    async def initialize_websocket(
        self, websocket: aiohttp.ClientWebSocketResponse
    ) -> None:
        """Send the setup message and wait for Gradium to confirm it.

        Raises:
            ASRError: If Gradium rejected the setup or did not confirm it.
        """
        await websocket.send_str(json.dumps(self.get_setup_message()))
        response = json.loads(await self.receive_handshake_message(websocket))
        if response.get("type") == "error":
            message = response.get("message", "unknown error")
            raise ASRError(f"{self.name()} ASR setup failed: {message}")
        if response.get("type") != "ready":
            raise ASRError(f"{self.name()} ASR did not confirm setup")

    def get_setup_message(self) -> Dict[str, Any]:
        """Build the setup message for the active language and audio format."""
        json_config = dict(self.config.json_config)
        json_config["language"] = (
            self.current_language_config.engine_language_key or "any"
        )
        json_config["delay_in_frames"] = self.config.delay_in_frames
        return {
            "type": "setup",
            "model_name": self.get_model(),
            "input_format": self.get_audio_encoding(),
            "json_config": json_config,
        }

    def encode_audio_message(self, engine_bytes: bytes) -> str:
        """Encode audio as a base64 Gradium ``audio`` message."""
        return json.dumps(
            {"type": "audio", "audio": base64.b64encode(engine_bytes).decode("ascii")}
        )

    def get_messages_after_audio(self) -> List[Dict[str, Any]]:
        """Return a ``flush`` once Gradium's VAD has heard enough silence."""
        if not self._flush_due:
            return []
        self._flush_due = False
        return [{"type": "flush", "flush_id": 1}]

    def get_audio_done_message(self) -> Dict[str, Any]:
        """Return Gradium's ``end_of_stream`` message."""
        return {"type": "end_of_stream"}

    def engine_event_to_asr_event(self, event: Any) -> Optional[ASREvent]:
        """Map Gradium text segments to Rasa partial and final transcript events."""
        data = self.parse_json_message(event)
        if data is None:
            return None

        event_type = data.get("type")
        stream_id = str(data.get("stream_id", "0"))
        if event_type == "text":
            text = data.get("text")
            if not isinstance(text, str) or not text:
                return None
            self._current_text[stream_id] = text
            self._high_vad_steps = 0
            return UserIsSpeaking(
                " ".join([self._transcript, *self._current_text.values()]).strip()
            )
        if event_type == "end_text":
            text = self._current_text.pop(stream_id, "")
            if text:
                self._transcript = " ".join((self._transcript, text)).strip()
            return None
        if event_type == "flushed":
            if not self._flush_pending:
                return None
            self._flush_pending = False
            text = self._take_transcript()
            return NewTranscript(text) if text else None
        if event_type == "end_of_stream":
            self._flush_pending = False
            text = self._take_transcript()
            return NewTranscript(text) if text else None
        if event_type in {"step", "vad"}:
            self._track_silence(data.get("vad"))
            return None
        if event_type == "error":
            structlogger.error(
                f"asr.{self.name()}.provider_error",
                error_code=data.get("code"),
                error_message=data.get("message"),
            )
        return None

    def drain_unfinalized_events(self) -> List[ASREvent]:
        """Return text Gradium recognized but never closed with a flush.

        The replacement session does not know the old turn, so it will not send
        the ``flushed`` that would have released this text.
        """
        self._flush_pending = False
        self._flush_due = False
        unfinalized_transcript = self._take_transcript()
        return [NewTranscript(unfinalized_transcript)] if unfinalized_transcript else []

    def _take_transcript(self) -> str:
        text = " ".join([self._transcript, *self._current_text.values()]).strip()
        self._transcript = ""
        self._current_text.clear()
        self._high_vad_steps = 0
        return text

    def _track_silence(self, vad: Any) -> None:
        """Mark a flush as due once Gradium's VAD has heard enough silence.

        The flush goes out right after the next audio chunk, through
        ``get_messages_after_audio``. Gradium then answers with ``flushed``,
        which ends the turn.
        """
        inactivity_prob = (
            vad[-1].get("inactivity_prob")
            if isinstance(vad, list) and vad and isinstance(vad[-1], dict)
            else None
        )
        if not isinstance(inactivity_prob, (int, float)):
            self._high_vad_steps = 0
            return

        self._high_vad_steps = (
            self._high_vad_steps + 1
            if inactivity_prob > VAD_INACTIVITY_THRESHOLD
            else 0
        )
        if (
            self._high_vad_steps >= VAD_CONSECUTIVE_STEPS
            and (self._transcript or self._current_text)
            and not self._flush_pending
        ):
            self._flush_pending = True
            self._flush_due = True
