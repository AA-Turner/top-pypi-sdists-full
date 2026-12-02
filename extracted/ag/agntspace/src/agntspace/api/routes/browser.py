"""``/api/browser/*`` — the agent's browser, driven by a PERSON (bots B2, 2026-09-03).

Human twins of the ``browser_read`` / ``computer_status`` tools plus the
session-management surface Settings → Computer needs:

  GET    /api/browser/status                 the ONE status aggregation (route = tool = CLI)
  GET    /api/browser/sites                  signed-in sites with policy + agents
  POST   /api/browser/sites/sign-in          open a HEADED sign-in window for the user (agent blinded)
  GET    /api/browser/sites/sign-in/{id}     that window's progress
  POST   /api/browser/record                 teach by watching: a HEADED window the user drives (bots B5 half 2)
  GET    /api/browser/record/{id}            that recording's status + steps so far
  POST   /api/browser/record/{id}/stop       end it; the steps become a routine DRAFT
  DELETE /api/browser/record/{id}            cancel it; nothing kept
  PUT    /api/browser/sites/{host}/policy    allow/never, vision, agents
  DELETE /api/browser/sites/{host}           sign out (cookies + storage removed, screens closed)
  GET    /api/browser/screens                open screens
  POST   /api/browser/screens                a fresh screen for an agent (the dock's "new browser")
  POST   /api/browser/read                   navigate + read (dock URL bar, CLI, and the worker/scheduler proxy)
  POST   /api/browser/screens/{id}/take-over | resume | stop
  POST   /api/browser/install                run `playwright install chromium` in the background

Session management maps to ``write_vault`` in the contract middleware —
the same tier the Settings credential forms use: the user's own session
state on their own machine. ``/read`` maps to ``browser_read`` (allow tier)
so the contract's block tier refuses it exactly as it refuses the tool.
Every user action lands as a Rule-13 event through the activity middleware
rows; sign-in / sign-out / policy also emit their own high-importance
security events from the profile manager.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from agntspace.agent.current_agent import agent_scope
from agntspace.integrations.browser_profile import SITE_POLICIES, host_of
from agntspace.integrations.browser_screens import ScreenPoolError
from agntspace.integrations.browser_vision import VISION_POLICIES
from agntspace.integrations.computer_status import build_computer_status

log = logging.getLogger(__name__)

router = APIRouter(prefix="/browser", tags=["browser"])

_NOT_OWNER = {
    "error": "browser_runtime_elsewhere",
    "message": "This process does not own the browser runtime; the web process does. Call it there.",
}


def _pool(request: Request) -> Any:
    pool = getattr(request.app.state, "browser", None)
    if pool is None:
        raise HTTPException(status_code=503, detail=_NOT_OWNER)
    return pool


def _profile(request: Request) -> Any:
    profile = getattr(request.app.state, "browser_profile", None)
    if profile is None:
        raise HTTPException(status_code=503, detail={"error": "unavailable", "message": "The browser profile is not available in this process."})
    return profile


def _http_status_for(code: str) -> int:
    return {
        "unknown_screen": 404, "unknown_sign_in": 404, "screen_not_yours": 403, "url_unsafe": 422, "site_policy_never": 403,
        "sign_in_in_progress": 409, "screen_taken_over": 409, "not_taken_over": 409, "screens_exhausted": 429,
        "chromium_missing": 503, "playwright_missing": 503, "playwright_driver_failed": 503, "browser_launch_failed": 503,
        "navigation_failed": 502, "bad_host": 422, "bad_input": 422, "input_failed": 502, "context_failed": 503,
        # B3
        "handoff_pending": 409, "no_handoff": 409, "secret_field": 403, "financial_site_blocked": 403, "site_policy_confirm": 409,
        "stale_ref": 409, "ref_label_mismatch": 409, "bad_action": 422, "act_failed": 502, "no_form": 422,
        "submit_not_previewed": 409, "submit_payload_changed": 409, "submit_unexpected_request": 502, "submit_no_request": 502,
        # B5 half 2: recordings
        "unknown_recording": 404, "recording_in_progress": 409,
    }.get(code, 400)


def _raise(exc: ScreenPoolError) -> None:
    raise HTTPException(status_code=_http_status_for(exc.code), detail={"error": exc.code, "message": exc.detail}) from exc


def _bind_conversation(conversation_id: str):
    """A proxied tool call carries its thread so a handoff opened here binds
    to it (the scheduler's routine parks on that binding)."""
    from agntspace.agent.agent import bind_active_conversation

    return bind_active_conversation(conversation_id or "")


# ── status + sites ─────────────────────────────────────────────────────


@router.get("/status")
async def browser_status(request: Request) -> dict[str, Any]:
    """What the agent's computer is doing — same helper the tool and CLI read."""
    return build_computer_status(request.app.state)


@router.get("/sites")
async def list_sites(request: Request) -> dict[str, Any]:
    profile = _profile(request)
    rows = profile.sites()
    # bounded by domain — one row per signed-in host; never paginated
    return {"sites": rows, "total": len(rows), "sign_ins": profile.sign_ins(),
            "policies": list(SITE_POLICIES), "vision_policies": list(VISION_POLICIES)}


@router.get("/site-catalog")
async def site_catalog(request: Request) -> dict[str, Any]:
    """The shipped sign-in catalog — one card per major site (name, host,
    login page, icon, category). Static per boot; the page merges the
    signed-in state from /status itself."""
    catalog = getattr(request.app.state, "browser_site_catalog", None)
    # bounded by domain — the shipped list; never paginated
    return catalog.to_dict() if catalog is not None else {"sites": [], "categories": [], "total": 0}


class SignInRequest(BaseModel):
    site: str = Field("", description="A catalog key (google, github, …) — fills host + login page from the catalog")
    host: str = Field("", description="Site to sign in to, e.g. linkedin.com (required unless site is given)")
    agents: list[str] | None = Field(None, description="Agent keys that may use this site's session ('*' = all); default from YAML")
    start_url: str = Field("", description="Optional page to open the window on (the site's login page); must be on that host")


@router.post("/sites/sign-in")
async def start_sign_in(request: Request, body: SignInRequest) -> dict[str, Any]:
    """Open a headed window on the profile for the USER to sign in. The
    agent is blinded for its duration; the captured session is folded into
    the profile when the window closes."""
    pool = _pool(request)
    start_url = body.start_url
    host = host_of(body.host)
    if body.site:
        from agntspace.integrations.browser_catalog import site_catalog_entry

        entry = site_catalog_entry(request.app.state, body.site)
        if entry is None:
            raise HTTPException(status_code=404, detail={"error": "unknown_site", "message": f"No catalog site {body.site!r}; give a host instead."})
        host = entry.host
        start_url = start_url or entry.login_url
    if not host:
        raise HTTPException(status_code=422, detail={"error": "bad_host", "message": "A hostname is required."})
    try:
        rec = await pool.sign_in(host, body.agents, start_url=start_url)
    except ScreenPoolError as exc:
        _raise(exc)
    return {"ok": True, "sign_in": rec}


@router.get("/sites/sign-in/{sign_in_id}")
async def sign_in_status(request: Request, sign_in_id: str) -> dict[str, Any]:
    profile = _profile(request)
    rec = profile.sign_in(sign_in_id)
    if rec is None:
        raise HTTPException(status_code=404, detail={"error": "unknown_sign_in", "message": f"No sign-in {sign_in_id!r}."})
    return {"sign_in": rec}


@router.delete("/sites/sign-in/{sign_in_id}")
async def cancel_sign_in(request: Request, sign_in_id: str) -> dict[str, Any]:
    """Close an in-flight sign-in window; nothing is kept."""
    pool = _pool(request)
    try:
        out = await pool.cancel_sign_in(sign_in_id)
    except ScreenPoolError as exc:
        raise HTTPException(status_code=404, detail={"error": exc.code, "message": exc.detail}) from exc
    return {"ok": True, **out}


class RecordRequest(BaseModel):
    host: str = Field(..., description="Site the routine works on, e.g. example.com")
    agent_key: str = Field("main", description="The agent the routine will run as — the window opens with THAT agent's sessions")
    name: str = Field(..., description="Name of the routine draft this recording becomes")
    task: str = Field("", description="What the routine is for (optional; the name is used when empty)")
    start_url: str = Field("", description="Page to open the window on; must be on that host")


def _drafts_or_503(request: Request) -> Any:
    drafts = getattr(request.app.state, "routine_drafts", None)
    if drafts is None:
        raise HTTPException(status_code=503, detail={"error": "unavailable", "message": "The routine draft store is not available in this process."})
    return drafts


@router.post("/record")
async def start_recording(request: Request, body: RecordRequest) -> dict[str, Any]:
    """Teach by watching (bots B5 half 2): open a HEADED window on the site
    for the USER to do the task once. The agent cannot see, read or act on
    that window — it is not a screen. What the user does becomes steps; a
    secret field is recorded as a marker with no value, ever. Stopping
    turns the steps into a routine DRAFT — the same card decides."""
    pool = _pool(request)
    _drafts_or_503(request)
    try:
        rec = await pool.record(body.host, body.agent_key, name=body.name, task=body.task, start_url=body.start_url)
    except ScreenPoolError as exc:
        _raise(exc)
    return {"ok": True, "recording": rec}


@router.get("/recordings")
async def list_recordings(request: Request) -> dict[str, Any]:
    pool = _pool(request)
    rows = pool.list_recordings()
    return {"recordings": rows, "total": len(rows)}  # bounded by domain — never paginated


@router.get("/record/{recording_id}")
async def recording_status(request: Request, recording_id: str) -> dict[str, Any]:
    pool = _pool(request)
    rec = pool.recording(recording_id)
    if rec is None:
        raise HTTPException(status_code=404, detail={"error": "unknown_recording", "message": f"No recording {recording_id!r}."})
    return {"recording": rec.to_dict()}


@router.post("/record/{recording_id}/stop")
async def stop_recording(request: Request, recording_id: str) -> dict[str, Any]:
    """End the recording (the window closes) and turn its steps into a
    routine DRAFT for the agent it was recorded for. Idempotent: stopping a
    recording that already has a draft returns that draft."""
    pool = _pool(request)
    drafts = _drafts_or_503(request)
    try:
        rec = await pool.stop_recording(recording_id)
    except ScreenPoolError as exc:
        _raise(exc)
    session = pool.recording(recording_id)
    if session is not None and session.draft_id:
        return {"ok": True, "recording": rec, "draft": drafts.get(session.draft_id)}
    steps = list(rec.get("steps") or [])
    if not steps:
        return {"ok": True, "recording": rec, "draft": None, "reason": "no_steps"}
    draft = drafts.create(
        agent_key=str(rec.get("agent_key") or "main"), name=str(rec.get("name") or ""),
        task=str(rec.get("task") or rec.get("name") or ""), steps=steps, proposed_by="recorder",
    )
    if session is not None:
        session.draft_id = draft["id"]
        rec = session.to_dict()
    return {"ok": True, "recording": rec, "draft": draft}


@router.delete("/record/{recording_id}")
async def cancel_recording(request: Request, recording_id: str) -> dict[str, Any]:
    """Close the recording window; nothing is kept."""
    pool = _pool(request)
    try:
        out = await pool.cancel_recording(recording_id)
    except ScreenPoolError as exc:
        _raise(exc)
    return {"ok": True, "recording": out}


class PolicyRequest(BaseModel):
    policy: str | None = Field(None, description="allow | never")
    vision: str | None = Field(None, description="cloud | local | text_only")
    agents: list[str] | None = Field(None, description="Agent keys that may use this site's session; '*' = all")


@router.put("/sites/{host}/policy")
async def set_site_policy(request: Request, host: str, body: PolicyRequest) -> dict[str, Any]:
    profile = _profile(request)
    try:
        pol = profile.set_site_policy(host, policy=body.policy, vision=body.vision, agents=body.agents)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"error": "bad_policy", "message": str(exc)}) from exc
    return {"ok": True, "site": pol.to_dict()}


@router.delete("/sites/{host}")
async def sign_out(request: Request, host: str) -> dict[str, Any]:
    """Sign out of one site: cookies + storage removed from the profile,
    any screen on that host closed. Reversible only by signing in again."""
    profile = _profile(request)
    removed = profile.sign_out(host)
    pool = getattr(request.app.state, "browser", None)
    closed: list[str] = []
    if pool is not None:
        try:
            closed = await pool.close_host(host)
        except Exception:  # noqa: BLE001
            closed = []
    return {"ok": True, **removed, "screens_closed": closed}


# ── screens ────────────────────────────────────────────────────────────


@router.get("/screens")
async def list_screens(request: Request) -> dict[str, Any]:
    pool = getattr(request.app.state, "browser", None)
    rows = pool.list_screens() if pool is not None else []
    # bounded by domain — max_screens contexts; never paginated
    return {"screens": rows, "total": len(rows), "owner": pool is not None}


class NewScreenRequest(BaseModel):
    agent_key: str = "main"
    url: str = ""


@router.post("/screens")
async def new_screen(request: Request, body: NewScreenRequest) -> dict[str, Any]:
    """A fresh screen for an agent (the dock's "new browser" gesture). With
    a URL it navigates too; without one it is a blank, signed-in tab."""
    pool = _pool(request)
    try:
        screen = await pool.lease(body.agent_key or "main")
        nav = await pool.navigate(screen, body.url) if body.url.strip() else None
    except ScreenPoolError as exc:
        _raise(exc)
    return {"ok": True, "screen": screen.to_dict(), "navigation": nav}


class ReadRequest(BaseModel):
    url: str = Field("", description="URL to navigate to (omit to read the screen as it is)")
    screen_id: str = Field("", description="Existing screen to reuse")
    agent_key: str = Field("main", description="Acting agent — decides which sessions the screen holds")
    question: str = Field("", description="What the caller wants to know (passed to the vision model)")
    screenshot: bool = Field(False, description="Also describe a screenshot under the site's vision policy")
    correlation_id: str = ""
    conversation_id: str = Field("", description="The thread a proxied tool call runs in (a handoff opened here binds to it)")


@router.post("/read")
async def read_page(request: Request, body: ReadRequest) -> dict[str, Any]:
    """Navigate + read — the same engine call the ``browser_read`` tool
    makes (via ``ToolExecutor.browser_read_engine``), so one path serves
    the dock, the CLI and the sibling processes' proxy."""
    executor = getattr(request.app.state, "tool_executor", None)
    pool = _pool(request)
    if executor is None or not hasattr(executor, "browser_read_engine"):
        raise HTTPException(status_code=503, detail={"error": "unavailable", "message": "The tool executor is not wired in this process."})
    from agntspace.agent.agent import reset_active_conversation

    token = _bind_conversation(body.conversation_id)
    try:
        with agent_scope(body.agent_key or "main"):
            out = await executor.browser_read_engine(
                pool, url=body.url, screen_id=body.screen_id, question=body.question,
                want_screenshot=body.screenshot, actor="user", correlation_id=body.correlation_id,
            )
    finally:
        reset_active_conversation(token)
    if not out.get("ok"):
        code = str(out.get("reason") or "browser_error")
        raise HTTPException(status_code=_http_status_for(code), detail={"error": code, "message": out.get("message", ""), **{k: v for k, v in out.items() if k not in ("ok", "reason", "message")}})
    return out


@router.post("/screens/{screen_id}/take-over")
async def take_over(request: Request, screen_id: str) -> dict[str, Any]:
    pool = _pool(request)
    try:
        screen = await pool.take_over(screen_id)
    except ScreenPoolError as exc:
        _raise(exc)
    return {"ok": True, "screen": screen.to_dict()}


@router.post("/screens/{screen_id}/resume")
async def resume(request: Request, screen_id: str) -> dict[str, Any]:
    pool = _pool(request)
    try:
        screen = await pool.resume(screen_id)
    except ScreenPoolError as exc:
        _raise(exc)
    return {"ok": True, "screen": screen.to_dict()}


@router.post("/screens/{screen_id}/stop")
async def stop(request: Request, screen_id: str) -> dict[str, Any]:
    pool = _pool(request)
    try:
        out = await pool.stop(screen_id, reason="stopped_by_user")
    except ScreenPoolError as exc:
        _raise(exc)
    return {"ok": True, **out}


# ── B3: act, submit, handoffs ──────────────────────────────────────────


class ActRequest(BaseModel):
    screen_id: str = Field(..., description="The screen to act on")
    kind: str = Field(..., description="click | hover | type | select | press | scroll")
    ref: str = ""
    label: str = ""
    text: str = ""
    append: bool = False
    value: str = ""
    key: str = ""
    dx: float = 0
    dy: float = 0
    agent_key: str = Field("main", description="Acting agent")
    correlation_id: str = ""
    conversation_id: str = ""
    actor: str = Field("user", description="user (the dock / CLI — the caller IS the approver) or agent (a sibling process proxying a tool call)")
    site_confirm_approved: bool = False


@router.post("/act")  # ui-exempt:agent-only — the browser_act tool's engine path + `agntspace computer act`; a human drives a screen through take-over in the dock
async def act(request: Request, body: ActRequest) -> dict[str, Any]:
    """ONE act — the same engine the browser_act tool runs, so the dock, the
    CLI and the sibling proxy share one path and one audit shape."""
    from agntspace.agent.agent import reset_active_conversation

    executor = getattr(request.app.state, "tool_executor", None)
    pool = _pool(request)
    if executor is None or not hasattr(executor, "browser_act_engine"):
        raise HTTPException(status_code=503, detail={"error": "unavailable", "message": "The tool executor is not wired in this process."})
    actor = "agent" if body.actor == "agent" else "user"
    token = _bind_conversation(body.conversation_id)
    try:
        with agent_scope(body.agent_key or "main"):
            out = await executor.browser_act_engine(
                pool, body.model_dump(exclude={"agent_key", "correlation_id", "conversation_id", "actor", "site_confirm_approved"}),
                actor=actor, correlation_id=body.correlation_id, site_confirm_approved=body.site_confirm_approved,
            )
    finally:
        reset_active_conversation(token)
    if not out.get("ok") and actor == "user":
        code = str(out.get("reason") or "browser_error")
        raise HTTPException(status_code=_http_status_for(code), detail={"error": code, "message": out.get("message", ""), **{k: v for k, v in out.items() if k not in ("ok", "reason", "message")}})
    return out


class SubmitRequest(BaseModel):
    screen_id: str = Field(..., description="The screen holding the form")
    ref: str = Field(..., description="A ref_N inside the form")
    agent_key: str = "main"
    correlation_id: str = ""
    conversation_id: str = ""
    actor: str = "user"


@router.post("/submit/preview")  # ui-exempt:agent-only — the confirmation card's payload for the browser_submit tool + `agntspace computer submit`
async def submit_preview(request: Request, body: SubmitRequest) -> dict[str, Any]:
    """The class-masked literal payload the confirmation card shows. Reads
    the form; sends nothing."""
    executor = getattr(request.app.state, "tool_executor", None)
    _pool(request)
    if executor is None or not hasattr(executor, "browser_submit_preview"):
        raise HTTPException(status_code=503, detail={"error": "unavailable", "message": "The tool executor is not wired in this process."})
    with agent_scope(body.agent_key or "main"):
        out = await executor.browser_submit_preview({"screen_id": body.screen_id, "ref": body.ref})
    if not out.get("ok") and body.actor != "agent":
        code = str(out.get("reason") or "browser_error")
        raise HTTPException(status_code=_http_status_for(code), detail={"error": code, "message": out.get("message", "")})
    return out


@router.post("/submit")  # ui-exempt:agent-only — the browser_submit tool's engine path + `agntspace computer submit`; a human sends a form through take-over in the dock
async def submit(request: Request, body: SubmitRequest) -> dict[str, Any]:
    """Send the previewed form under the request-hold — the browser_submit
    engine. For a user caller (dock / CLI) the preview is taken inline: the
    caller is the approver and the contract middleware already gated this
    route as browser_submit."""
    from agntspace.agent.agent import reset_active_conversation

    executor = getattr(request.app.state, "tool_executor", None)
    pool = _pool(request)
    if executor is None or not hasattr(executor, "browser_submit_engine"):
        raise HTTPException(status_code=503, detail={"error": "unavailable", "message": "The tool executor is not wired in this process."})
    actor = "agent" if body.actor == "agent" else "user"
    token = _bind_conversation(body.conversation_id)
    try:
        with agent_scope(body.agent_key or "main"):
            out = await executor.browser_submit_engine(pool, {"screen_id": body.screen_id, "ref": body.ref}, actor=actor, correlation_id=body.correlation_id)
    finally:
        reset_active_conversation(token)
    if not out.get("ok") and actor == "user" and out.get("reason") not in ("submit_unexpected_request", "submit_no_request"):
        code = str(out.get("reason") or "browser_error")
        raise HTTPException(status_code=_http_status_for(code), detail={"error": code, "message": out.get("message", "")})
    return out


def _handoffs(request: Request) -> Any:
    broker = getattr(request.app.state, "browser_handoffs", None)
    if broker is None:
        raise HTTPException(status_code=503, detail={"error": "unavailable", "message": "Handoffs are not available in this process."})
    return broker


@router.get("/handoffs")
async def list_handoffs(request: Request, pending: bool = False) -> dict[str, Any]:
    """Every handoff this vault knows (newest first) — or only the pending
    ones. Readable in every process (the vault mirror)."""
    broker = _handoffs(request)
    rows = broker.list(pending_only=pending)
    # bounded by domain — the broker keeps at most _MAX_RECORDS; never paginated
    return {"handoffs": rows, "total": len(rows), "pending": sum(1 for r in rows if r.get("status") == "pending")}


@router.post("/handoffs/{handoff_id}/done")
async def handoff_done(request: Request, handoff_id: str) -> dict[str, Any]:
    """The user finished the step: fold their sign-in into the profile and
    give the screen back to the agent."""
    broker = _handoffs(request)
    pool = _pool(request)
    rec = broker.get(handoff_id)
    if rec is None:
        raise HTTPException(status_code=404, detail={"error": "unknown_handoff", "message": f"No handoff {handoff_id!r}."})
    try:
        out = await pool.complete_handoff(rec.screen_id)
    except ScreenPoolError as exc:
        _raise(exc)
    return {"ok": True, **out}


@router.post("/handoffs/{handoff_id}/cancel")
async def handoff_cancel(request: Request, handoff_id: str) -> dict[str, Any]:
    broker = _handoffs(request)
    pool = _pool(request)
    rec = broker.get(handoff_id)
    if rec is None:
        raise HTTPException(status_code=404, detail={"error": "unknown_handoff", "message": f"No handoff {handoff_id!r}."})
    try:
        out = await pool.cancel_handoff(rec.screen_id, reason="user_cancelled")
    except ScreenPoolError as exc:
        _raise(exc)
    return {"ok": True, **out}


# ── install ────────────────────────────────────────────────────────────


@router.post("/install")
async def install_chromium(request: Request) -> dict[str, Any]:
    """Run ``playwright install chromium`` in the background (the ``auto``
    remedy behind the chromium_missing catalog rule). Poll ``/status``."""
    installer = getattr(request.app.state, "browser_installer", None)
    if installer is None:
        raise HTTPException(status_code=503, detail={"error": "unavailable", "message": "The installer is not available in this process."})
    out = installer.start()
    if not out.get("ok"):
        raise HTTPException(status_code=409, detail={"error": out.get("reason", "conflict"), "message": out.get("message", "")})
    return out
