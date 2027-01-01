"""Configuration for the Deepgram TTS engine."""

from typing import Optional

from rasa.api.voice.tts.v1.config import TTSEngineConfig


class DeepgramTTSConfig(TTSEngineConfig):
    model_id: Optional[str] = None
