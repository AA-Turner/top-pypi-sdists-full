"""Configuration for the AssemblyAI ASR engine."""

from rasa.api.voice.asr.v1.assemblyai.constants import DEFAULT_ENDPOINT
from rasa.api.voice.asr.v1.config import ASREngineConfig


class AssemblyAIASRConfig(ASREngineConfig):
    """Connection settings for AssemblyAI realtime transcription."""

    endpoint: str = DEFAULT_ENDPOINT
    format_turns: bool = True
