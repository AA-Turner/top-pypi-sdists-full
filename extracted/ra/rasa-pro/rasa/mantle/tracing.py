"""GenAI span wiring for the engine turn.

Glue between the engine and the generic span helpers in
:mod:`rasa.tracing.genai.spans`: resolves request attributes from engine
types (``LLMResponse``, ``LLMToolCall``) and stamps ``rasa.event.ids`` from
the live tracker. Tracker events receive their ``event_id`` when they are
appended, so every span can list the ids of the events appended while it was
open.

Within a turn each event is attributed to one ``chat`` or ``execute_tool``
span: a ``chat`` span stays open while its response is applied, which can
include tool dispatches and nested LLM calls (e.g. a confirmation rephrase),
so it lists the events appended while it was open minus those an
``execute_tool`` or nested ``chat`` span already listed. ``rasa.turn`` lists
every event of the turn.

All helpers are cheap no-ops when no span processor is attached; the tracker
is only inspected for recording spans.

Cancellation is an expected outcome, not a failure: a ``chat`` or
``execute_tool`` span aborted by ``OperationCancelled`` is marked
``rasa.cancelled`` instead of ``ERROR``, and the turn span records its
terminal ``rasa.turn.outcome``.

When the Langfuse sink is attached, the ``rasa.turn`` span links to its
Langfuse trace and session. Mantle events carry no ``langfuse_*`` metadata:
readers take the links from the span (CALM v1 keeps stamping the keys from
the Langfuse SDK).
"""

from __future__ import annotations

import asyncio
import json
from contextlib import contextmanager
from contextvars import ContextVar
from typing import (
    TYPE_CHECKING,
    Any,
    Dict,
    Iterator,
    List,
    Mapping,
    Optional,
    Set,
)

import structlog
from opentelemetry.trace import Span, Status, StatusCode, format_trace_id

from rasa.agents.core.cancellation import OperationCancelled
from rasa.mantle.llm.client import tool_schema_names
from rasa.shared.core.events import Event
from rasa.shared.core.trackers import DialogueStateTracker
from rasa.shared.providers.llm.llm_response import LLMResponse
from rasa.tracing.genai import semconv
from rasa.tracing.genai.langfuse_export import active_langfuse_trace_links
from rasa.tracing.genai.spans import (
    CancellationExceptionTypes,
    LLMInferenceSpan,
    ToolExecutionSpan,
    llm_call_purpose,
    record_event_ids,
    set_error_type,
    skill_phase_span,
    start_llm_inference_span,
    tool_execution_span,
    turn_span,
)
from rasa.tracing.turn import TurnOutcome, get_current_turn_observability_context

if TYPE_CHECKING:
    from rasa.mantle.skills.catalog import SkillCatalog
    from rasa.mantle.state.tracker_handle import TrackerHandle

structlogger = structlog.get_logger()

# Engine-side exceptions that abort an in-flight call on purpose (e.g. voice
# barge-in); spans treat them as cancellations, not failures.
_ENGINE_CANCELLATION_EXCEPTIONS: CancellationExceptionTypes = (OperationCancelled,)

_claimed_event_ids: ContextVar[Optional[Set[str]]] = ContextVar(
    "rasa_mantle_claimed_event_ids", default=None
)


class TrackerEventCursor:
    """Collect the ids of events appended to a tracker after a start point."""

    def __init__(self, tracker: DialogueStateTracker) -> None:
        self._tracker = tracker
        self._start_sequence = tracker.next_event_sequence

    def appended_events(self) -> List[Event]:
        """Return the events appended since the cursor was created.

        Walks back from the newest event only as far as the start point, so
        the cost is proportional to the appended events, not the history.

        Returns:
            Events in append order.
        """
        appended: List[Event] = []
        for event in reversed(self._tracker.events):
            if event.sequence is None or event.sequence < self._start_sequence:
                break
            appended.append(event)
        appended.reverse()
        return appended

    def appended_event_ids(self) -> List[str]:
        """Return the ids of the events appended since the cursor was created.

        Every Mantle event appended to a live tracker carries an id that the
        tracker store persists and the broker publishes, so each listed id
        resolves to an event on a reloaded tracker and on the event stream.

        Returns:
            Event ids in append order.
        """
        return [
            event.event_id
            for event in self.appended_events()
            if event.event_id is not None
        ]


class LLMResponseSpan:
    """A ``chat`` span that stays open while its response is applied.

    Started before the network call and ended by :meth:`finish` once the
    caller has applied the response (e.g. emitted the agent message), so
    ``rasa.event.ids`` lists the tracker events the response produced.
    """

    def __init__(
        self, inference: LLMInferenceSpan, tracker: DialogueStateTracker
    ) -> None:
        self._inference = inference
        self._cursor = _cursor_for(inference.span, tracker)

    @contextmanager
    def activate(self) -> Iterator[None]:
        """Make the span current around the network call.

        See :meth:`LLMInferenceSpan.activate`: an exception escaping the block
        ends the span (cancellations mark it ``rasa.cancelled``). The ids of
        the events appended so far are stamped before it ends, so a failed or
        cancelled call still carries ``rasa.event.ids`` (usually empty).
        """
        succeeded = False
        with self._inference.activate():
            try:
                yield
                succeeded = True
            finally:
                if not succeeded:
                    _stamp_unclaimed_event_ids(self._inference.span, self._cursor)

    def record_response(self, response: LLMResponse) -> None:
        """Stamp the response on the span."""
        record_llm_response(self._inference, response)

    def mark_response_dropped(self) -> None:
        """Flag that the response was discarded because the user spoke over it.

        On voice, input that arrives during the call is answered instead of
        this response; the span still records the completion it received.
        """
        if self._inference.span.is_recording():
            self._inference.span.set_attribute(semconv.RASA_LLM_RESPONSE_DROPPED, True)

    def finish(self, *, cancelled: bool = False) -> None:
        """Stamp the ids of the events the response produced and end the span.

        Events already listed by an ``execute_tool`` span or a nested
        ``chat`` span of the turn are left out. No-op when the span already
        ended because the call raised.

        Args:
            cancelled: Whether the turn was cancelled while the response was
                being applied (e.g. call teardown during tool dispatch); the
                span is then flagged ``rasa.cancelled`` like a call aborted
                mid-flight, with its status left unset.
        """
        if self._inference.ended:
            return
        _stamp_unclaimed_event_ids(self._inference.span, self._cursor)
        if cancelled and self._inference.span.is_recording():
            self._inference.span.set_attribute(semconv.RASA_CANCELLED, True)
        self._inference.end()


def start_llm_response_span(
    tracker: DialogueStateTracker,
    *,
    request_model: Optional[str],
    messages: List[Dict[str, Any]],
    tools: Optional[List[Dict[str, Any]]] = None,
    gated_tool_names: Optional[List[str]] = None,
    iteration: Optional[int] = None,
    skill_id: Optional[str] = None,
) -> LLMResponseSpan:
    """Start a ``chat`` span for an engine LLM call.

    Args:
        tracker: Live tracker the response will be applied to.
        request_model: Configured model name, if known.
        messages: Prompt messages sent to the model.
        tools: OpenAI-format tool schemas offered to the call.
        gated_tool_names: Declared tools withheld by an inactive gate.
        iteration: Zero-based loop iteration of the call within the turn.
        skill_id: Id of the skill active for the call, if any.

    Returns:
        The open span; wrap the network call in :meth:`LLMResponseSpan.activate`
        and call :meth:`LLMResponseSpan.finish` once the response is applied.
    """
    inference = start_llm_inference_span(
        request_model=request_model or None,
        messages=list(messages),
        tool_names=tool_schema_names(tools) if tools else None,
        tool_definitions=list(tools) if tools else None,
        gated_tool_names=gated_tool_names,
        iteration=iteration,
        skill_id=skill_id,
        cancellation_exceptions=_ENGINE_CANCELLATION_EXCEPTIONS,
    )
    return LLMResponseSpan(inference, tracker)


@contextmanager
def llm_response_span(
    tracker: DialogueStateTracker,
    *,
    purpose: str,
    request_model: Optional[str],
    messages: List[Dict[str, Any]],
    tools: Optional[List[Dict[str, Any]]] = None,
    skill_id: Optional[str] = None,
) -> Iterator[LLMResponseSpan]:
    """Open a ``chat`` span for an LLM call outside the main loop.

    For calls whose response is applied inside one block (fact discovery). The span is
    labelled ``rasa.llm.purpose = purpose`` and ends when the block exits, so
    ``rasa.event.ids`` lists the events appended in the block, also when it raises. The
    span is not made current: wrap the network call in :meth:`LLMResponseSpan.activate`,
    so a failed call is recorded on the span even when the block handles it, and stamp
    the parsed response with :meth:`LLMResponseSpan.record_response`.

    Args:
        tracker: Live tracker the response will be applied to.
        purpose: One of the ``semconv.LLM_PURPOSE_*`` values.
        request_model: Configured model name, if known.
        messages: Prompt messages sent to the model.
        tools: OpenAI-format tool schemas offered to the call.
        skill_id: Id of the skill active for the call, if any.

    Yields:
        The open span.
    """
    with llm_call_purpose(purpose):
        llm_span = start_llm_response_span(
            tracker,
            request_model=request_model,
            messages=messages,
            tools=tools,
            skill_id=skill_id,
        )
    try:
        yield llm_span
    finally:
        llm_span.finish()


def record_llm_response(inference: LLMInferenceSpan, response: LLMResponse) -> None:
    """Stamp an ``LLMResponse`` (model, usage, content, tool calls) on a span.

    Args:
        inference: The ``chat`` span recorder.
        response: The completion returned by the provider.
    """
    if not inference.span.is_recording():
        return
    usage = response.usage
    inference.record_response(
        model=response.model or None,
        input_tokens=usage.prompt_tokens if usage else None,
        output_tokens=usage.completion_tokens if usage else None,
        response_text=response.response_text(),
        tool_calls=[
            {
                "id": tool_call.id,
                "name": tool_call.tool_name,
                "arguments": tool_call.tool_args,
            }
            for tool_call in response.tool_calls or []
        ],
        time_to_first_token_ms=response.llm_time_to_first_token_ms,
    )


class TracedTurn:
    """The open ``rasa.turn`` span of one engine turn.

    Created by :func:`traced_turn`.

    Args:
        span: The turn span.
        tracker: Live tracker of the conversation; the events appended to it
            from now on are the turn's events.
    """

    def __init__(self, span: Span, tracker: DialogueStateTracker) -> None:
        self.span = span
        self._cursor = _cursor_for(span, tracker)

    def record_content(self, user_text: str, agent_messages: List[str]) -> None:
        """Stamp the turn's text in and out as content attributes.

        ``rasa.turn.input`` is the user text (left off when empty, e.g. a
        session-start or silence turn) and ``rasa.turn.output`` the JSON list
        of agent messages the turn sent. Both are content: each sink keeps or
        removes them per its ``capture_content``; Langfuse shows them as the
        trace's input and output.

        Args:
            user_text: The text of the message the turn answers.
            agent_messages: The agent messages sent during the turn, in order.
        """
        if not self.span.is_recording():
            return
        if user_text:
            self.span.set_attribute(semconv.RASA_TURN_INPUT, user_text)
        self.span.set_attribute(semconv.RASA_TURN_OUTPUT, json.dumps(agent_messages))

    def record_outcome(self, *, error: Optional[str], interrupted: bool) -> None:
        """Stamp the turn's terminal ``rasa.turn.outcome`` on the span.

        Uses the precedence of the turn metrics (``TurnObservabilityContext.
        turn_outcome``): an interruption wins over an error, so span and
        metric agree. Only an ``error`` outcome sets ``ERROR`` status, with
        *error* as its description and ``error.type = engine_error``. Any
        engine error is also kept as
        ``rasa.turn.error``, so an interrupted turn does not lose it. An
        exception escaping :func:`traced_turn` later overrides the outcome.

        Args:
            error: The engine-reported failure of the turn, if any.
            interrupted: Whether the turn was cancelled mid-flight (e.g. by a
                voice barge-in).
        """
        if not self.span.is_recording():
            return
        if error:
            self.span.set_attribute(semconv.RASA_TURN_ERROR, error)
        if interrupted:
            _set_turn_outcome(self.span, TurnOutcome.INTERRUPTED)
        elif error:
            _set_turn_outcome(self.span, TurnOutcome.ERROR)
            self.span.set_status(Status(StatusCode.ERROR, error))
            set_error_type(self.span, semconv.ERROR_TYPE_ENGINE)
        else:
            _set_turn_outcome(self.span, TurnOutcome.COMPLETED)


@contextmanager
def traced_turn(tracker: DialogueStateTracker, turn_id: str) -> Iterator[TracedTurn]:
    """Open the ``rasa.turn`` span for one engine turn.

    The span parents to the current span: in a voice call, open it inside
    ``voice_tracing.engine_turn()`` so it is a child of the call's root span.

    ``rasa.event.ids`` is stamped with every event appended to *tracker*
    while the block ran, also when it raises. The ids of the events that
    interrupted the turn (e.g. a voice barge-in's ``UserBargeIn``, appended
    only after the turn ended) are stamped as
    ``rasa.turn.interrupted_by_event_ids`` and never in ``rasa.event.ids``,
    so every id there resolves to an event. The caller records the turn
    outcome with :meth:`TracedTurn.record_outcome`; an exception escaping the
    block records ``error`` (with the exception, ``ERROR`` status and
    ``error.type``), and a cancelled task or ``OperationCancelled`` records
    ``cancelled`` with ``rasa.cancelled``. Whatever the path, a turn that an
    event interrupted ends with the ``interrupted`` outcome, so a turn never
    names an interrupting event while reporting another outcome. When the
    Langfuse sink is
    attached and its project id is known, the span also links to its
    Langfuse trace and session (``rasa.langfuse.trace.url`` /
    ``rasa.langfuse.session.url``).

    Args:
        tracker: Live tracker of the conversation.
        turn_id: Id of the turn (see :func:`rasa.mantle.state.turn.turn_id_for`).

    Yields:
        The turn span.
    """
    with turn_span(
        tracker.sender_id,
        turn_id,
        cancellation_exceptions=_ENGINE_CANCELLATION_EXCEPTIONS,
    ) as span:
        _stamp_langfuse_links(span, tracker.sender_id)
        traced = TracedTurn(span, tracker)
        claimed_reset_token = _claimed_event_ids.set(set())
        try:
            yield traced
        except (asyncio.CancelledError, OperationCancelled):
            _set_turn_outcome(span, TurnOutcome.CANCELLED)
            raise
        except Exception:
            _set_turn_outcome(span, TurnOutcome.ERROR)
            raise
        finally:
            _claimed_event_ids.reset(claimed_reset_token)
            _stamp_turn_event_ids(span, traced._cursor)


@contextmanager
def traced_skill_phase(
    tracker_handle: "TrackerHandle",
    catalog: "SkillCatalog",
    *,
    iteration: int,
) -> Iterator[Span]:
    """Open an ``advance_steps`` span around one deterministic phase.

    ``rasa.event.ids`` lists the events the phase appended that no nested
    ``execute_tool`` span claimed (utter steps, skill and block lifecycle
    events). When the block exits, the skill state the phase left behind is
    stamped as ``rasa.skill.*`` / ``rasa.tool.gates`` attributes
    (:func:`rasa.mantle.inspector.skill_state_snapshot`); a failure to build
    it is logged and leaves the span without those attributes, never the
    turn without its phase.

    Args:
        tracker_handle: Live state wrapper of the conversation.
        catalog: The loaded skill catalog.
        iteration: Zero-based index of the phase within the turn's loop.

    Yields:
        The span.
    """
    with skill_phase_span(
        iteration=iteration, cancellation_exceptions=_ENGINE_CANCELLATION_EXCEPTIONS
    ) as span:
        cursor = _cursor_for(span, tracker_handle.tracker)
        try:
            yield span
        finally:
            _stamp_unclaimed_event_ids(span, cursor)
            if span.is_recording():
                _stamp_skill_state(span, tracker_handle, catalog)


def _stamp_skill_state(
    span: Span, tracker_handle: "TrackerHandle", catalog: "SkillCatalog"
) -> None:
    """Stamp the current skill state on an ``advance_steps`` span."""
    from rasa.mantle.inspector import skill_state_snapshot, skill_state_span_attributes

    try:
        snapshot = skill_state_snapshot(tracker_handle, catalog)
    except Exception as error:
        structlogger.warning(
            "mantle.tracing.skill_state_failed",
            error_type=type(error).__name__,
            event_info="Could not build the skill state for the advance_steps span.",
        )
        return
    span.set_attributes(skill_state_span_attributes(snapshot))


@contextmanager
def traced_tool_execution(
    tracker: DialogueStateTracker,
    *,
    tool_name: str,
    tool_call_id: Optional[str],
    arguments: Mapping[str, Any],
    skill_id: Optional[str],
    source: str,
) -> Iterator[ToolExecutionSpan]:
    """Open an ``execute_tool`` span around one engine tool dispatch.

    ``rasa.event.ids`` is stamped with every event appended to *tracker*
    while the block ran (the tool execution markers and whatever the tool
    wrote), also when it raises. A dispatch aborted by ``OperationCancelled``
    marks the span ``rasa.cancelled`` instead of ``ERROR``.

    Args:
        tracker: Live tracker of the conversation.
        tool_name: Name of the dispatched tool.
        tool_call_id: Provider tool-call id; ``None`` for a tool run by an
            ordered-block step.
        arguments: Tool arguments as requested by the model or the step.
        skill_id: Id of the skill active at dispatch, if any.
        source: Who requested the tool (``semconv.TOOL_SOURCE_MODEL`` or
            ``semconv.TOOL_SOURCE_STEP``).

    Yields:
        The span recorder; stamp the outcome via ``record_result``.
    """
    with tool_execution_span(
        tool_name=tool_name,
        tool_call_id=tool_call_id,
        arguments=dict(arguments),
        skill_id=skill_id,
        source=source,
        cancellation_exceptions=_ENGINE_CANCELLATION_EXCEPTIONS,
    ) as tool_span:
        cursor = _cursor_for(tool_span.span, tracker)
        try:
            yield tool_span
        finally:
            _stamp_unclaimed_event_ids(tool_span.span, cursor)


def _cursor_for(
    span: Span, tracker: DialogueStateTracker
) -> Optional[TrackerEventCursor]:
    """Return an event cursor for a recording span, ``None`` otherwise."""
    return TrackerEventCursor(tracker) if span.is_recording() else None


def _stamp_unclaimed_event_ids(
    span: Span, cursor: Optional[TrackerEventCursor]
) -> None:
    """Stamp the appended events no other span of the turn listed, and claim them.

    Outside a traced turn nothing is claimed and every appended event is
    stamped.
    """
    if cursor is None:
        return
    claimed = _claimed_event_ids.get()
    event_ids = cursor.appended_event_ids()
    if claimed is not None:
        event_ids = [event_id for event_id in event_ids if event_id not in claimed]
        claimed.update(event_ids)
    record_event_ids(span, event_ids)


def _stamp_turn_event_ids(span: Span, cursor: Optional[TrackerEventCursor]) -> None:
    """Stamp the turn's appended event ids and the ids that interrupted it.

    The interrupting events (e.g. ``UserBargeIn``) are appended after the
    turn ended, so the cursor never sees them; their pre-minted ids come from
    the turn's observability state and go only to
    ``rasa.turn.interrupted_by_event_ids``, as they may never be appended
    (the call can end first). An interrupted turn ends ``interrupted``
    whatever else happened to it.
    """
    if cursor is None:
        return
    turn_observability = get_current_turn_observability_context()
    interrupting_event_ids = (
        list(turn_observability.interrupted_by_event_ids)
        if turn_observability is not None
        else []
    )
    if interrupting_event_ids:
        span.set_attribute(
            semconv.RASA_TURN_INTERRUPTED_BY_EVENT_IDS, interrupting_event_ids
        )
        _set_turn_outcome(span, TurnOutcome.INTERRUPTED)
    record_event_ids(span, cursor.appended_event_ids())


def _set_turn_outcome(span: Span, outcome: TurnOutcome) -> None:
    """Set ``rasa.turn.outcome`` on a recording turn span."""
    if span.is_recording():
        span.set_attribute(semconv.RASA_TURN_OUTCOME, outcome.value)


def _stamp_langfuse_links(span: Span, conversation_id: str) -> None:
    """Link a turn span to its Langfuse trace and session, when known.

    The URLs need the Langfuse project id, which the sink resolves in the
    background and is never awaited here: turns that start before it is known
    carry no links.

    Args:
        span: The turn span.
        conversation_id: The tracker ``sender_id`` (the Langfuse session id).
    """
    links = active_langfuse_trace_links()
    if links is None or not span.is_recording():
        return
    trace_id = format_trace_id(span.get_span_context().trace_id)
    trace_url = links.trace_url(trace_id)
    session_url = links.session_url(conversation_id)
    if trace_url:
        span.set_attribute(semconv.LANGFUSE_TRACE_URL, trace_url)
    if session_url:
        span.set_attribute(semconv.LANGFUSE_SESSION_URL, session_url)
