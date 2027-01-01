"""Public API for voice observability.

Import this package under a single alias so call sites read as tracing calls:

    from rasa.tracing import voice as voice_tracing

    with voice_tracing.play_audio_span() as playback_recorder:
        ...
    voice_tracing.record_turn_tts_first_byte()

Every function is safe to call regardless of configuration. Span writes are
no-ops without tracing, and metric writes are no-ops until metrics are registered.

Package layout:

- ``shared``    — semantic conventions and call/turn observability state.
- ``spans``     — tracer gating and span builders.
- ``metrics``   — metric schema, instrument registry, and recording helpers.
- ``recorders`` — stage-specific recorders and failure helpers for call,
  channel, ASR, TTS, turn, playback, and composer signals.
"""

from rasa.tracing.voice.recorders.asr import (
    get_current_transcribe_audio_recorder,
    get_or_create_transcribe_audio_recorder,
    trace_asr_event,
    traced_asr_connect,
    traced_asr_disconnect,
)
from rasa.tracing.voice.recorders.channel import (
    record_channel_message_failure,
    record_event_composition_failure,
)
from rasa.tracing.voice.recorders.composer import (
    handle_barge_in_span,
    handle_dtmf_span,
    handle_silence_span,
    record_dtmf_timeout,
    traced_interaction_event_enqueue,
)
from rasa.tracing.voice.recorders.input import record_transcript_rejected
from rasa.tracing.voice.recorders.playback import (
    get_current_play_audio_recorder,
    play_audio_span,
)
from rasa.tracing.voice.recorders.reconnect import (
    get_current_reconnect_recorder,
    reconnect_span,
    record_asr_closed_by_provider,
)
from rasa.tracing.voice.recorders.tts import (
    get_current_synthesize_speech_recorder,
    get_or_create_synthesize_speech_recorder,
    traced_tts_connect,
    traced_tts_disconnect,
)
from rasa.tracing.voice.recorders.turn import (
    engine_turn,
    get_current_voice_turn_recorder,
)
from rasa.tracing.voice.shared import semconv
from rasa.tracing.voice.shared.context import (
    record_call_input_audio,
    record_call_output_audio,
    record_turn_tts_first_byte,
    turn_input_anchor_from_event,
)
from rasa.tracing.voice.spans import (
    get_current_call_root_span,
    voice_call_context,
    voice_call_span,
    voice_observability_enabled,
    voice_tracing_enabled,
)

__all__ = [
    "engine_turn",
    "get_current_call_root_span",
    "get_current_play_audio_recorder",
    "get_current_reconnect_recorder",
    "get_current_synthesize_speech_recorder",
    "get_current_transcribe_audio_recorder",
    "get_current_voice_turn_recorder",
    "get_or_create_synthesize_speech_recorder",
    "get_or_create_transcribe_audio_recorder",
    "handle_barge_in_span",
    "handle_dtmf_span",
    "handle_silence_span",
    "play_audio_span",
    "reconnect_span",
    "record_asr_closed_by_provider",
    "record_call_input_audio",
    "record_call_output_audio",
    "record_channel_message_failure",
    "record_dtmf_timeout",
    "record_event_composition_failure",
    "record_turn_tts_first_byte",
    "record_transcript_rejected",
    "semconv",
    "trace_asr_event",
    "traced_asr_connect",
    "traced_asr_disconnect",
    "traced_interaction_event_enqueue",
    "traced_tts_connect",
    "traced_tts_disconnect",
    "turn_input_anchor_from_event",
    "voice_call_context",
    "voice_call_span",
    "voice_observability_enabled",
    "voice_tracing_enabled",
]
