"""Configuration for the ElevenLabs TTS engine."""

from typing import List, Optional

from pydantic import Field, model_validator

from rasa.api.voice.tts.v1.config import TTSEngineConfig
from rasa.api.voice.tts.v1.elevenlabs.constants import DEFAULT_ENDPOINT, DEFAULT_MODEL
from rasa.api.voice.tts.v1.exceptions import TTSConfigError


class ElevenLabsTTSConfig(TTSEngineConfig):
    """Configuration for ElevenLabs speech synthesis."""

    endpoint: str = DEFAULT_ENDPOINT
    model_id: str = DEFAULT_MODEL
    stability: Optional[float] = Field(default=None, ge=0, le=1)
    similarity_boost: Optional[float] = Field(default=None, ge=0, le=1)

    def validate_language_map_keys(
        self,
        rasa_language: Optional[str],
        additional_languages: Optional[List[str]] = None,
    ) -> None:
        if not self.language_map:
            language = rasa_language or "<language>"
            raise TTSConfigError(
                "ElevenLabs TTS has no default voice. Set an ElevenLabs voice ID "
                f"under 'language_map' -> '{language}' -> 'voice' in the TTS "
                f"config, for example 'language_map: {{{language}: {{voice: "
                "<voice ID>}}'."
            )
        super().validate_language_map_keys(rasa_language, additional_languages)

    @model_validator(mode="after")
    def _validate_voice_ids(self) -> "ElevenLabsTTSConfig":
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
                "ElevenLabs TTS has no default voice. Set 'voice' to an "
                "ElevenLabs voice ID in the 'language_map' entry for: "
                f"{language_list}."
            )
        return self
