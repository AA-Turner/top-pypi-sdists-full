"""Best-effort Langfuse SDK trace and span updates.

Used by CALM v1 and the Studio builder. Mantle does not use the Langfuse SDK:
its engine spans reach Langfuse through the OTLP span sink
(:mod:`rasa.tracing.genai.langfuse_export`).
"""

from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Any, Dict, Generator, List, Literal, Optional, Tuple

import structlog

from rasa.builder.telemetry.langfuse_integration.langfuse_compat import (
    is_langfuse_configured,
    with_langfuse,
)
from rasa.tracing.constants import (
    LANGFUSE_SESSION_URL_METADATA_KEY,
    LANGFUSE_TRACE_ID_METADATA_KEY,
    LANGFUSE_TRACE_URL_METADATA_KEY,
)

structlogger = structlog.get_logger()
LANGFUSE_SESSION_URL_TEMPLATE_ENV_VAR = "LANGFUSE_SESSION_URL_TEMPLATE"


def get_current_trace_context(sender_id: Optional[str] = None) -> Dict[str, str]:
    """Return current Langfuse trace context for attaching to events."""
    if not is_langfuse_configured():
        return {}
    try:
        with with_langfuse() as lf:
            if not lf:
                return {}
            langfuse_client = lf.get_client()
            trace_id = langfuse_client.get_current_trace_id()
            if not trace_id:
                return {}

            trace_context: Dict[str, str] = {
                LANGFUSE_TRACE_ID_METADATA_KEY: str(trace_id)
            }

            trace_url: Optional[str]
            try:
                trace_url = langfuse_client.get_trace_url(trace_id=trace_id)
            except TypeError:
                # Compatibility with older SDK versions
                # Trace ID inferred from active trace context
                trace_url = langfuse_client.get_trace_url()

            if trace_url:
                trace_context[LANGFUSE_TRACE_URL_METADATA_KEY] = trace_url

            if sender_id:
                session_template = os.getenv(LANGFUSE_SESSION_URL_TEMPLATE_ENV_VAR)
                if session_template:
                    try:
                        trace_context[LANGFUSE_SESSION_URL_METADATA_KEY] = (
                            session_template.format(
                                session_id=sender_id,
                                sender_id=sender_id,
                            )
                        )
                    except Exception:
                        pass

            return trace_context
    except Exception as e:
        structlogger.debug(
            "langfuse_telemetry.get_current_trace_context.failed",
            error=repr(e),
        )
        return {}


@contextmanager
def langfuse_turn_attributes(
    *,
    sender_id: Optional[str],
    message_id: Optional[str],
    user_id: Optional[str] = None,
    assistant_id: Optional[str] = None,
    model_id: Optional[str] = None,
    input_channel: Optional[str] = None,
    tags: Optional[List[str]] = None,
) -> Generator[None, None, None]:
    """Attach turn-level trace attributes for the duration of the wrapped block.

    The sender ID becomes the Langfuse session, alongside the user, tags and the
    turn's IDs as metadata. They are set on the current observation (the turn's
    root span) and on every observation opened inside the block.

    Best-effort: if Langfuse is unavailable or the attributes cannot be applied,
    the block still runs. Exceptions raised inside the block always propagate.
    """
    with langfuse_trace_attributes(
        session_id=sender_id,
        user_id=user_id,
        tags=tags,
        metadata={
            "sender_id": sender_id,
            "message_id": message_id,
            "assistant_id": assistant_id,
            "model_id": model_id,
            "input_channel": input_channel,
        },
    ):
        yield


@contextmanager
def langfuse_trace_attributes(
    *,
    session_id: Optional[str] = None,
    user_id: Optional[str] = None,
    tags: Optional[List[str]] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> Generator[None, None, None]:
    """Attach trace attributes for the duration of the wrapped block.

    The session, user, tags and metadata are set on the current observation and
    on every observation opened inside the block; Langfuse shows them as the
    trace's attributes. The session and user IDs and metadata values are sent as
    strings, with ``None`` metadata values left out, as Langfuse only propagates
    string values.

    Best-effort: if Langfuse is unavailable or the attributes cannot be applied,
    the block still runs. Exceptions raised inside the block always propagate.
    """
    string_metadata = {
        key: str(value) for key, value in (metadata or {}).items() if value is not None
    }
    # IDs from message metadata or job payloads can be numbers despite the type.
    attributes_context_manager = _start_trace_attributes(
        session_id=None if session_id is None else str(session_id),
        user_id=None if user_id is None else str(user_id),
        tags=tags,
        metadata=string_metadata or None,
    )
    with _best_effort_context(
        attributes_context_manager,
        log_event_prefix="langfuse_telemetry.trace_attributes",
    ):
        yield


def set_current_trace_attributes(
    *,
    session_id: Optional[str] = None,
    user_id: Optional[str] = None,
    tags: Optional[List[str]] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> None:
    """Attach trace attributes to the current observation only (best-effort).

    Same as :func:`langfuse_trace_attributes`, for attributes known only after
    the observations that would inherit them have been opened, e.g. a run's
    outcome recorded on the trace's root span at the end.
    """
    with langfuse_trace_attributes(
        session_id=session_id, user_id=user_id, tags=tags, metadata=metadata
    ):
        pass


def update_current_trace_io(
    *,
    trace_input: Optional[Any] = None,
    trace_output: Optional[Any] = None,
) -> None:
    """Best-effort update of the current trace's input and output.

    A value left as ``None`` is not sent, so it keeps what was set earlier, e.g.
    an output-only update keeps the trace's input.
    """
    if not is_langfuse_configured():
        return
    try:
        with with_langfuse() as lf:
            if not lf:
                return
            lf.get_client().set_current_trace_io(input=trace_input, output=trace_output)
    except Exception as e:
        structlogger.debug(
            "langfuse_telemetry.update_current_trace_io.failed",
            error=repr(e),
        )


def update_current_span_metadata(
    *,
    name: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
    span_input: Optional[Any] = None,
    span_output: Optional[Any] = None,
) -> None:
    """Best-effort update of current observation/span metadata."""
    if not is_langfuse_configured():
        return
    try:
        with with_langfuse() as lf:
            if not lf:
                return
            langfuse_client = lf.get_client()
            kwargs: Dict[str, Any] = {}
            if name:
                kwargs["name"] = name
            if metadata:
                kwargs["metadata"] = metadata
            if span_input is not None:
                kwargs["input"] = span_input
            if span_output is not None:
                kwargs["output"] = span_output
            if kwargs:
                langfuse_client.update_current_span(**kwargs)
    except Exception as e:
        structlogger.debug(
            "langfuse_telemetry.update_current_span_metadata.failed",
            error=repr(e),
        )


def mark_current_observation_failed(status_message: str) -> None:
    """Best-effort: set the current observation's level to ``ERROR``.

    For operations that report a failure as data rather than raising, e.g. a
    tool that returns an error to the model: Langfuse marks an observation
    ``ERROR`` only when its span fails, so without this the failure cannot be
    found by filtering on the level.

    Args:
        status_message: Why the operation failed, shown on the observation.
    """
    if not is_langfuse_configured():
        return
    try:
        with with_langfuse() as lf:
            if not lf:
                return
            lf.get_client().update_current_span(
                level="ERROR", status_message=status_message
            )
    except Exception as e:
        structlogger.debug(
            "langfuse_telemetry.mark_current_observation_failed.failed",
            error=repr(e),
        )


class LangfuseSpanHandle:
    """Handle yielded by :func:`langfuse_span` for recording span I/O.

    ``update`` targets the current observation — the span opened by the
    enclosing :func:`langfuse_span` block — so call it inside the ``with`` body
    to attach the span's output (or extra metadata/name). It is best-effort and
    a no-op when Langfuse is unavailable.
    """

    def update(
        self,
        *,
        name: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        output: Optional[Any] = None,
    ) -> None:
        """Record name/metadata/output on the current span (best-effort)."""
        update_current_span_metadata(name=name, metadata=metadata, span_output=output)


class LangfuseGenerationHandle:
    """Handle yielded by :func:`langfuse_generation` for recording LLM call details.

    ``update`` writes to the generation opened by the enclosing
    :func:`langfuse_generation` block, so call it inside the ``with`` body. It is
    best-effort and a no-op when the generation could not be opened.
    """

    def __init__(self, generation: Optional[Any]) -> None:
        self._generation = generation

    def update(
        self,
        *,
        output: Optional[Any] = None,
        model: Optional[str] = None,
        model_parameters: Optional[Dict[str, Any]] = None,
        usage_details: Optional[Dict[str, int]] = None,
        cost_details: Optional[Dict[str, float]] = None,
    ) -> None:
        """Record output, model and usage on the generation (best-effort)."""
        fields = {
            key: value
            for key, value in {
                "output": output,
                "model": model,
                "model_parameters": model_parameters,
                "usage_details": usage_details,
                "cost_details": cost_details,
            }.items()
            if value is not None
        }
        if self._generation is None or not fields:
            return
        try:
            self._generation.update(**fields)
        except Exception as e:
            structlogger.debug(
                "langfuse_telemetry.langfuse_generation.update_failed",
                error=repr(e),
            )


@contextmanager
def langfuse_span(
    *,
    name: str,
    metadata: Optional[Dict[str, Any]] = None,
    span_input: Optional[Any] = None,
    as_type: Literal["span", "chain", "tool"] = "span",
) -> Generator[LangfuseSpanHandle, None, None]:
    """Open a best-effort child Langfuse span around the wrapped block.

    Reuses the existing Langfuse/LiteLLM OTEL context: the span becomes the
    current observation for the duration of the block, so any LLM generation
    emitted inside it (via the LiteLLM success callback) nests underneath.

    The span is best-effort. If Langfuse is unavailable, span creation fails, or
    entering/closing the span raises, the block still runs, just untraced.
    Exceptions raised inside the block are never swallowed — they propagate to
    the caller after the span records them on exit.

    Args:
        name: Span name, e.g. ``"llm.main"``.
        metadata: Optional structured metadata (IDs, counts, flags) to attach to
            the span. Do not put raw prompt/response text or PII here — span
            metadata is not redacted. Prompt/response content belongs in
            ``span_input`` and the span output (the Langfuse observation
            input/output fields), consistent with the nested LLM generation.
        span_input: Optional span input value (e.g. prompt messages). May carry
            user content; recorded as the Langfuse observation input, not
            metadata.
        as_type: Langfuse observation type: ``"tool"`` for a tool call,
            ``"chain"`` for a step that prepares and makes an LLM call (the call
            itself is the nested generation), ``"span"`` otherwise.

    Yields:
        A :class:`LangfuseSpanHandle`; call ``handle.update(output=...)`` inside
        the block to record the span output.
    """
    span_context_manager = _start_langfuse_span(
        name=name,
        metadata=_metadata_with_bound_call_type(metadata),
        span_input=span_input,
        as_type=as_type,
    )
    with _best_effort_context(
        span_context_manager, log_event_prefix="langfuse_telemetry.langfuse_span"
    ):
        yield LangfuseSpanHandle()


@contextmanager
def langfuse_generation(
    *,
    name: str,
    generation_input: Optional[Any] = None,
) -> Generator[LangfuseGenerationHandle, None, None]:
    """Open a best-effort Langfuse generation (one LLM call) around the wrapped block.

    Same guarantees as :func:`langfuse_span`: if the generation cannot be opened,
    the block still runs untraced, and exceptions raised inside the block always
    propagate.

    Args:
        name: Generation name, e.g. ``"MessageClassifier.classify"``.
        generation_input: Optional generation input (e.g. the prompt). May carry
            user content; recorded as the Langfuse observation input.

    Yields:
        A :class:`LangfuseGenerationHandle`; call ``handle.update(...)`` inside the
        block to record the output, model parameters and usage.
    """
    generation_context_manager = _start_langfuse_span(
        name=name, metadata=None, span_input=generation_input, as_type="generation"
    )
    with _best_effort_context(
        generation_context_manager,
        log_event_prefix="langfuse_telemetry.langfuse_generation",
    ) as generation:
        yield LangfuseGenerationHandle(generation)


def _metadata_with_bound_call_type(
    metadata: Optional[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    """Copy the bound call type into span metadata when the caller omitted it.

    An explicit ``call_type`` wins, so a span that already names its call is
    left alone. Spans opened with no binding stay unlabelled.
    """
    from rasa.tracing.engine_token_usage import current_engine_call_type

    call_type = current_engine_call_type()
    if call_type is None:
        return metadata
    merged = dict(metadata or {})
    merged.setdefault("call_type", call_type)
    return merged


def _start_langfuse_span(
    *,
    name: str,
    metadata: Optional[Dict[str, Any]],
    span_input: Optional[Any],
    as_type: Literal["span", "chain", "tool", "generation"],
) -> Optional[Any]:
    """Return a current-observation context manager, or None when unavailable.

    Only the span *setup* is guarded so that a failure to create the span
    degrades gracefully, while exceptions raised by the traced block itself
    still propagate (the block runs outside this ``try``).

    Returns:
        The Langfuse ``start_as_current_observation`` context manager, or ``None``
        if Langfuse is not available or the span could not be created.
    """
    if not is_langfuse_configured():
        return None
    try:
        with with_langfuse() as lf:
            if not lf:
                return None
            langfuse_client = lf.get_client()
            kwargs: Dict[str, Any] = {"name": name}
            if span_input is not None:
                kwargs["input"] = span_input
            if metadata is not None:
                kwargs["metadata"] = metadata
            return langfuse_client.start_as_current_observation(
                as_type=as_type, **kwargs
            )
    except Exception as e:
        structlogger.debug(
            "langfuse_telemetry.langfuse_span.failed",
            as_type=as_type,
            error=repr(e),
        )
        return None


def _start_trace_attributes(
    *,
    session_id: Optional[str],
    user_id: Optional[str],
    tags: Optional[List[str]],
    metadata: Optional[Dict[str, str]],
) -> Optional[Any]:
    """Return a ``propagate_attributes`` context manager, or None when unavailable.

    Only the setup is guarded, as in :func:`_start_langfuse_span`; the block the
    attributes wrap runs outside this ``try``.
    """
    if not is_langfuse_configured():
        return None
    try:
        with with_langfuse() as lf:
            if not lf:
                return None
            return lf.propagate_attributes(
                session_id=session_id,
                user_id=user_id,
                tags=tags,
                metadata=metadata,
            )
    except Exception as e:
        structlogger.debug(
            "langfuse_telemetry.trace_attributes.failed",
            error=repr(e),
        )
        return None


@contextmanager
def _best_effort_context(
    context_manager: Optional[Any], *, log_event_prefix: str
) -> Generator[Optional[Any], None, None]:
    """Run the wrapped block inside *context_manager* without letting it fail.

    If *context_manager* is ``None`` or entering it raises, the block runs
    without it. An exception raised by the block (incl. ``CancelledError``) is
    passed to ``__exit__`` and then re-raised; a failure while exiting is logged
    and never surfaces to the caller.

    Args:
        context_manager: Langfuse context manager to enter, or ``None``.
        log_event_prefix: Prefix for the ``enter_failed`` / ``exit_failed`` debug
            log events.

    Yields:
        The value returned by entering *context_manager* (e.g. the opened
        observation), or ``None`` when the block runs without it.
    """
    if context_manager is None:
        yield None
        return

    # Best-effort: if *entering* fails, run the wrapped block untraced rather
    # than letting a tracing error abort the caller.
    try:
        entered = context_manager.__enter__()
    except Exception as enter_error:
        structlogger.debug(
            f"{log_event_prefix}.enter_failed",
            error=repr(enter_error),
        )
        yield None
        return

    exc_info: Tuple[Any, Any, Any] = (None, None, None)
    try:
        yield entered
    except BaseException as block_error:
        # Capture the exception so the context records it on close, then
        # re-raise — the block's exception is never swallowed.
        exc_info = (type(block_error), block_error, block_error.__traceback__)
        raise
    finally:
        # Closing is best-effort too: a close failure must neither mask a block
        # exception nor surface as an error in the caller.
        try:
            context_manager.__exit__(*exc_info)
        except Exception as exit_error:
            structlogger.debug(
                f"{log_event_prefix}.exit_failed",
                error=repr(exit_error),
            )
