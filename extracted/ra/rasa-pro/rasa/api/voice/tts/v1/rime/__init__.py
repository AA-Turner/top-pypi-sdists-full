"""Rime TTS engine package."""

from rasa.api.voice.tts.v1.rime.config import RimeTTSConfig
from rasa.api.voice.tts.v1.rime.engine import RimeTTS

__all__ = [
    "RimeTTS",
    "RimeTTSConfig",
]
