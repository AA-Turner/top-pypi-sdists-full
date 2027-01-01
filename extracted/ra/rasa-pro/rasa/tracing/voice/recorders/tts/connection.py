"""Decorators instrumenting TTS engine connect and disconnect."""

from rasa.tracing.voice.metrics import VoiceComponent
from rasa.tracing.voice.recorders.connection import (
    observed_connect,
    observed_disconnect,
)
from rasa.tracing.voice.recorders.tts.span_attributes import (
    connect_attributes,
    engine_attributes,
)
from rasa.tracing.voice.shared import semconv

# Apply to TTSEngine.connect and to every provider override of connect().
traced_tts_connect = observed_connect(
    span_name=semconv.SPAN_NAME_CONNECT_TTS,
    start_attributes=connect_attributes,
    component=VoiceComponent.TTS,
)

# Apply to TTSEngine.close_connection and to every provider override of it.
traced_tts_disconnect = observed_disconnect(
    span_name=semconv.SPAN_NAME_DISCONNECT_TTS,
    disconnect_attributes=engine_attributes,
    component=VoiceComponent.TTS,
)
