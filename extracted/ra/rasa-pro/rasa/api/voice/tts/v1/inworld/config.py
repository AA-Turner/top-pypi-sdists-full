"""Configuration for the Inworld TTS engine."""

from typing import List, Literal, Optional

from pydantic import model_validator

from rasa.api.voice.tts.v1.config import TTSEngineConfig
from rasa.api.voice.tts.v1.exceptions import TTSConfigError
from rasa.api.voice.tts.v1.inworld.constants import (
    DEFAULT_AUTO_MODE,
    DEFAULT_AUTO_MODE_STRATEGY,
    DEFAULT_ENDPOINT,
    DEFAULT_MODEL,
)


class InworldTTSConfig(TTSEngineConfig):
    """Configuration for Inworld speech synthesis."""

    endpoint: str = DEFAULT_ENDPOINT
    model_id: str = DEFAULT_MODEL
    auto_mode: bool = DEFAULT_AUTO_MODE
    auto_mode_strategy: Literal["CLIENT_SEGMENTED", "SENTENCE_BOUNDARY"] = (
        DEFAULT_AUTO_MODE_STRATEGY
    )

    def validate_language_map_keys(
        self,
        rasa_language: Optional[str],
        additional_languages: Optional[List[str]] = None,
    ) -> None:
        """Require a voice map before validating its language keys."""
        if not self.language_map:
            raise TTSConfigError(
                "Inworld TTS requires a voice ID. Configure 'voice' in "
                "each 'language_map' entry."
            )
        super().validate_language_map_keys(rasa_language, additional_languages)

    @model_validator(mode="after")
    def _validate_voice_ids(self) -> "InworldTTSConfig":
        """Require every configured language to select a provider voice."""
        if self.language_map is None:
            return self

        missing_voice_languages = [
            language
            for language, entry in self.language_map.items()
            if entry.voice is None or not entry.voice.strip()
        ]
        if missing_voice_languages:
            language_list = ", ".join(sorted(missing_voice_languages))
            raise ValueError(
                "Inworld TTS requires a voice ID in each language_map entry. "
                f"Missing voice ID for: {language_list}."
            )
        return self
