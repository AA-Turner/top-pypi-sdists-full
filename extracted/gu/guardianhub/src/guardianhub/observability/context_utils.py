import hashlib
import os
import re
from collections import OrderedDict
from contextlib import contextmanager
from typing import Optional, Dict, Any, Tuple

from opentelemetry import baggage, context, trace
from opentelemetry.trace import SpanContext, TraceFlags


# --- One trace per mission ---------------------------------------------------------------------------------------
# A mission's trace id is fixed by its session (guardianhub.agents.observability.mission_trace_id): the SDK's phase,
# step and LLM spans already write to it. Work done for the mission elsewhere (Sutram's graph runs, the mission's
# Temporal workflow and activities, and the services they call) joins it by running under mission_context(session).
# The parent is a fixed span id per session that nobody writes: the spans hang under the mission trace, and a span with
# a parent is never read as the trace's root, so the trace keeps its name (mission:<agent>).

# --- One tree per run (plan dna-governance-and-one-trace-2026-12-20, part B) ---------------------------------------
# Sutram sends every gate and dispatch with metadata.trace_session (the run: the root's session) and
# metadata.trace_parent (the hex id of its gate or dispatch span). An agent binds its own session to them: its trace
# is then the run's (Dhruv's dna_resolution_<mission> no longer starts a trace of its own), and its spans hang under
# one "agent <service>" span (agent_anchor) recorded under that parent. A session bound to nothing traces as before.
_BINDINGS: "OrderedDict[str, Tuple[str, Optional[str]]]" = OrderedDict()
_MAX_BINDINGS = 20000
MISSION_BAGGAGE = "gh_mission"      # the run, carried to every service the run calls (Langfuse export keeps these)
_RUN_SUFFIX = re.compile(r"-R\d+$")


def _service() -> str:
    for key in ("GH_SERVICE__NAME", "OTEL_SERVICE_NAME", "SERVICE_NAME"):
        try:
            value = (os.environ.get(key) or "").strip()
        except Exception:
            value = ""
        if value:
            return value
    return "agent"


def bind(session_id: Optional[str], metadata: Any) -> bool:
    """Record that session_id belongs to the run metadata.trace_session, under the span metadata.trace_parent."""
    if not session_id or not isinstance(metadata, dict):
        return False
    root = str(metadata.get("trace_session") or "").strip()
    parent = str(metadata.get("trace_parent") or "").strip().lower() or None
    if parent and not re.fullmatch(r"[0-9a-f]{16}", parent):
        parent = None
    if not root and not parent:
        return False
    sid = str(session_id)
    _BINDINGS[sid] = (root or sid, parent)
    _BINDINGS.move_to_end(sid)
    while len(_BINDINGS) > _MAX_BINDINGS:
        _BINDINGS.popitem(last=False)
    return True


def bind_from(obj: Any) -> Optional[str]:
    """bind() from a MissionRequest, a mission payload or a step payload; returns the session it found."""
    if obj is None:
        return None
    get = (lambda k: obj.get(k)) if isinstance(obj, dict) else (lambda k: getattr(obj, k, None))
    sid = get("session_id")
    meta = get("metadata")
    if not isinstance(meta, dict):
        board = get("mission_board")
        if isinstance(board, dict):
            sid = sid or board.get("session_id")
            meta = board.get("metadata")
    if sid and isinstance(meta, dict):
        bind(str(sid), meta)
    return str(sid) if sid else None


def is_bound(session_id: Optional[str]) -> bool:
    return bool(session_id) and str(session_id) in _BINDINGS


def trace_root(session_id: Optional[str]) -> Optional[str]:
    """The run a session's spans belong to: its bound trace_session, else the session itself."""
    if not session_id:
        return None
    b = _BINDINGS.get(str(session_id))
    return b[0] if b else str(session_id)


def trace_parent(session_id: Optional[str]) -> Optional[str]:
    b = _BINDINGS.get(str(session_id)) if session_id else None
    return b[1] if b else None


def run_session(root: Optional[str]) -> Optional[str]:
    """The Langfuse session of a run: the mission key (a rerun's -R<n> removed), so a mission's runs sit together."""
    return _RUN_SUFFIX.sub("", str(root)) if root else None


def root_anchor_span_id(root: str) -> int:
    """The run's root span (Sutram records it): fixed by the run, never 0."""
    return int(hashlib.sha256(f"{root}:workflows".encode()).hexdigest()[:16], 16) or 1


def agent_anchor_span_id(session_id: str, service: Optional[str] = None) -> int:
    root = trace_root(session_id) or session_id
    return int(hashlib.sha256(f"{root}:{service or _service()}:{session_id}:agent".encode()).hexdigest()[:16], 16) or 1


def anchor_span_id(session_id: str) -> int:
    """The parent span id under which this process's spans for the session hang: its agent span when the session is
    bound to a run (agent_anchor_span_id), else the session's own root (as before part B)."""
    if is_bound(session_id):
        return agent_anchor_span_id(str(session_id))
    return root_anchor_span_id(str(session_id))


def _is_plumbing(span: Any) -> bool:
    """The current span is an HTTP server or client span (FastAPI, httpx, ...): it stays out of Langfuse
    (trace_routing.INFRASTRUCTURE_SCOPES), so spans under it would hang under a parent Langfuse never gets. Work
    started inside a request (an agent's /v1/mission/propose starting its workflow) is re-anchored instead."""
    scope = getattr(span, "instrumentation_scope", None) or getattr(span, "instrumentation_info", None)
    if scope is None:
        return False
    try:
        from guardianhub.observability.trace_routing import INFRASTRUCTURE_SCOPES
        return getattr(scope, "name", None) in INFRASTRUCTURE_SCOPES
    except Exception:
        return False


def span_hex(span_id: int) -> str:
    return f"{span_id:016x}"


def _mission_trace_int(session_id: Optional[str]) -> Optional[int]:
    if not session_id:
        return None
    try:
        from guardianhub.agents.observability import mission_trace_id
        hex_id = mission_trace_id(str(session_id))      # the run's (trace_root), there
        return int(hex_id, 16) if hex_id else None
    except Exception:
        return None


def mission_context(session_id: Optional[str], base_ctx: Optional[context.Context] = None) -> Optional[context.Context]:
    """A context (base_ctx, else the current one, so its baggage is kept) whose current span is in the mission's
    trace. None when there is no session or no trace id, or when the current span already is in that trace."""
    trace_id = _mission_trace_int(session_id)
    if not trace_id:
        return None
    span = trace.get_current_span(base_ctx)
    current = span.get_span_context()
    if current.is_valid and current.trace_id == trace_id and not _is_plumbing(span):
        return None
    parent = SpanContext(trace_id=trace_id, span_id=anchor_span_id(str(session_id)), is_remote=True,
                         trace_flags=TraceFlags(TraceFlags.SAMPLED))
    ctx = trace.set_span_in_context(trace.NonRecordingSpan(parent), context=base_ctx)
    # The run travels as baggage, so the services it calls (aura-llm, ashtadhyayi, MCP tools) mark their spans as
    # part of a mission and the Langfuse export keeps them (trace_routing.MissionSpanExporter)
    return baggage.set_baggage(MISSION_BAGGAGE, trace_root(str(session_id)), context=ctx)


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
