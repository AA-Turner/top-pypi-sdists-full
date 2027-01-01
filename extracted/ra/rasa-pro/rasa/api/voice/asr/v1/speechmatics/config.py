"""Configuration for the Speechmatics ASR engine."""

from typing import Literal, Optional

from pydantic import ConfigDict, model_validator

from rasa.api.voice.asr.v1.config import ASREngineConfig
from rasa.api.voice.asr.v1.exceptions import ASRConfigError
from rasa.api.voice.asr.v1.speechmatics.constants import (
    DEFAULT_REGION,
    SpeechmaticsRegion,
)


class SpeechmaticsASRConfig(ASREngineConfig):
    """Configuration for Speechmatics Agent STT.

    ``endpoint``, when set, replaces the URL of ``region``.
    """

    region: SpeechmaticsRegion = DEFAULT_REGION
    enable_partials: bool = True
    diarization: Literal["none", "speaker"] = "none"
    emit_sentences: bool = False
    domain: Optional[str] = None

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def _validate_language_map_has_language(self) -> "SpeechmaticsASRConfig":
        for rasa_lang, entry in (self.language_map or {}).items():
            if not entry.language:
                raise ASRConfigError(
                    f"Speechmatics language_map entry for '{rasa_lang}' is missing "
                    f"a 'language' value (e.g. 'en'). Speechmatics requires an "
                    f"explicit language code for each entry."
                )
        return self
