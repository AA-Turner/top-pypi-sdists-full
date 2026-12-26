# guardianhub/agents/mission_ledger.py
"""
Mission ledger: keep Temporal payloads small by storing step outputs in the tool registry.

    workflow ──(step + slim board)──▶ activity
                                         │  @ledger_activity
                                         ├─ reads the inputs it needs from the ledger
                                         ├─ runs the activity body unchanged
                                         ├─ writes the full output to the ledger
                                         └─ returns {step_id, attained, status, summary, data=<ref>}

The ledger lives in the tool registry (tenant DB): `mission_requests` (one row per mission, with
status/progress) and `mission_step_outputs` (one row per step). The UI's mission sidebar reads both.

A reference is a small dict that keeps what workflows branch on (status, reason, counts):

    {"_ledger_ref": "<step_id>", "status": "...", "reason": "...", "item_count": 42}

Empty outputs ({} / [] / None) are passed through unchanged, so "healthy equilibrium" checks still work.

Usage (agent service):

    from guardianhub.agents.mission_ledger import ledger_activity, open_mission, close_mission

    @activity.defn(name="loki_log_extract")
    @ledger_activity
    async def loki_log_extract(self, payload): ...      # body unchanged

Env:
    MISSION_LEDGER_ENABLED    true (default) | false: wrapper becomes a no-op (legacy payloads)
    TOOL_REGISTRY_SERVICE_KEY optional X-Service-Key; agents normally use their AGENT_API_KEY

If the ledger can't be written, the wrapper logs and returns the full (legacy) result, so a ledger
outage degrades to the old behaviour instead of failing missions. Reading a *referenced* input that
the ledger can't return raises, so Temporal retries the activity.
"""
import asyncio
import functools
import json
import os
from typing import Any, Awaitable, Callable, Dict, Iterable, List, Optional

import httpx

from guardianhub import get_logger
from guardianhub.config.settings import settings
from guardianhub.agents import observability as obs

logger = get_logger(__name__)

LEDGER_REF_KEY = "_ledger_ref"
# Temporal rejects payloads above 2 MB (TMPRL1103) and then retries, re-uploading each time. An output this
# large is never returned inline; and anything above the store cap is not sent to the registry either.
_INLINE_MAX = int(os.getenv("LEDGER_INLINE_MAX_BYTES", str(1_500_000)))
_STORE_MAX = int(os.getenv("LEDGER_MAX_STORE_BYTES", str(25 * 1024 * 1024)))
TOO_LARGE = "PAYLOAD_TOO_LARGE"


def _too_large(result: Dict[str, Any], data: Any, size: int, limit: int, where: str) -> Dict[str, Any]:
    reason = (f"step output is {size:,} bytes, over the {where} limit of {limit:,}: narrow the query "
              f"(window, resolution, limit) or store it as a result set")
    logger.error(f"🧱 [LEDGER] {TOO_LARGE}: {reason}")
    return {**{k: v for k, v in result.items() if k != "data"}, "attained": False, "status": TOO_LARGE,
            "reason": reason, "data": {"status": TOO_LARGE, "reason": reason,
                                       "item_count": len(data) if hasattr(data, "__len__") else None}}
# confidence: step support reads it from the reference (an activity's "certain, nothing to do" result, e.g. an
# empty inbox at confidence 1.0, otherwise scored 0.0 there and recruited a helper on every run)
_SUMMARY_KEYS = ("status", "reason", "summary_narrative", "summary", "extracted_count", "count", "total", "message",
                 "confidence")
_MAX_SUMMARY = 500


def ledger_enabled() -> bool:
    return os.getenv("MISSION_LEDGER_ENABLED", "true").strip().lower() == "true"


class LedgerUnavailable(Exception):
    pass


# =============================================================================
# Client
# =============================================================================
class MissionLedgerClient:
    """Thin client for the tool registry's /api/v1/mission-requests ledger routes."""

    def __init__(self, tenant_id: str, base_url: Optional[str] = None, timeout: float = 15.0):
        if not tenant_id:
            raise ValueError("tenant_id is required for the mission ledger")
        self.tenant_id = tenant_id
        self.base_url = str(base_url or settings.endpoints.get("TOOL_REGISTRY_URL", "http://localhost:8000")).rstrip("/")
        self.timeout = timeout

    def _headers(self) -> Dict[str, str]:
        from guardianhub.agents.auth import agent_auth_headers

        headers = {"X-Tenant-ID": self.tenant_id, "Content-Type": "application/json", **agent_auth_headers()}
        service_key = (os.getenv("TOOL_REGISTRY_SERVICE_KEY") or "").strip()
        if service_key:
            headers["X-Service-Key"] = service_key
        return headers

    async def _call(self, method: str, path: str, *, json_body: Any = None, params: Optional[Dict] = None,
                    allow_404: bool = False) -> Any:
        url = f"{self.base_url}/api/v1/mission-requests{path}"
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.request(method, url, headers=self._headers(), json=json_body, params=params)
        except httpx.HTTPError as e:
            raise LedgerUnavailable(f"{method} {path}: {e}") from e
        if allow_404 and resp.status_code == 404:
            return None
        if resp.status_code >= 400:
            raise LedgerUnavailable(f"{method} {path}: HTTP {resp.status_code} {resp.text[:300]}")
        return resp.json() if resp.content else None

    async def open_mission(self, mission: Dict[str, Any], step_count: int = 0) -> Dict[str, Any]:
        return await self._call("POST", "/ledger/open", json_body={"mission": mission, "step_count": step_count})

    async def link_lineage(self, session_id: str, lineage_key: Optional[str], template_id: Optional[str],
                           **fields) -> Dict[str, Any]:
        """Record which lineage/DNA a mission belongs to (creates a PENDING mission row if needed)."""
        body = {"lineage_key": lineage_key, "template_id": template_id, **fields}
        return await self._call("PUT", f"/session/{session_id}/lineage", json_body=_jsonable(body))

    async def set_status(self, session_id: str, status: str, current_step: Optional[str] = None,
                         error: Optional[str] = None) -> Dict[str, Any]:
        body = {"status": status, "current_step": current_step, "error": error}
        return await self._call("PATCH", f"/session/{session_id}/status", json_body=body)

    async def put_step(self, session_id: str, step_id: str, **fields) -> Dict[str, Any]:
        return await self._call("PUT", f"/session/{session_id}/steps/{step_id}", json_body=_jsonable(fields))

    async def get_step_data(self, session_id: str, step_id: str) -> Any:
        row = await self._call("GET", f"/session/{session_id}/steps/{step_id}", params={"include_data": "true"},
                               allow_404=True)
        if row is None:
            raise LedgerUnavailable(f"step '{step_id}' of mission '{session_id}' has no stored output")
        return row.get("data")

    async def find_step(self, session_id: str, step_id: str) -> Optional[Dict[str, Any]]:
        """One step's row with its data, or None when the mission has no such step."""
        return await self._call("GET", f"/session/{session_id}/steps/{step_id}", params={"include_data": "true"},
                                allow_404=True)

    async def list_steps(self, session_id: str) -> List[Dict[str, Any]]:
        return await self._call("GET", f"/session/{session_id}/steps") or []

    async def get_mission(self, session_id: str) -> Optional[Dict[str, Any]]:
        """One mission's row (lineage_key, template_id, status ...), or None when the ledger does not know it."""
        from urllib.parse import quote
        return await self._call("GET", f"/session/{quote(session_id, safe='')}", allow_404=True)

    async def list_missions(self, lineage_key: Optional[str] = None, status: Optional[str] = None,
                            agent_name: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """Mission summaries of the tenant, newest first (an agent sees the whole tenant), optionally one lineage's."""
        params = {k: v for k, v in {"lineage_key": lineage_key, "status": status, "agent_name": agent_name,
                                    "limit": limit}.items() if v is not None}
        return await self._call("GET", "", params=params) or []

    async def discard(self, session_id: str) -> Dict[str, Any]:
        """Remove a mission and its step outputs (e.g. a scheduled run that found nothing to do)."""
        return await self._call("DELETE", f"/session/{session_id}", allow_404=True) or {}


# =============================================================================
# References
# =============================================================================
def is_ledger_ref(value: Any) -> bool:
    return isinstance(value, dict) and LEDGER_REF_KEY in value


def make_ref(step_id: str, data: Any, session_id: Optional[str] = None) -> Any:
    """
    Small stand-in for a step's output; empty outputs pass through so equilibrium checks still work.
    session_id: set when the output lives under another mission (e.g. a parent handing context to a
    child mission); readers then fetch it from that session instead of their own.
    """
    if not data:
        return data
    ref: Dict[str, Any] = {LEDGER_REF_KEY: step_id}
    if session_id:
        ref["_ledger_session"] = session_id
    if isinstance(data, dict):
        for key in _SUMMARY_KEYS:
            value = data.get(key)
            if isinstance(value, (str, int, float, bool)) and value is not None:
                ref[key] = value[:_MAX_SUMMARY] if isinstance(value, str) else value
        ref["item_count"] = len(data)
    elif isinstance(data, list):
        ref["item_count"] = len(data)
    else:
        ref["value_preview"] = str(data)[:_MAX_SUMMARY]
    return ref


def summarize(data: Any) -> str:
    if isinstance(data, dict):
        for key in ("summary_narrative", "summary", "reason", "message", "status"):
            if isinstance(data.get(key), str) and data[key]:
                return data[key][:_MAX_SUMMARY]
        return f"{len(data)} field(s)"
    if isinstance(data, list):
        return f"{len(data)} item(s)"
    return "" if data is None else str(data)[:_MAX_SUMMARY]


def tenant_of(payload: Dict[str, Any]) -> Optional[str]:
    board = payload.get("mission_board") or {}
    metadata = board.get("metadata") or {}
    return payload.get("tenant_id") or metadata.get("tenant_id") or board.get("tenant_id")


def _jsonable(value: Any) -> Any:
    return json.loads(json.dumps(value, default=str))


def _referenced_keys(step: Dict[str, Any], candidates: Iterable[str]) -> List[str]:
    """Which ledger refs this step needs: its dependencies plus any key named in its tool args."""
    candidates = set(candidates)
    wanted = set(step.get("dependencies") or []) & candidates
    args = step.get("tool_args") or step.get("action_input") or {}

    def scan(v):
        if isinstance(v, str) and v in candidates:
            wanted.add(v)
        elif isinstance(v, dict):
            for x in v.values():
                scan(x)
        elif isinstance(v, list):
            for x in v:
                scan(x)

    scan(args)
    return sorted(wanted or candidates)  # unknown usage: hydrate everything referenced


# =============================================================================
# Activity wrapper
# =============================================================================
def ledger_activity(fn: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
    """
    Wrap an `async def activity(self, payload)` that returns {attained, data, step_id}: mission ledger
    row for the step, plus mission observability (context for memory ops and LLM calls, a step span in
    the mission's Langfuse trace, and a step_check score from the step's verdict).
    """
    return _observe_step(_ledger_activity_impl(fn))


def _observe_step(fn: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
    @functools.wraps(fn)
    async def wrapper(*args, **kwargs):
        payload = kwargs.get("payload", args[-1] if args else None)
        if not isinstance(payload, dict) or "step" not in payload:
            return await fn(*args, **kwargs)
        step = payload.get("step") or {}
        board = payload.get("mission_board") or {}
        session_id = payload.get("session_id") or board.get("session_id")
        step_id = step.get("step_id") or "step"
        tool = step.get("tool_name") or step_id
        board_meta = board.get("metadata") or {}
        if session_id:
            from guardianhub.observability.context_utils import bind
            bind(str(session_id), board_meta)
        agent = step.get("agent_name") or board.get("agent_name") or board_meta.get("agent_name")
        span = obs.start_span(f"step.{tool}", session_id, input=step.get("tool_args"),
                              metadata={"step_id": step_id, "agent": agent},
                              trace=obs.mission_trace(session_id, agent, board_meta.get("user_id"), [agent]),
                              tenant_id=tenant_of(payload))
        token = obs.MISSION.set({"session_id": session_id, "tenant_id": tenant_of(payload),
                                 "agent": step.get("agent_name"), "phase": f"step:{step_id}",
                                 "span_id": obs.span_id(span), "memory_counts": {}})
        try:
            result = await fn(*args, **kwargs)
        except Exception as e:
            obs.end_span(span, error=f"{type(e).__name__}: {e}")
            raise
        finally:
            obs.MISSION.reset(token)
        verdict = result.get("verdict") if isinstance(result, dict) else None
        failed = ((result.get("check") or {}).get("failed") or []) if isinstance(result, dict) else []
        obs.end_span(span, output={"attained": result.get("attained") if isinstance(result, dict) else None,
                                   "verdict": verdict, "failed": failed},
                     error="; ".join(str(f.get("reason")) for f in failed) if verdict == "RED" else None)
        if verdict in ("GREEN", "RED"):
            obs.score(session_id, "step_check", 1 if verdict == "GREEN" else 0, data_type="BOOLEAN",
                      observation_id=obs.span_id(span),
                      comment="; ".join(str(f.get("reason")) for f in failed) or None,
                      metadata={"step_id": step_id, "tool": tool}, tenant_id=tenant_of(payload))
        return result

    return wrapper


observe_step = _observe_step   # for agents that keep their own ledger rows (aiops step_ledger): the step span only


def _ledger_activity_impl(fn: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
    """Ledger part of ledger_activity (store the step output, return a reference)."""

    @functools.wraps(fn)
    async def wrapper(*args, **kwargs):
        payload = kwargs.get("payload", args[-1] if args else None)
        if not ledger_enabled() or not isinstance(payload, dict) or "step" not in payload:
            return await fn(*args, **kwargs)

        step = payload.get("step") or {}
        board = payload.setdefault("mission_board", {})
        step_id = step.get("step_id")
        session_id = payload.get("session_id") or board.get("session_id")
        tenant_id = tenant_of(payload)
        if not (step_id and session_id and tenant_id):
            return await fn(*args, **kwargs)

        client = MissionLedgerClient(tenant_id)
        step_meta = {"step_name": step.get("step_name"), "tool_name": step.get("tool_name"),
                     "agent_name": step.get("agent_name")}

        # 1. Hydrate referenced inputs (raise on failure: the activity can't run without them).
        #    anchored_data: this workflow's steps; anchored_data_history: upstream (parent) workflow
        #    outputs, e.g. Dhruv reading what Akshi stored.
        for board_key in ("anchored_data", "anchored_data_history"):
            anchored = board.get(board_key)
            if not isinstance(anchored, dict):
                continue
            refs = [k for k, v in anchored.items() if is_ledger_ref(v)]
            for key in _referenced_keys(step, refs) if refs else []:
                ref = anchored[key]
                anchored[key] = await client.get_step_data(ref.get("_ledger_session") or session_id, ref[LEDGER_REF_KEY])

        try:
            await client.put_step(session_id, step_id, status="RUNNING", **step_meta)
        except LedgerUnavailable as e:
            logger.warning(f"⚠️ [LEDGER] could not mark '{step_id}' running: {e}")

        # 2. Run the activity body unchanged
        try:
            result = await fn(*args, **kwargs)
        except Exception as e:
            try:
                await client.put_step(session_id, step_id, status="FAILED", error=str(e)[:4000], **step_meta)
            except LedgerUnavailable:
                pass
            raise

        if not isinstance(result, dict) or "data" not in result:
            return result

        # 3. Store the full output, return a reference
        data = result.get("data")
        try:
            size = len(json.dumps(data, default=str))
        except Exception:
            size = 0
        if size > _STORE_MAX:
            try:
                await client.put_step(session_id, step_id, status="FAILED", attained=False,
                                      error=f"{TOO_LARGE}: {size} bytes", **step_meta)
            except LedgerUnavailable:
                pass
            return _too_large(result, data, size, _STORE_MAX, "ledger store")
        attained = result.get("attained")
        status = "NOT_ATTAINED" if attained is False else "COMPLETED"
        # A RED step check (guardianhub.agents.checks) says why: the failed rules become the row's error
        failed_rules = (result.get("check") or {}).get("failed") or [] if result.get("verdict") == "RED" else []
        check_error = "; ".join(f"{f.get('reason')} (got {f.get('evidence')})" for f in failed_rules)[:4000] or None
        try:
            await client.put_step(session_id, step_id, status=status, attained=attained,
                                  summary=summarize(data), data=data,
                                  **({"error": check_error} if check_error else {}), **step_meta)
        except LedgerUnavailable as e:
            if size > _INLINE_MAX:
                return _too_large(result, data, size, _INLINE_MAX, "inline (Temporal payload)")
            logger.warning(f"⚠️ [LEDGER] output of '{step_id}' not stored ({e}); returning it inline")
            return result
        return {**{k: v for k, v in result.items() if k != "data"}, "data": make_ref(step_id, data), "ledger": True}

    return wrapper


# =============================================================================
# Mission open / close (call from activities: workflows can't do I/O)
# =============================================================================
async def open_mission(payload: Dict[str, Any]) -> Dict[str, Any]:
    """payload: {tenant_id, mission: <MissionRequest dict>, step_count}. Never raises."""
    try:
        client = MissionLedgerClient(payload["tenant_id"])
        return await client.open_mission(payload["mission"], step_count=int(payload.get("step_count") or 0))
    except Exception as e:
        logger.warning(f"⚠️ [LEDGER] could not open mission: {e}")
        return {}


async def close_mission(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    payload: {tenant_id, session_id, status, error?, discard?}. Never raises.
    discard=True removes the mission instead of recording a final status: used when a run ends
    without anything actionable, so empty runs don't pile up in the mission sidebar.
    """
    try:
        client = MissionLedgerClient(payload["tenant_id"])
        if payload.get("discard"):
            return await client.discard(payload["session_id"])
        return await client.set_status(payload["session_id"], payload["status"], error=payload.get("error"))
    except Exception as e:
        logger.warning(f"⚠️ [LEDGER] could not close mission: {e}")
        return {}


# =============================================================================
# Lifecycle phases (SpecialistMissionWorkflow's default activities)
# =============================================================================
LIFECYCLE_STEP_PREFIX = "lifecycle."
_PHASE_SUMMARY_KEYS = ("narrative_summary", "justification", "reflection", "decision", "recruitment_status",
                       "summary", "message", "status")


def _as_dict(value: Any) -> Dict[str, Any]:
    if hasattr(value, "model_dump"):
        try:
            return value.model_dump(mode="json")
        except Exception:
            return value.model_dump()
    return value if isinstance(value, dict) else {}


def _phase_context(contract: Dict[str, Any]) -> Dict[str, Optional[str]]:
    """session / tenant / agent from a lifecycle contract (SovereignBaseContract or a raw dict)."""
    metadata = contract.get("metadata") or {}
    session_id = contract.get("session_id") or contract.get("correlation_id") or metadata.get("session_id")
    if session_id:
        from guardianhub.observability.context_utils import bind
        bind(str(session_id), metadata)          # a gate's or dispatch's session joins its run's trace
    tenant_id = contract.get("tenant_id") or metadata.get("tenant_id")
    if not tenant_id:
        try:  # set per activity by the Temporal tenant interceptor
            from guardianhub.agents.workflows.temporal_interceptors import X_TENANT_ID
            tenant_id = X_TENANT_ID.get()
        except Exception:
            tenant_id = None
    return {"session_id": session_id, "tenant_id": tenant_id,
            "agent_name": contract.get("agent_name") or metadata.get("agent_name"),
            "user_id": contract.get("user_id") or metadata.get("user_id")}


def _phase_summary(result: Dict[str, Any]) -> str:
    for key in _PHASE_SUMMARY_KEYS:
        value = result.get(key)
        if isinstance(value, str) and value:
            return value[:_MAX_SUMMARY]
    return summarize(result)


def ledger_phase(phase: str, title: Optional[str] = None):
    """
    Record a lifecycle activity in the mission ledger as step `lifecycle.<phase>`.

        @activity.defn(name=ActivityRoles.RECON)
        @ledger_phase("recon", "Reconnaissance")
        async def conduct_reconnaissance(self, request_input): ...

    Unlike @ledger_activity it never changes the activity's input or return value (lifecycle
    contracts are typed, and the workflow branches on them). It writes RUNNING before the body,
    then COMPLETED / FAILED (from `success` / `error_message` when the result has them) with a
    summary and the result as data. The tool registry leaves lifecycle.* rows out of mission
    progress counts. Ledger errors are logged and never fail the activity.
    """
    step_id = f"{LIFECYCLE_STEP_PREFIX}{phase}"
    step_name = title or phase.replace("_", " ").title()

    def decorator(fn: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
        @functools.wraps(fn)
        async def wrapper(*args, **kwargs):
            contract_in = args[1] if len(args) > 1 else (next(iter(kwargs.values())) if kwargs else None)
            contract = _as_dict(contract_in)
            ctx = _phase_context(contract)
            session_id = ctx["session_id"]

            # Observability: the phase is a span in the mission trace; memory ops and LLM calls inside it
            # attach to the mission through obs.MISSION.
            span = obs.start_span(f"lifecycle.{phase}", session_id,
                                  input={k: contract.get(k) for k in ("sub_objective", "objective", "search_query",
                                                                      "target_specialty", "mission_status")
                                         if contract.get(k) is not None} or None,
                                  metadata={"agent": ctx["agent_name"], "phase": phase},
                                  trace=obs.mission_trace(session_id, ctx["agent_name"], ctx["user_id"],
                                                          [ctx["agent_name"], contract.get("template_id")]),
                                  tenant_id=ctx["tenant_id"])
            mission_ctx = {"session_id": session_id, "tenant_id": ctx["tenant_id"],
                           "agent": ctx["agent_name"], "phase": phase,
                           "span_id": obs.span_id(span), "memory_counts": {}}
            if phase == "debrief":
                # The evaluators chosen for this mission mark its debrief generations (eval_selection.py)
                from guardianhub.agents import eval_selection
                mission_ctx["eval_marks"] = eval_selection.marks(contract.get("metadata"), session_id)
            token = obs.MISSION.set(mission_ctx)
            client = MissionLedgerClient(ctx["tenant_id"]) if (ledger_enabled() and session_id and ctx["tenant_id"]) else None
            meta = {"step_name": step_name, "tool_name": fn.__name__, "agent_name": ctx["agent_name"]}

            async def put(**fields):
                if client is None:
                    return
                try:
                    await client.put_step(session_id, step_id, **meta, **fields)
                except Exception as e:  # LedgerUnavailable or anything else: never fail the phase
                    logger.warning(f"⚠️ [LEDGER] {step_id}: {e}")

            try:
                await put(status="RUNNING")
                try:
                    result = await fn(*args, **kwargs)
                except Exception as e:
                    await put(status="FAILED", error=str(e)[:4000])
                    obs.end_span(span, error=f"{type(e).__name__}: {e}")
                    obs.score(session_id, f"phase.{phase}", 0, data_type="BOOLEAN", comment=str(e)[:500],
                              tenant_id=ctx["tenant_id"])
                    raise

                result_dict = _as_dict(result)
                if not result_dict and result is not None:
                    result_dict = {"result": result}
                failed = result_dict.get("success") is False
                summary = _phase_summary(result_dict)
                await put(status="FAILED" if failed else "COMPLETED",
                          attained=not failed,
                          error=(result_dict.get("error_message") or None) if failed else None,
                          summary=summary,
                          data=_jsonable(result_dict))
                trace_update = None
                if not obs.owns_run_io(session_id):
                    pass               # a gate's session: its input and answer are not the run's
                elif phase == "recon":   # first phase: the mission's input (name, session and tags: every span)
                    trace_update = {"input": contract.get("sub_objective") or contract.get("objective")}
                elif phase == "debrief":  # the mission's answer is the trace output evaluators judge
                    trace_update = {"output": result_dict.get("narrative_summary") or summary}
                obs.end_span(span, output={"summary": summary, "success": not failed},
                             error=(result_dict.get("error_message") if failed else None), trace_update=trace_update)
                obs.score(session_id, f"phase.{phase}", 0 if failed else 1, data_type="BOOLEAN",
                          observation_id=obs.span_id(span),
                          comment=(result_dict.get("error_message") if failed else None), tenant_id=ctx["tenant_id"])
                return result
            finally:
                obs.MISSION.reset(token)

        wrapper._ledger_phase = phase  # get_activities() uses this to avoid wrapping twice
        return wrapper

    return decorator


# =============================================================================
# Memory operations (episodic / memory / prompt managers) as mission steps
# =============================================================================
_BACKGROUND: set = set()


def _memory_summary(result: Any) -> str:
    if result is None:
        return "no result"
    if isinstance(result, bool):
        return "ok" if result else "not applied"
    if isinstance(result, (list, tuple)):
        return f"{len(result)} item(s)"
    if isinstance(result, dict):
        for key in ("facts", "episodes", "items", "results", "lessons", "directives"):
            if isinstance(result.get(key), list):
                return f"{len(result[key])} {key}"
        return f"{len(result)} field(s)"
    if isinstance(result, str):
        return f"{len(result)} chars"
    return type(result).__name__


_ITEM_ID_KEYS = ("id", "bullet_id", "lesson_id", "episode_id", "fact_id", "doc_id", "key", "uuid", "name",
                 "session_id")
_ITEM_SCORE_KEYS = ("score", "similarity", "confidence", "relevance")
_ITEM_TITLE_KEYS = ("title", "summary", "lesson", "name", "text", "document", "content", "description")
MAX_PICKED = 10


def _as_mapping(item: Any) -> Dict[str, Any]:
    if isinstance(item, str):
        return {"title": item}
    if isinstance(item, dict):
        return item
    if hasattr(item, "model_dump"):
        try:
            return item.model_dump()
        except Exception:
            return {}
    return {k: getattr(item, k) for k in (*_ITEM_ID_KEYS, *_ITEM_SCORE_KEYS, *_ITEM_TITLE_KEYS) if hasattr(item, k)}


def picked_items(result: Any) -> List[Dict[str, Any]]:
    """Which items a memory read returned, by identity only: {id, score, title, fit} (title cut to 120 chars; fit: why it was recalled), at most
    MAX_PICKED. Lets the mission view say which episodes or lessons were used without storing memory contents."""
    items: Any = result
    if isinstance(result, dict):
        items = next((result[k] for k in ("facts", "episodes", "items", "results", "lessons", "directives")
                      if isinstance(result.get(k), list)), None)
    if not isinstance(items, (list, tuple)):
        return []
    out = []
    for item in list(items)[:MAX_PICKED]:
        m = _as_mapping(item)
        if not m and isinstance(item, str):
            m = {"title": item}
        ident = next((str(m[k]) for k in _ITEM_ID_KEYS if m.get(k) not in (None, "")), None)
        score = next((m[k] for k in _ITEM_SCORE_KEYS if isinstance(m.get(k), (int, float))), None)
        title = next((str(m[k]) for k in _ITEM_TITLE_KEYS if isinstance(m.get(k), str) and m[k].strip()), "")
        title = " ".join(title.split())
        entry = {k: v for k, v in {"id": ident, "score": round(float(score), 3) if score is not None else None,
                                   "title": title[:119] + "…" if len(title) > 120 else title or None,
                                   "fit": m.get("fit")}.items() if v is not None}
        if entry:
            out.append(entry)
    return out


def memory_op(store: str, kind: str = "read"):
    """
    Record a memory-manager call made inside a mission (episodic / memory / prompt): a ledger row
    lifecycle.memory.<phase>.<store>.<method> (call count, result size and which items were picked: their id,
    score and a short title, never the memory contents) and a
    child span under the running phase or step in the mission's Langfuse trace. Outside a mission (no
    obs.MISSION context) the method runs untouched. The ledger write is sent in the background.
    A list read leaves out what a person told this run to ignore (ignored_memories.py); when that cannot be known the
    read gives nothing.
    """
    def decorator(fn: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
        op = f"{store}.{fn.__name__}"

        @functools.wraps(fn)
        async def wrapper(*args, **kwargs):
            ctx = obs.MISSION.get()
            if not ctx or not ctx.get("session_id"):
                return await fn(*args, **kwargs)
            counts = ctx.setdefault("memory_counts", {})
            counts[op] = counts.get(op, 0) + 1
            span = obs.start_span(f"memory.{op}", ctx["session_id"], input={"kind": kind, "args": sorted(kwargs)},
                                  parent_span_id=ctx.get("span_id"))
            error, result, left_out, unknown = None, None, 0, False
            try:
                result = await fn(*args, **kwargs)
                if kind == "read" and isinstance(result, list) and result:
                    from guardianhub.agents import ignored_memories as im
                    try:
                        kept = im.keep(result, await im.ignored_by(ctx.get("tenant_id"), ctx["session_id"]))
                    except im.ChoiceUnknown as e:
                        logger.warning(f"⚠️ [MEMORY] {op}: nothing used, what to ignore could not be read ({e})")
                        kept, unknown = [], True
                    left_out, result = len(result) - len(kept), kept
                return result
            except BaseException as e:   # CancelledError too: the read cancelled with its activity (aiops recon, 10 Dec)
                error = f"{type(e).__name__}: {e}" if str(e) else type(e).__name__
                raise
            finally:
                summary = error or _memory_summary(result)
                if left_out:
                    summary += (f", {left_out} not used: what to ignore could not be read" if unknown
                                else f", {left_out} left out by an administrator")
                obs.end_span(span, output={"summary": summary}, error=error)
                if ledger_enabled() and ctx.get("tenant_id"):
                    phase = str(ctx.get("phase") or "mission").replace(":", "_")
                    picked = picked_items(result) if not error else []
                    fields = {"status": "FAILED" if error else "COMPLETED", "attained": error is None,
                              "summary": f"{kind} x{counts[op]}: {summary}"[:500],
                              "step_name": f"Memory {kind}: {op}", "tool_name": op, "agent_name": ctx.get("agent"),
                              **({"data": {"picked": picked, "kind": kind, "store": store,
                                           **({"left_out": left_out} if left_out else {})}}
                                 if picked or left_out else {}),
                              **({"error": error[:2000]} if error else {})}

                    async def _write(session=ctx["session_id"], tenant=ctx["tenant_id"],
                                     step=f"{LIFECYCLE_STEP_PREFIX}memory.{phase}.{op}", f=fields):
                        try:
                            await MissionLedgerClient(tenant).put_step(session, step, **f)
                        except Exception as e:
                            logger.debug(f"[LEDGER] memory row {step} not written: {e}")

                    try:
                        task = asyncio.get_running_loop().create_task(_write())
                        _BACKGROUND.add(task)
                        task.add_done_callback(_BACKGROUND.discard)
                    except RuntimeError:
                        pass

        wrapper._memory_op = op
        return wrapper

    return decorator
