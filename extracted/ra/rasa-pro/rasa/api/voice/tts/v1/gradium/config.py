"""Configuration for the Gradium TTS engine."""

from typing import Any, Dict, Optional

from pydantic import Field

from rasa.api.voice.tts.v1.config import TTSEngineConfig
from rasa.api.voice.tts.v1.gradium.constants import DEFAULT_ENDPOINT, DEFAULT_MODEL


class GradiumTTSConfig(TTSEngineConfig):
    """Configuration for Gradium streaming speech synthesis."""

    endpoint: str = DEFAULT_ENDPOINT
    model_name: str = DEFAULT_MODEL
    pronunciation_id: Optional[str] = None
    json_config: Dict[str, Any] = Field(default_factory=dict)
