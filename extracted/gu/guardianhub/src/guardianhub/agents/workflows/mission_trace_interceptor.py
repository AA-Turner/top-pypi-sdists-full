"""
One trace per mission: a mission's Temporal workflow starts inside the mission's trace.

The mission trace (observability.mission_trace_id: fixed by the session) holds the phase, step and LLM spans the SDK
writes itself. Everything else a run does was traced by OpenTelemetry under a fresh trace per workflow run: Temporal's
StartWorkflow / RunWorkflow / StartActivity / RunActivity spans, and through the activities' HTTP calls, aura-llm,
ashtadhyayi and the MCP tools. On 18 Dec that was ~28,000 spans in 6 hours, none of them findable from the mission.

Temporal's TracingInterceptor writes the current OpenTelemetry context into the workflow's headers when the workflow
is started, and the worker opens every workflow, child workflow and activity span under it. So it is enough that the
start happens inside the mission trace: this client interceptor, placed before TracingInterceptor (the first in the
list is the outermost), finds the session in the workflow's input and makes the mission trace current for the start.
Workflows whose input names no session (schedules, sync jobs) start as before, one trace per run.

The context itself (a fixed parent span per session in the mission trace) is
guardianhub.observability.context_utils.mission_context, which Sutram uses too.

    client_interceptors()   [MissionTraceInterceptor(), TracingInterceptor()]: for every Client.connect
"""
from __future__ import annotations

from typing import Any, Optional

from temporalio import client

from guardianhub.observability.context_utils import (  # noqa: F401  (re-exported)
    anchor_span_id, mission_context, mission_trace_scope)

WORKFLOW_ID_PREFIX = "mission-"


def session_of(input: Any) -> Optional[str]:
    """The mission session a workflow start is for: its first argument's session_id (a MissionRequest or a dict), else
    a workflow id of the form mission-<session>. None when the start is not for a mission."""
    args = list(getattr(input, "args", None) or [])
    if args:
        first = args[0]
        sid = first.get("session_id") if isinstance(first, dict) else getattr(first, "session_id", None)
        if sid:
            # A gate's or a dispatch's session joins its run (metadata.trace_session / trace_parent from Sutram)
            from guardianhub.observability.context_utils import bind
            meta = first.get("metadata") if isinstance(first, dict) else getattr(first, "metadata", None)
            bind(str(sid), meta)
            return str(sid)
    wid = str(getattr(input, "id", "") or "")
    if wid.startswith(WORKFLOW_ID_PREFIX):
        return wid[len(WORKFLOW_ID_PREFIX):] or None
    return None


class MissionTraceInterceptor(client.Interceptor):
    """Starts a mission's workflow inside the mission trace (see the module doc). Goes before TracingInterceptor."""

    def intercept_client(self, next: client.OutboundInterceptor) -> client.OutboundInterceptor:
        return _MissionTraceOutbound(next)


class _MissionTraceOutbound(client.OutboundInterceptor):
    async def start_workflow(self, input: client.StartWorkflowInput) -> client.WorkflowHandle:
        with mission_trace_scope(session_of(input)):
            return await super().start_workflow(input)


# --- Worker side: a workflow whose input names a session runs in that mission's trace, however it was started ------
# A Temporal Schedule starts its workflows on the server (no client interceptor runs), and a mission's child workflow
# inherits its parent's trace: Dhruv's dhruv_agent_step runs under Kobra's Telegram intake run, a schedule. Temporal's
# TracingWorkflowInboundInterceptor reads the workflow's context from its start headers once, into
# _workflow_context_carrier; MissionTracingInterceptor sets that carrier from the workflow's input first.

def mission_carrier(session_id: Optional[str]) -> Optional[dict]:
    """The W3C carrier (traceparent) of the mission trace, under the session's fixed parent span; None without one."""
    from guardianhub.observability.context_utils import _mission_trace_int
    trace_id = _mission_trace_int(session_id)
    if not trace_id:
        return None
    from guardianhub.observability.context_utils import MISSION_BAGGAGE, trace_root
    return {"traceparent": f"00-{trace_id:032x}-{anchor_span_id(str(session_id)):016x}-01",
            "baggage": f"{MISSION_BAGGAGE}={trace_root(str(session_id))}"}


def _trace_of(carrier: Optional[dict]) -> Optional[str]:
    parts = str((carrier or {}).get("traceparent") or "").split("-")
    return parts[1] if len(parts) == 4 else None


def join_mission(inbound: Any, args: Any, workflow_id: Optional[str]) -> bool:
    """Point a TracingWorkflowInboundInterceptor at the mission trace of its workflow's session (before it reads its
    headers). False when the workflow is for no session, is already in that trace, or the interceptor is not the
    kind this knows (another temporalio version): it then traces as before."""
    carrier = mission_carrier(session_of(type("Start", (), {"args": args, "id": workflow_id})))
    if carrier is None or not hasattr(inbound, "_load_workflow_context_carrier") \
            or not hasattr(inbound, "_workflow_context_carrier"):
        return False
    try:
        if _trace_of(inbound._load_workflow_context_carrier()) == _trace_of(carrier):
            return False
    except Exception:
        pass
    inbound._workflow_context_carrier = carrier
    return True


_INBOUND_CLASSES: dict = {}


def _mission_inbound_class(base: type) -> type:
    if base not in _INBOUND_CLASSES:
        class MissionTracingWorkflowInbound(base):
            async def execute_workflow(self, input):
                from temporalio import workflow
                join_mission(self, getattr(input, "args", None), workflow.info().workflow_id)
                return await super().execute_workflow(input)
        _INBOUND_CLASSES[base] = MissionTracingWorkflowInbound
    return _INBOUND_CLASSES[base]


try:
    from temporalio.contrib.opentelemetry import TracingInterceptor as _TracingInterceptor

    class MissionTracingInterceptor(_TracingInterceptor):
        """Temporal's TracingInterceptor, with a mission's workflows in the mission trace (client and worker side)."""

        def workflow_interceptor_class(self, input):
            return _mission_inbound_class(super().workflow_interceptor_class(input))
except ImportError:   # temporalio without OpenTelemetry support
    MissionTracingInterceptor = None


def has_tracing(interceptors: Any) -> bool:
    """Whether a client's interceptors already trace with the mission (a worker on that client gets them too)."""
    return MissionTracingInterceptor is not None and \
        any(isinstance(i, MissionTracingInterceptor) for i in interceptors or [])


def client_interceptors() -> list:
    """The interceptors every Temporal client gets: the mission trace first, then Temporal's OpenTelemetry tracing
    (mission-aware). A worker on this client uses the tracing one too: do not add another."""
    if MissionTracingInterceptor is None:
        return [MissionTraceInterceptor()]
    return [MissionTraceInterceptor(), MissionTracingInterceptor()]
