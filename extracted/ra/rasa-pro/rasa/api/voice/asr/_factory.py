"""Open a published ASR engine and normalize it to the current API."""

from __future__ import annotations

from typing import Any, Optional

from rasa.api._class_resolution import require_published_version
from rasa.api.versioning import prepare_instance
from rasa.api.voice.v1.audio import AudioFormat


def open_asr_engine(
    engine_cls: Any,
    config: dict[str, Any],
    audio_format: AudioFormat,
    language: str,
    additional_languages: Optional[list[str]] = None,
) -> Any:
    """Construct ``engine_cls`` and return the current ASR interface."""
    require_published_version(
        engine_cls,
        "voice.asr",
        message=(
            f"{engine_cls.__module__}.{engine_cls.__qualname__} must be a "
            f"subclass of ASREngine from rasa.api.voice.asr.v1."
        ),
    )
    engine = engine_cls.from_config_dict(
        config, audio_format, language, additional_languages
    )
    return prepare_instance(engine, "voice.asr")
