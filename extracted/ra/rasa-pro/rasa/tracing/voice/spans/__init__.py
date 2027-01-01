"""Span plumbing for voice observability.

Tracer gating and the builders lifecycle recorders use to open spans.
Import from this package rather than from ``core`` directly.
"""

from rasa.tracing.voice.spans.core import (
    add_event_to_current_span,
    get_current_call_root_span,
    set_span_error,
    start_voice_span,
    voice_call_context,
    voice_call_span,
    voice_observability_enabled,
    voice_stage_span,
    voice_tracing_enabled,
)

__all__ = [
    "add_event_to_current_span",
    "get_current_call_root_span",
    "set_span_error",
    "start_voice_span",
    "voice_call_context",
    "voice_call_span",
    "voice_observability_enabled",
    "voice_stage_span",
    "voice_tracing_enabled",
]
