"""Configuration for the AssemblyAI TTS engine."""

from rasa.api.voice.tts.v1.assemblyai.constants import DEFAULT_ENDPOINT
from rasa.api.voice.tts.v1.config import TTSEngineConfig


class AssemblyAITTSConfig(TTSEngineConfig):
    """Connection settings for AssemblyAI streaming synthesis."""

    endpoint: str = DEFAULT_ENDPOINT
