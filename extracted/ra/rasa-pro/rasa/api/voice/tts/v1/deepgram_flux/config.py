"""Configuration for the Deepgram Flux TTS engine."""

from __future__ import annotations

from typing import ClassVar, FrozenSet, Literal, Optional

from pydantic import field_validator, model_validator

from rasa.api.voice.tts.v1.config import (
    TTSEngineConfig,
)
from rasa.api.voice.tts.v1.deepgram_flux.constants import DEFAULT_EXPRESSIVITY


class DeepgramFluxTTSConfig(TTSEngineConfig):
    """Connection-level configuration for Deepgram Flux TTS."""

    endpoint_schemes: ClassVar[FrozenSet[str]] = frozenset({"wss"})

    speed: Optional[float] = None
    expressivity: Literal[-2, -1, 0, 1, 2] = DEFAULT_EXPRESSIVITY
    mip_opt_out: bool = False
    tag: Optional[str] = None

    @field_validator("speed")
    @classmethod
    def validate_speed(cls, speed: Optional[float]) -> Optional[float]:
        if speed is None:
            return speed

        speed_step = speed * 20
        is_supported_increment = abs(round(speed_step) - speed_step) < 1e-9
        if not 0.5 <= speed <= 1.5 or not is_supported_increment:
            raise ValueError(f"Unsupported Deepgram Flux speed: {speed}")
        return speed

    @model_validator(mode="after")
    def validate_flux_settings(self) -> "DeepgramFluxTTSConfig":
        if self.language_map:
            for language, entry in self.language_map.items():
                if entry.model is None or not entry.model.startswith("flux-"):
                    raise ValueError(
                        "Deepgram Flux language_map entry "
                        f"'{language}' requires a model starting with 'flux-'"
                    )
        return self

    def apply_deprecated_fields(self, rasa_language: str) -> "DeepgramFluxTTSConfig":
        config = super().apply_deprecated_fields(rasa_language)
        return self.__class__.model_validate(config.model_dump())
