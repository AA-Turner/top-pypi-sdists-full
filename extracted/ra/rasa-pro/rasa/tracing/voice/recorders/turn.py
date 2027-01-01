"""Observability for one engine turn.

The turn lifecycle binds the turn's observability state, emits the
channel-neutral ``rasa.turn.*`` metrics from its calculations and records the
turn's events (``rasa.turn.response_dropped``, ``rasa.voice.filler_sent``) on
the engine's ``rasa.turn`` span for text and voice turns alike. In a voice
call the span also gets the call's correlation attributes and the turn index.
Voice has no turn span of its own.
"""

from __future__ import annotations

import asyncio
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Iterator, Optional

from opentelemetry import trace
from opentelemetry.trace import Span

from rasa.tracing.turn import (
    SilenceAction,
    TurnObservabilityContext,
    TurnOutcome,
    TurnOutputModality,
    bind_turn_observability_context,
    get_current_turn_input_anchor,
    record_turn_duration_metric,
    record_turn_time_to_first_output_metric,
)
from rasa.tracing.voice.shared import semconv
from rasa.tracing.voice.shared.context import (
    CallObservabilityContext,
    get_current_call_observability_context,
)
from rasa.tracing.voice.spans import voice_call_context

# ---------------------------------------------------------------------------
# Recorder
# ---------------------------------------------------------------------------


class VoiceTurnRecorder:
    """Record turn events and voice attributes on one engine turn's `rasa.turn` span.

    A detached recorder does not record anything.
    """

    def __init__(self, span: Span) -> None:
        self.span = span

    @classmethod
    def detached(cls) -> "VoiceTurnRecorder":
        """Return a recorder without a span, e.g. outside any turn."""
        return cls(trace.INVALID_SPAN)

    def record_call(self, observability: CallObservabilityContext) -> None:
        """Stamp the call's correlation attributes (``rasa.voice.channel.call_id``).

        Uses the same keys the voice spans carry
        (:meth:`CallObservabilityContext.get_span_correlation_attributes`),
        so the turn span never drifts from them.

        Args:
            observability: The active call's observability context.
        """
        if self.span.is_recording():
            self.span.set_attributes(observability.get_span_correlation_attributes())

    def record_turn_index(self, turn_index: int) -> None:
        """Stamp the 1-based index of the turn within its call.

        Args:
            turn_index: Index of the turn within the call.
        """
        if self.span.is_recording():
            self.span.set_attribute(semconv.VOICE_TURN_INDEX, turn_index)

    def record_silence_decision(
        self,
        *,
        count: Optional[int],
        action: Optional[SilenceAction],
    ) -> None:
        """Stamp the silence count and action, skipping turns without a decision.

        Args:
            count: Consecutive silence timeouts counted, including this one.
            action: Check-in or hangup, as chosen for this timeout.
        """
        if count is None or action is None or not self.span.is_recording():
            return
        self.span.set_attribute(semconv.VOICE_SILENCE_COUNT, count)
        self.span.set_attribute(semconv.VOICE_SILENCE_ACTION, action.value)

    def record_first_response_cache_hit(self, cache_hit: Optional[bool]) -> None:
        """Stamp whether the turn's first audio came from the TTS cache.

        Args:
            cache_hit: Cache use of the message that played first; ``None``
                for turns without audio, which get no attribute.
        """
        if cache_hit is None or not self.span.is_recording():
            return
        self.span.set_attribute(semconv.VOICE_TTS_FIRST_RESPONSE_CACHE_HIT, cache_hit)

    def record_response_dropped(
        self,
        *,
        text: Optional[str] = None,
        is_filler: bool = False,
    ) -> None:
        """Record a generated agent message that cancellation dropped before commit.

        Args:
            text: Dropped text (content; filtered per sink on export).
            is_filler: Whether the message was a filler rather than a full response.
        """
        if not self.span.is_recording():
            return
        attributes: dict = {
            semconv.RASA_TURN_RESPONSE_DROPPED_IS_FILLER: is_filler,
        }
        if text is not None:
            attributes[semconv.RASA_TURN_RESPONSE_DROPPED_TEXT] = text
        self.span.add_event(semconv.EVENT_RESPONSE_DROPPED, attributes)

    def record_filler_sent(
        self,
        *,
        response_name: Optional[str] = None,
        text: Optional[str] = None,
    ) -> None:
        """Record that a filler message was sent during this turn.

        Args:
            response_name: Response/template name of the filler (e.g.
                ``utter_ack_processing``); absent for LLM-generated fillers.
            text: The filler text (content; filtered per sink on export).
        """
        if not self.span.is_recording():
            return
        attributes = {}
        if response_name is not None:
            attributes[semconv.VOICE_FILLER_RESPONSE_NAME] = response_name
        if text is not None:
            attributes[semconv.VOICE_FILLER_TEXT] = text
        self.span.add_event(semconv.EVENT_FILLER_SENT, attributes)


class EngineTurnScope:
    """The observability scope of one engine turn, open before its turn span.

    Yielded by :func:`engine_turn`; attach the turn's ``rasa.turn`` span with
    :meth:`record_on` once it is open.
    """

    def __init__(
        self,
        turn_observability: TurnObservabilityContext,
        call_observability: Optional[CallObservabilityContext] = None,
    ) -> None:
        self.turn_observability = turn_observability
        self._call_observability = call_observability

    @contextmanager
    def record_on(self, turn_span: Span) -> Iterator[VoiceTurnRecorder]:
        """Bind a turn recorder to *turn_span* for the block.

        Every turn gets a recorder, so a text turn's dropped responses and
        fillers land on its span too. In a voice call the span also gets the
        call's correlation attributes and ``rasa.voice.turn.index`` now, so
        open this inside the span's block. An interruption is recorded by the
        span's ``rasa.turn.outcome``. A silence decision made during the block,
        and the TTS cache use of the turn's first audio, are stamped when it
        closes.

        Args:
            turn_span: The turn's ``rasa.turn`` span.

        Yields:
            The recorder, also reachable via :func:`get_current_voice_turn_recorder`.
        """
        turn_recorder = VoiceTurnRecorder(turn_span)
        if self._call_observability is not None:
            turn_recorder.record_call(self._call_observability)
            turn_recorder.record_turn_index(self.turn_observability.index)
        with bind_voice_turn_recorder(turn_recorder):
            try:
                yield turn_recorder
            finally:
                turn_recorder.record_silence_decision(
                    count=self.turn_observability.silence_count,
                    action=self.turn_observability.silence_action,
                )
                turn_recorder.record_first_response_cache_hit(
                    self.turn_observability.first_audio_tts_cache_hit
                )


# ---------------------------------------------------------------------------
# Context bindings
# ---------------------------------------------------------------------------


_current_voice_turn_recorder: ContextVar[Optional[VoiceTurnRecorder]] = ContextVar(
    "rasa_voice_current_turn_recorder", default=None
)


@contextmanager
def bind_voice_turn_recorder(
    turn_recorder: VoiceTurnRecorder,
) -> Iterator[VoiceTurnRecorder]:
    """Bind ``turn_recorder`` as the active turn recorder, unbinding on exit."""
    token = _current_voice_turn_recorder.set(turn_recorder)
    try:
        yield turn_recorder
    finally:
        _current_voice_turn_recorder.reset(token)


# ---------------------------------------------------------------------------
# Accessors
# ---------------------------------------------------------------------------


def get_current_voice_turn_recorder() -> VoiceTurnRecorder:
    """Return the active turn recorder or a detached no-op recorder."""
    current_turn_recorder = _current_voice_turn_recorder.get()
    if current_turn_recorder is not None:
        return current_turn_recorder
    return VoiceTurnRecorder.detached()


def current_turn_parent_span() -> Optional[Span]:
    """Return the turn span that turn-scoped voice spans parent to.

    Audio work of a turn (`rasa.voice.synthesize_speech`, `rasa.voice.play_audio`)
    parents to the turn's ``rasa.turn`` span explicitly, so an LLM span that
    happens to be current (e.g. the ``chat`` span that streamed the response)
    never owns it. Tasks spawned during the turn, such as the response delivery
    worker, inherit the binding. Audio often plays after the turn span ended,
    so the parent is the turn span's context, which stays valid after it ends.

    Returns:
        A non-recording span carrying the turn span's context, or ``None``
        outside a traced voice turn.
    """
    span_context = get_current_voice_turn_recorder().span.get_span_context()
    if not span_context.is_valid:
        return None
    return trace.NonRecordingSpan(span_context)


# ---------------------------------------------------------------------------
# Turn lifecycle
# ---------------------------------------------------------------------------


@contextmanager
def engine_turn() -> Iterator[EngineTurnScope]:
    """Scope one engine turn for turn and voice observability.

    Opens no span: open the turn's ``rasa.turn`` span inside the block and
    attach it with :meth:`EngineTurnScope.record_on`.

    Signal behavior:

    - Active voice call: opens the call's turn state and re-attaches the call
      context, so a span opened inside the block (``rasa.turn``) is a child
      of the call's root span and shares the call's trace.
    - No active voice call: binds text-turn state; ``record_on`` binds a
      recorder without call attributes.
    - Either way the channel-neutral ``rasa.turn.*`` metrics measure the turn
      when it closes.

    Yields:
        The turn's observability scope.
    """
    anchor = get_current_turn_input_anchor()
    observability = get_current_call_observability_context()
    if observability is None:
        turn_observability = TurnObservabilityContext.from_input_anchor(
            anchor,
            output_modality=TurnOutputModality.TEXT,
        )
        with bind_turn_observability_context(turn_observability):
            yield from _finalized_turn(EngineTurnScope(turn_observability))
        return

    turn_observability = observability.begin_turn(anchor)
    try:
        with voice_call_context():
            yield from _finalized_turn(
                EngineTurnScope(turn_observability, observability)
            )
    finally:
        observability.end_turn()


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------


def _finalized_turn(scope: EngineTurnScope) -> Iterator[EngineTurnScope]:
    """Yield the scope and record the turn's metrics exactly once.

    Before propagating an exception, record ``CancelledError`` as a cancellation
    and any other exception as an error. Metrics use the resulting outcome
    from the turn context.
    """
    turn_observability = scope.turn_observability
    try:
        yield scope
    except asyncio.CancelledError:
        turn_observability.record_cancelled()
        raise
    except BaseException:
        turn_observability.record_error()
        raise
    finally:
        _record_turn_metrics(turn_observability, turn_observability.turn_outcome())


def _record_turn_metrics(
    turn_observability: TurnObservabilityContext, outcome: TurnOutcome
) -> None:
    """Emit the channel-neutral ``rasa.turn.*`` metrics for a finished turn.

    Records ``rasa.turn.duration`` for each eligible turn and
    ``rasa.turn.time_to_first_output`` only when the turn produced output in
    its output modality. Turns without an ``input_type`` emit nothing.
    """
    if turn_observability.input_type is None:
        return
    record_turn_duration_metric(
        turn_observability.calculate_turn_duration_seconds(),
        input_type=turn_observability.input_type,
        outcome=outcome,
    )
    time_to_first_output_s = turn_observability.calculate_time_to_first_output_seconds()
    if time_to_first_output_s is None or turn_observability.output_modality is None:
        return
    record_turn_time_to_first_output_metric(
        time_to_first_output_s,
        input_type=turn_observability.input_type,
        output_type=turn_observability.output_modality,
    )
