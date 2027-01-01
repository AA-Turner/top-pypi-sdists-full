"""Configuration for the Gradium ASR engine."""

from typing import Any, Dict

from pydantic import Field

from rasa.api.voice.asr.v1.config import (
    ASREngineConfig,
    ASRLanguageMapEntry,
)
from rasa.api.voice.asr.v1.gradium.constants import (
    DEFAULT_DELAY_IN_FRAMES,
    DEFAULT_ENDPOINT,
    DEFAULT_MODEL,
)


class GradiumASRConfig(ASREngineConfig):
    """Configuration for the Gradium streaming speech recognizer."""

    endpoint: str = DEFAULT_ENDPOINT
    model_name: str = DEFAULT_MODEL
    delay_in_frames: int = Field(default=DEFAULT_DELAY_IN_FRAMES, ge=7, le=55)
    json_config: Dict[str, Any] = Field(default_factory=dict)

    @staticmethod
    def default_language(rasa_language: str) -> str:
        """Return a Gradium language code for a Rasa language."""
        if rasa_language in {"en", "fr", "de", "es", "pt", "any"}:
            return rasa_language
        return "any"

    @classmethod
    def get_default(cls, rasa_language: str) -> "GradiumASRConfig":
        """Create a default configuration for a Rasa language."""
        return cls(
            language_map={
                rasa_language: ASRLanguageMapEntry(
                    language=cls.default_language(rasa_language),
                ),
            }
        )
