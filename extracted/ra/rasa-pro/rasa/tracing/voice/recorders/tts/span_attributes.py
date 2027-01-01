"""Safe-config span attributes for TTS spans (never secrets/URLs)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict

from rasa.tracing.voice.recorders.reconnect import get_current_reconnect_attempt
from rasa.tracing.voice.shared import semconv

if TYPE_CHECKING:
    from rasa.api.voice.tts.v1.base.engine import TTSEngine


def engine_attributes(engine: "TTSEngine") -> Dict[str, Any]:
    """Safe-config attributes for a TTS span."""
    attributes: Dict[str, Any] = {semconv.VOICE_TTS_PROVIDER: engine.name()}
    language_config = engine.current_language_config
    if language_config.rasa_language_key:
        attributes[semconv.VOICE_LOCALE] = language_config.rasa_language_key
    if language_config.engine_language_key:
        attributes[semconv.VOICE_TTS_LANGUAGE] = language_config.engine_language_key
    if model := engine.get_model():
        attributes[semconv.VOICE_TTS_MODEL] = model
    return attributes


def connect_attributes(engine: "TTSEngine", reconnect: bool) -> Dict[str, Any]:
    """Safe-config attributes for a `rasa.voice.connect_tts` span."""
    attributes = engine_attributes(engine)
    if reconnect:
        attributes[semconv.VOICE_CONNECT_RECONNECT] = True
        # Read from the context ``reconnect_with_backoff`` sets around each
        # attempt, so nothing is passed in. None outside a recovery, e.g. on a
        # language switch.
        if (attempt := get_current_reconnect_attempt()) is not None:
            attributes.update(attempt.span_attributes())
    return attributes
