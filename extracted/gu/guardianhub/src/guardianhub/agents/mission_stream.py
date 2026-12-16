"""
Shared by the agents that run OpenClaw tasks (aiops, self-org): import from guardianhub.agents.mission_stream.

Streams the OpenClaw agent's work (tool calls, their results, its replies) to the mission's live timeline in Sutram
(POST /api/v1/mission/{session_id}/events; sutram-ai-host sutram_services/agents/orchestration/mission_events.py),
so the studio's Mission Stream shows the investigation as it happens.

The SDK's run_agent_task polls the OpenClaw session every ~8 s and hands each poll's new messages to `on_messages`
(guardianhub >= the release with that parameter; older SDKs simply do not stream). Best effort throughout: a slow
or failing Sutram never delays or fails the step, and after a few failures the stream stops trying.
"""
from __future__ import annotations

import datetime
import inspect
import json
import logging
import os
from typing import Any, Callable, Dict, List, Optional

import httpx

# The user missions run as and are signed by: the agent account in the tenant (display name yantram-code-agent),
# not a seeded tenantadmin or the mailbox account.
MISSION_ACTOR = os.getenv("YANTRAM_AGENT_USER", "agent.github@yantramops.com")


logger = logging.getLogger(__name__)

MAX_EVENTS_PER_RUN = int(os.getenv("MISSION_STREAM_MAX_EVENTS", "400"))
POST_TIMEOUT_S = float(os.getenv("MISSION_STREAM_POST_TIMEOUT_S", "15"))
# The Mission Stream shows the whole call and its output; Sutram caps detail at the same size
MAX_CALL = 4000
MAX_OUTPUT = 8000
MAX_TEXT = 6000
_ARG_KEYS = ("command", "cmd", "query", "promql", "logql", "url", "path", "file_path", "pattern", "name", "message")


def one_line(text: Any, limit: int) -> str:
    text = " ".join(str(text or "").split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _args(raw: Any) -> Any:
    if isinstance(raw, str) and raw[:1] in "{[":
        try:
            return json.loads(raw)
        except ValueError:
            return raw
    return raw


def tool_title(name: str, args: Any) -> str:
    """'exec: kubectl get pods -n yantram-mind', 'read: /app/main.py': the argument that says what the call does."""
    args = _args(args)
    if isinstance(args, dict):
        key = next((k for k in _ARG_KEYS if args.get(k)), None)
        what = args[key] if key else ", ".join(f"{k}={v}" for k, v in list(args.items())[:3])
    else:
        what = args
    return one_line(f"{name or 'tool'}: {what}" if what not in (None, "") else (name or "tool"), 200)


def _blocks(message: Dict[str, Any]) -> List[Dict[str, Any]]:
    content = message.get("content")
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return [b for b in (content or []) if isinstance(b, dict)]


def _ts(message: Dict[str, Any]) -> Optional[str]:
    """OpenClaw's own time for a message (epoch ms), so events keep their real order and spacing."""
    raw = message.get("timestamp")
    try:
        return datetime.datetime.fromtimestamp(float(raw) / 1000, datetime.timezone.utc).isoformat(timespec="milliseconds")
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def _cut(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[:limit] + f"\n… ({len(text) - limit} more characters)"


def openclaw_events(messages: List[Dict[str, Any]], agent: str, step_id: Optional[str],
                    step_name: Optional[str] = None) -> List[Dict[str, Any]]:
    """OpenClaw session messages as timeline events: each tool call (with its id, so the studio pairs it with its
    result), each result with its output, and the agent's text."""
    source = f"openclaw:{agent}"
    base = {"source": source, "step_id": step_id}
    meta = {"agent": agent, **({"step_name": step_name} if step_name else {})}
    out: List[Dict[str, Any]] = []
    for m in messages or []:
        if not isinstance(m, dict):
            continue
        role = m.get("role")
        ts = _ts(m)
        stamp = {"ts": ts} if ts else {}
        for b in _blocks(m):
            kind = b.get("type")
            if role == "assistant" and kind == "toolCall":
                args = _args(b.get("arguments"))
                out.append({**base, **stamp, "kind": "tool", "status": "started",
                            "title": "🔧 " + tool_title(b.get("name") or "", args),
                            "detail": _cut(json.dumps(args, default=str, indent=1) if isinstance(args, (dict, list))
                                           else str(args or ""), MAX_CALL),
                            "data": {**meta, "call_id": b.get("id"), "tool": b.get("name"),
                                     **_annotation(b.get("name"))}})
            elif role in ("toolResult", "tool") and kind == "text" and str(b.get("text") or "").strip():
                text = str(b["text"]).strip()
                out.append({**base, **stamp, "kind": "tool", "status": "failed" if m.get("isError") else "done",
                            "title": "↳ " + one_line(text.splitlines()[0], 160), "detail": _cut(text, MAX_OUTPUT),
                            "data": {**meta, "call_id": m.get("toolCallId"), "tool": m.get("toolName"),
                                     "lines": text.count("\n") + 1}})
                typed = None if m.get("isError") else _typed_result(m.get("toolName"), text, step_id, source)
                if typed:
                    out.append({**typed, **stamp})
            elif role == "assistant" and kind == "text" and str(b.get("text") or "").strip():
                text = str(b["text"]).strip()
                lines = [line for line in text.splitlines() if line.strip()]
                out.append({**base, **stamp, "kind": "text", "status": "info",
                            "title": "💬 " + one_line(lines[0], 200), "detail": _cut(text, MAX_TEXT), "data": meta})
    return out


def _annotation(tool: Optional[str]) -> Dict[str, Any]:
    """What the tool's @ashtadhyayi_tool annotation says it does (OpenClaw calls MCP tools '<agent>_brain__<tool>')."""
    from guardianhub.agents import step_events
    m = step_events.meta_for({"tool_name": tool or ""})
    return {k: m[k] for k in ("action_directive", "asset_domain", "governance_tier", "ui_node") if m.get(k)}


def _typed_result(tool: Optional[str], text: str, step_id: Any, source: str) -> Optional[Dict[str, Any]]:
    """A result event for an annotated tool (ui_node + result_model) whose output is JSON that fits its model."""
    from guardianhub.agents import result_views, step_events
    meta = step_events.meta_for({"tool_name": tool or ""})
    if not (meta.get("ui_node") and meta.get("result_model")):
        return None
    try:
        parsed = json.loads(text)
    except (TypeError, ValueError):
        return None
    view = step_events.typed_result(meta, parsed if isinstance(parsed, dict) else {})
    return result_views.result_event({"step_id": step_id}, view, source) if view else None


# Events Sutram did not take yet, per mission: sent ahead of the next post that works, so a Sutram restart costs
# a delay, not the run's stream (a restart used to stop streaming for the rest of the run, 2026-11-27)
MAX_PENDING = 400
_pending: Dict[str, List[Dict[str, Any]]] = {}
_failures: Dict[str, int] = {}


def _settings_sutram_url() -> Optional[str]:
    try:
        from guardianhub.config.settings import settings
        return settings.endpoints.get("SUTRAM_SERVICE_URL")
    except Exception:
        return None


def resolve_tenant(tenant_id: Optional[str]) -> Optional[str]:
    """The mission's tenant (guardianhub.tenancy.current_tenant): the one given, else baggage, the Temporal header
    or the namespace. None when nothing says: never a guess."""
    from guardianhub.tenancy import current_tenant
    return current_tenant(tenant_id)


def _target(session_id: str, tenant_id: Optional[str], base_url: Optional[str]) -> Optional[tuple]:
    base = (base_url or _settings_sutram_url() or os.getenv("GH_ENDPOINTS__SUTRAM_SERVICE_URL") or "").rstrip("/")
    tenant = resolve_tenant(tenant_id)
    if not (session_id and base and tenant):
        return None
    from guardianhub.agents.auth import caller_auth_headers   # who posts: the agent's key, else the platform key
    return (f"{base}/api/v1/mission/{session_id}/events",
            {"Content-Type": "application/json", "X-Tenant-ID": tenant, "X-User-Email": MISSION_ACTOR,
             **caller_auth_headers()})


async def _http_post(url: str, headers: Dict[str, str], events: List[Dict[str, Any]]) -> None:
    async with httpx.AsyncClient(timeout=POST_TIMEOUT_S) as client:
        r = await client.post(url, json={"events": events}, headers=headers)
        r.raise_for_status()


async def post_events(session_id: Optional[str], tenant_id: Optional[str], events: List[Dict[str, Any]],
                      base_url: Optional[str] = None, send: Optional[Callable] = None) -> bool:
    """Post to the mission timeline, with whatever earlier posts for this mission could not deliver first. Never
    raises: a failed batch waits (up to MAX_PENDING events, oldest dropped) for the next post that works."""
    target = _target(session_id or "", tenant_id, base_url)
    if not target:
        return False
    batch = _pending.pop(session_id, []) + list(events or [])
    if not batch:
        return False
    url, headers = target
    try:
        await (send(batch) if send else _http_post(url, headers, batch))
    except Exception as e:
        _pending[session_id] = batch[-MAX_PENDING:]
        n = _failures[session_id] = _failures.get(session_id, 0) + 1
        if n == 1 or n % 5 == 0:
            # A warning, not an error: an ERROR line would be picked up by Akshi and open a mission about itself.
            # str() of an httpx timeout is empty: name the exception so the reason is never blank
            logger.warning(f"⚠️ [MISSION_STREAM] {session_id}: Sutram did not take {len(batch)} event(s) "
                           f"({n} failure(s) in a row, kept for the next post): {type(e).__name__}: {e}")
        return False
    if _failures.pop(session_id, 0):
        logger.info(f"✅ [MISSION_STREAM] {session_id}: delivered {len(batch)} event(s) after Sutram came back")
    return True


def mission_stream(session_id: Optional[str], tenant_id: Optional[str], step_id: Optional[str], agent: str,
                   base_url: Optional[str] = None, post: Optional[Callable] = None,
                   step_name: Optional[str] = None) -> Optional[Callable]:
    """An async on_messages callback that posts the new messages' events to Sutram, or None when there is nowhere
    to post (no session or no Sutram URL). Keeps going through Sutram restarts (post_events buffers)."""
    if not _target(session_id or "", tenant_id, base_url):
        return None
    state = {"sent": 0}

    async def on_messages(new: List[Dict[str, Any]]) -> None:
        events = openclaw_events(new, agent, step_id, step_name)[: max(0, MAX_EVENTS_PER_RUN - state["sent"])]
        if not events and not _pending.get(session_id):
            return
        state["sent"] += len(events)
        await post_events(session_id, tenant_id, events, base_url, send=post)

    return on_messages


_RESULT_KEYS_SKIP = {"evidence", "commands_run", "error_lines", "diff", "raw", "messages", "anchored_data"}


def _scalar_fields(data: Any, limit: int = 14) -> Dict[str, Any]:
    """The short, plain fields of a step's output (status, reason, counts, names): what a card can show."""
    if not isinstance(data, dict):
        return {}
    out: Dict[str, Any] = {}
    for k, v in data.items():
        if k in _RESULT_KEYS_SKIP or len(out) >= limit:
            continue
        if isinstance(v, (bool, int, float)) or v is None:
            out[k] = v
        elif isinstance(v, str) and v.strip():
            out[k] = v if len(v) <= 400 else v[:399] + "…"
    return out


def step_events(step: Dict[str, Any], phase: str, result: Any = None, error: Optional[str] = None,
                agent: str = "agent") -> List[Dict[str, Any]]:
    """A plan step's start or end as a timeline event (kind 'step'): name, status, what it found."""
    name = step.get("step_name") or step.get("tool_name") or step.get("step_id")
    base = {"kind": "step", "source": agent, "step_id": step.get("step_id"),
            "data": {"tool": step.get("tool_name"), "step_name": name, "phase": phase}}
    if phase == "started":
        return [{**base, "status": "started", "title": f"▶ {name}"}]
    data = result.get("data") if isinstance(result, dict) else None
    fields = _scalar_fields(data)
    outcome = str(fields.get("status") or "").upper()
    attained = result.get("attained") if isinstance(result, dict) else None
    failed = bool(error) or attained is False
    summary = error or fields.get("reason") or fields.get("summary") or fields.get("message") or ""
    return [{**base, "status": "failed" if failed else "done",
             "title": f"{'✖' if failed else '✔'} {name}" + (f" · {outcome}" if outcome else ""),
             "detail": str(summary)[:2000],
             "data": {**base["data"], "outcome": outcome or None, "attained": attained, "fields": fields}}]


def stream_kwargs(run_agent_task: Callable, on_messages: Optional[Callable]) -> Dict[str, Any]:
    """{'on_messages': cb} when the installed SDK's run_agent_task takes it, else {} (older SDK: no streaming)."""
    if not on_messages:
        return {}
    try:
        return {"on_messages": on_messages} if "on_messages" in inspect.signature(run_agent_task).parameters else {}
    except (TypeError, ValueError):
        return {}
