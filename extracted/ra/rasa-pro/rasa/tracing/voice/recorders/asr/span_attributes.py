"""Safe-config span attributes for ASR spans (never secrets/URLs)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict

from rasa.tracing.voice.recorders.reconnect import get_current_reconnect_attempt
from rasa.tracing.voice.shared import semconv

if TYPE_CHECKING:
    from rasa.core.channels.voice_stream.asr.asr_engine import ASREngine


def engine_attributes(engine: "ASREngine") -> Dict[str, Any]:
    """Safe-config attributes for an ASR span, with the open connection's ID."""
    return {**_config_attributes(engine), **request_id_attributes(engine)}


def connect_attributes(engine: "ASREngine", reconnect: bool) -> Dict[str, Any]:
    """Safe-config attributes for a `rasa.voice.connect_asr` span.

    The request ID is left out: at this point it belongs to the previous
    connection. ``request_id_attributes`` adds the new one once it is open.
    """
    attributes = _config_attributes(engine)
    if reconnect:
        attributes[semconv.VOICE_CONNECT_RECONNECT] = True
        # Read from the context ``reconnect_with_backoff`` sets around each
        # attempt, so nothing is passed in. None outside a recovery, e.g. on a
        # language switch.
        if (attempt := get_current_reconnect_attempt()) is not None:
            attributes.update(attempt.span_attributes())
    return attributes


def request_id_attributes(engine: "ASREngine") -> Dict[str, Any]:
    """Return the provider request ID of the engine's open connection, if any."""
    # Imported lazily: ``asr_engine`` imports this tracing package at module load.
    from rasa.core.channels.voice_stream.asr.asr_engine import (
        ASR_METADATA_REQUEST_ID_KEY,
    )

    request_id = engine.vendor_metadata().get(ASR_METADATA_REQUEST_ID_KEY)
    return {semconv.VOICE_ASR_REQUEST_ID: request_id} if request_id else {}


def _config_attributes(engine: "ASREngine") -> Dict[str, Any]:
    attributes: Dict[str, Any] = {semconv.VOICE_ASR_PROVIDER: engine.name()}
    language_config = engine.current_language_config
    if language_config.rasa_language_key:
        attributes[semconv.VOICE_LOCALE] = language_config.rasa_language_key
    if language_config.engine_language_key:
        attributes[semconv.VOICE_ASR_LANGUAGE] = language_config.engine_language_key
    if model := engine.get_model():
        attributes[semconv.VOICE_ASR_MODEL] = model
    return attributes
