"""Configuration for the Cartesia TTS engine."""

from typing import Optional

from rasa.api.voice.tts.v1.config import (
    TTSEngineConfig,
)


class CartesiaTTSConfig(TTSEngineConfig):
    model_id: Optional[str] = None
    version: Optional[str] = None
