"""Deepgram TTS engine package."""

from rasa.api.voice.tts.v1.deepgram.config import DeepgramTTSConfig
from rasa.api.voice.tts.v1.deepgram.engine import DeepgramTTS

__all__ = [
    "DeepgramTTS",
    "DeepgramTTSConfig",
]
