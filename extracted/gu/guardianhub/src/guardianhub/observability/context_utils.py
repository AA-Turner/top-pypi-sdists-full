import hashlib
import os
from contextlib import contextmanager
from typing import Optional, Dict, Any

from opentelemetry import baggage, context, trace
from opentelemetry.trace import SpanContext, TraceFlags


# --- One trace per mission ---------------------------------------------------------------------------------------
# A mission's trace id is fixed by its session (guardianhub.agents.observability.mission_trace_id): the SDK's phase,
# step and LLM spans already write to it. Work done for the mission elsewhere (Sutram's graph runs, the mission's
# Temporal workflow and activities, and the services they call) joins it by running under mission_context(session).
# The parent is a fixed span id per session that nobody writes: the spans hang under the mission trace, and a span with
# a parent is never read as the trace's root, so the trace keeps its name (mission:<agent>).

def anchor_span_id(session_id: str) -> int:
    """The parent span id under which a mission's other spans hang: fixed by the session, never 0."""
    return int(hashlib.sha256(f"{session_id}:workflows".encode()).hexdigest()[:16], 16) or 1


def _mission_trace_int(session_id: Optional[str]) -> Optional[int]:
    if not session_id:
        return None
    try:
        from guardianhub.agents.observability import mission_trace_id
        hex_id = mission_trace_id(str(session_id))
        return int(hex_id, 16) if hex_id else None
    except Exception:
        return None


def mission_context(session_id: Optional[str], base_ctx: Optional[context.Context] = None) -> Optional[context.Context]:
    """A context (base_ctx, else the current one, so its baggage is kept) whose current span is in the mission's
    trace. None when there is no session or no trace id, or when the current span already is in that trace."""
    trace_id = _mission_trace_int(session_id)
    if not trace_id:
        return None
    current = trace.get_current_span(base_ctx).get_span_context()
    if current.is_valid and current.trace_id == trace_id:
        return None
    parent = SpanContext(trace_id=trace_id, span_id=anchor_span_id(str(session_id)), is_remote=True,
                         trace_flags=TraceFlags(TraceFlags.SAMPLED))
    return trace.set_span_in_context(trace.NonRecordingSpan(parent), context=base_ctx)


@contextmanager
def mission_trace_scope(session_id: Optional[str]):
    """Run a block inside the mission trace (a Sutram graph run for a mission, a workflow start). No-op without one."""
    ctx = mission_context(session_id)
    if ctx is None:
        yield
        return
    token = context.attach(ctx)
    try:
        yield
    finally:
        context.detach(token)


async def in_mission_trace(stream, session_id: Optional[str]):
    """An async iterator (a graph's astream) run inside the mission trace. The context is attached only while the next
    item is produced, never across a yield, so a consumer in another context (a streaming HTTP response) is safe."""
    ctx = mission_context(session_id)
    iterator = stream.__aiter__()
    while True:
        token = context.attach(ctx) if ctx is not None else None
        try:
            item = await iterator.__anext__()
        except StopAsyncIteration:
            return
        finally:
            if token is not None:
                context.detach(token)
        yield item


def build_sovereign_context(
    baggage_items: Dict[str, Any],
    trace_id_hex: Optional[str] = None,
    base_ctx: Optional[context.Context] = None,
    join_mission: bool = True,
) -> context.Context:
    """
    The Master Builder: Creates an immutable OTel context chain.

    With a session_id in the baggage (and join_mission), the context is in that mission's trace, whatever trace_id_hex
    says: Sutram's graph runs for a mission belong to the mission trace, not to the HTTP request that resumed them.
    """
    # 1. Inherit existing reality (crucial for Baggage continuity)
    ctx = base_ctx if base_ctx is not None else context.get_current()

    session_id = baggage_items.get("session_id") if join_mission else None
    in_mission = False
    if session_id:
        joined = mission_context(session_id, base_ctx=ctx)
        if joined is not None:
            ctx, in_mission = joined, True
        else:
            in_mission = _mission_trace_int(session_id) is not None and \
                trace.get_current_span(ctx).get_span_context().trace_id == _mission_trace_int(session_id)

    # 2. 🔗 Lazarus Logic: Rebuild the Lineage
    if trace_id_hex and not in_mission:
        try:
            # Fallback span_id: Get current or generate a deterministic one from session_id
            # Using 0 is often ignored by exporters like Langfuse
            current_span = trace.get_current_span().get_span_context()
            fallback_span_id = current_span.span_id if current_span.span_id != 0 else int(os.urandom(8).hex(), 16)

            span_context = SpanContext(
                trace_id=int(trace_id_hex, 16),
                span_id=fallback_span_id,
                is_remote=True,
                trace_flags=TraceFlags(TraceFlags.SAMPLED)
            )
            # This "Welds" the trace ID to the context
            ctx = trace.set_span_in_context(trace.NonRecordingSpan(span_context), context=ctx)
        except Exception as e:
            # Don't let a trace parsing error kill the mission
            print(f"⚠️ Trace reconstitution failed: {e}")

    # 3. 🎒 Immutable Baggage Chain
    for key, value in baggage_items.items():
        if value:
            # We use str() to ensure it's not a NoneType or Object
            ctx = baggage.set_value(key, str(value), context=ctx)

    return ctx

def set_baggage_context(baggage_items: Dict[str, Any], current_ctx: Optional[context.Context] = None) -> context.Token:
    """Attaches identity baggage to the current execution thread. Baggage only: the trace stays the caller's (a state
    read for a mission is not part of the mission's trace)."""
    ctx = build_sovereign_context(baggage_items, base_ctx=current_ctx or context.get_current(), join_mission=False)
    return context.attach(ctx)

def reconstitute_trace_context(trace_id_hex: str, baggage_items: Dict[str, Any]) -> context.Context:
    """Helper for /resume logic to rebuild a trace from Postgres state: the mission's trace when the baggage names the
    session, else the stored trace id."""
    return build_sovereign_context(baggage_items, trace_id_hex=trace_id_hex)
