"""Span helpers for GenAI observability in the Mantle engine.

The helpers are safe to call unconditionally. When the global tracer provider
has no span processor attached (tracing unconfigured, or the owned provider
without any sink), they hand out non-recording spans and skip every attribute
assembly and JSON dump, so they cost next to nothing.

Content (prompt and response messages, tool definitions, tool arguments and
results) is stamped onto recording spans whenever at least one attached span
processor may export it (:func:`rasa.tracing.provider.content_capture_wanted`),
so a process whose only sinks drop content skips the JSON encoding. Deciding
which sink sees content is the job of each sink's exporter.

Correlation: :func:`turn_span` stores the conversation and turn ids in a
``ContextVar`` so every child span (LLM inference, tool execution) created in
the same asyncio context carries the same ids and can be routed and joined
independently of its parent. :func:`bind_correlation_ids` binds the same ids
without a turn span, for work that runs after the turn span has ended. Spans
join to tracker events through ``rasa.event.ids`` (see
:func:`record_event_ids`).

Parenting: ``chat`` and ``execute_tool`` spans opened inside :func:`turn_span`
are parented to the turn span explicitly, not to whatever span is current, so
spans from other instrumentation (e.g. Langfuse observations) that wrap the
engine code cannot change the ``rasa.turn`` -> ``chat`` / ``execute_tool``
shape of the tree.

Cancellation: an aborted call is an expected outcome, not a failure. When a
cancellation exception escapes a ``rasa.turn``, ``chat`` or ``execute_tool``
span, the span gets ``rasa.cancelled = true``, keeps an unset status and records
no exception. ``asyncio.CancelledError`` always counts; callers pass their own
cancellation types (e.g. the engine's ``OperationCancelled``) so this package
stays independent of the code that raises them.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any, Dict, Iterator, List, Optional, Sequence, Tuple, Type, Union

from opentelemetry import trace
from opentelemetry.context import Context
from opentelemetry.trace import Span, SpanKind, Status, StatusCode

from rasa.tracing.genai import semconv
from rasa.tracing.provider import (
    TracerCache,
    content_capture_wanted,
    tracing_enabled,
)

_correlation_ids: ContextVar[Optional[Dict[str, str]]] = ContextVar(
    "rasa_genai_correlation_ids", default=None
)

_call_purpose: ContextVar[str] = ContextVar(
    "rasa_genai_call_purpose", default=semconv.LLM_PURPOSE_MAIN
)

_turn_parent_context: ContextVar[Optional[Context]] = ContextVar(
    "rasa_genai_turn_parent_context", default=None
)

CancellationExceptionTypes = Tuple[Type[BaseException], ...]


class LLMInferenceSpan:
    """Typed recorder for stamping an LLM response onto an inference span.

    Returned by :func:`start_llm_inference_span`; the caller ends the span
    with :meth:`end`.
    """

    def __init__(
        self,
        span: Span,
        cancellation_exceptions: CancellationExceptionTypes = (),
    ) -> None:
        self.span = span
        self._cancellation_exceptions = cancellation_exceptions
        self._ended = False

    @contextmanager
    def activate(self) -> Iterator[None]:
        """Make the span current for the duration of the block.

        A block that completes leaves the span open for the caller to stamp
        the applied response and :meth:`end` it. A block that raises ends the
        span here: a cancellation marks it ``rasa.cancelled``, any other
        exception is recorded and sets its status to ``ERROR``.
        """
        try:
            with trace.use_span(
                self.span,
                end_on_exit=False,
                record_exception=False,
                set_status_on_exception=False,
            ):
                yield
        except (asyncio.CancelledError, Exception) as exc:
            _record_escaped_exception(self.span, exc, self._cancellation_exceptions)
            self.end()
            raise

    @property
    def ended(self) -> bool:
        """Whether the span has been ended."""
        return self._ended

    def end(self) -> None:
        """End the span; later calls are no-ops."""
        if self._ended:
            return
        self._ended = True
        self.span.end()

    def record_response(
        self,
        *,
        model: Optional[str] = None,
        input_tokens: Optional[int] = None,
        output_tokens: Optional[int] = None,
        response_text: Optional[str] = None,
        tool_calls: Optional[List[Dict[str, Any]]] = None,
        time_to_first_token_ms: Optional[float] = None,
    ) -> None:
        """Stamp response metadata and content on the span.

        Args:
            model: Model name reported by the provider.
            input_tokens: Prompt token count.
            output_tokens: Completion token count.
            response_text: Assistant plain-text response, if any.
            tool_calls: Tool calls as dicts with ``id``, ``name`` and
                ``arguments`` keys.
            time_to_first_token_ms: Streaming time-to-first-token, if known.
        """
        if not self.span.is_recording():
            return
        self.span.set_attributes(
            _optional_attributes(
                {
                    semconv.GEN_AI_RESPONSE_MODEL: model,
                    semconv.GEN_AI_USAGE_INPUT_TOKENS: input_tokens,
                    semconv.GEN_AI_USAGE_OUTPUT_TOKENS: output_tokens,
                    semconv.RASA_LLM_TIME_TO_FIRST_TOKEN_MS: time_to_first_token_ms,
                    semconv.RASA_LLM_RESPONSE_TOOL_NAMES: (
                        [str(tool_call.get("name")) for tool_call in tool_calls]
                        if tool_calls
                        else None
                    ),
                    semconv.RASA_LLM_RESPONSE_TOOL_CALL_IDS: (
                        [str(tool_call.get("id")) for tool_call in tool_calls]
                        if tool_calls
                        else None
                    ),
                    semconv.GEN_AI_OUTPUT_MESSAGES: (
                        _json_dump([_output_message(response_text, tool_calls)])
                        if content_capture_wanted()
                        else None
                    ),
                }
            )
        )


class ToolExecutionSpan:
    """Typed recorder for stamping a tool result onto an execution span."""

    def __init__(self, span: Span) -> None:
        self.span = span

    def record_arguments(self, arguments: Mapping[str, Any]) -> None:
        """Replace the span's tool arguments.

        For callers whose recorded arguments differ from the ones the span
        started with, e.g. after a hook rewrote them.

        Args:
            arguments: JSON-serialisable tool arguments.
        """
        if not self.span.is_recording() or not content_capture_wanted():
            return
        self.span.set_attribute(
            semconv.GEN_AI_TOOL_CALL_ARGUMENTS, _json_dump(dict(arguments))
        )

    def record_result(
        self,
        *,
        result: Any = None,
        is_error: bool = False,
        error_message: Optional[str] = None,
    ) -> None:
        """Stamp the tool outcome on the span.

        The tool's own error text is content: it can carry customer data a
        tool echoed back, so it lives only in ``gen_ai.tool.call.result``
        (filtered per sink) and never in the status description, which
        every sink receives.

        Args:
            result: JSON-serialisable tool result; non-serialisable values
                are stringified.
            is_error: Whether the tool reported a failure. Sets the span
                status to ``ERROR`` and ``error.type`` to ``tool_error``.
            error_message: Ignored for the status description, kept for
                callers that already extract it; the text is in *result*.
        """
        if not self.span.is_recording():
            return
        if is_error:
            self.span.set_status(
                Status(StatusCode.ERROR, TOOL_ERROR_STATUS_DESCRIPTION)
            )
        self.span.set_attributes(
            _optional_attributes(
                {
                    semconv.ERROR_TYPE: semconv.ERROR_TYPE_TOOL if is_error else None,
                    semconv.GEN_AI_TOOL_CALL_RESULT: (
                        _json_dump(result)
                        if result is not None and content_capture_wanted()
                        else None
                    ),
                }
            )
        )


@contextmanager
def llm_call_purpose(purpose: str) -> Iterator[None]:
    """Label LLM inference spans opened in this context with *purpose*.

    Callers other than the main conversation loop (rephrasing, fact
    discovery) wrap their completion call so the resulting ``chat`` span's
    ``rasa.llm.purpose`` tells it apart from the main loop. Calls outside any
    such context carry ``semconv.LLM_PURPOSE_MAIN``.

    Args:
        purpose: One of the ``semconv.LLM_PURPOSE_*`` values.
    """
    reset_token = _call_purpose.set(purpose)
    try:
        yield
    finally:
        _call_purpose.reset(reset_token)


def record_event_ids(
    target: Union[Span, LLMInferenceSpan, ToolExecutionSpan],
    event_ids: Sequence[str],
) -> None:
    """Stamp the ids of tracker events appended while *target* was open.

    This is the span-to-event join: events carry no span reference, spans
    list the events they produced. Calling it again replaces the previous
    list, so callers pass the complete set once, before the span ends.

    Args:
        target: A span, or a recorder wrapping one.
        event_ids: Tracker event ids, in append order. An empty sequence is
            recorded as an empty list, so consumers can tell "produced no
            events" apart from "not stamped".
    """
    span = target if isinstance(target, Span) else target.span
    if not span.is_recording():
        return
    span.set_attribute(
        semconv.RASA_EVENT_IDS, [str(event_id) for event_id in event_ids]
    )


def record_turn_latency(span: Span, latency_breakdown: Mapping[str, Any]) -> None:
    """Stamp a turn latency breakdown on *span* as ``rasa.turn.latency.*``.

    Nested mappings are flattened with ``_`` (``{"full_turn":
    {"prediction_loop_ms": 1}}`` becomes
    ``rasa.turn.latency.full_turn_prediction_loop_ms``). Every name ends in
    ``_ms``; non-numeric values (including booleans) are skipped.

    Args:
        span: The ``rasa.turn`` span.
        latency_breakdown: Latency values in milliseconds, possibly nested.
    """
    if not span.is_recording():
        return
    for name, value in _flatten_latency(latency_breakdown).items():
        span.set_attribute(f"{semconv.RASA_TURN_LATENCY_PREFIX}{name}", value)


def set_error_type(span: Span, error_type: str) -> None:
    """Stamp ``error.type`` on a recording span that ends with ``ERROR``.

    Args:
        span: The failing span.
        error_type: The exception class name, or one of the
            ``semconv.ERROR_TYPE_*`` kinds for a reported failure.
    """
    if span.is_recording():
        span.set_attribute(semconv.ERROR_TYPE, error_type)


def current_turn_span() -> Span:
    """Return the ``rasa.turn`` span of the current context.

    Returns:
        The innermost active turn span, or a non-recording span outside
        :func:`turn_span`.
    """
    parent_context = _turn_parent_context.get()
    if parent_context is None:
        return trace.INVALID_SPAN
    return trace.get_current_span(parent_context)


@contextmanager
def bind_correlation_ids(conversation_id: str, turn_id: str) -> Iterator[None]:
    """Bind correlation ids to the context without opening a turn span.

    GenAI spans opened inside the block carry ``rasa.conversation.id`` and
    ``rasa.turn.id``, so work that runs after the turn span has ended (e.g.
    post-turn fact discovery) still routes and joins with its turn.

    Args:
        conversation_id: The tracker ``sender_id``.
        turn_id: Id of the turn the work belongs to.
    """
    reset_token = _correlation_ids.set(
        {
            semconv.RASA_CONVERSATION_ID: conversation_id,
            semconv.RASA_TURN_ID: turn_id,
        }
    )
    try:
        yield
    finally:
        _correlation_ids.reset(reset_token)


@contextmanager
def turn_span(
    conversation_id: str,
    turn_id: str,
    cancellation_exceptions: CancellationExceptionTypes = (),
) -> Iterator[Span]:
    """Open the per-turn root span and bind correlation ids to the context.

    Every GenAI span opened while this context manager is active, across
    ``await`` boundaries in the same task context, is stamped with the same
    ``rasa.conversation.id`` / ``rasa.turn.id`` pair and parented to the
    turn span. The turn span itself parents to the current span, if any. An
    exception escaping the block records the exception and sets ``ERROR``
    status and ``error.type``, except cancellations, which mark the span
    ``rasa.cancelled``.

    Args:
        conversation_id: The tracker ``sender_id``.
        turn_id: The triggering ``UserUttered.message_id``, or a fresh uuid
            for engine-driven turns without a user message.
        cancellation_exceptions: Exception types that mean the turn was
            cancelled rather than failed, in addition to
            ``asyncio.CancelledError``.

    Yields:
        The turn span (non-recording when no span processor is attached).
    """
    with bind_correlation_ids(conversation_id, turn_id):
        with _tracer().start_as_current_span(
            semconv.SPAN_NAME_TURN,
            kind=SpanKind.INTERNAL,
            attributes=_correlation_ids.get(),
            record_exception=False,
            set_status_on_exception=False,
        ) as span:
            reset_token = _turn_parent_context.set(trace.set_span_in_context(span))
            try:
                yield span
            except (asyncio.CancelledError, Exception) as exc:
                _record_escaped_exception(span, exc, cancellation_exceptions)
                raise
            finally:
                _turn_parent_context.reset(reset_token)


def start_llm_inference_span(
    *,
    request_model: Optional[str] = None,
    messages: Optional[List[Dict[str, Any]]] = None,
    tool_names: Optional[List[str]] = None,
    tool_definitions: Optional[List[Dict[str, Any]]] = None,
    gated_tool_names: Optional[List[str]] = None,
    iteration: Optional[int] = None,
    skill_id: Optional[str] = None,
    cancellation_exceptions: CancellationExceptionTypes = (),
) -> LLMInferenceSpan:
    """Start a ``chat`` inference span around one LLM call.

    The span may stay open after the network call returns, e.g. until the
    caller has applied the response to the tracker and can stamp the
    resulting event ids. The span is not made current; wrap the network call
    in :meth:`LLMInferenceSpan.activate` and finish with
    :meth:`LLMInferenceSpan.end`.

    Request attributes, content included, are stamped at span *start* so
    in-flight consumers (the Inspector) can display a running call; the
    response is added via :meth:`LLMInferenceSpan.record_response`.

    Args:
        request_model: Configured model name, if known before the call.
        messages: OpenAI-format message list sent to the model.
        tool_names: Names of the tools offered to the call. The caller
            extracts them so this module stays agnostic of the provider
            schema format.
        tool_definitions: Full tool schemas offered to the call.
        gated_tool_names: Declared tools withheld from this call because
            their gate condition is inactive.
        iteration: Zero-based index of this call within the turn's
            LLM/tool loop.
        skill_id: Id of the skill active for this call, if any.
        cancellation_exceptions: Exception types that mean the call was
            cancelled rather than failed, in addition to
            ``asyncio.CancelledError``.

    Returns:
        A recorder wrapping the started span.
    """
    tracer = _tracer()
    span_name = (
        f"{semconv.OPERATION_CHAT} {request_model}"
        if request_model
        else semconv.OPERATION_CHAT
    )
    span = tracer.start_span(
        span_name,
        context=_turn_parent_context.get(),
        kind=SpanKind.CLIENT,
        attributes=_llm_request_attributes(
            request_model=request_model,
            messages=messages,
            tool_names=tool_names,
            tool_definitions=tool_definitions,
            gated_tool_names=gated_tool_names,
            iteration=iteration,
            skill_id=skill_id,
        )
        if _is_recording_tracer(tracer)
        else None,
    )
    return LLMInferenceSpan(span, cancellation_exceptions)


@contextmanager
def skill_phase_span(
    *,
    iteration: int,
    cancellation_exceptions: CancellationExceptionTypes = (),
) -> Iterator[Span]:
    """Open an ``advance_steps`` span around one deterministic phase of the loop.

    The span is a child of the turn span and carries the turn's correlation
    ids. The caller stamps the skill state the phase left behind
    (``rasa.skill.*`` / ``rasa.tool.gates``) before it ends. Exceptions
    escaping the block are recorded like on the other engine spans:
    cancellations mark it ``rasa.cancelled``, anything else sets ``ERROR``.

    Args:
        iteration: Zero-based index of the phase within the turn's loop.
        cancellation_exceptions: Exception types that mean the phase was
            cancelled rather than failed.

    Yields:
        The span (non-recording when no span processor is attached).
    """
    tracer = _tracer()
    attributes: Optional[Dict[str, Any]] = None
    if _is_recording_tracer(tracer):
        attributes = {
            **(_correlation_ids.get() or {}),
            semconv.RASA_LLM_ITERATION: iteration,
        }
    with tracer.start_as_current_span(
        semconv.SPAN_NAME_ADVANCE_STEPS,
        kind=SpanKind.INTERNAL,
        context=_turn_parent_context.get(),
        attributes=attributes,
        record_exception=False,
        set_status_on_exception=False,
    ) as span:
        try:
            yield span
        except (asyncio.CancelledError, Exception) as exc:
            _record_escaped_exception(span, exc, cancellation_exceptions)
            raise


@contextmanager
def tool_execution_span(
    *,
    tool_name: str,
    tool_call_id: Optional[str] = None,
    arguments: Optional[Dict[str, Any]] = None,
    skill_id: Optional[str] = None,
    source: Optional[str] = None,
    cancellation_exceptions: CancellationExceptionTypes = (),
) -> Iterator[ToolExecutionSpan]:
    """Open an ``execute_tool`` span around one tool dispatch.

    Exceptions escaping the block are recorded on the span and set its status
    to ``ERROR``, except cancellations, which mark the span
    ``rasa.cancelled``. Tool-reported failures are recorded via
    :meth:`ToolExecutionSpan.record_result`.

    Args:
        tool_name: Name of the tool being executed.
        tool_call_id: Provider tool-call id pairing the execution to the
            LLM response that requested it; ``None`` for tools no model
            requested.
        arguments: Tool arguments.
        skill_id: Id of the skill the tool belongs to, if any.
        source: Who requested the tool (``semconv.TOOL_SOURCE_*``),
            stamped as ``rasa.tool.source``.
        cancellation_exceptions: Exception types that mean the dispatch was
            cancelled rather than failed, in addition to
            ``asyncio.CancelledError``.

    Yields:
        A recorder wrapping the live span.
    """
    tracer = _tracer()
    attributes: Optional[Dict[str, Any]] = None
    if _is_recording_tracer(tracer):
        attributes = {
            semconv.GEN_AI_OPERATION_NAME: semconv.OPERATION_EXECUTE_TOOL,
            semconv.GEN_AI_TOOL_NAME: tool_name,
            **(_correlation_ids.get() or {}),
        }
        attributes.update(
            _optional_attributes(
                {
                    semconv.GEN_AI_TOOL_CALL_ID: tool_call_id,
                    semconv.RASA_TOOL_SOURCE: source,
                    semconv.RASA_SKILL_ID: skill_id,
                    semconv.GEN_AI_TOOL_CALL_ARGUMENTS: (
                        _json_dump(arguments)
                        if arguments is not None and content_capture_wanted()
                        else None
                    ),
                }
            )
        )

    with tracer.start_as_current_span(
        f"{semconv.OPERATION_EXECUTE_TOOL} {tool_name}",
        context=_turn_parent_context.get(),
        kind=SpanKind.INTERNAL,
        attributes=attributes,
        record_exception=False,
        set_status_on_exception=False,
    ) as span:
        try:
            yield ToolExecutionSpan(span)
        except (asyncio.CancelledError, Exception) as exc:
            _record_escaped_exception(span, exc, cancellation_exceptions)
            raise


def _llm_request_attributes(
    *,
    request_model: Optional[str],
    messages: Optional[List[Dict[str, Any]]],
    tool_names: Optional[List[str]],
    tool_definitions: Optional[List[Dict[str, Any]]],
    gated_tool_names: Optional[List[str]],
    iteration: Optional[int],
    skill_id: Optional[str],
) -> Dict[str, Any]:
    """Build the start-time attributes of a ``chat`` span.

    Messages and tool definitions are encoded only when some attached span
    processor wants content.
    """
    capture_content = content_capture_wanted()
    return {
        semconv.GEN_AI_OPERATION_NAME: semconv.OPERATION_CHAT,
        semconv.RASA_LLM_PURPOSE: _call_purpose.get(),
        **(_correlation_ids.get() or {}),
        **_optional_attributes(
            {
                semconv.GEN_AI_REQUEST_MODEL: request_model or None,
                semconv.RASA_LLM_ITERATION: iteration,
                semconv.RASA_SKILL_ID: skill_id,
                semconv.RASA_LLM_TOOL_NAMES: list(tool_names) if tool_names else None,
                semconv.RASA_LLM_GATED_TOOL_NAMES: (
                    list(gated_tool_names) if gated_tool_names else None
                ),
                semconv.GEN_AI_INPUT_MESSAGES: (
                    _json_dump(messages) if messages and capture_content else None
                ),
                semconv.GEN_AI_TOOL_DEFINITIONS: (
                    _json_dump(tool_definitions)
                    if tool_definitions and capture_content
                    else None
                ),
            }
        ),
    }


def _output_message(
    response_text: Optional[str], tool_calls: Optional[List[Dict[str, Any]]]
) -> Dict[str, Any]:
    """Build the OpenAI-format assistant message of a response."""
    output_message: Dict[str, Any] = {"role": "assistant"}
    if response_text is not None:
        output_message["content"] = response_text
    if tool_calls:
        output_message["tool_calls"] = tool_calls
    return output_message


# Status description of a failed tool call; the tool's own message is content.
TOOL_ERROR_STATUS_DESCRIPTION = "Tool reported an error."


def _mark_cancelled(span: Span) -> None:
    """Flag *span* as cancelled; its status stays unset."""
    if span.is_recording():
        span.set_attribute(semconv.RASA_CANCELLED, True)


def _record_escaped_exception(
    span: Span,
    exc: BaseException,
    cancellation_exceptions: CancellationExceptionTypes,
) -> None:
    """Record an exception escaping *span* as a cancellation or a failure.

    ``asyncio.CancelledError`` and *cancellation_exceptions* mark the span
    cancelled. Failures get the recorded exception and an ``ERROR`` status,
    worded like the OTel SDK's own ``set_status_on_exception`` description.
    """
    if isinstance(exc, (asyncio.CancelledError, *cancellation_exceptions)):
        _mark_cancelled(span)
        return
    if not span.is_recording():
        return
    span.record_exception(exc)
    span.set_status(Status(StatusCode.ERROR, f"{type(exc).__name__}: {exc}"))
    set_error_type(span, type(exc).__name__)


def _flatten_latency(
    latency_breakdown: Mapping[str, Any], prefix: str = ""
) -> Dict[str, float]:
    """Flatten nested latency values into ``<path>_ms`` names."""
    flattened: Dict[str, float] = {}
    for key, value in latency_breakdown.items():
        name = f"{prefix}{key}"
        if isinstance(value, Mapping):
            flattened.update(_flatten_latency(value, prefix=f"{name}_"))
        elif isinstance(value, (int, float)) and not isinstance(value, bool):
            attribute_name = name if name.endswith("_ms") else f"{name}_ms"
            flattened[attribute_name] = float(value)
    return flattened


def _optional_attributes(optional_attributes: Dict[str, Any]) -> Dict[str, Any]:
    """Return the non-``None`` entries of *optional_attributes*.

    Shared by every place that stamps a set of attributes some of which may be
    unknown (request and response of a ``chat`` span, a tool result), so an
    unset value is consistently left off the span instead of recorded as
    ``None``.
    """
    return {
        key: value for key, value in optional_attributes.items() if value is not None
    }


_NO_OP_TRACER = trace.NoOpTracer()
_tracer_cache = TracerCache(semconv.TRACER_NAME)


def _tracer() -> trace.Tracer:
    """Resolve the tracer at call time so late-attached sinks apply.

    Without any span processor, spans would be recorded only to be dropped,
    so a no-op tracer is returned instead.
    """
    if not tracing_enabled():
        return _NO_OP_TRACER
    return _tracer_cache.get()


def _is_recording_tracer(tracer: trace.Tracer) -> bool:
    """Return whether spans from *tracer* are worth building attributes for."""
    return not isinstance(tracer, trace.NoOpTracer)


def _json_dump(value: Any) -> str:
    """JSON-encode a payload for a span attribute without ever raising.

    Non-serialisable leaves are stringified; a payload that cannot be encoded
    at all (e.g. a circular reference) is recorded as its ``str`` form.
    """
    try:
        return json.dumps(value, default=str)
    except (TypeError, ValueError):
        return json.dumps(str(value))
