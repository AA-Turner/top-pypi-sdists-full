"""Voice span, event and metric names, re-exported from the shared registry.

All names live in :mod:`rasa.tracing.shared.semconv`; this module keeps the
``rasa.tracing.voice.semconv`` import path for the voice helpers.
"""

from rasa.tracing.shared.semconv import AUDIO_BYTES_TOTAL as AUDIO_BYTES_TOTAL
from rasa.tracing.shared.semconv import AUDIO_CHUNK_COUNT as AUDIO_CHUNK_COUNT
from rasa.tracing.shared.semconv import (
    AUDIO_INPUT_BYTES_TOTAL as AUDIO_INPUT_BYTES_TOTAL,
)
from rasa.tracing.shared.semconv import (
    AUDIO_INPUT_CHUNK_COUNT as AUDIO_INPUT_CHUNK_COUNT,
)
from rasa.tracing.shared.semconv import (
    AUDIO_OUTPUT_BYTES_TOTAL as AUDIO_OUTPUT_BYTES_TOTAL,
)
from rasa.tracing.shared.semconv import (
    AUDIO_OUTPUT_CHUNK_COUNT as AUDIO_OUTPUT_CHUNK_COUNT,
)
from rasa.tracing.shared.semconv import ERROR_TYPE as ERROR_TYPE
from rasa.tracing.shared.semconv import (
    EVENT_ASR_CLOSED_BY_PROVIDER as EVENT_ASR_CLOSED_BY_PROVIDER,
)
from rasa.tracing.shared.semconv import EVENT_ASR_ERROR as EVENT_ASR_ERROR
from rasa.tracing.shared.semconv import (
    EVENT_BARGE_IN_ACCEPTED as EVENT_BARGE_IN_ACCEPTED,
)
from rasa.tracing.shared.semconv import (
    EVENT_BARGE_IN_ATTEMPTED as EVENT_BARGE_IN_ATTEMPTED,
)
from rasa.tracing.shared.semconv import EVENT_BARGE_IN_FAILED as EVENT_BARGE_IN_FAILED
from rasa.tracing.shared.semconv import EVENT_BARGE_IN_IGNORED as EVENT_BARGE_IN_IGNORED
from rasa.tracing.shared.semconv import EVENT_CALL_ENDED as EVENT_CALL_ENDED
from rasa.tracing.shared.semconv import EVENT_CALL_STARTED as EVENT_CALL_STARTED
from rasa.tracing.shared.semconv import EVENT_DISCONNECT as EVENT_DISCONNECT
from rasa.tracing.shared.semconv import EVENT_DTMF_ACCEPTED as EVENT_DTMF_ACCEPTED
from rasa.tracing.shared.semconv import EVENT_DTMF_DIGIT as EVENT_DTMF_DIGIT
from rasa.tracing.shared.semconv import EVENT_DTMF_IGNORED as EVENT_DTMF_IGNORED
from rasa.tracing.shared.semconv import EVENT_DTMF_STARTED as EVENT_DTMF_STARTED
from rasa.tracing.shared.semconv import EVENT_DTMF_TIMEOUT as EVENT_DTMF_TIMEOUT
from rasa.tracing.shared.semconv import EVENT_FILLER_SENT as EVENT_FILLER_SENT
from rasa.tracing.shared.semconv import EVENT_FINAL_TRANSCRIPT as EVENT_FINAL_TRANSCRIPT
from rasa.tracing.shared.semconv import EVENT_HANGUP_REQUESTED as EVENT_HANGUP_REQUESTED
from rasa.tracing.shared.semconv import (
    EVENT_PARTIAL_TRANSCRIPT as EVENT_PARTIAL_TRANSCRIPT,
)
from rasa.tracing.shared.semconv import (
    EVENT_PLAYBACK_CANCELLED as EVENT_PLAYBACK_CANCELLED,
)
from rasa.tracing.shared.semconv import (
    EVENT_PLAYBACK_FINISHED as EVENT_PLAYBACK_FINISHED,
)
from rasa.tracing.shared.semconv import (
    EVENT_PLAYBACK_INTERRUPTED as EVENT_PLAYBACK_INTERRUPTED,
)
from rasa.tracing.shared.semconv import EVENT_PLAYBACK_START as EVENT_PLAYBACK_START
from rasa.tracing.shared.semconv import (
    EVENT_RECONNECT_BACKOFF as EVENT_RECONNECT_BACKOFF,
)
from rasa.tracing.shared.semconv import EVENT_RESPONSE_DROPPED as EVENT_RESPONSE_DROPPED
from rasa.tracing.shared.semconv import EVENT_SILENCE_ACCEPTED as EVENT_SILENCE_ACCEPTED
from rasa.tracing.shared.semconv import EVENT_SILENCE_DETECTED as EVENT_SILENCE_DETECTED
from rasa.tracing.shared.semconv import (
    EVENT_TRANSCRIPT_REJECTED as EVENT_TRANSCRIPT_REJECTED,
)
from rasa.tracing.shared.semconv import EVENT_TTS_CACHE_HIT as EVENT_TTS_CACHE_HIT
from rasa.tracing.shared.semconv import EVENT_TTS_COMPLETE as EVENT_TTS_COMPLETE
from rasa.tracing.shared.semconv import EVENT_TTS_ERROR as EVENT_TTS_ERROR
from rasa.tracing.shared.semconv import (
    EVENT_TTS_FIRST_AUDIO_GENERATED as EVENT_TTS_FIRST_AUDIO_GENERATED,
)
from rasa.tracing.shared.semconv import EVENT_TTS_REQUEST as EVENT_TTS_REQUEST
from rasa.tracing.shared.semconv import (
    EVENT_TURN_EVENT_ENQUEUED as EVENT_TURN_EVENT_ENQUEUED,
)
from rasa.tracing.shared.semconv import (
    METRIC_ATTR_AUDIO_DIRECTION as METRIC_ATTR_AUDIO_DIRECTION,
)
from rasa.tracing.shared.semconv import METRIC_ATTR_COMPONENT as METRIC_ATTR_COMPONENT
from rasa.tracing.shared.semconv import METRIC_ATTR_ERROR_TYPE as METRIC_ATTR_ERROR_TYPE
from rasa.tracing.shared.semconv import METRIC_ATTR_OPERATION as METRIC_ATTR_OPERATION
from rasa.tracing.shared.semconv import METRIC_ATTR_OUTCOME as METRIC_ATTR_OUTCOME
from rasa.tracing.shared.semconv import METRIC_ATTR_PROVIDER as METRIC_ATTR_PROVIDER
from rasa.tracing.shared.semconv import METRIC_ATTR_REASON as METRIC_ATTR_REASON
from rasa.tracing.shared.semconv import (
    METRIC_ATTR_SILENCE_TIMEOUT_S as METRIC_ATTR_SILENCE_TIMEOUT_S,
)
from rasa.tracing.shared.semconv import (
    METRIC_ATTR_TTS_CACHE_HIT as METRIC_ATTR_TTS_CACHE_HIT,
)
from rasa.tracing.shared.semconv import (
    METRIC_VOICE_AUDIO_BYTES as METRIC_VOICE_AUDIO_BYTES,
)
from rasa.tracing.shared.semconv import (
    METRIC_VOICE_BARGE_IN_DECISIONS as METRIC_VOICE_BARGE_IN_DECISIONS,
)
from rasa.tracing.shared.semconv import (
    METRIC_VOICE_CALL_DURATION as METRIC_VOICE_CALL_DURATION,
)
from rasa.tracing.shared.semconv import (
    METRIC_VOICE_DTMF_DECISIONS as METRIC_VOICE_DTMF_DECISIONS,
)
from rasa.tracing.shared.semconv import (
    METRIC_VOICE_OPERATION_FAILURES as METRIC_VOICE_OPERATION_FAILURES,
)
from rasa.tracing.shared.semconv import (
    METRIC_VOICE_PLAYBACK_DURATION as METRIC_VOICE_PLAYBACK_DURATION,
)
from rasa.tracing.shared.semconv import (
    METRIC_VOICE_SILENCE_TIMEOUTS as METRIC_VOICE_SILENCE_TIMEOUTS,
)
from rasa.tracing.shared.semconv import (
    METRIC_VOICE_TTS_SYNTHESIS_DURATION as METRIC_VOICE_TTS_SYNTHESIS_DURATION,
)
from rasa.tracing.shared.semconv import (
    METRIC_VOICE_TTS_TIME_TO_FIRST_AUDIO as METRIC_VOICE_TTS_TIME_TO_FIRST_AUDIO,
)
from rasa.tracing.shared.semconv import (
    PARTIAL_TRANSCRIPT_COUNT as PARTIAL_TRANSCRIPT_COUNT,
)
from rasa.tracing.shared.semconv import RASA_CONVERSATION_ID as RASA_CONVERSATION_ID
from rasa.tracing.shared.semconv import RASA_TURN_ID as RASA_TURN_ID
from rasa.tracing.shared.semconv import (
    RASA_TURN_RESPONSE_DROPPED_IS_FILLER as RASA_TURN_RESPONSE_DROPPED_IS_FILLER,
)
from rasa.tracing.shared.semconv import (
    RASA_TURN_RESPONSE_DROPPED_TEXT as RASA_TURN_RESPONSE_DROPPED_TEXT,
)
from rasa.tracing.shared.semconv import (
    SPAN_NAME_COMPOSE_EVENT as SPAN_NAME_COMPOSE_EVENT,
)
from rasa.tracing.shared.semconv import SPAN_NAME_CONNECT_ASR as SPAN_NAME_CONNECT_ASR
from rasa.tracing.shared.semconv import SPAN_NAME_CONNECT_TTS as SPAN_NAME_CONNECT_TTS
from rasa.tracing.shared.semconv import (
    SPAN_NAME_DISCONNECT_ASR as SPAN_NAME_DISCONNECT_ASR,
)
from rasa.tracing.shared.semconv import (
    SPAN_NAME_DISCONNECT_TTS as SPAN_NAME_DISCONNECT_TTS,
)
from rasa.tracing.shared.semconv import (
    SPAN_NAME_HANDLE_BARGE_IN as SPAN_NAME_HANDLE_BARGE_IN,
)
from rasa.tracing.shared.semconv import SPAN_NAME_HANDLE_DTMF as SPAN_NAME_HANDLE_DTMF
from rasa.tracing.shared.semconv import (
    SPAN_NAME_HANDLE_SILENCE as SPAN_NAME_HANDLE_SILENCE,
)
from rasa.tracing.shared.semconv import SPAN_NAME_PLAY_AUDIO as SPAN_NAME_PLAY_AUDIO
from rasa.tracing.shared.semconv import (
    SPAN_NAME_PROCESS_CHANNEL_MESSAGE as SPAN_NAME_PROCESS_CHANNEL_MESSAGE,
)
from rasa.tracing.shared.semconv import (
    SPAN_NAME_RECONNECT_ASR as SPAN_NAME_RECONNECT_ASR,
)
from rasa.tracing.shared.semconv import (
    SPAN_NAME_RECONNECT_TTS as SPAN_NAME_RECONNECT_TTS,
)
from rasa.tracing.shared.semconv import (
    SPAN_NAME_SYNTHESIZE_SPEECH as SPAN_NAME_SYNTHESIZE_SPEECH,
)
from rasa.tracing.shared.semconv import (
    SPAN_NAME_TRANSCRIBE_AUDIO as SPAN_NAME_TRANSCRIBE_AUDIO,
)
from rasa.tracing.shared.semconv import SPAN_NAME_VOICE_CALL as SPAN_NAME_VOICE_CALL
from rasa.tracing.shared.semconv import (
    TTS_AUDIO_SOURCE_CACHED as TTS_AUDIO_SOURCE_CACHED,
)
from rasa.tracing.shared.semconv import (
    TTS_AUDIO_SOURCE_FALLBACK as TTS_AUDIO_SOURCE_FALLBACK,
)
from rasa.tracing.shared.semconv import (
    TTS_AUDIO_SOURCE_GENERATED as TTS_AUDIO_SOURCE_GENERATED,
)
from rasa.tracing.shared.semconv import VOICE_ASR_CLOSE_CODE as VOICE_ASR_CLOSE_CODE
from rasa.tracing.shared.semconv import VOICE_ASR_CLOSE_REASON as VOICE_ASR_CLOSE_REASON
from rasa.tracing.shared.semconv import VOICE_ASR_LANGUAGE as VOICE_ASR_LANGUAGE
from rasa.tracing.shared.semconv import VOICE_ASR_MODEL as VOICE_ASR_MODEL
from rasa.tracing.shared.semconv import VOICE_ASR_PROVIDER as VOICE_ASR_PROVIDER
from rasa.tracing.shared.semconv import VOICE_ASR_REQUEST_ID as VOICE_ASR_REQUEST_ID
from rasa.tracing.shared.semconv import (
    VOICE_BARGE_IN_AUDIO_WAS_ACTIVE as VOICE_BARGE_IN_AUDIO_WAS_ACTIVE,
)
from rasa.tracing.shared.semconv import (
    VOICE_BARGE_IN_BACKCHANNEL_CLASSIFIER as VOICE_BARGE_IN_BACKCHANNEL_CLASSIFIER,
)
from rasa.tracing.shared.semconv import (
    VOICE_BARGE_IN_BACKCHANNEL_THRESHOLD as VOICE_BARGE_IN_BACKCHANNEL_THRESHOLD,
)
from rasa.tracing.shared.semconv import (
    VOICE_BARGE_IN_COOLDOWN_DURATION as VOICE_BARGE_IN_COOLDOWN_DURATION,
)
from rasa.tracing.shared.semconv import (
    VOICE_BARGE_IN_COOLDOWN_MAX_INTERRUPTIONS as VOICE_BARGE_IN_COOLDOWN_MAX_INTERRUPTIONS,  # noqa: E501
)
from rasa.tracing.shared.semconv import (
    VOICE_BARGE_IN_COOLDOWN_SCOPE as VOICE_BARGE_IN_COOLDOWN_SCOPE,
)
from rasa.tracing.shared.semconv import (
    VOICE_BARGE_IN_COOLDOWN_WINDOW as VOICE_BARGE_IN_COOLDOWN_WINDOW,
)
from rasa.tracing.shared.semconv import VOICE_BARGE_IN_ENABLED as VOICE_BARGE_IN_ENABLED
from rasa.tracing.shared.semconv import (
    VOICE_BARGE_IN_MIN_WORDS as VOICE_BARGE_IN_MIN_WORDS,
)
from rasa.tracing.shared.semconv import VOICE_BARGE_IN_REASON as VOICE_BARGE_IN_REASON
from rasa.tracing.shared.semconv import (
    VOICE_BARGE_IN_TRANSCRIPT as VOICE_BARGE_IN_TRANSCRIPT,
)
from rasa.tracing.shared.semconv import VOICE_CHANNEL_CALL_ID as VOICE_CHANNEL_CALL_ID
from rasa.tracing.shared.semconv import VOICE_CHANNEL_NAME as VOICE_CHANNEL_NAME
from rasa.tracing.shared.semconv import (
    VOICE_CONNECT_RECONNECT as VOICE_CONNECT_RECONNECT,
)
from rasa.tracing.shared.semconv import (
    VOICE_CONTENT_ATTRIBUTES as VOICE_CONTENT_ATTRIBUTES,
)
from rasa.tracing.shared.semconv import (
    VOICE_DTMF_BUFFER_LENGTH as VOICE_DTMF_BUFFER_LENGTH,
)
from rasa.tracing.shared.semconv import (
    VOICE_FILLER_RESPONSE_NAME as VOICE_FILLER_RESPONSE_NAME,
)
from rasa.tracing.shared.semconv import VOICE_FILLER_TEXT as VOICE_FILLER_TEXT
from rasa.tracing.shared.semconv import VOICE_INTERRUPTED as VOICE_INTERRUPTED
from rasa.tracing.shared.semconv import (
    VOICE_LATENCY_TTS_FIRST_BYTE_MS as VOICE_LATENCY_TTS_FIRST_BYTE_MS,
)
from rasa.tracing.shared.semconv import VOICE_LOCALE as VOICE_LOCALE
from rasa.tracing.shared.semconv import VOICE_METER_NAME, VOICE_TRACER_NAME
from rasa.tracing.shared.semconv import VOICE_PLAYBACK_TEXT as VOICE_PLAYBACK_TEXT
from rasa.tracing.shared.semconv import VOICE_QUEUE_SIZE as VOICE_QUEUE_SIZE
from rasa.tracing.shared.semconv import (
    VOICE_RECONNECT_ATTEMPT as VOICE_RECONNECT_ATTEMPT,
)
from rasa.tracing.shared.semconv import (
    VOICE_RECONNECT_ATTEMPT_TIMEOUT_MS as VOICE_RECONNECT_ATTEMPT_TIMEOUT_MS,
)
from rasa.tracing.shared.semconv import (
    VOICE_RECONNECT_ATTEMPTS as VOICE_RECONNECT_ATTEMPTS,
)
from rasa.tracing.shared.semconv import VOICE_RECONNECT_CAUSE as VOICE_RECONNECT_CAUSE
from rasa.tracing.shared.semconv import (
    VOICE_RECONNECT_CLOSE_CODE as VOICE_RECONNECT_CLOSE_CODE,
)
from rasa.tracing.shared.semconv import (
    VOICE_RECONNECT_DELAY_MS as VOICE_RECONNECT_DELAY_MS,
)
from rasa.tracing.shared.semconv import (
    VOICE_RECONNECT_MAX_ATTEMPTS as VOICE_RECONNECT_MAX_ATTEMPTS,
)
from rasa.tracing.shared.semconv import (
    VOICE_RECONNECT_OUTCOME as VOICE_RECONNECT_OUTCOME,
)
from rasa.tracing.shared.semconv import VOICE_SILENCE_ACTION as VOICE_SILENCE_ACTION
from rasa.tracing.shared.semconv import VOICE_SILENCE_COUNT as VOICE_SILENCE_COUNT
from rasa.tracing.shared.semconv import (
    VOICE_SILENCE_TIMEOUT_S as VOICE_SILENCE_TIMEOUT_S,
)
from rasa.tracing.shared.semconv import (
    VOICE_SILENCE_TIMEOUT_SOURCE as VOICE_SILENCE_TIMEOUT_SOURCE,
)
from rasa.tracing.shared.semconv import VOICE_SILENCE_WAITED_S as VOICE_SILENCE_WAITED_S
from rasa.tracing.shared.semconv import VOICE_TRANSCRIPT_FINAL as VOICE_TRANSCRIPT_FINAL
from rasa.tracing.shared.semconv import (
    VOICE_TRANSCRIPT_REJECTION_REASON as VOICE_TRANSCRIPT_REJECTION_REASON,
)
from rasa.tracing.shared.semconv import VOICE_TTS_AUDIO_SOURCE as VOICE_TTS_AUDIO_SOURCE
from rasa.tracing.shared.semconv import VOICE_TTS_CACHE_HIT as VOICE_TTS_CACHE_HIT
from rasa.tracing.shared.semconv import (
    VOICE_TTS_FIRST_RESPONSE_CACHE_HIT as VOICE_TTS_FIRST_RESPONSE_CACHE_HIT,
)
from rasa.tracing.shared.semconv import VOICE_TTS_LANGUAGE as VOICE_TTS_LANGUAGE
from rasa.tracing.shared.semconv import VOICE_TTS_MODEL as VOICE_TTS_MODEL
from rasa.tracing.shared.semconv import VOICE_TTS_PROVIDER as VOICE_TTS_PROVIDER
from rasa.tracing.shared.semconv import VOICE_TTS_TEXT as VOICE_TTS_TEXT
from rasa.tracing.shared.semconv import VOICE_TURN_EVENT_TYPE as VOICE_TURN_EVENT_TYPE
from rasa.tracing.shared.semconv import VOICE_TURN_INDEX as VOICE_TURN_INDEX

TRACER_NAME = VOICE_TRACER_NAME
METER_NAME = VOICE_METER_NAME
