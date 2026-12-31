"""
What each mission step set out to do, and what it returned, on the mission's timeline: posted by the agent's Temporal
worker around every step activity (StepEventsInterceptor, installed by MuscleFactory), so every agent gets it at its
next rebuild without code of its own. Design: local_ai_guardian docs 02-principles/foundation/agent-result-views.md.

A mission step runs as a Temporal activity whose input is {"step": {...}, "session_id": ..., "mission_request"?}.
Around it the interceptor posts:

    intent  status started   the tool, its action directive, asset domain and governance tier (from the tool's
                             @ashtadhyayi_tool annotation when it has one) and its arguments, minus personal data
    intent  status done      or failed, with the error
    result                   the typed result, for a tool annotated with ui_node and result_model, unless the agent
                             already posted one (its outcome carries "ui")

Tools that OpenClaw calls over MCP during a step (AIOps's investigator, code fix and dry run) already stream as
'tool' events from the step (mission_stream.openclaw_events, via run_agent_task's on_messages). Those events carry
the same annotation, and an annotated tool's JSON output becomes a 'result' event there too.

Only step activities are touched (an input without step and session_id passes straight through). Best effort: a
slow or failing Sutram never delays a step by more than POST_BUDGET_S or fails it. STEP_EVENTS=off disables it.

The same interceptor asks, before a step runs, whether its mission may do what its tool needs
(guardianhub.agents.abilities): in shadow it only records, and STEP_EVENTS does not turn that off.
"""
from __future__ import annotations

import asyncio
import os
import re
from typing import Any, Dict, Optional

from guardianhub import get_logger

logger = get_logger(__name__)

POST_BUDGET_S = float(os.getenv("STEP_EVENTS_POST_BUDGET_S", "3"))
SPECS_DIR = os.getenv("SDUI_SPECS_DIR", "specs/sdui")      # the agent's nodes, relative to where it runs (/app)
MAX_ARGS = 12
MAX_ARG_CHARS = 160

# tool_id -> its @ashtadhyayi_tool metadata (filled by the decorator, guardianhub.mcp.annotations)
TOOL_META: Dict[str, Dict[str, Any]] = {}

# Arguments that name or describe a person, carry their words, or are bulky: never shown on the timeline
PRIVATE_ARGS = {"principal", "email", "objective", "client_answers", "answers", "values", "files", "file_ids",
                "documents", "phone", "pan", "aadhaar", "name", "full_name", "address", "message", "body", "text",
                "notes", "context", "mission_board", "history", "content", "prompt", "instruction", "password",
                "token", "secret", "api_key", "key"}
_PERSONAL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+|\b[A-Z]{5}\d{4}[A-Z]\b|\b\d{4}\s?\d{4}\s?\d{4}\b|\+?\d[\d\s-]{9,}\d")


def enabled() -> bool:
    return os.getenv("STEP_EVENTS", "on").strip().lower() not in ("off", "0", "false", "no")


def register(tool_id: str, meta: Dict[str, Any]) -> None:
    TOOL_META[tool_id] = meta


def tool_of(step: Dict[str, Any], activity_type: str = "") -> str:
    """The tool a step runs: its tool_name without the agent prefix ('lexguard_brain__income_tax_work')."""
    name = str(step.get("tool_name") or activity_type or "")
    return name.split("__", 1)[-1]


def meta_for(step: Dict[str, Any], activity_type: str = "") -> Dict[str, Any]:
    for key in (tool_of(step, activity_type), str(step.get("tool_name") or ""), activity_type):
        if key and key in TOOL_META:
            return TOOL_META[key]
    return {}


def safe_args(args: Any) -> Dict[str, Any]:
    """The step's arguments as the timeline may show them: short scalars only, no personal data (unit-tested)."""
    out: Dict[str, Any] = {}
    for k, v in (args or {}).items() if isinstance(args, dict) else []:
        key = str(k)
        if key.lower() in PRIVATE_ARGS or key.startswith("_") or not isinstance(v, (str, int, float, bool)):
            continue
        text = str(v)
        if _PERSONAL.search(text):
            continue
        out[key] = v if len(text) <= MAX_ARG_CHARS else text[:MAX_ARG_CHARS] + "…"
        if len(out) >= MAX_ARGS:
            break
    return out


def _words(code: Optional[str]) -> str:
    return str(code or "").replace("EXECUTE_", "").replace("_", " ").strip().lower()


def intent_event(step: Dict[str, Any], meta: Dict[str, Any], agent: str, status: str = "started",
                 error: Optional[str] = None, activity_type: str = "") -> Dict[str, Any]:
    """The timeline event (kind 'intent') for a step's tool call (unit-tested)."""
    tool = tool_of(step, activity_type)
    action = _words(meta.get("action_directive")) or _words(tool)
    domain = str(meta.get("asset_domain") or "").replace("_", " ")
    title = (step.get("step_name") or f"{action.capitalize()}{' on ' + domain if domain else ''}")
    data = {"tool": tool, "action_directive": meta.get("action_directive"), "asset_domain": meta.get("asset_domain"),
            "governance_tier": meta.get("governance_tier"), "args": safe_args(step.get("tool_args"))}
    if meta.get("ui_node"):
        data["ui_node"] = meta["ui_node"]
    ev = {"kind": "intent", "status": status, "source": agent, "step_id": step.get("step_id"), "title": str(title),
          "data": {k: v for k, v in data.items() if v not in (None, {}, "")}}
    if error:
        ev["detail"] = str(error)[:2000]
    return ev


def done_event(step: Dict[str, Any], meta: Dict[str, Any], agent: str, result: Any,
               activity_type: str = "") -> Dict[str, Any]:
    """The closing intent event: done, or info with the reason when the step returned without attaining its goal
    (waiting on a client's documents is not a failure). Exceptions post 'failed' (around_step)."""
    if isinstance(result, dict) and result.get("attained") is False:
        data = result.get("data") if isinstance(result.get("data"), dict) else {}
        reason = (result.get("error") or result.get("reason") or data.get("reason") or data.get("status")
                  or "the step returned without attaining its goal")
        return intent_event(step, meta, agent, "info", str(reason), activity_type)
    return intent_event(step, meta, agent, "done", activity_type=activity_type)


def step_input(args: Any) -> Optional[Dict[str, Any]]:
    """The step payload of an activity's arguments, or None for any other activity."""
    first = args[0] if isinstance(args, (list, tuple)) and args else None
    if isinstance(first, dict) and "step" not in first and isinstance(first.get("step_spec"), dict):
        first = {**first, "step": first["step_spec"]}          # LexGuard's activities say step_spec
    if isinstance(first, dict) and isinstance(first.get("step"), dict) and first["step"].get("step_id"):
        if first.get("session_id") or (first.get("mission_request") or {}).get("mission_request_id"):
            return first
    return None


def session_of(payload: Dict[str, Any]) -> str:
    req = payload.get("mission_request") or {}
    req = req if isinstance(req, dict) else getattr(req, "__dict__", {}) or {}
    return str(req.get("mission_request_id") or payload.get("session_id") or "")


def tenant_of(payload: Dict[str, Any]) -> Optional[str]:
    req = payload.get("mission_request") or {}
    req = req if isinstance(req, dict) else getattr(req, "__dict__", {}) or {}
    meta = req.get("metadata") if isinstance(req.get("metadata"), dict) else {}
    args = payload["step"].get("tool_args") or {}
    from guardianhub.tenancy import current_tenant
    return current_tenant(req.get("tenant_id"), meta.get("tenant_id"),
                          args.get("tenant_id") if isinstance(args, dict) else None,
                          (payload.get("metadata") or {}).get("tenant_id"), payload.get("tenant_id"))


def typed_result(meta: Dict[str, Any], result: Any) -> Optional[Dict[str, Any]]:
    """{node, title, payload} for an annotated tool's outcome, validated by its result_model; None otherwise."""
    model, node = meta.get("result_model"), meta.get("ui_node")
    if not model or not node or not isinstance(result, dict):
        return None
    data = result.get("data") if isinstance(result.get("data"), dict) else result
    if isinstance(data.get("ui"), dict) or isinstance(result.get("ui"), dict):
        return None                                   # the agent posted its own result
    try:
        payload = model.model_validate(data).model_dump(mode="json")
    except Exception as e:
        logger.warning(f"⚠️ [STEP_EVENTS] {node}: result does not fit {getattr(model, '__name__', model)}: "
                       f"{type(e).__name__}")
        return None
    return {"node": node, "title": meta.get("ui_title") or None, "payload": payload}


async def _post(session_id: str, tenant_id: Optional[str], events, sutram_url: Optional[str]) -> None:
    from guardianhub.agents import mission_stream
    try:
        await asyncio.wait_for(mission_stream.post_events(session_id, tenant_id, events, sutram_url), POST_BUDGET_S)
    except Exception as e:
        logger.debug(f"[STEP_EVENTS] {session_id}: not posted: {type(e).__name__}")


async def register_nodes(tenant_id: Optional[str], specs_dir: Optional[str] = None) -> None:
    """Registers every annotated tool's node with the tenant (once each; ensure_node caches) before a step runs, so
    a typed result from a tool OpenClaw calls inside the step (mission_stream.openclaw_events) has its node."""
    if not tenant_id:
        return
    from guardianhub.agents import result_views
    for meta in list(TOOL_META.values()):
        if meta.get("ui_node") and meta.get("result_model"):
            try:
                await asyncio.wait_for(result_views.ensure_node(tenant_id, meta["ui_node"],
                                                                specs_dir or meta.get("specs_dir") or SPECS_DIR),
                                       POST_BUDGET_S)
            except Exception:
                pass


def worth_posting(attempt: int) -> bool:
    """A retried step posts on attempts 1-3 and every 10th after: BE470293-R7's audits retried 60+ times."""
    return attempt <= 3 or attempt % 10 == 0


async def around_step(payload: Dict[str, Any], activity_type: str, run, *, agent: str,
                      sutram_url: Optional[str], specs_dir: Optional[str] = None, attempt: int = 1):
    """Runs `run()` (the step activity) between its intent events, then posts its typed result if it has one."""
    step = payload["step"]
    session_id, tenant_id = session_of(payload), tenant_of(payload)
    meta = meta_for(step, activity_type)
    post = worth_posting(attempt)
    if attempt == 1:
        await register_nodes(tenant_id, specs_dir)
        await _post(session_id, tenant_id, [intent_event(step, meta, agent, "started", activity_type=activity_type)],
                    sutram_url)
    try:
        result = await run()
    except BaseException as e:
        if post:
            note = f"{type(e).__name__}: {e}" + (f" (attempt {attempt})" if attempt > 1 else "")
            await _post(session_id, tenant_id, [intent_event(step, meta, agent, "failed", note, activity_type)],
                        sutram_url)
        raise
    events = [done_event(step, meta, agent, result, activity_type)]
    await _post(session_id, tenant_id, events, sutram_url)
    view = typed_result(meta, result)
    if view:
        from guardianhub.agents import result_views
        ui = await result_views.post_result(view, step=step, session_id=session_id, tenant_id=tenant_id,
                                            sutram_url=sutram_url, agent=agent,
                                            specs_dir=specs_dir or meta.get("specs_dir") or SPECS_DIR)
        if ui and isinstance(result, dict):
            target = result["data"] if isinstance(result.get("data"), dict) else result
            target.setdefault("ui", ui)
    return result


try:
    from temporalio import activity as _activity
    from temporalio import worker as _worker

    class StepEventsInterceptor(_worker.Interceptor):
        """Posts each mission step's intent (and typed result) to the mission timeline (see the module doc)."""

        def __init__(self, agent: Optional[str] = None, sutram_url: Optional[str] = None,
                     specs_dir: Optional[str] = None):
            self.agent, self.sutram_url, self.specs_dir = agent, sutram_url, specs_dir

        def intercept_activity(self, next: _worker.ActivityInboundInterceptor) -> _worker.ActivityInboundInterceptor:
            return _StepEventsActivity(next, self)

    class _StepEventsActivity(_worker.ActivityInboundInterceptor):
        def __init__(self, next: _worker.ActivityInboundInterceptor, owner: "StepEventsInterceptor"):
            super().__init__(next)
            self.owner = owner

        async def execute_activity(self, input: _worker.ExecuteActivityInput) -> Any:
            payload = step_input(input.args)
            if payload is None:
                return await super().execute_activity(input)
            try:
                info = _activity.info()
                activity_type, attempt = info.activity_type, int(info.attempt or 1)
            except Exception:
                activity_type, attempt = getattr(input.fn, "__name__", ""), 1

            from guardianhub.agents import abilities

            async def run():
                # What the mission may do, asked before the step runs; also when the events are off
                step = payload["step"]
                refused = await abilities.check_step(tool_of(step, activity_type), meta_for(step, activity_type),
                                                     str(step["step_id"]), step)
                return refused if refused is not None else await super(_StepEventsActivity, self).execute_activity(input)
            if not enabled():
                return await run()
            from guardianhub.config.settings import settings
            agent = self.owner.agent or settings.service.name
            sutram = self.owner.sutram_url or settings.endpoints.get("SUTRAM_SERVICE_URL")
            return await around_step(payload, activity_type, run, agent=agent, sutram_url=sutram,
                                     specs_dir=self.owner.specs_dir, attempt=attempt)
except ImportError:                                   # temporalio not installed: the helpers above still work
    StepEventsInterceptor = None  # type: ignore
