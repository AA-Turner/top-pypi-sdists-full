"""Configuration models for the Deepgram Nova ASR engine."""

from typing import ClassVar, Optional

from pydantic import ConfigDict, Field, model_validator
from typing_extensions import Literal

from rasa.api.voice.asr.v1.config import ASREngineConfig
from rasa.api.voice.asr.v1.deepgram.constants import DEEPGRAM_API_V1
from rasa.api.voice.asr.v1.exceptions import ASRConfigError


class DeepgramASRConfigBase(ASREngineConfig):
    """Connection settings for the Deepgram ASR engines, Nova and Flux."""

    _endpoint_allows_bare_host: ClassVar[bool] = True

    model_config = ConfigDict(extra="forbid")


class DeepgramASRConfig(DeepgramASRConfigBase):
    """Configuration for Deepgram Nova ASR."""

    version: Literal["v1"] = DEEPGRAM_API_V1
    endpointing: Optional[int] = Field(default=None, ge=0)
    smart_format: Optional[bool] = None
    # 0 or less turns utterance-end detection off; the engine omits the
    # parameter. Older configs use -1 for that, so negatives stay valid.
    utterance_end_ms: Optional[int] = None

    @model_validator(mode="after")
    def _validate_language_map_has_language(self) -> "DeepgramASRConfig":
        """Require each Nova language-map entry to specify a language code."""
        for rasa_lang, entry in (self.language_map or {}).items():
            if not entry.language:
                if entry.model and entry.model.startswith("flux"):
                    raise ASRConfigError(
                        f"Deepgram language_map entry for '{rasa_lang}' uses "
                        f"the Flux model '{entry.model}' with the 'deepgram' "
                        f"ASR, which only supports Nova models. Set the ASR "
                        f"provider to 'deepgram_flux' instead."
                    )
                raise ASRConfigError(
                    f"Deepgram language_map entry for '{rasa_lang}' is missing "
                    f"a 'language' value (e.g. 'en'). Deepgram requires an "
                    f"explicit language code for each entry."
                )
        return self


DeepgramV1ASRConfig = DeepgramASRConfig
