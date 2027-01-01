"""OpenAI Realtime speech model configuration."""

from typing import Any, Literal, cast

from openai.types.realtime.realtime_audio_input_turn_detection_param import (
    RealtimeAudioInputTurnDetectionParam,
    SemanticVad,
    ServerVad,
)

from rasa.api.voice.speech_model.v1.engine import (
    OpenAICompatibleSpeechModel,
    RealtimeSpeechModelConfig,
)
from rasa.api.voice.v1.audio import MULAW_8KHZ


class OpenAIRealtimeConfig(RealtimeSpeechModelConfig):
    """Configure an OpenAI Realtime interaction-model session."""

    model: str = "gpt-realtime"
    voice: str = "marin"
    turn_detection: Literal["server_vad", "semantic_vad"] = "semantic_vad"


class OpenAIRealtimeEngine(OpenAICompatibleSpeechModel):
    """Apply OpenAI-specific configuration to the Realtime protocol."""

    provider_name = "OpenAI Realtime"
    config_type = OpenAIRealtimeConfig
    config_error_name = "OpenAI Realtime"

    @property
    def openai_config(self) -> OpenAIRealtimeConfig:
        return cast(OpenAIRealtimeConfig, self.config)

    def _turn_detection_config(self) -> RealtimeAudioInputTurnDetectionParam:
        if self.openai_config.turn_detection == "server_vad":
            return ServerVad(type="server_vad")
        return SemanticVad(type="semantic_vad")

    def _audio_output_config(self) -> dict[str, Any]:
        return {
            "format": (
                {"type": "audio/pcmu"}
                if self.audio_format == MULAW_8KHZ
                else {"type": "audio/pcm", "rate": 24000}
            ),
            "voice": self.openai_config.voice,
        }

    def _provider_outputs_mulaw(self) -> bool:
        return self.audio_format == MULAW_8KHZ
