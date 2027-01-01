"""Configuration for the ElevenLabs ASR engine."""

from typing import Literal

from rasa.api.voice.asr.v1.config import ASREngineConfig
from rasa.api.voice.asr.v1.elevenlabs.constants import DEFAULT_ENDPOINT


class ElevenLabsASRConfig(ASREngineConfig):
    """Configuration for ElevenLabs Scribe v2 Realtime."""

    endpoint: str = DEFAULT_ENDPOINT
    commit_strategy: Literal["vad", "manual"] = "vad"
    include_timestamps: bool = False
    include_language_detection: bool = False
