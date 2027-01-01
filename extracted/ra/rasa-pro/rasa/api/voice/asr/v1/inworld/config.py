"""Configuration for the Inworld ASR engine."""

from rasa.api.voice.asr.v1.config import ASREngineConfig
from rasa.api.voice.asr.v1.inworld.constants import DEFAULT_ENDPOINT


class InworldASRConfig(ASREngineConfig):
    """Configuration for Inworld speech recognition."""

    endpoint: str = DEFAULT_ENDPOINT
