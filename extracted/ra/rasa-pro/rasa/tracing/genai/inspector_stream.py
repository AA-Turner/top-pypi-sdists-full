"""In-process span streaming for the Inspector.

``InspectorSpanProcessor`` is an OTel ``SpanProcessor`` that forwards engine
spans to registered async sinks (the Inspector channels) as small JSON-safe
messages: a ``span_started`` message at span start, so long-running LLM calls
are visible while in flight, and a ``span_ended`` message on completion.

Spans can start and end on worker threads while the Inspector's servers live
on the Sanic event loop, so delivery always goes through
``asyncio.run_coroutine_threadsafe`` onto the loop captured at sink
registration. Spans without a ``rasa.conversation.id`` attribute are dropped:
they cannot be routed to a conversation and must never be broadcast. Only
spans of instrumentation scope ``rasa.genai`` are forwarded, so voice spans
(and their spoken content) never reach the Inspector stream or its history.

The processor is attached to the process-owned tracer provider
(:func:`rasa.tracing.provider.get_tracer_provider`) and keeps span content:
the Inspector is a development tool that shows prompts and tool payloads.

Every routable ``span_ended`` message is also handed to the registered span
history (:func:`register_span_history`), which persists it locally so the
Inspector can replay a conversation's spans after a reload or restart.
``span_started`` messages are live only.
"""

from __future__ import annotations

import asyncio
import threading
from typing import Any, Awaitable, Callable, Dict, Mapping, Optional, Sequence, Tuple

import structlog
from opentelemetry.context import Context
from opentelemetry.sdk.trace import ReadableSpan, Span, SpanProcessor
from opentelemetry.sdk.trace import TracerProvider as SdkTracerProvider

from rasa.tracing.genai import semconv
from rasa.tracing.genai.span_store import SpanHistory, SpanHistoryWriter
from rasa.tracing.provider import get_tracer_provider

structlogger = structlog.get_logger()

INSPECTOR_INSTRUMENTATION_SCOPES = frozenset({semconv.TRACER_NAME})

SPAN_STARTED_MESSAGE_TYPE = "span_started"
SPAN_ENDED_MESSAGE_TYPE = "span_ended"

SpanSink = Callable[[str, Dict[str, Any]], Awaitable[None]]
"""Async callable receiving ``(conversation_id, span_message)``."""

_NANOSECONDS_PER_MILLISECOND = 1_000_000


class _SinkRegistration:
    """A sink plus the event loop its coroutine must run on."""

    def __init__(self, sink: SpanSink, loop: asyncio.AbstractEventLoop) -> None:
        self.sink = sink
        self.loop = loop


class _HistoryRegistration:
    """A span history writer shared by the registrations of one key and loop."""

    def __init__(self, store: SpanHistory, loop: asyncio.AbstractEventLoop) -> None:
        self.store = store
        self.loop = loop
        self.writer = SpanHistoryWriter(store, loop)
        self.reference_count = 0

    def serves(self, store: SpanHistory, loop: asyncio.AbstractEventLoop) -> bool:
        """Whether this registration writes *store*'s storage on *loop*."""
        return self.store.key == store.key and self.loop is loop


# Replaced wholesale under the lock, never mutated: span callbacks on other
# threads iterate a consistent snapshot without taking the lock.
_sink_registrations: Tuple[_SinkRegistration, ...] = ()
_history_registrations: Tuple[_HistoryRegistration, ...] = ()
_registry_lock = threading.Lock()
_provider_with_processor: Optional[SdkTracerProvider] = None


def register_inspector_span_sink(
    sink: SpanSink, loop: asyncio.AbstractEventLoop
) -> Callable[[], None]:
    """Register an async sink for streamed span messages.

    Args:
        sink: Coroutine function called with ``(conversation_id, message)``.
        loop: Event loop the sink must be scheduled on (the server loop).

    Returns:
        A zero-argument callable that removes the registration again. Calling
        it more than once is a no-op.
    """
    global _sink_registrations

    registration = _SinkRegistration(sink, loop)
    with _registry_lock:
        _sink_registrations = (*_sink_registrations, registration)

    def _unregister() -> None:
        global _sink_registrations
        with _registry_lock:
            _sink_registrations = tuple(
                existing
                for existing in _sink_registrations
                if existing is not registration
            )

    return _unregister


class SpanSubscription:
    """A sink (and optional history) registration that can be undone and drained.

    Callable for convenience: calling it unsubscribes.
    """

    def __init__(
        self,
        unregister_callbacks: Sequence[Callable[[], Optional[SpanHistoryWriter]]],
    ) -> None:
        self._unregister_callbacks = list(unregister_callbacks)
        self._closed_writers: list[SpanHistoryWriter] = []
        self._unsubscribed = False

    def __call__(self) -> None:
        self.unsubscribe()

    def unsubscribe(self) -> None:
        """Remove every registration made for this subscription (idempotent)."""
        if self._unsubscribed:
            return
        self._unsubscribed = True
        for unregister in self._unregister_callbacks:
            writer = unregister()
            if writer is not None:
                self._closed_writers.append(writer)

    async def wait_history_closed(self, timeout: Optional[float] = None) -> None:
        """Await the history writers this subscription closed, bounded.

        Must be awaited on the writers' loop. Writers still shared with other
        subscriptions were not closed and are not awaited.
        """
        writers, self._closed_writers = self._closed_writers, []
        for writer in writers:
            if timeout is None:
                await writer.wait_closed()
            else:
                await writer.wait_closed(timeout)


def register_span_history(
    store: SpanHistory, loop: asyncio.AbstractEventLoop
) -> Callable[[], Optional[SpanHistoryWriter]]:
    """Persist every routable ``span_ended`` message to ``store``.

    Registrations are keyed by the store's ``key`` (its root directory, or
    the identity of an in-memory store) and *loop*: channels of one server that
    resolve to the same storage (the development inspector wrapping the
    Inspector channel, or several Inspector channels) share one writer, so a
    span is written once. The first registration for a key and loop starts
    its writer task, which prunes expired history once. A registration left
    behind by a server whose loop has closed (e.g. one restarted in-process)
    is dropped, since its writer can no longer run.

    Args:
        store: The history store to write to.
        loop: The server event loop the writer task runs on.

    Returns:
        A zero-argument callable that removes this registration and returns
        the writer when this removal closed it (last registration of its
        key), else ``None``. Calling it more than once is a no-op.
    """
    global _history_registrations

    with _registry_lock:
        live_registrations = tuple(
            existing
            for existing in _history_registrations
            if not existing.loop.is_closed()
        )
        registration = next(
            (
                existing
                for existing in live_registrations
                if existing.serves(store, loop)
            ),
            None,
        )
        if registration is None:
            registration = _HistoryRegistration(store, loop)
            live_registrations = (*live_registrations, registration)
        _history_registrations = live_registrations
        registration.reference_count += 1

    unregistered = False

    def _unregister() -> Optional[SpanHistoryWriter]:
        nonlocal unregistered
        global _history_registrations
        with _registry_lock:
            if unregistered:
                return None
            unregistered = True
            registration.reference_count -= 1
            if registration.reference_count > 0:
                return None
            _history_registrations = tuple(
                existing
                for existing in _history_registrations
                if existing is not registration
            )
        registration.writer.close()
        return registration.writer

    return _unregister


def active_span_history_stores() -> Tuple[SpanHistory, ...]:
    """Return the stores of every live span history registration.

    Lets code without a channel reference (the REST tracker endpoint) read the
    history the running Inspector channels persist. Empty when no channel
    persists span history.
    """
    return tuple(registration.store for registration in _history_registrations)


def subscribe(
    sink: SpanSink,
    loop: asyncio.AbstractEventLoop,
    history_store: Optional[SpanHistory] = None,
) -> SpanSubscription:
    """Stream span messages to *sink* and optionally persist them to history.

    Attaches the :class:`InspectorSpanProcessor` to the owned provider (once
    per provider), registers *sink*, and registers *history_store* for ended
    spans when given.

    Args:
        sink: Coroutine function called with ``(conversation_id, message)``.
        loop: Event loop the sink must be scheduled on (the server loop).
        history_store: Store that persists ended spans for replay, if any.

    Returns:
        The subscription; its ``unsubscribe()`` (or calling it) removes every
        registration made here, and ``wait_history_closed()`` awaits the
        history writer it closed. Unsubscribing more than once is a no-op.
    """
    ensure_inspector_span_processor()
    unregister_callbacks: list[Callable[[], Optional[SpanHistoryWriter]]] = [
        _without_result(register_inspector_span_sink(sink, loop))
    ]
    if history_store is not None:
        unregister_callbacks.append(register_span_history(history_store, loop))
    return SpanSubscription(unregister_callbacks)


def _without_result(
    unregister: Callable[[], None],
) -> Callable[[], Optional[SpanHistoryWriter]]:
    def _call() -> Optional[SpanHistoryWriter]:
        unregister()
        return None

    return _call


def ensure_inspector_span_processor() -> None:
    """Attach an :class:`InspectorSpanProcessor` to the owned tracer provider.

    Idempotent per provider: repeated calls (several Inspector channels, or a
    server restarted in-process) never attach a second processor, so spans are
    never streamed twice.
    """
    global _provider_with_processor

    provider = get_tracer_provider()
    with _registry_lock:
        if _provider_with_processor is provider:
            return
        provider.add_span_processor(InspectorSpanProcessor())
        _provider_with_processor = provider


class InspectorSpanProcessor(SpanProcessor):
    """Streams engine spans to registered Inspector sinks as they happen.

    The processor stays attached once an Inspector channel started, but it
    only counts as a listening sink (:attr:`is_active`) while a sink or a
    history store is registered: without subscribers the tracing gate stays
    closed, so no span content is built for nobody.
    """

    @property
    def is_active(self) -> bool:
        """Whether a sink or history store is registered to receive spans."""
        return bool(_sink_registrations or _history_registrations)

    def on_start(self, span: Span, parent_context: Optional[Context] = None) -> None:
        """Forward a ``span_started`` message for routable spans."""
        self._dispatch(span, SPAN_STARTED_MESSAGE_TYPE)

    def on_end(self, span: ReadableSpan) -> None:
        """Forward a ``span_ended`` message for routable spans."""
        self._dispatch(span, SPAN_ENDED_MESSAGE_TYPE)

    def shutdown(self) -> None:
        """Nothing to release: sinks are owned by their channels."""

    def force_flush(self, timeout_millis: int = 30000) -> bool:
        """Report success: delivery is scheduled per span, nothing is buffered."""
        return True

    def _dispatch(self, span: ReadableSpan, message_type: str) -> None:
        """Serialize the span, schedule it to every sink and persist it."""
        registrations = _sink_registrations
        histories = (
            _history_registrations if message_type == SPAN_ENDED_MESSAGE_TYPE else ()
        )
        if not registrations and not histories:
            return
        scope = span.instrumentation_scope
        if scope is None or scope.name not in INSPECTOR_INSTRUMENTATION_SCOPES:
            return
        attributes = span.attributes or {}
        conversation_id = attributes.get(semconv.RASA_CONVERSATION_ID)
        if not isinstance(conversation_id, str) or not conversation_id:
            return
        # Built now, not at delivery: the span keeps mutating after on_start.
        # Sinks and history writers share the dict and must not mutate it.
        message = span_message(span, message_type)
        for registration in registrations:
            _schedule_delivery(registration, conversation_id, message)
        for history in histories:
            history.writer.submit(conversation_id, message)


def span_message(span: ReadableSpan, message_type: str) -> Dict[str, Any]:
    """Build the JSON-safe wire message for one span lifecycle edge.

    Args:
        span: The started or ended span.
        message_type: ``span_started`` or ``span_ended``.

    Returns:
        The message dict. ``end_time_ms`` is ``None`` and ``status`` is
        ``"unset"`` while the span is in flight.
    """
    context = span.context
    return {
        "type": message_type,
        "span_id": f"{context.span_id:016x}" if context else None,
        "trace_id": f"{context.trace_id:032x}" if context else None,
        "parent_span_id": (
            f"{span.parent.span_id:016x}" if span.parent is not None else None
        ),
        "name": span.name,
        "kind": span.kind.name,
        "start_time_ms": _nanoseconds_to_milliseconds(span.start_time),
        "end_time_ms": _nanoseconds_to_milliseconds(span.end_time),
        "status": span.status.status_code.name.lower(),
        "status_message": span.status.description,
        "attributes": _json_safe_attributes(span.attributes or {}),
    }


def _schedule_delivery(
    registration: _SinkRegistration,
    conversation_id: str,
    message: Dict[str, Any],
) -> None:
    """Hand the message to the sink on its loop; never raise into tracing."""
    delivery = _deliver(registration.sink, conversation_id, message)
    try:
        asyncio.run_coroutine_threadsafe(delivery, registration.loop)
    except RuntimeError as error:
        # The loop is closed while the server shuts down.
        delivery.close()
        structlogger.debug(
            "tracing.genai.inspector_stream.loop_unavailable",
            error=str(error),
        )


async def _deliver(
    sink: SpanSink, conversation_id: str, message: Dict[str, Any]
) -> None:
    """Await the sink, containing any sink failure to a warning log."""
    try:
        await sink(conversation_id, message)
    except Exception as error:
        structlogger.warning(
            "tracing.genai.inspector_stream.sink_failed",
            error=str(error),
            error_type=type(error).__name__,
        )


def _nanoseconds_to_milliseconds(timestamp_ns: Optional[int]) -> Optional[float]:
    """Convert an OTel epoch-nanosecond timestamp to float milliseconds."""
    if timestamp_ns is None:
        return None
    return timestamp_ns / _NANOSECONDS_PER_MILLISECOND


def _json_safe_attributes(attributes: Mapping[str, Any]) -> Dict[str, Any]:
    """Copy OTel attributes, turning sequence values (tuples) into lists."""
    return {
        key: list(value) if isinstance(value, tuple) else value
        for key, value in attributes.items()
    }
