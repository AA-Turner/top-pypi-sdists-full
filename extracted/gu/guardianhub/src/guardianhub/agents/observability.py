"""
Mission observability: one Langfuse trace per mission, a span per lifecycle phase / plan step /
memory operation, deterministic scores, and read-back of the evaluators configured in Langfuse.

    trace id = Langfuse.create_trace_id(seed=session_id)

so every activity, memory call and LLM call of a mission lands in the same trace without passing
ids around. Hooks: mission_ledger.ledger_phase (phases), mission_ledger.ledger_activity (plan steps),
memory_op (the episodic / memory / prompt managers), LLMClient (defaults its langfuse_trace_id).

Scores written by the SDK (source API):
    phase.<phase>   BOOLEAN  the lifecycle activity succeeded
    step_check      BOOLEAN  a plan step's check verdict (GREEN 1 / RED 0), comment = failed rules
Evaluator scores (source EVAL) come from Langfuse's own LLM-as-judge configs on the mission trace;
fetch_scores() reads them back after the mission for the ledger's lifecycle.evaluation row.

Everything here is best effort: no Langfuse, no keys or an error never affects the mission.
Env: MISSION_TRACING_ENABLED (default true).
"""
import asyncio
import contextvars
import hashlib
import json
import os
from typing import Any, Dict, List, Optional

from guardianhub import get_logger

logger = get_logger(__name__)

# {session_id, tenant_id, agent, phase, span_id} for the activity currently running
MISSION: contextvars.ContextVar = contextvars.ContextVar("guardianhub_mission", default=None)

_PREVIEW = 4000


def tracing_enabled() -> bool:
    return os.getenv("MISSION_TRACING_ENABLED", "true").strip().lower() == "true"


# Trace ids of mission runs this process has worked on (the Langfuse export keeps their spans)
_MISSION_TRACES: "dict[str, None]" = {}


def mission_trace_id(session_id: Optional[str]) -> Optional[str]:
    """The trace of the run the session belongs to (context_utils.trace_root: a gate's or a dispatch's session is
    bound to its run), fixed by the run's id."""
    if not session_id:
        return None
    from guardianhub.observability.context_utils import trace_root
    seed = trace_root(str(session_id)) or str(session_id)
    try:
        from langfuse import Langfuse
        hex_id = Langfuse.create_trace_id(seed=seed)
    except Exception:
        hex_id = hashlib.sha256(seed.encode()).hexdigest()[:32]
    _MISSION_TRACES[hex_id] = None
    if len(_MISSION_TRACES) > 20000:
        _MISSION_TRACES.pop(next(iter(_MISSION_TRACES)))
    return hex_id


def is_mission_trace(trace_hex: str) -> bool:
    return trace_hex in _MISSION_TRACES


def current_trace_id() -> Optional[str]:
    ctx = MISSION.get()
    return mission_trace_id(ctx.get("session_id")) if ctx else None


def _client(tenant_id: Optional[str] = None):
    """The Langfuse client of the tenant's own project (the mission's tenant when not given)."""
    if not tracing_enabled():
        return None
    if not tenant_id:
        mission = MISSION.get()
        tenant_id = mission.get("tenant_id") if mission else None
    try:
        from guardianhub.clients.langfuse.manager import LangfuseManager
        return LangfuseManager.for_tenant(tenant_id)
    except Exception:
        return None


def preview(value: Any, limit: int = _PREVIEW) -> Any:
    if value is None:
        return None
    if isinstance(value, str):
        return value if len(value) <= limit else value[:limit] + f"... [+{len(value) - limit} chars]"
    try:
        if hasattr(value, "model_dump"):
            value = value.model_dump(mode="json")
        text = json.dumps(value, default=str)
    except Exception:
        text = str(value)
    return text if len(text) <= limit else text[:limit] + f"... [+{len(text) - limit} chars]"


def mission_trace(session_id: Optional[str], agent: Optional[str], user_id: Optional[str] = None,
                  tags: Optional[List[str]] = None) -> Dict[str, Any]:
    """The mission trace's attributes. Every span of a mission sets the same ones: each phase and step span is a
    root span of the trace, and Langfuse names a trace after whichever root span it reads last unless the span says
    otherwise (on 1 Dec every mission trace was named `lifecycle.completion`)."""
    from guardianhub.observability.context_utils import is_bound, run_session, trace_root
    if is_bound(session_id):
        # Part of a run Sutram traces: the run's name (record_run_root's), never the agent's. Langfuse names a trace
        # after a span that sets trace attributes without a name (Test 10, 20 Dec: "lifecycle.completion").
        root = trace_root(session_id)
        return {"name": run_trace_name(root), "session_id": run_session(root),
                "tags": [t for t in (tags or []) if t] or None}
    return {"name": f"mission:{agent or 'agent'}", "session_id": run_session(session_id) if session_id else None,
            "user_id": user_id, "tags": [t for t in (tags or []) if t] or None}


def start_span(name: str, session_id: Optional[str], input: Any = None, metadata: Optional[Dict] = None,
               parent_span_id: Optional[str] = None, trace: Optional[Dict[str, Any]] = None,
               tenant_id: Optional[str] = None):
    lf = _client(tenant_id)
    trace_id = mission_trace_id(session_id)
    if not lf or not trace_id:
        return None
    try:
        ctx = {"trace_id": trace_id}
        parent_span_id = parent_span_id or _agent_parent(session_id, tenant_id)
        if parent_span_id:
            ctx["parent_span_id"] = parent_span_id
        span = lf.start_span(trace_context=ctx, name=name, input=preview(input), metadata=metadata)
        if trace:
            span.update_trace(**{k: v for k, v in trace.items() if v is not None})
        return span
    except Exception as e:
        logger.debug(f"[OBS] span {name} not started: {e}")
        return None


# The response models of a mission's debrief report: the generation the chosen evaluators judge
REPORT_MODELS = frozenset({"MissionDebriefReport"})


def start_generation(name: str, model: Optional[str], messages: Any, model_parameters: Optional[Dict] = None,
                     metadata: Optional[Dict] = None):
    """An LLM call inside a mission, as a generation under the current phase / step span of the mission trace (in
    the tenant's Langfuse project). None outside a mission or without Langfuse. Never raises."""
    mission = MISSION.get()
    if not mission or not mission.get("session_id"):
        return None
    lf = _client(mission.get("tenant_id"))
    trace_id = mission_trace_id(mission["session_id"])
    if not lf or not trace_id:
        return None
    try:
        ctx = {"trace_id": trace_id}
        parent = mission.get("span_id") or _agent_parent(mission["session_id"], mission.get("tenant_id"))
        if parent:
            ctx["parent_span_id"] = parent
        params = {k: v for k, v in (model_parameters or {}).items() if v is not None} or None
        if mission.get("eval_marks") and (metadata or {}).get("response_model") in REPORT_MODELS:
            # eval_<name>: "1" for each evaluator chosen for the mission, on the debrief report only: an agent's own
            # debrief may make other calls first (aiops catalogues the error lines), which are not what is judged
            metadata = {**(metadata or {}), **mission["eval_marks"]}
        return lf.start_generation(trace_context=ctx, name=name, model=model, input=preview(messages),
                                   model_parameters=params, metadata=metadata)
    except Exception as e:
        logger.debug(f"[OBS] generation {name} not started: {e}")
        return None


def end_generation(generation, response: Any = None, error: Optional[str] = None,
                   cost: Optional[float] = None) -> None:
    """Close a generation with the model that answered, its output, token usage (OpenAI response shape) and cost.

    cost is LiteLLM's (USD), sent only when above 0: LiteLLM reports 0 for a model it has no price for, and an
    ingested cost overrides the one Langfuse would compute from its own model prices (Settings > Models)."""
    if generation is None:
        return
    try:
        kwargs: Dict[str, Any] = {}
        if isinstance(response, dict):
            if response.get("model"):
                kwargs["model"] = response["model"]
            usage = response.get("usage") or {}
            usage_details = {k: int(usage[src]) for k, src in (("input", "prompt_tokens"), ("output", "completion_tokens"),
                                                               ("total", "total_tokens"))
                             if isinstance(usage.get(src), (int, float))}
            if usage_details:
                kwargs["usage_details"] = usage_details
        if isinstance(cost, (int, float)) and cost > 0:
            kwargs["cost_details"] = {"total": float(cost)}
        if isinstance(response, dict):
            choices = response.get("choices") or []
            message = (choices[0].get("message") or {}) if choices and isinstance(choices[0], dict) else {}
            kwargs["output"] = preview(message.get("content") if message.get("content") is not None else
                                       message.get("tool_calls") or response)
        if error:
            kwargs.update(level="ERROR", status_message=str(error)[:500])
        generation.update(**kwargs)
        generation.end()
    except Exception as e:
        logger.debug(f"[OBS] generation not ended cleanly: {e}")


class AgentRunTrace:
    """An OpenClaw agent run inside a mission step, recorded in the mission trace (tenant's project):

        step span
          └ openclaw.<agent>              the run: task in, final answer (or error) out, session key
              ├ openclaw.turn             each model turn: model group, provider, tokens, stop reason, text + tool calls
              └ tool.<name>               each tool call: arguments in, result out, ERROR when the tool failed

    OpenClaw calls LiteLLM itself and knows nothing of the mission, so the SDK records the run from the session
    messages it already polls (chat.history). Times are when a poll saw the message (up to the poll interval
    late); OpenClaw's own timestamp is in each observation's metadata. Never raises; a no-op outside a mission.
    """

    _SKIP = {("openclaw", "delivery-mirror")}     # OpenClaw copying its final reply to a channel: no model call

    def __init__(self, agent_id: str, session_key: str, task: Any):
        self.span, self._lf, self._calls = None, None, {}
        mission = MISSION.get()
        if not mission or not mission.get("session_id"):
            return
        self._lf = _client(mission.get("tenant_id"))
        trace_id = mission_trace_id(mission["session_id"])
        if not self._lf or not trace_id:
            return
        try:
            ctx = {"trace_id": trace_id}
            if mission.get("span_id"):
                ctx["parent_span_id"] = mission["span_id"]
            self.span = self._lf.start_span(trace_context=ctx, name=f"openclaw.{agent_id}", input=preview(task),
                                            metadata={"session_key": session_key, "agent_id": agent_id})
            self._ctx = {"trace_id": trace_id, "parent_span_id": self.span.id}
        except Exception as e:
            logger.debug(f"[OBS] openclaw run span not started: {e}")
            self.span = None

    @staticmethod
    def _blocks(m: Dict[str, Any]) -> List[Dict[str, Any]]:
        content = m.get("content")
        if isinstance(content, str):
            return [{"type": "text", "text": content}]
        return [b for b in content or [] if isinstance(b, dict)]

    def record(self, messages: List[Any]) -> None:
        if self.span is None:
            return
        for m in messages or []:
            try:
                if not isinstance(m, dict):
                    continue
                if m.get("role") == "assistant":
                    self._turn(m)
                elif m.get("role") == "toolResult":
                    self._tool(m)
            except Exception as e:
                logger.debug(f"[OBS] openclaw message not recorded: {e}")

    def _turn(self, m: Dict[str, Any]) -> None:
        if (m.get("provider"), m.get("model")) in self._SKIP:
            return
        blocks = self._blocks(m)
        calls = [b for b in blocks if b.get("type") == "toolCall"]
        for b in calls:
            self._calls[b.get("id")] = b
        text = "".join(b.get("text") or "" for b in blocks if b.get("type") == "text").strip()
        usage = m.get("usage") or {}
        usage_details = {k: int(usage[src]) for k, src in (("input", "input"), ("output", "output"),
                                                           ("cache_read", "cacheRead"), ("cache_write", "cacheWrite"),
                                                           ("total", "totalTokens"))
                         if isinstance(usage.get(src), (int, float))}
        cost = usage.get("cost") if isinstance(usage.get("cost"), dict) else {}
        cost_details = {k: float(v) for k, v in cost.items() if isinstance(v, (int, float))}
        error = m.get("stopReason") in ("error", "aborted")
        gen = self._lf.start_generation(
            trace_context=self._ctx, name="openclaw.turn", model=m.get("model"),
            output=preview({"text": text, "tool_calls": [{"name": b.get("name"), "arguments": b.get("arguments")}
                                                         for b in calls]} if calls else text),
            usage_details=usage_details or None,
            cost_details=cost_details if sum(cost_details.values()) > 0 else None,
            metadata={"provider": m.get("provider"), "stop_reason": m.get("stopReason"),
                      "response_id": m.get("responseId"), "openclaw_timestamp": m.get("timestamp")},
            level="ERROR" if error else None,
            status_message=str(m.get("errorMessage") or m.get("stopReason"))[:500] if error else None)
        gen.end()

    def _tool(self, m: Dict[str, Any]) -> None:
        call = self._calls.pop(m.get("toolCallId"), {})
        text = "".join(b.get("text") or "" for b in self._blocks(m) if b.get("type") == "text")
        failed = bool(m.get("isError"))
        span = self._lf.start_span(trace_context=self._ctx, name=f"tool.{m.get('toolName') or call.get('name') or 'tool'}",
                                   input=preview(call.get("arguments")), output=preview(text),
                                   metadata={"tool_call_id": m.get("toolCallId"), "openclaw_timestamp": m.get("timestamp")},
                                   level="ERROR" if failed else None,
                                   status_message=text[:500] if failed else None)
        span.end()

    def end(self, result: Dict[str, Any]) -> None:
        if self.span is None:
            return
        try:
            error = (result or {}).get("error")
            self.span.update(output=preview((result or {}).get("final_text") or error),
                             metadata={"ok": (result or {}).get("ok"), "tool_calls": (result or {}).get("tool_calls")},
                             **({"level": "ERROR", "status_message": str(error)[:500]} if error else {}))
            self.span.end()
        except Exception as e:
            logger.debug(f"[OBS] openclaw run span not ended cleanly: {e}")
        self.span = None


def end_span(span, output: Any = None, error: Optional[str] = None, trace_update: Optional[Dict] = None) -> None:
    if span is None:
        return
    try:
        kwargs: Dict[str, Any] = {"output": preview(output)}
        if error:
            kwargs.update(level="ERROR", status_message=str(error)[:500])
        span.update(**kwargs)
        if trace_update:
            span.update_trace(**{k: (preview(v) if k in ("input", "output") else v)
                                 for k, v in trace_update.items() if v is not None})
        span.end()
    except Exception as e:
        logger.debug(f"[OBS] span not ended cleanly: {e}")


def span_id(span) -> Optional[str]:
    return getattr(span, "id", None) if span is not None else None


def score(session_id: Optional[str], name: str, value: Any, comment: Optional[str] = None,
          data_type: Optional[str] = None, observation_id: Optional[str] = None,
          metadata: Optional[Dict] = None, tenant_id: Optional[str] = None) -> None:
    lf = _client(tenant_id)
    trace_id = mission_trace_id(session_id)
    if not lf or not trace_id:
        return
    try:
        lf.create_score(name=name, value=value, trace_id=trace_id, observation_id=observation_id,
                        data_type=data_type, comment=(comment or None) and str(comment)[:1000], metadata=metadata)
    except Exception as e:
        logger.debug(f"[OBS] score {name} not written: {e}")


# Langfuse's client gives up after about 5 s by default; reading one trace's scores took 6-8 s at home (25 Dec 2026), so
# most reads failed. The activity that reads them has 60 s.
SCORES_TIMEOUT_S = 40


async def fetch_scores(session_id: Optional[str], limit: int = 100,
                       tenant_id: Optional[str] = None) -> Optional[List[Dict[str, Any]]]:
    """All scores on the mission trace: [{name, value, source, comment, observation_id}] (sources API/EVAL/ANNOTATION).
    None when Langfuse could not be read, which is not the same as a trace without scores ([])."""
    lf = _client(tenant_id)
    trace_id = mission_trace_id(session_id)
    if not lf or not trace_id:
        return []

    def _get():
        return lf.api.score_v_2.get(trace_id=trace_id, limit=limit,
                                    request_options={"timeout_in_seconds": SCORES_TIMEOUT_S})

    try:
        resp = await asyncio.to_thread(_get)
    except Exception as e:
        logger.warning(f"[OBS] scores for {session_id} not readable: {type(e).__name__}: {e}")
        return None
    out = []
    for s in getattr(resp, "data", []) or []:
        source = getattr(s, "source", None)
        out.append({"name": getattr(s, "name", None), "value": getattr(s, "value", None),
                    "string_value": getattr(s, "string_value", None),
                    "source": getattr(source, "value", source), "comment": getattr(s, "comment", None),
                    "observation_id": getattr(s, "observation_id", None)})
    return out


def flush(tenant_id: Optional[str] = None) -> None:
    lf = _client(tenant_id)
    if lf:
        try:
            lf.flush()
        except Exception:
            pass



# ---------------------------------------------------------------- the run's tree (plan dna-governance-and-one-trace, B2)
# Spans whose ids are fixed (the run's root, each agent's span) are written through Langfuse's ingestion API, the only
# way to give an observation a chosen id; OTel spans and Langfuse spans that name them as parent then hang under them.
_RECORDED: "dict[str, None]" = {}
_RUN_ROOTS: "dict[str, str]" = {}          # runs whose root this process recorded (Sutram): run -> root span hex


def _ingest(lf, trace_body: Optional[Dict[str, Any]], span_body: Dict[str, Any]) -> bool:
    from datetime import datetime, timezone
    import uuid
    from langfuse.api.resources.ingestion.types import (CreateSpanBody, IngestionEvent_SpanCreate,
                                                        IngestionEvent_TraceCreate, TraceBody)
    now = datetime.now(timezone.utc)
    batch = []
    if trace_body:
        batch.append(IngestionEvent_TraceCreate(id=str(uuid.uuid4()), timestamp=now.isoformat(),
                                                body=TraceBody(**trace_body)))
    batch.append(IngestionEvent_SpanCreate(id=str(uuid.uuid4()), timestamp=now.isoformat(),
                                           body=CreateSpanBody(start_time=now, **span_body)))
    lf.api.ingestion.batch(batch=batch)
    return True


def record_span(session_id: Optional[str], span_hex_id: str, name: str, parent_hex: Optional[str] = None,
                input: Any = None, metadata: Optional[Dict[str, Any]] = None, trace: Optional[Dict[str, Any]] = None,
                tenant_id: Optional[str] = None, once: bool = True) -> bool:
    """Write one observation with a fixed id into the session's run trace (and the trace's own attributes when given).
    Once per process per id unless once=False. Never raises."""
    if not session_id or not span_hex_id or (once and span_hex_id in _RECORDED):
        return False
    lf = _client(tenant_id)
    trace_id = mission_trace_id(session_id)
    if not lf or not trace_id:
        return False
    try:
        body = {"id": span_hex_id, "trace_id": trace_id, "name": name, "input": preview(input),
                "metadata": metadata, "parent_observation_id": parent_hex}
        tb = {"id": trace_id, **{k: v for k, v in (trace or {}).items() if v is not None}} if trace else None
        _ingest(lf, tb, {k: v for k, v in body.items() if v is not None})
        _RECORDED[span_hex_id] = None
        if len(_RECORDED) > 20000:
            _RECORDED.pop(next(iter(_RECORDED)))
        return True
    except Exception as e:
        logger.debug(f"[OBS] span {name} not recorded: {e}")
        return False


def record_run_root(root: str, name: str, input: Any = None, user_id: Optional[str] = None,
                    tags: Optional[List[str]] = None, metadata: Optional[Dict[str, Any]] = None,
                    tenant_id: Optional[str] = None) -> Optional[str]:
    """Sutram: the run's root span (the anchor every unbound span of the run already names) and the trace's name,
    session (the mission key) and user. Returns the root span's hex id."""
    from guardianhub.observability.context_utils import root_anchor_span_id, run_session, span_hex
    hex_id = span_hex(root_anchor_span_id(root))
    name = name or run_trace_name(root)
    _RUN_ROOTS[root] = hex_id
    if len(_RUN_ROOTS) > 20000:
        _RUN_ROOTS.pop(next(iter(_RUN_ROOTS)))
    record_span(root, hex_id, name, input=input, metadata=metadata, tenant_id=tenant_id, trace={
        "name": name, "session_id": run_session(root), "user_id": user_id,
        "tags": [t for t in (tags or []) if t] or None, "input": preview(input)})
    return hex_id


def run_trace_name(root: str) -> str:
    return f"mission {root}"


def owns_run_io(session_id: Optional[str]) -> bool:
    """Whether this session's input and answer are the run's (the trace's input and output): the run's own session,
    or an unbound one. A gate's session (dna_resolution_<mission>, ...) is part of the run but not its answer."""
    from guardianhub.observability.context_utils import trace_root
    return not session_id or trace_root(session_id) == str(session_id)


def child_span_hex(root: str, key: str) -> str:
    """A fixed id for one of Sutram's gate or dispatch spans in the run (it becomes the agent's trace_parent)."""
    return hashlib.sha256(f"{root}:{key}".encode()).hexdigest()[:16]


def _agent_parent(session_id: Optional[str], tenant_id: Optional[str] = None) -> Optional[str]:
    """For a session bound to a run: this agent's span (recorded once, under the run's gate or dispatch span); the
    parent of the agent's phase and step spans. None for an unbound session."""
    from guardianhub.observability.context_utils import (_service, agent_anchor_span_id, is_bound, root_anchor_span_id,
                                                         span_hex, trace_parent, trace_root)
    if not is_bound(session_id):
        # The run's own process (Sutram): its spans for the run hang under the run's root span
        return _RUN_ROOTS.get(str(session_id)) if session_id else None
    hex_id = span_hex(agent_anchor_span_id(str(session_id)))
    if hex_id not in _RECORDED:
        parent = trace_parent(session_id) or span_hex(root_anchor_span_id(trace_root(session_id)))
        record_span(session_id, hex_id, f"agent {_service()}", parent_hex=parent,
                    metadata={"session_id": session_id, "service": _service()}, tenant_id=tenant_id)
    return hex_id
