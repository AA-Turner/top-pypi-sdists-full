"""Every span name, span-event name, attribute key and metric name Rasa emits.

This module is the single registry of observability names for both span
families (the engine's GenAI spans and the voice spans) and their metrics.
:mod:`rasa.tracing.genai.semconv`, :mod:`rasa.tracing.voice.shared.semconv`
and :mod:`rasa.tracing.turn.semconv` only re-export names defined here.

Naming rules (see ``rasa/tracing/genai/WIRE_CONTRACT.md``, "Naming rules"):

- An OpenTelemetry semantic-convention name is used verbatim where one exists
  (``gen_ai.*``, ``error.type``).
- Every other name is Rasa-owned: dotted lowercase under ``rasa.`` (voice
  names under ``rasa.voice.``), with a ``_ms`` suffix for durations in
  milliseconds; list values are string arrays.
- Span names follow the OTel GenAI ``{operation} {target}`` form for engine
  calls (``chat {model}``, ``execute_tool {tool}``), ``{verb} {object}`` for
  voice spans, and ``rasa.turn`` for the turn.

Privacy rule: content attributes (``CONTENT_ATTRIBUTES``) are recorded on
spans and span events in-process and removed per sink unless that sink's
``capture_content`` allows them. All other attributes carry bounded signals
(ids, counts, durations, flags); DTMF digit values, partial transcripts and
raw audio are never recorded.

``REGISTRY`` describes every emitted name (kind, value type, where it
appears, description). ``scripts/generate_tracing_semconv.py`` renders it to
``rasa/tracing/genai/schemas/semconv.json``; a test keeps that file current.
"""

from typing import Optional, Tuple

from opentelemetry.semconv.attributes import exception_attributes
from pydantic import BaseModel, ConfigDict

# ---------------------------------------------------------------------------
# Instrumentation scopes
# ---------------------------------------------------------------------------

GENAI_TRACER_NAME = "rasa.genai"
VOICE_TRACER_NAME = "rasa.voice"
VOICE_METER_NAME = "rasa.voice"
# Also the engine's turn span name; meters and spans are different signals.
TURN_METER_NAME = "rasa.turn"
PRIVACY_METER_NAME = "rasa.privacy"

# ---------------------------------------------------------------------------
# Correlation and failure attributes (both span families)
# ---------------------------------------------------------------------------

# The tracker key (``sender_id``) of the conversation a span belongs to.
RASA_CONVERSATION_ID = "rasa.conversation.id"

# Id of the engine turn a span belongs to: the triggering
# ``UserUttered.message_id``, or a fresh uuid hex for engine-driven turns.
RASA_TURN_ID = "rasa.turn.id"

# Stable, low-cardinality failure class stamped on every span that ends with
# ERROR status: the exception class name, or a fixed kind for failures that
# are reported rather than raised (``ERROR_TYPE_*``).
ERROR_TYPE = "error.type"
ERROR_TYPE_ENGINE = "engine_error"
ERROR_TYPE_TOOL = "tool_error"

# The span event ``Span.record_exception`` adds, with the OTel ``exception.*``
# attributes. ``exception.type`` and ``exception.escaped`` are bounded;
# message and stack trace are free text that can quote content, so sinks
# without content drop them (``EXCEPTION_CONTENT_ATTRIBUTES``).
EXCEPTION_EVENT_NAME = "exception"
EXCEPTION_TYPE = exception_attributes.EXCEPTION_TYPE
EXCEPTION_MESSAGE = exception_attributes.EXCEPTION_MESSAGE
EXCEPTION_STACKTRACE = exception_attributes.EXCEPTION_STACKTRACE
EXCEPTION_CONTENT_ATTRIBUTES = frozenset({EXCEPTION_MESSAGE, EXCEPTION_STACKTRACE})

# ---------------------------------------------------------------------------
# Engine span names and operations
# ---------------------------------------------------------------------------

OPERATION_CHAT = "chat"
OPERATION_EXECUTE_TOOL = "execute_tool"
SPAN_NAME_TURN = "rasa.turn"
# Templates, documentation only: the spans are named ``f"{operation} {target}"``.
SPAN_NAME_CHAT = "chat {model}"
SPAN_NAME_EXECUTE_TOOL = "execute_tool {tool}"
SPAN_NAME_ADVANCE_STEPS = "advance_steps"

# ---------------------------------------------------------------------------
# OTel GenAI attributes
# ---------------------------------------------------------------------------

GEN_AI_OPERATION_NAME = "gen_ai.operation.name"
GEN_AI_REQUEST_MODEL = "gen_ai.request.model"
GEN_AI_RESPONSE_MODEL = "gen_ai.response.model"
GEN_AI_USAGE_INPUT_TOKENS = "gen_ai.usage.input_tokens"
GEN_AI_USAGE_OUTPUT_TOKENS = "gen_ai.usage.output_tokens"
GEN_AI_TOOL_NAME = "gen_ai.tool.name"
GEN_AI_TOOL_CALL_ID = "gen_ai.tool.call.id"

# Content (Development status upstream).
GEN_AI_INPUT_MESSAGES = "gen_ai.input.messages"
GEN_AI_OUTPUT_MESSAGES = "gen_ai.output.messages"
GEN_AI_TOOL_DEFINITIONS = "gen_ai.tool.definitions"
GEN_AI_TOOL_CALL_ARGUMENTS = "gen_ai.tool.call.arguments"
GEN_AI_TOOL_CALL_RESULT = "gen_ai.tool.call.result"

# ---------------------------------------------------------------------------
# Rasa engine attributes
# ---------------------------------------------------------------------------

RASA_EVENT_IDS = "rasa.event.ids"
RASA_SKILL_ID = "rasa.skill.id"
RASA_LLM_ITERATION = "rasa.llm.iteration"
RASA_LLM_TOOL_NAMES = "rasa.llm.tool_names"
RASA_LLM_GATED_TOOL_NAMES = "rasa.llm.gated_tool_names"
RASA_LLM_RESPONSE_TOOL_NAMES = "rasa.llm.response.tool_names"
RASA_LLM_RESPONSE_TOOL_CALL_IDS = "rasa.llm.response.tool_call_ids"
RASA_LLM_TIME_TO_FIRST_TOKEN_MS = "rasa.llm.time_to_first_token_ms"
RASA_LLM_RESPONSE_DROPPED = "rasa.llm.response_dropped"
RASA_LLM_PURPOSE = "rasa.llm.purpose"
# ``rasa.llm.purpose`` values. Every ``chat`` span carries one.
LLM_PURPOSE_MAIN = "main"
LLM_PURPOSE_REPHRASE = "rephrase"
LLM_PURPOSE_CONFIRM_REPHRASE = "confirm_rephrase"
LLM_PURPOSE_FACT_DISCOVERY = "fact_discovery"

# Who requested an ``execute_tool`` span's tool: the model (an LLM tool call,
# with a ``gen_ai.tool.call.id``) or a deterministic ordered-block step (no
# tool call id).
RASA_TOOL_SOURCE = "rasa.tool.source"
RASA_TOOL_GATES = "rasa.tool.gates"
RASA_TOOL_LLM_INVOKABLE = "rasa.tool.llm_invokable"
RASA_SKILL_ACTIVE_ID = "rasa.skill.active.id"
RASA_SKILL_ACTIVE_BLOCK_ID = "rasa.skill.active.block_id"
RASA_SKILL_ACTIVE_STEP_ID = "rasa.skill.active.step_id"
RASA_SKILL_PENDING = "rasa.skill.pending"
RASA_SKILL_BLOCK_STATUSES = "rasa.skill.block_statuses"
RASA_SKILL_CONDITIONS = "rasa.skill.conditions"
RASA_SKILL_UNAVAILABLE = "rasa.skill.unavailable"
TOOL_SOURCE_MODEL = "model"
TOOL_SOURCE_STEP = "step"

# Terminal outcome of the turn on ``rasa.turn``. Same key and values as the
# ``rasa.turn.outcome`` metric attribute (``TurnOutcome`` in
# ``rasa.tracing.turn.attribute_values``).
RASA_TURN_OUTCOME = "rasa.turn.outcome"
# Engine-reported error message of the turn, also when the outcome is
# ``interrupted`` (interruption wins, the error is kept here).
RASA_TURN_ERROR = "rasa.turn.error"
# Ids of the events that interrupted the turn (e.g. the ``UserBargeIn`` of a
# voice barge-in). Minted before the event is appended, so an event that is
# never appended leaves an id that matches no event.
RASA_TURN_INTERRUPTED_BY_EVENT_IDS = "rasa.turn.interrupted_by_event_ids"
RASA_TURN_INPUT = "rasa.turn.input"
RASA_TURN_OUTPUT = "rasa.turn.output"

# ``true`` on a ``chat`` or ``execute_tool`` span whose call was aborted by a
# cancellation (e.g. a voice barge-in), whatever the operation.
RASA_CANCELLED = "rasa.cancelled"

# Turn latency breakdown keys are ``rasa.turn.latency.<name>_ms``.
RASA_TURN_LATENCY_PREFIX = "rasa.turn.latency."
TURN_LATENCY_NAMES = (
    "user_perceived_latency_ms",
    "llm_generation_before_first_output_ms",
    "first_agent_response_llm_time_to_first_token_ms",
    "first_agent_response_llm_total_generation_ms",
    "first_voice_response_tts_time_to_first_byte_ms",
    "rasa_processing_ms",
)

# Links into the Langfuse UI, set on ``rasa.turn`` when the Langfuse sink is
# attached and its project id is known. Rasa-owned, hence ``rasa.``: the
# ``langfuse.*`` namespace is Langfuse's own attribute mapping.
LANGFUSE_TRACE_URL = "rasa.langfuse.trace.url"
LANGFUSE_SESSION_URL = "rasa.langfuse.session.url"

# Span event on ``rasa.turn``: cancellation skipped committing a generated
# agent message.
EVENT_RESPONSE_DROPPED = "rasa.turn.response_dropped"
RASA_TURN_RESPONSE_DROPPED_IS_FILLER = "rasa.turn.response_dropped.is_filler"
RASA_TURN_RESPONSE_DROPPED_TEXT = "rasa.turn.response_dropped.text"

# ---------------------------------------------------------------------------
# Voice span names
# ---------------------------------------------------------------------------

# Rasa-owned span names follow the attribute rule: ``rasa.voice.`` plus a
# ``snake_case`` segment, so a voice trace reads ``rasa.voice.call`` >
# ``rasa.turn`` > ``rasa.voice.play_audio``.
SPAN_NAME_VOICE_CALL = "rasa.voice.call"
SPAN_NAME_CONNECT_ASR = "rasa.voice.connect_asr"
SPAN_NAME_CONNECT_TTS = "rasa.voice.connect_tts"
SPAN_NAME_DISCONNECT_ASR = "rasa.voice.disconnect_asr"
SPAN_NAME_DISCONNECT_TTS = "rasa.voice.disconnect_tts"
# One recovery of a provider connection that dropped mid-call; each attempt's
# `rasa.voice.connect_asr` / `rasa.voice.connect_tts` span nests under it.
SPAN_NAME_RECONNECT_ASR = "rasa.voice.reconnect_asr"
SPAN_NAME_RECONNECT_TTS = "rasa.voice.reconnect_tts"
SPAN_NAME_TRANSCRIBE_AUDIO = "rasa.voice.transcribe_audio"
SPAN_NAME_HANDLE_BARGE_IN = "rasa.voice.handle_barge_in"
SPAN_NAME_HANDLE_DTMF = "rasa.voice.handle_dtmf"
SPAN_NAME_HANDLE_SILENCE = "rasa.voice.handle_silence"
SPAN_NAME_SYNTHESIZE_SPEECH = "rasa.voice.synthesize_speech"
SPAN_NAME_PLAY_AUDIO = "rasa.voice.play_audio"
# Created only when channel-message processing fails.
SPAN_NAME_PROCESS_CHANNEL_MESSAGE = "rasa.voice.process_channel_message"
# Created only when composing a raw event through the handler graph fails.
SPAN_NAME_COMPOSE_EVENT = "rasa.voice.compose_event"

# ---------------------------------------------------------------------------
# Voice span-event names
# ---------------------------------------------------------------------------

EVENT_CALL_STARTED = "rasa.voice.call_started"
# Emitted when active call processing hands over to teardown, not when the
# call is fully torn down; the `rasa.voice.disconnect_asr` /
# `rasa.voice.disconnect_tts` spans cover that tail.
EVENT_CALL_ENDED = "rasa.voice.call_ended"
EVENT_DISCONNECT = "rasa.voice.disconnect"
# The agent requested a hangup (deferred until the goodbye audio drains).
EVENT_HANGUP_REQUESTED = "rasa.voice.hangup_requested"
EVENT_TURN_EVENT_ENQUEUED = "rasa.voice.turn_event_enqueued"
# A gated transcript entered barge-in classification; the verdict follows as
# its own event.
EVENT_BARGE_IN_ATTEMPTED = "rasa.voice.barge_in_attempted"
EVENT_BARGE_IN_ACCEPTED = "rasa.voice.barge_in_accepted"
EVENT_BARGE_IN_IGNORED = "rasa.voice.barge_in_ignored"
EVENT_BARGE_IN_FAILED = "rasa.voice.barge_in_failed"
EVENT_DTMF_STARTED = "rasa.voice.dtmf_started"
EVENT_DTMF_DIGIT = "rasa.voice.dtmf_digit"
EVENT_DTMF_ACCEPTED = "rasa.voice.dtmf_accepted"
EVENT_DTMF_IGNORED = "rasa.voice.dtmf_ignored"
EVENT_DTMF_TIMEOUT = "rasa.voice.dtmf_timeout"
EVENT_SILENCE_DETECTED = "rasa.voice.silence_detected"
EVENT_SILENCE_ACCEPTED = "rasa.voice.silence_accepted"
EVENT_TRANSCRIPT_REJECTED = "rasa.voice.transcript_rejected"
EVENT_FILLER_SENT = "rasa.voice.filler_sent"
EVENT_PARTIAL_TRANSCRIPT = "rasa.voice.partial_transcript"
EVENT_FINAL_TRANSCRIPT = "rasa.voice.final_transcript"
EVENT_ASR_ERROR = "rasa.voice.asr_error"
EVENT_ASR_CLOSED_BY_PROVIDER = "rasa.voice.asr_closed_by_provider"
EVENT_RECONNECT_BACKOFF = "rasa.voice.reconnect.backoff"
EVENT_TTS_REQUEST = "rasa.voice.tts_request"
EVENT_TTS_CACHE_HIT = "rasa.voice.tts_cache_hit"
EVENT_TTS_FIRST_AUDIO_GENERATED = "rasa.voice.tts_first_audio_generated"
EVENT_TTS_COMPLETE = "rasa.voice.tts_complete"
EVENT_TTS_ERROR = "rasa.voice.tts_error"
EVENT_PLAYBACK_START = "rasa.voice.playback_start"
EVENT_PLAYBACK_FINISHED = "rasa.voice.playback_finished"
EVENT_PLAYBACK_CANCELLED = "rasa.voice.playback_cancelled"
EVENT_PLAYBACK_INTERRUPTED = "rasa.voice.playback_interrupted"

# ---------------------------------------------------------------------------
# Voice attributes
# ---------------------------------------------------------------------------

# The channel's call identifier (e.g. a Twilio CallSid), which may differ from
# the tracker key in rasa.conversation.id.
VOICE_CHANNEL_CALL_ID = "rasa.voice.channel.call_id"
VOICE_CHANNEL_NAME = "rasa.voice.channel.name"
VOICE_LOCALE = "rasa.voice.locale"
# True on mid-call `rasa.voice.connect_asr` / `rasa.voice.connect_tts` spans (a
# language switch or a recovery) rather than the initial call setup.
VOICE_CONNECT_RECONNECT = "rasa.voice.connect.reconnect"

# On `rasa.voice.reconnect_asr` / `rasa.voice.reconnect_tts` spans.
VOICE_RECONNECT_CAUSE = "rasa.voice.reconnect.cause"
# Absent when no close frame arrived, i.e. the TCP connection dropped.
VOICE_RECONNECT_CLOSE_CODE = "rasa.voice.reconnect.close_code"
VOICE_RECONNECT_MAX_ATTEMPTS = "rasa.voice.reconnect.max_attempts"
VOICE_RECONNECT_ATTEMPTS = "rasa.voice.reconnect.attempts"
# `succeeded`, `exhausted` or `failed` (non-retryable error).
VOICE_RECONNECT_OUTCOME = "rasa.voice.reconnect.outcome"

# On per-attempt `rasa.voice.connect_asr` / `rasa.voice.connect_tts` spans and
# backoff events.
VOICE_RECONNECT_ATTEMPT = "rasa.voice.reconnect.attempt"
VOICE_RECONNECT_ATTEMPT_TIMEOUT_MS = "rasa.voice.reconnect.attempt_timeout_ms"
VOICE_RECONNECT_DELAY_MS = "rasa.voice.reconnect.delay_ms"

# On the `rasa.voice.asr_closed_by_provider` event.
VOICE_ASR_CLOSE_CODE = "rasa.voice.asr.close_code"
VOICE_ASR_CLOSE_REASON = "rasa.voice.asr.close_reason"

# Safe provider config: never secrets or full URLs.
VOICE_ASR_PROVIDER = "rasa.voice.asr.provider"
VOICE_ASR_MODEL = "rasa.voice.asr.model"
VOICE_ASR_LANGUAGE = "rasa.voice.asr.language"
VOICE_ASR_REQUEST_ID = "rasa.voice.asr.request_id"
VOICE_TTS_PROVIDER = "rasa.voice.tts.provider"
VOICE_TTS_MODEL = "rasa.voice.tts.model"
VOICE_TTS_LANGUAGE = "rasa.voice.tts.language"
VOICE_TTS_CACHE_HIT = "rasa.voice.tts.cache_hit"
VOICE_TTS_AUDIO_SOURCE = "rasa.voice.tts.audio_source"
TTS_AUDIO_SOURCE_CACHED = "cached"
TTS_AUDIO_SOURCE_FALLBACK = "fallback"
TTS_AUDIO_SOURCE_GENERATED = "generated"

# Stamped on the engine's ``rasa.turn`` span in voice calls.
VOICE_TURN_INDEX = "rasa.voice.turn.index"
# Whether the audio of the turn's first spoken message came from the TTS cache.
VOICE_TTS_FIRST_RESPONSE_CACHE_HIT = "rasa.voice.tts.first_response_cache_hit"
VOICE_INTERRUPTED = "rasa.voice.interrupted"
# Response/template name of a filler message (e.g. `utter_ack_processing`), a
# developer-controlled token, absent for LLM-generated fillers.
VOICE_FILLER_RESPONSE_NAME = "rasa.voice.filler.response_name"

VOICE_QUEUE_SIZE = "rasa.voice.queue.size"
# Class name of the turn event flowing through the composer (e.g.
# `UserDTMFInput`).
VOICE_TURN_EVENT_TYPE = "rasa.voice.turn_event.type"

# Barge-in settings resolved for the call from the channel and agent.yml.
VOICE_BARGE_IN_ENABLED = "rasa.voice.barge_in.enabled"
VOICE_BARGE_IN_MIN_WORDS = "rasa.voice.barge_in.min_words"
VOICE_BARGE_IN_BACKCHANNEL_THRESHOLD = "rasa.voice.barge_in.backchannel_threshold"
VOICE_BARGE_IN_BACKCHANNEL_CLASSIFIER = "rasa.voice.barge_in.backchannel_classifier"
VOICE_BARGE_IN_COOLDOWN_MAX_INTERRUPTIONS = (
    "rasa.voice.barge_in.cooldown.max_interruptions"
)
VOICE_BARGE_IN_COOLDOWN_WINDOW = "rasa.voice.barge_in.cooldown.window"
VOICE_BARGE_IN_COOLDOWN_DURATION = "rasa.voice.barge_in.cooldown.duration"
VOICE_BARGE_IN_COOLDOWN_SCOPE = "rasa.voice.barge_in.cooldown.scope"
VOICE_BARGE_IN_REASON = "rasa.voice.barge_in.reason"
VOICE_BARGE_IN_AUDIO_WAS_ACTIVE = "rasa.voice.barge_in.audio_was_active"
VOICE_TRANSCRIPT_REJECTION_REASON = "rasa.voice.transcript_rejection.reason"
# Digits buffered after handling the keypress: a count, never the values.
VOICE_DTMF_BUFFER_LENGTH = "rasa.voice.dtmf.buffer_length"
# Silence timeout that elapsed, in seconds (a config value, not a measurement).
VOICE_SILENCE_TIMEOUT_S = "rasa.voice.silence.timeout_s"
# Seconds from arming the watcher to the timeout firing (a measured duration).
VOICE_SILENCE_WAITED_S = "rasa.voice.silence.waited_s"
# Where the timeout in effect came from: "step" when the step being answered
# sets it, otherwise "channel", "agent", or "default".
VOICE_SILENCE_TIMEOUT_SOURCE = "rasa.voice.silence.timeout_source"
# On the silence turn's ``rasa.turn`` span: consecutive timeouts counted,
# including this one, and the action taken (`check_in` or `hangup`).
VOICE_SILENCE_COUNT = "rasa.voice.silence.count"
VOICE_SILENCE_ACTION = "rasa.voice.silence.action"
VOICE_LATENCY_TTS_FIRST_BYTE_MS = "rasa.voice.latency.tts_first_byte_ms"
PARTIAL_TRANSCRIPT_COUNT = "rasa.voice.partial_transcript.count"

AUDIO_BYTES_TOTAL = "rasa.voice.audio.bytes.total"
AUDIO_CHUNK_COUNT = "rasa.voice.audio.chunk.count"
AUDIO_INPUT_BYTES_TOTAL = "rasa.voice.audio.input.bytes.total"
AUDIO_INPUT_CHUNK_COUNT = "rasa.voice.audio.input.chunk.count"
AUDIO_OUTPUT_BYTES_TOTAL = "rasa.voice.audio.output.bytes.total"
AUDIO_OUTPUT_CHUNK_COUNT = "rasa.voice.audio.output.chunk.count"

# Voice content. Raw audio, partial transcripts and DTMF digits are never
# recorded at all.
VOICE_TRANSCRIPT_FINAL = "rasa.voice.transcript.final"
VOICE_BARGE_IN_TRANSCRIPT = "rasa.voice.barge_in.transcript"
VOICE_TTS_TEXT = "rasa.voice.tts.text"
VOICE_FILLER_TEXT = "rasa.voice.filler.text"
VOICE_PLAYBACK_TEXT = "rasa.voice.playback.text"

# ---------------------------------------------------------------------------
# Content registries
# ---------------------------------------------------------------------------

GENAI_CONTENT_ATTRIBUTES = frozenset(
    {
        GEN_AI_INPUT_MESSAGES,
        GEN_AI_OUTPUT_MESSAGES,
        GEN_AI_TOOL_DEFINITIONS,
        GEN_AI_TOOL_CALL_ARGUMENTS,
        GEN_AI_TOOL_CALL_RESULT,
        RASA_TURN_INPUT,
        RASA_TURN_OUTPUT,
    }
)

VOICE_CONTENT_ATTRIBUTES = frozenset(
    {
        VOICE_TRANSCRIPT_FINAL,
        VOICE_BARGE_IN_TRANSCRIPT,
        VOICE_TTS_TEXT,
        VOICE_FILLER_TEXT,
        VOICE_PLAYBACK_TEXT,
        RASA_TURN_RESPONSE_DROPPED_TEXT,
    }
)

# Every content attribute key, on spans and on span events alike.
CONTENT_ATTRIBUTES = GENAI_CONTENT_ATTRIBUTES | VOICE_CONTENT_ATTRIBUTES

# ---------------------------------------------------------------------------
# Metrics (OTel Metrics API), exported whenever a `metrics:` endpoint is
# configured, independently of tracing
# ---------------------------------------------------------------------------

METRIC_TURN_DURATION = "rasa.turn.duration"
METRIC_TURN_TIME_TO_FIRST_OUTPUT = "rasa.turn.time_to_first_output"
METRIC_VOICE_CALL_DURATION = "rasa.voice.call.duration"
METRIC_VOICE_TTS_TIME_TO_FIRST_AUDIO = "rasa.voice.tts.time_to_first_audio"
METRIC_VOICE_TTS_SYNTHESIS_DURATION = "rasa.voice.tts.synthesis.duration"
METRIC_VOICE_PLAYBACK_DURATION = "rasa.voice.playback.duration"
METRIC_VOICE_OPERATION_FAILURES = "rasa.voice.operation.failures"
METRIC_VOICE_BARGE_IN_DECISIONS = "rasa.voice.barge_in.decisions"
METRIC_VOICE_DTMF_DECISIONS = "rasa.voice.dtmf.decisions"
METRIC_VOICE_SILENCE_TIMEOUTS = "rasa.voice.silence_timeouts"
METRIC_VOICE_AUDIO_BYTES = "rasa.voice.audio.bytes"
METRIC_PRIVACY_DROPPED_SAVES = "rasa.privacy.live_anonymization.dropped_saves"
METRIC_PRIVACY_ALL_WORKERS_STUCK = "rasa.privacy.live_anonymization.all_workers_stuck"

# Metric attribute values are short developer-controlled tokens (enums, engine
# names, exception class names, booleans, config values); ids, content, model
# names, URLs and exception messages never are. SDK Views enforce
# per-instrument allowlists on top.
METRIC_ATTR_TURN_INPUT_TYPE = "rasa.turn.input.type"
METRIC_ATTR_TURN_OUTPUT_TYPE = "rasa.turn.output.type"
METRIC_ATTR_TURN_OUTCOME = "rasa.turn.outcome"
METRIC_ATTR_PRIVACY_DROP_REASON = "rasa.privacy.drop_reason"
METRIC_ATTR_COMPONENT = "rasa.voice.component"
METRIC_ATTR_OPERATION = "rasa.voice.operation"
METRIC_ATTR_PROVIDER = "rasa.voice.provider"
METRIC_ATTR_OUTCOME = "rasa.voice.outcome"
METRIC_ATTR_REASON = "rasa.voice.reason"
METRIC_ATTR_ERROR_TYPE = "rasa.voice.error_type"
METRIC_ATTR_AUDIO_DIRECTION = "rasa.voice.audio.direction"
METRIC_ATTR_TTS_CACHE_HIT = "rasa.voice.tts.cache_hit"
METRIC_ATTR_SILENCE_TIMEOUT_S = "rasa.voice.silence.timeout_s"

# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

KIND_SPAN = "span"
KIND_ATTRIBUTE = "attribute"
KIND_EVENT = "event"
KIND_METRIC = "metric"
KIND_METRIC_ATTRIBUTE = "metric_attribute"

TYPE_STRING = "string"
TYPE_INT = "int"
TYPE_DOUBLE = "double"
TYPE_BOOL = "bool"
TYPE_STRING_ARRAY = "string[]"
TYPE_HISTOGRAM_SECONDS = "histogram (s)"
TYPE_COUNTER = "counter"


class SemconvEntry(BaseModel):
    """One emitted name and where it appears.

    Attributes:
        name: The span name, event name, attribute key or metric name.
        kind: One of the ``KIND_*`` values.
        type: Value type of an attribute (``TYPE_*``), instrument type of a
            metric, ``None`` for spans and events.
        scope: Instrumentation scope (tracer or meter name) of a span or a
            metric.
        spans: Span names an attribute or event appears on.
        events: For attributes recorded on span events, the event names.
        description: What the name means.
    """

    model_config = ConfigDict(frozen=True)

    name: str
    kind: str
    type: Optional[str] = None
    scope: Optional[str] = None
    spans: Tuple[str, ...] = ()
    events: Tuple[str, ...] = ()
    description: str


_ENGINE_SPANS = (
    SPAN_NAME_TURN,
    SPAN_NAME_CHAT,
    SPAN_NAME_EXECUTE_TOOL,
    SPAN_NAME_ADVANCE_STEPS,
)
_TOOL_SPANS = (SPAN_NAME_EXECUTE_TOOL,)
_ADVANCE_STEPS_SPANS = (SPAN_NAME_ADVANCE_STEPS,)
_CHAT_SPANS = (SPAN_NAME_CHAT,)
_TURN_SPANS = (SPAN_NAME_TURN,)
_VOICE_SPANS = (
    SPAN_NAME_VOICE_CALL,
    SPAN_NAME_CONNECT_ASR,
    SPAN_NAME_CONNECT_TTS,
    SPAN_NAME_DISCONNECT_ASR,
    SPAN_NAME_DISCONNECT_TTS,
    SPAN_NAME_RECONNECT_ASR,
    SPAN_NAME_RECONNECT_TTS,
    SPAN_NAME_TRANSCRIBE_AUDIO,
    SPAN_NAME_HANDLE_BARGE_IN,
    SPAN_NAME_HANDLE_DTMF,
    SPAN_NAME_HANDLE_SILENCE,
    SPAN_NAME_SYNTHESIZE_SPEECH,
    SPAN_NAME_PLAY_AUDIO,
    SPAN_NAME_PROCESS_CHANNEL_MESSAGE,
    SPAN_NAME_COMPOSE_EVENT,
)
_ASR_SPANS = (
    SPAN_NAME_CONNECT_ASR,
    SPAN_NAME_DISCONNECT_ASR,
    SPAN_NAME_RECONNECT_ASR,
    SPAN_NAME_TRANSCRIBE_AUDIO,
)
_TTS_SPANS = (
    SPAN_NAME_CONNECT_TTS,
    SPAN_NAME_DISCONNECT_TTS,
    SPAN_NAME_RECONNECT_TTS,
    SPAN_NAME_SYNTHESIZE_SPEECH,
)
_CONNECT_SPANS = (SPAN_NAME_CONNECT_ASR, SPAN_NAME_CONNECT_TTS)
_RECONNECT_SPANS = (SPAN_NAME_RECONNECT_ASR, SPAN_NAME_RECONNECT_TTS)
_COMPOSER_EVENT_SPANS = ("current span",)


def _span(name: str, scope: str, description: str) -> SemconvEntry:
    return SemconvEntry(name=name, kind=KIND_SPAN, scope=scope, description=description)


def _attribute(
    name: str,
    value_type: str,
    spans: Tuple[str, ...],
    description: str,
    events: Tuple[str, ...] = (),
) -> SemconvEntry:
    return SemconvEntry(
        name=name,
        kind=KIND_ATTRIBUTE,
        type=value_type,
        spans=spans,
        events=events,
        description=description,
    )


def _event(name: str, spans: Tuple[str, ...], description: str) -> SemconvEntry:
    return SemconvEntry(
        name=name, kind=KIND_EVENT, spans=spans, description=description
    )


def _metric(name: str, instrument: str, description: str) -> SemconvEntry:
    if name.startswith("rasa.turn."):
        scope = TURN_METER_NAME
    elif name.startswith("rasa.privacy."):
        scope = PRIVACY_METER_NAME
    else:
        scope = VOICE_METER_NAME
    return SemconvEntry(
        name=name,
        kind=KIND_METRIC,
        type=instrument,
        scope=scope,
        description=description,
    )


def _metric_attribute(name: str, description: str) -> SemconvEntry:
    return SemconvEntry(
        name=name, kind=KIND_METRIC_ATTRIBUTE, type=TYPE_STRING, description=description
    )


_SPAN_ENTRIES = (
    _span(SPAN_NAME_TURN, GENAI_TRACER_NAME, "One engine turn (INTERNAL)."),
    _span(SPAN_NAME_CHAT, GENAI_TRACER_NAME, "One LLM call (CLIENT)."),
    _span(
        SPAN_NAME_EXECUTE_TOOL,
        GENAI_TRACER_NAME,
        "One tool call, model-requested or run by an ordered-block step (INTERNAL).",
    ),
    _span(
        SPAN_NAME_ADVANCE_STEPS,
        GENAI_TRACER_NAME,
        "One deterministic phase of the engine loop, the ordered-block steps run "
        "before an LLM call, carrying the skill state it left behind (INTERNAL).",
    ),
    _span(SPAN_NAME_VOICE_CALL, VOICE_TRACER_NAME, "Root span of one voice call."),
    _span(SPAN_NAME_CONNECT_ASR, VOICE_TRACER_NAME, "Opening the ASR connection."),
    _span(SPAN_NAME_CONNECT_TTS, VOICE_TRACER_NAME, "Opening the TTS connection."),
    _span(SPAN_NAME_DISCONNECT_ASR, VOICE_TRACER_NAME, "Closing the ASR connection."),
    _span(SPAN_NAME_DISCONNECT_TTS, VOICE_TRACER_NAME, "Closing the TTS connection."),
    _span(
        SPAN_NAME_RECONNECT_ASR,
        VOICE_TRACER_NAME,
        "Recovering an ASR connection that dropped mid-call.",
    ),
    _span(
        SPAN_NAME_RECONNECT_TTS,
        VOICE_TRACER_NAME,
        "Recovering a TTS connection that dropped mid-call.",
    ),
    _span(
        SPAN_NAME_TRANSCRIBE_AUDIO,
        VOICE_TRACER_NAME,
        "Transcribing one user utterance.",
    ),
    _span(
        SPAN_NAME_HANDLE_BARGE_IN, VOICE_TRACER_NAME, "Classifying a barge-in attempt."
    ),
    _span(SPAN_NAME_HANDLE_DTMF, VOICE_TRACER_NAME, "Handling DTMF input."),
    _span(SPAN_NAME_HANDLE_SILENCE, VOICE_TRACER_NAME, "Handling a silence timeout."),
    _span(
        SPAN_NAME_SYNTHESIZE_SPEECH,
        VOICE_TRACER_NAME,
        "Synthesizing one agent message.",
    ),
    _span(SPAN_NAME_PLAY_AUDIO, VOICE_TRACER_NAME, "Playing one agent message."),
    _span(
        SPAN_NAME_PROCESS_CHANNEL_MESSAGE,
        VOICE_TRACER_NAME,
        "Created only when channel-message processing fails.",
    ),
    _span(
        SPAN_NAME_COMPOSE_EVENT,
        VOICE_TRACER_NAME,
        "Created only when composing a raw event through the handler graph fails.",
    ),
)

_GENAI_ATTRIBUTE_ENTRIES = (
    _attribute(
        RASA_CONVERSATION_ID,
        TYPE_STRING,
        _ENGINE_SPANS + _VOICE_SPANS,
        "Tracker sender_id of the conversation.",
    ),
    _attribute(
        RASA_TURN_ID,
        TYPE_STRING,
        _ENGINE_SPANS,
        "Triggering UserUttered.message_id, or a fresh uuid hex for engine-driven "
        "turns.",
    ),
    _attribute(
        RASA_EVENT_IDS,
        TYPE_STRING_ARRAY,
        _ENGINE_SPANS,
        "Ids of the tracker events the span produced, in append order.",
    ),
    _attribute(
        ERROR_TYPE,
        TYPE_STRING,
        _ENGINE_SPANS + _VOICE_SPANS,
        "Failure class on ERROR spans: exception class name, engine_error or "
        "tool_error.",
    ),
    _attribute(
        GEN_AI_OPERATION_NAME,
        TYPE_STRING,
        _CHAT_SPANS + _TOOL_SPANS,
        "chat or execute_tool.",
    ),
    _attribute(GEN_AI_REQUEST_MODEL, TYPE_STRING, _CHAT_SPANS, "Configured model."),
    _attribute(
        GEN_AI_RESPONSE_MODEL, TYPE_STRING, _CHAT_SPANS, "Provider-reported model."
    ),
    _attribute(GEN_AI_USAGE_INPUT_TOKENS, TYPE_INT, _CHAT_SPANS, "Prompt tokens."),
    _attribute(GEN_AI_USAGE_OUTPUT_TOKENS, TYPE_INT, _CHAT_SPANS, "Completion tokens."),
    _attribute(
        GEN_AI_INPUT_MESSAGES,
        TYPE_STRING,
        _CHAT_SPANS,
        "JSON: OpenAI-format message list.",
    ),
    _attribute(
        GEN_AI_OUTPUT_MESSAGES,
        TYPE_STRING,
        _CHAT_SPANS,
        "JSON: assistant message including tool calls.",
    ),
    _attribute(
        GEN_AI_TOOL_DEFINITIONS, TYPE_STRING, _CHAT_SPANS, "JSON: tool schemas."
    ),
    _attribute(GEN_AI_TOOL_NAME, TYPE_STRING, _TOOL_SPANS, "Tool name."),
    _attribute(
        GEN_AI_TOOL_CALL_ID,
        TYPE_STRING,
        _TOOL_SPANS,
        "Provider tool-call id; model-requested calls only.",
    ),
    _attribute(
        GEN_AI_TOOL_CALL_ARGUMENTS, TYPE_STRING, _TOOL_SPANS, "JSON: tool arguments."
    ),
    _attribute(GEN_AI_TOOL_CALL_RESULT, TYPE_STRING, _TOOL_SPANS, "JSON: tool result."),
    _attribute(
        RASA_SKILL_ID, TYPE_STRING, _CHAT_SPANS + _TOOL_SPANS, "Active skill, if any."
    ),
    _attribute(
        RASA_LLM_ITERATION,
        TYPE_INT,
        _CHAT_SPANS + _ADVANCE_STEPS_SPANS,
        "Zero-based index of the call, or deterministic phase, within the "
        "turn's LLM/tool loop.",
    ),
    _attribute(
        RASA_SKILL_ACTIVE_ID,
        TYPE_STRING,
        _ADVANCE_STEPS_SPANS,
        "Skill whose frame is live after the phase; absent while routing.",
    ),
    _attribute(
        RASA_SKILL_ACTIVE_BLOCK_ID,
        TYPE_STRING,
        _ADVANCE_STEPS_SPANS,
        "Compiled ordered-block id (<skill>__<block>) the engine is running.",
    ),
    _attribute(
        RASA_SKILL_ACTIVE_STEP_ID,
        TYPE_STRING,
        _ADVANCE_STEPS_SPANS,
        "Step the active block is on, when it is on one.",
    ),
    _attribute(
        RASA_SKILL_PENDING,
        TYPE_STRING,
        _ADVANCE_STEPS_SPANS,
        "JSON list of {skill_id, name}: skills parked behind an unmet "
        "precondition, bottom to top.",
    ),
    _attribute(
        RASA_SKILL_BLOCK_STATUSES,
        TYPE_STRING,
        _ADVANCE_STEPS_SPANS,
        "JSON map of compiled ordered-block id to active, completed or inactive, "
        "across the catalog.",
    ),
    _attribute(
        RASA_SKILL_CONDITIONS,
        TYPE_STRING,
        _ADVANCE_STEPS_SPANS,
        "JSON map of each condition expression reachable from the active skill "
        "to its evaluation (false on evaluation failure).",
    ),
    _attribute(
        RASA_SKILL_UNAVAILABLE,
        TYPE_STRING,
        _ADVANCE_STEPS_SPANS,
        "JSON list of skill ids off for this session: unavailable: true, or an "
        "unavailable condition that holds for the session's memory.",
    ),
    _attribute(
        RASA_TOOL_GATES,
        TYPE_STRING,
        _ADVANCE_STEPS_SPANS,
        "JSON map of tool name to whether its gate currently offers it to the "
        "model; empty while routing.",
    ),
    _attribute(
        RASA_TOOL_LLM_INVOKABLE,
        TYPE_STRING,
        _ADVANCE_STEPS_SPANS,
        "JSON map of tool name to whether the model may call it (false = "
        "step-only, set by llm_invokable: false); empty while routing.",
    ),
    _attribute(
        RASA_LLM_PURPOSE,
        TYPE_STRING,
        _CHAT_SPANS,
        "main, rephrase, confirm_rephrase or fact_discovery.",
    ),
    _attribute(
        RASA_LLM_TOOL_NAMES,
        TYPE_STRING_ARRAY,
        _CHAT_SPANS,
        "Tools offered to the call.",
    ),
    _attribute(
        RASA_LLM_GATED_TOOL_NAMES,
        TYPE_STRING_ARRAY,
        _CHAT_SPANS,
        "Declared tools withheld because their gate is inactive.",
    ),
    _attribute(
        RASA_LLM_RESPONSE_TOOL_NAMES,
        TYPE_STRING_ARRAY,
        _CHAT_SPANS,
        "Tools the response called.",
    ),
    _attribute(
        RASA_LLM_RESPONSE_TOOL_CALL_IDS,
        TYPE_STRING_ARRAY,
        _CHAT_SPANS,
        "Provider tool-call ids of the response.",
    ),
    _attribute(
        RASA_LLM_RESPONSE_DROPPED,
        TYPE_BOOL,
        _CHAT_SPANS,
        "True when the user spoke during the call and the response was discarded "
        "instead of applied (voice).",
    ),
    _attribute(
        RASA_LLM_TIME_TO_FIRST_TOKEN_MS,
        TYPE_DOUBLE,
        _CHAT_SPANS,
        "Time to first token; streamed responses only.",
    ),
    _attribute(
        RASA_CANCELLED,
        TYPE_BOOL,
        _CHAT_SPANS + _TOOL_SPANS,
        "true when the call was aborted by a cancellation.",
    ),
    _attribute(RASA_TOOL_SOURCE, TYPE_STRING, _TOOL_SPANS, "model or step."),
    _attribute(
        RASA_TURN_OUTCOME,
        TYPE_STRING,
        _TURN_SPANS,
        "completed, interrupted, cancelled or error.",
    ),
    _attribute(
        RASA_TURN_ERROR, TYPE_STRING, _TURN_SPANS, "Engine-reported error message."
    ),
    _attribute(
        RASA_TURN_INTERRUPTED_BY_EVENT_IDS,
        TYPE_STRING_ARRAY,
        _TURN_SPANS,
        "Ids of the events that interrupted the turn.",
    ),
    _attribute(
        RASA_TURN_INPUT,
        TYPE_STRING,
        _TURN_SPANS,
        "Content: the user text the turn answers; absent for engine-driven turns.",
    ),
    _attribute(
        RASA_TURN_OUTPUT,
        TYPE_STRING,
        _TURN_SPANS,
        "Content: JSON list of the agent messages the turn sent.",
    ),
    _attribute(
        LANGFUSE_TRACE_URL,
        TYPE_STRING,
        _TURN_SPANS,
        "Link to the turn's (or voice call's) Langfuse trace.",
    ),
    _attribute(
        LANGFUSE_SESSION_URL,
        TYPE_STRING,
        _TURN_SPANS,
        "Link to the conversation's Langfuse session.",
    ),
    *(
        _attribute(
            f"{RASA_TURN_LATENCY_PREFIX}{latency_name}",
            TYPE_DOUBLE,
            _TURN_SPANS,
            "Turn latency breakdown value.",
        )
        for latency_name in TURN_LATENCY_NAMES
    ),
    _attribute(
        RASA_TURN_RESPONSE_DROPPED_IS_FILLER,
        TYPE_BOOL,
        _TURN_SPANS,
        "Whether the dropped message was a filler.",
        events=(EVENT_RESPONSE_DROPPED,),
    ),
    _attribute(
        RASA_TURN_RESPONSE_DROPPED_TEXT,
        TYPE_STRING,
        _TURN_SPANS,
        "Text of the dropped message.",
        events=(EVENT_RESPONSE_DROPPED,),
    ),
)

_VOICE_ATTRIBUTE_ENTRIES = (
    _attribute(
        VOICE_CHANNEL_CALL_ID,
        TYPE_STRING,
        _VOICE_SPANS + _TURN_SPANS,
        "Channel call identifier (e.g. a Twilio CallSid).",
    ),
    _attribute(
        VOICE_CHANNEL_NAME, TYPE_STRING, (SPAN_NAME_VOICE_CALL,), "Voice channel name."
    ),
    _attribute(
        VOICE_LOCALE,
        TYPE_STRING,
        (SPAN_NAME_VOICE_CALL, *_ASR_SPANS, *_TTS_SPANS),
        "Rasa language key of the call.",
    ),
    _attribute(
        VOICE_CONNECT_RECONNECT,
        TYPE_BOOL,
        _CONNECT_SPANS,
        "true for a mid-call reconnect.",
    ),
    _attribute(
        VOICE_RECONNECT_CAUSE,
        TYPE_STRING,
        _RECONNECT_SPANS,
        "Why the connection is being replaced.",
    ),
    _attribute(
        VOICE_RECONNECT_CLOSE_CODE,
        TYPE_INT,
        _RECONNECT_SPANS,
        "WebSocket close code received with the drop; absent when the TCP "
        "connection dropped without a close frame.",
    ),
    _attribute(
        VOICE_RECONNECT_MAX_ATTEMPTS,
        TYPE_INT,
        _RECONNECT_SPANS,
        "Configured attempt limit.",
    ),
    _attribute(
        VOICE_RECONNECT_ATTEMPTS,
        TYPE_INT,
        _RECONNECT_SPANS,
        "Attempts made before the recovery ended.",
    ),
    _attribute(
        VOICE_RECONNECT_OUTCOME,
        TYPE_STRING,
        _RECONNECT_SPANS,
        "succeeded, exhausted or failed (non-retryable error).",
    ),
    _attribute(
        VOICE_RECONNECT_ATTEMPT,
        TYPE_INT,
        _CONNECT_SPANS + _RECONNECT_SPANS,
        "Number of the reconnect attempt.",
        events=(EVENT_RECONNECT_BACKOFF,),
    ),
    _attribute(
        VOICE_RECONNECT_ATTEMPT_TIMEOUT_MS,
        TYPE_INT,
        _CONNECT_SPANS,
        "Timeout of the reconnect attempt.",
    ),
    _attribute(
        VOICE_RECONNECT_DELAY_MS,
        TYPE_INT,
        _RECONNECT_SPANS,
        "Wait before the attempt.",
        events=(EVENT_RECONNECT_BACKOFF,),
    ),
    _attribute(
        VOICE_ASR_CLOSE_CODE,
        TYPE_INT,
        _COMPOSER_EVENT_SPANS,
        "WebSocket close code the ASR provider sent.",
        events=(EVENT_ASR_CLOSED_BY_PROVIDER,),
    ),
    _attribute(
        VOICE_ASR_CLOSE_REASON,
        TYPE_STRING,
        _COMPOSER_EVENT_SPANS,
        "Close reason the ASR provider sent.",
        events=(EVENT_ASR_CLOSED_BY_PROVIDER,),
    ),
    _attribute(
        VOICE_ASR_PROVIDER,
        TYPE_STRING,
        (SPAN_NAME_VOICE_CALL, *_ASR_SPANS),
        "ASR engine name.",
    ),
    _attribute(VOICE_ASR_MODEL, TYPE_STRING, _ASR_SPANS, "ASR model."),
    _attribute(VOICE_ASR_LANGUAGE, TYPE_STRING, _ASR_SPANS, "ASR engine language key."),
    _attribute(
        VOICE_ASR_REQUEST_ID,
        TYPE_STRING,
        _ASR_SPANS,
        "Vendor request id of the ASR session, when the engine reports one.",
    ),
    _attribute(
        VOICE_TTS_PROVIDER,
        TYPE_STRING,
        (SPAN_NAME_VOICE_CALL, *_TTS_SPANS),
        "TTS engine name.",
    ),
    _attribute(VOICE_TTS_MODEL, TYPE_STRING, _TTS_SPANS, "TTS model."),
    _attribute(VOICE_TTS_LANGUAGE, TYPE_STRING, _TTS_SPANS, "TTS engine language key."),
    _attribute(
        VOICE_TTS_CACHE_HIT,
        TYPE_BOOL,
        (SPAN_NAME_SYNTHESIZE_SPEECH,),
        "Whether the audio came from the TTS cache.",
    ),
    _attribute(
        VOICE_TTS_AUDIO_SOURCE,
        TYPE_STRING,
        (SPAN_NAME_SYNTHESIZE_SPEECH,),
        "cached, fallback or generated.",
        events=(EVENT_TTS_FIRST_AUDIO_GENERATED,),
    ),
    _attribute(
        VOICE_LATENCY_TTS_FIRST_BYTE_MS,
        TYPE_DOUBLE,
        (SPAN_NAME_SYNTHESIZE_SPEECH,),
        "Synthesis request to first audio byte.",
    ),
    _attribute(
        VOICE_TURN_INDEX, TYPE_INT, _TURN_SPANS, "1-based turn index within the call."
    ),
    _attribute(
        VOICE_INTERRUPTED,
        TYPE_BOOL,
        (SPAN_NAME_PLAY_AUDIO,),
        "true when the playback was interrupted.",
    ),
    _attribute(
        VOICE_FILLER_RESPONSE_NAME,
        TYPE_STRING,
        _TURN_SPANS,
        "Response name of a templated filler message.",
        events=(EVENT_FILLER_SENT,),
    ),
    _attribute(
        VOICE_FILLER_TEXT,
        TYPE_STRING,
        _TURN_SPANS,
        "Text of a filler message.",
        events=(EVENT_FILLER_SENT,),
    ),
    _attribute(
        VOICE_QUEUE_SIZE,
        TYPE_INT,
        _COMPOSER_EVENT_SPANS,
        "Turn event queue size after enqueueing.",
        events=(EVENT_TURN_EVENT_ENQUEUED,),
    ),
    _attribute(
        VOICE_TURN_EVENT_TYPE,
        TYPE_STRING,
        (SPAN_NAME_COMPOSE_EVENT, *_COMPOSER_EVENT_SPANS),
        "Class name of the turn event.",
        events=(EVENT_TURN_EVENT_ENQUEUED,),
    ),
    _attribute(
        VOICE_BARGE_IN_ENABLED,
        TYPE_BOOL,
        (SPAN_NAME_VOICE_CALL,),
        "Whether barge-in is enabled for the call.",
    ),
    _attribute(
        VOICE_BARGE_IN_MIN_WORDS,
        TYPE_INT,
        (SPAN_NAME_VOICE_CALL,),
        "Minimum words for a barge-in, when barge-in is enabled.",
    ),
    _attribute(
        VOICE_BARGE_IN_BACKCHANNEL_THRESHOLD,
        TYPE_DOUBLE,
        (SPAN_NAME_VOICE_CALL,),
        "Backchannel threshold, when barge-in is enabled.",
    ),
    _attribute(
        VOICE_BARGE_IN_BACKCHANNEL_CLASSIFIER,
        TYPE_BOOL,
        (SPAN_NAME_VOICE_CALL,),
        "Whether the backchannel classifier is on, when barge-in is enabled.",
    ),
    _attribute(
        VOICE_BARGE_IN_COOLDOWN_MAX_INTERRUPTIONS,
        TYPE_INT,
        (SPAN_NAME_VOICE_CALL,),
        "Interruptions allowed before the barge-in cooldown starts.",
    ),
    _attribute(
        VOICE_BARGE_IN_COOLDOWN_WINDOW,
        TYPE_DOUBLE,
        (SPAN_NAME_VOICE_CALL,),
        "Window in seconds in which interruptions are counted.",
    ),
    _attribute(
        VOICE_BARGE_IN_COOLDOWN_DURATION,
        TYPE_DOUBLE,
        (SPAN_NAME_VOICE_CALL,),
        "Barge-in cooldown duration in seconds.",
    ),
    _attribute(
        VOICE_BARGE_IN_COOLDOWN_SCOPE,
        TYPE_STRING,
        (SPAN_NAME_VOICE_CALL,),
        "What the barge-in cooldown applies to.",
    ),
    _attribute(
        VOICE_BARGE_IN_REASON,
        TYPE_STRING,
        (SPAN_NAME_HANDLE_BARGE_IN,),
        "Why a barge-in was accepted or ignored.",
        events=(EVENT_BARGE_IN_ACCEPTED, EVENT_BARGE_IN_IGNORED),
    ),
    _attribute(
        VOICE_BARGE_IN_AUDIO_WAS_ACTIVE,
        TYPE_BOOL,
        (SPAN_NAME_HANDLE_BARGE_IN,),
        "Whether agent audio was playing or queued.",
        events=(EVENT_BARGE_IN_ACCEPTED, EVENT_BARGE_IN_IGNORED),
    ),
    _attribute(
        VOICE_BARGE_IN_TRANSCRIPT,
        TYPE_STRING,
        (SPAN_NAME_HANDLE_BARGE_IN,),
        "Transcript that triggered barge-in classification.",
        events=(
            EVENT_BARGE_IN_ATTEMPTED,
            EVENT_BARGE_IN_ACCEPTED,
            EVENT_BARGE_IN_IGNORED,
        ),
    ),
    _attribute(
        VOICE_TRANSCRIPT_REJECTION_REASON,
        TYPE_STRING,
        _COMPOSER_EVENT_SPANS,
        "Why a transcript was rejected.",
        events=(EVENT_TRANSCRIPT_REJECTED,),
    ),
    _attribute(
        VOICE_DTMF_BUFFER_LENGTH,
        TYPE_INT,
        (SPAN_NAME_HANDLE_DTMF,),
        "Digits buffered after the keypress (a count, never the values).",
    ),
    _attribute(
        VOICE_SILENCE_TIMEOUT_S,
        TYPE_DOUBLE,
        (SPAN_NAME_HANDLE_SILENCE,),
        "Silence timeout that elapsed, in seconds (a config value).",
    ),
    _attribute(
        VOICE_SILENCE_TIMEOUT_SOURCE,
        TYPE_STRING,
        (SPAN_NAME_HANDLE_SILENCE,),
        "step, channel, agent or default: where the silence timeout came from.",
    ),
    _attribute(
        VOICE_SILENCE_WAITED_S,
        TYPE_DOUBLE,
        (SPAN_NAME_HANDLE_SILENCE,),
        "Seconds from arming the watcher to the timeout firing.",
    ),
    _attribute(
        VOICE_SILENCE_COUNT,
        TYPE_INT,
        _TURN_SPANS,
        "Consecutive silence timeouts counted, including this one.",
    ),
    _attribute(
        VOICE_SILENCE_ACTION,
        TYPE_STRING,
        _TURN_SPANS,
        "check_in or hangup: the action taken for the silence timeout.",
    ),
    _attribute(
        VOICE_TTS_FIRST_RESPONSE_CACHE_HIT,
        TYPE_BOOL,
        _TURN_SPANS,
        "Whether the turn's first audio came from the TTS cache.",
    ),
    _attribute(
        VOICE_TRANSCRIPT_FINAL,
        TYPE_STRING,
        (SPAN_NAME_TRANSCRIBE_AUDIO,),
        "Final transcript.",
    ),
    _attribute(
        PARTIAL_TRANSCRIPT_COUNT,
        TYPE_INT,
        (SPAN_NAME_TRANSCRIBE_AUDIO,),
        "Partial transcripts received (never their text).",
    ),
    _attribute(
        VOICE_TTS_TEXT, TYPE_STRING, (SPAN_NAME_SYNTHESIZE_SPEECH,), "Synthesized text."
    ),
    _attribute(
        VOICE_PLAYBACK_TEXT, TYPE_STRING, (SPAN_NAME_PLAY_AUDIO,), "Played text."
    ),
    _attribute(
        AUDIO_BYTES_TOTAL,
        TYPE_INT,
        (SPAN_NAME_SYNTHESIZE_SPEECH, SPAN_NAME_PLAY_AUDIO),
        "Audio bytes synthesized or played.",
    ),
    _attribute(
        AUDIO_CHUNK_COUNT,
        TYPE_INT,
        (SPAN_NAME_SYNTHESIZE_SPEECH, SPAN_NAME_PLAY_AUDIO),
        "Audio chunks synthesized or played.",
    ),
    _attribute(
        AUDIO_INPUT_BYTES_TOTAL,
        TYPE_INT,
        (SPAN_NAME_VOICE_CALL,),
        "Audio bytes received in the call.",
    ),
    _attribute(
        AUDIO_INPUT_CHUNK_COUNT,
        TYPE_INT,
        (SPAN_NAME_VOICE_CALL,),
        "Audio chunks received in the call.",
    ),
    _attribute(
        AUDIO_OUTPUT_BYTES_TOTAL,
        TYPE_INT,
        (SPAN_NAME_VOICE_CALL,),
        "Audio bytes sent in the call.",
    ),
    _attribute(
        AUDIO_OUTPUT_CHUNK_COUNT,
        TYPE_INT,
        (SPAN_NAME_VOICE_CALL,),
        "Audio chunks sent in the call.",
    ),
)

_CALL_SPANS = (SPAN_NAME_VOICE_CALL,)
_EVENT_ENTRIES = (
    _event(EVENT_RESPONSE_DROPPED, _TURN_SPANS, "Cancellation dropped a message."),
    _event(EVENT_FILLER_SENT, _TURN_SPANS, "A filler message was sent."),
    _event(EVENT_CALL_STARTED, _CALL_SPANS, "The call started."),
    _event(EVENT_CALL_ENDED, _CALL_SPANS, "Call processing handed over to teardown."),
    _event(EVENT_DISCONNECT, _CALL_SPANS, "The call was disconnected."),
    _event(EVENT_HANGUP_REQUESTED, _CALL_SPANS, "The agent requested a hangup."),
    _event(
        EVENT_TURN_EVENT_ENQUEUED,
        _COMPOSER_EVENT_SPANS,
        "A turn event entered the queue.",
    ),
    _event(
        EVENT_BARGE_IN_ATTEMPTED,
        (SPAN_NAME_HANDLE_BARGE_IN,),
        "A transcript entered barge-in classification.",
    ),
    _event(EVENT_BARGE_IN_ACCEPTED, (SPAN_NAME_HANDLE_BARGE_IN,), "Barge-in accepted."),
    _event(EVENT_BARGE_IN_IGNORED, (SPAN_NAME_HANDLE_BARGE_IN,), "Barge-in ignored."),
    _event(
        EVENT_BARGE_IN_FAILED,
        (SPAN_NAME_HANDLE_BARGE_IN,),
        "Barge-in classification failed.",
    ),
    _event(EVENT_DTMF_STARTED, (SPAN_NAME_HANDLE_DTMF,), "DTMF input started."),
    _event(EVENT_DTMF_DIGIT, (SPAN_NAME_HANDLE_DTMF,), "A DTMF digit was received."),
    _event(EVENT_DTMF_ACCEPTED, (SPAN_NAME_HANDLE_DTMF,), "DTMF input accepted."),
    _event(EVENT_DTMF_IGNORED, (SPAN_NAME_HANDLE_DTMF,), "DTMF input ignored."),
    _event(EVENT_DTMF_TIMEOUT, _COMPOSER_EVENT_SPANS, "DTMF input timed out."),
    _event(
        EVENT_SILENCE_DETECTED, (SPAN_NAME_HANDLE_SILENCE,), "A silence timeout fired."
    ),
    _event(
        EVENT_SILENCE_ACCEPTED,
        (SPAN_NAME_HANDLE_SILENCE,),
        "The silence timeout was handled.",
    ),
    _event(
        EVENT_TRANSCRIPT_REJECTED, _COMPOSER_EVENT_SPANS, "A transcript was rejected."
    ),
    _event(
        EVENT_PARTIAL_TRANSCRIPT,
        (SPAN_NAME_TRANSCRIBE_AUDIO,),
        "A partial transcript arrived (text never recorded).",
    ),
    _event(
        EVENT_FINAL_TRANSCRIPT,
        (SPAN_NAME_TRANSCRIBE_AUDIO,),
        "The final transcript arrived.",
    ),
    _event(EVENT_ASR_ERROR, (SPAN_NAME_TRANSCRIBE_AUDIO,), "The ASR engine failed."),
    _event(
        EVENT_ASR_CLOSED_BY_PROVIDER,
        _COMPOSER_EVENT_SPANS,
        "The ASR provider ended the session.",
    ),
    _event(
        EVENT_RECONNECT_BACKOFF,
        _RECONNECT_SPANS,
        "The wait before a reconnect attempt started.",
    ),
    _event(EVENT_TTS_REQUEST, (SPAN_NAME_SYNTHESIZE_SPEECH,), "Synthesis requested."),
    _event(
        EVENT_TTS_CACHE_HIT, (SPAN_NAME_SYNTHESIZE_SPEECH,), "Audio served from cache."
    ),
    _event(
        EVENT_TTS_FIRST_AUDIO_GENERATED,
        (SPAN_NAME_SYNTHESIZE_SPEECH,),
        "First audio chunk generated.",
    ),
    _event(EVENT_TTS_COMPLETE, (SPAN_NAME_SYNTHESIZE_SPEECH,), "Synthesis completed."),
    _event(EVENT_TTS_ERROR, (SPAN_NAME_SYNTHESIZE_SPEECH,), "Synthesis failed."),
    _event(EVENT_PLAYBACK_START, (SPAN_NAME_PLAY_AUDIO,), "First chunk delivered."),
    _event(EVENT_PLAYBACK_FINISHED, (SPAN_NAME_PLAY_AUDIO,), "Playback finished."),
    _event(EVENT_PLAYBACK_CANCELLED, (SPAN_NAME_PLAY_AUDIO,), "Playback cancelled."),
    _event(
        EVENT_PLAYBACK_INTERRUPTED, (SPAN_NAME_PLAY_AUDIO,), "Playback interrupted."
    ),
)

_METRIC_ENTRIES = (
    _metric(
        METRIC_TURN_DURATION,
        TYPE_HISTOGRAM_SECONDS,
        "Turn processing start to its terminal state.",
    ),
    _metric(
        METRIC_TURN_TIME_TO_FIRST_OUTPUT,
        TYPE_HISTOGRAM_SECONDS,
        "Input trigger to the first output in the expected modality.",
    ),
    _metric(METRIC_VOICE_CALL_DURATION, TYPE_HISTOGRAM_SECONDS, "Total call duration."),
    _metric(
        METRIC_VOICE_TTS_TIME_TO_FIRST_AUDIO,
        TYPE_HISTOGRAM_SECONDS,
        "Synthesis request to first generated audio chunk.",
    ),
    _metric(
        METRIC_VOICE_TTS_SYNTHESIS_DURATION,
        TYPE_HISTOGRAM_SECONDS,
        "Synthesis request to the utterance's terminal state.",
    ),
    _metric(
        METRIC_VOICE_PLAYBACK_DURATION,
        TYPE_HISTOGRAM_SECONDS,
        "First delivered chunk to the playback's terminal state.",
    ),
    _metric(
        METRIC_VOICE_OPERATION_FAILURES,
        TYPE_COUNTER,
        "Unexpected operational failures.",
    ),
    _metric(
        METRIC_VOICE_BARGE_IN_DECISIONS,
        TYPE_COUNTER,
        "Evaluated barge-in decisions, by outcome and reason.",
    ),
    _metric(
        METRIC_VOICE_DTMF_DECISIONS,
        TYPE_COUNTER,
        "Evaluated DTMF decisions, by outcome.",
    ),
    _metric(
        METRIC_VOICE_SILENCE_TIMEOUTS,
        TYPE_COUNTER,
        "Fired silence timeouts, by outcome and configured timeout.",
    ),
    _metric(
        METRIC_VOICE_AUDIO_BYTES,
        TYPE_COUNTER,
        "Audio throughput in bytes, by direction.",
    ),
    _metric(
        METRIC_PRIVACY_DROPPED_SAVES,
        TYPE_COUNTER,
        "Saves dropped instead of sent unanonymized to the event broker, by reason.",
    ),
    _metric(
        METRIC_PRIVACY_ALL_WORKERS_STUCK,
        TYPE_COUNTER,
        "Times every anonymization worker was busy with a timed-out save, "
        "so new saves waited and were dropped once too many were pending.",
    ),
    _metric_attribute(METRIC_ATTR_TURN_INPUT_TYPE, "Turn input type."),
    _metric_attribute(METRIC_ATTR_TURN_OUTPUT_TYPE, "Turn output type."),
    _metric_attribute(METRIC_ATTR_TURN_OUTCOME, "Turn outcome."),
    _metric_attribute(METRIC_ATTR_PRIVACY_DROP_REASON, "Why a save was dropped."),
    _metric_attribute(METRIC_ATTR_COMPONENT, "Voice component."),
    _metric_attribute(METRIC_ATTR_OPERATION, "Voice operation."),
    _metric_attribute(METRIC_ATTR_PROVIDER, "ASR/TTS engine name."),
    _metric_attribute(METRIC_ATTR_OUTCOME, "Decision outcome."),
    _metric_attribute(METRIC_ATTR_REASON, "Decision reason."),
    _metric_attribute(METRIC_ATTR_ERROR_TYPE, "Exception class name."),
    _metric_attribute(METRIC_ATTR_AUDIO_DIRECTION, "input or output."),
    _metric_attribute(METRIC_ATTR_TTS_CACHE_HIT, "Whether TTS audio was cached."),
    _metric_attribute(
        METRIC_ATTR_SILENCE_TIMEOUT_S, "Configured silence timeout in seconds."
    ),
)

REGISTRY: Tuple[SemconvEntry, ...] = (
    *_SPAN_ENTRIES,
    *_GENAI_ATTRIBUTE_ENTRIES,
    *_VOICE_ATTRIBUTE_ENTRIES,
    *_EVENT_ENTRIES,
    *_METRIC_ENTRIES,
)
"""Every name the tracing stack emits; rendered to ``semconv.json``."""
