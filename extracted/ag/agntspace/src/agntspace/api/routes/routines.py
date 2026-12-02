"""Routines — recurring tasks an agent carries out (bots A3, 2026-09-02).

A routine is a cron job with ``action=routine_run`` (see
``automation/routines.py``). These routes are the ONE surface behind the
/routines page, the ``agntspace routines`` CLI and the ``create_automation``
agent tool — all three create through the ``bot-routine`` blueprint so the
job shape cannot drift.
"""

from __future__ import annotations

import logging
import re
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from agntspace.automation.routine_drafts import diff_draft
from agntspace.automation.routines import (
    ACTION,
    BLUEPRINT,
    routine_conversation_id,
    routine_view,
    validate_schedule,
)

log = logging.getLogger(__name__)

router = APIRouter(prefix="/routines", tags=["routines"])
_PROJECT_SCOPE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")


class RoutineCreate(BaseModel):
    agent_key: str
    task: str
    schedule: str = ""
    label: str = ""
    deliver_to: str = "observations"
    # always | on_finding (passive: post only when a run finds something)
    notify: str = ""
    # Dollars of LLM spend allowed in the last 7 days; None or 0 = no cap.
    cap_week_usd: float | None = None
    execution_mode: Literal["native", "subscription"] = "native"
    target_id: str = ""
    selection_mode: Literal["manual", "jev"] = "manual"
    project_id: str = "general"
    share_project_memory: bool = False
    share_chat_memory: bool = False
    allow_project_recall: bool = False


def _cap(value: float | None) -> str:
    """A cap to store: "" for none, else the dollars; a negative one is a 422."""
    if value is None or value == 0:
        return ""
    if value < 0:
        raise HTTPException(status_code=422, detail={"error": "invalid_cap", "message": "the weekly cap cannot be negative"})
    return f"{value:g}"


def _execution_values(
    *, execution_mode: str, target_id: str, selection_mode: str,
    project_id: str, share_project_memory: bool, share_chat_memory: bool,
    allow_project_recall: bool,
) -> dict[str, Any]:
    mode = (execution_mode or "native").strip().lower()
    if mode == "native":
        return {
            "execution_mode": "native", "target_id": "", "selection_mode": "manual",
            "project_id": "general", "share_project_memory": False,
            "share_chat_memory": False, "allow_project_recall": False,
        }
    target = (target_id or "").strip()
    try:
        from agntspace.agent_execution.admission import parse_runtime_target

        parse_runtime_target(target)
    except Exception:
        raise HTTPException(status_code=422, detail={
            "error": "subscription_target_required",
            "message": "choose a verified subscription agent before saving this routine",
        }) from None
    project = (project_id or "general").strip() or "general"
    if not _PROJECT_SCOPE.fullmatch(project):
        raise HTTPException(status_code=422, detail={
            "error": "invalid_project", "message": "project must use letters, numbers, dots, dashes or underscores",
        })
    return {
        "execution_mode": "subscription", "target_id": target,
        "selection_mode": selection_mode if selection_mode in {"manual", "jev"} else "manual",
        "project_id": project, "share_project_memory": bool(share_project_memory),
        "share_chat_memory": bool(share_chat_memory),
        "allow_project_recall": bool(allow_project_recall),
    }


def _notify_mode(request: Request, value: str | None) -> str:
    """The mode to store: the routine-notify default when none is given, a 422
    for one the policy does not know."""
    from agntspace.automation.routine_notify import choose_mode

    try:
        return choose_mode(getattr(request.app.state, "routine_notify", None), value)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"error": "invalid_notify", "message": str(exc)}) from exc


def _cron(request: Request):
    cron = getattr(request.app.state, "cron", None)
    if cron is None:
        raise HTTPException(status_code=503, detail="Cron scheduler not initialized")
    return cron


async def _find(request: Request, name: str) -> dict[str, Any]:
    cron = _cron(request)
    orchestrator = getattr(request.app.state, "orchestrator", None)
    for job in await cron.list_jobs():
        if isinstance(job, dict) and job.get("name") == name and str(job.get("action")) == "routine_run":
            return routine_view(job, orchestrator)
    raise HTTPException(status_code=404, detail={"error": "unknown_routine", "message": f"no routine named {name!r}"})


@router.get("")
async def list_routines_route(request: Request, sort: str = "") -> dict:
    """Every routine (bounded by domain — the cron table is small and this
    returns ALL routines, so total is the true count), each with its LLM
    spend over the last 7 days (``week``; None when the cost log cannot be
    read) and its weekly cap. ``sort=cost`` puts the most expensive first."""
    from agntspace.automation.routines import WEEK_DAYS, routines_with_costs

    items = await routines_with_costs(
        _cron(request), getattr(request.app.state, "orchestrator", None),
        getattr(request.app.state, "cost_tracker", None), by_cost=sort == "cost",
    )
    return {"items": items, "total": len(items), "has_more": False, "window_days": WEEK_DAYS}


@router.get("/today")
async def routines_today_route(request: Request) -> dict:
    """The scheduler's day in the user's timezone: every scheduled job (the
    user's routines and the system's own jobs) with each run today, each slot
    skipped while this computer was off, and what runs next. The launcher's
    Routines panel, ``agntspace routines today`` and the ``list_automations``
    tool (``today: true``) read the same builder. Each failed or missed run
    carries its cause and remedies from the failure catalog (Rule 26)."""
    from agntspace.automation.routines_today import build_routines_today, explain_failures

    day = await build_routines_today(_cron(request), getattr(request.app.state, "orchestrator", None))
    return explain_failures(day, getattr(request.app.state, "remediation_catalog", None))


@router.post("")
async def create_routine(request: Request, body: RoutineCreate) -> dict:
    """Create a routine through the ``bot-routine`` blueprint. The agent must
    exist and be active (404 otherwise); the schedule is validated by the
    cron engine (422). The routine's thread is bound to the agent right away so
    it appears in the sidebar's Agents group before its first run."""
    orchestrator = getattr(request.app.state, "orchestrator", None)
    agent_key = body.agent_key.strip()
    agent_def = None
    try:
        agent_def = (orchestrator.agents or {}).get(agent_key) if orchestrator is not None else None
    except Exception:
        agent_def = None
    if agent_def is None or getattr(agent_def, "status", "active") != "active":
        raise HTTPException(status_code=404, detail={"error": "unknown_bot", "message": f"no active agent {agent_key!r}"})
    task = body.task.strip()
    if not task:
        raise HTTPException(status_code=422, detail={"error": "empty_task", "message": "task is required"})
    return await _instantiate_routine(
        request, agent_key=agent_key, task=task, schedule=body.schedule, label=body.label,
        deliver_to=body.deliver_to, notify=body.notify, cap_week_usd=body.cap_week_usd,
        execution_mode=body.execution_mode, target_id=body.target_id,
        selection_mode=body.selection_mode, project_id=body.project_id,
        share_project_memory=body.share_project_memory,
        share_chat_memory=body.share_chat_memory,
        allow_project_recall=body.allow_project_recall,
    )


async def _instantiate_routine(
    request: Request, *, agent_key: str, task: str, schedule: str, label: str, deliver_to: str, notify: str = "",
    cap_week_usd: float | None = None,
    execution_mode: str = "native", target_id: str = "", selection_mode: str = "manual",
    project_id: str = "general", share_project_memory: bool = False,
    share_chat_memory: bool = False, allow_project_recall: bool = False,
) -> dict:
    """ONE create path for the form and for a saved draft (bot-routine blueprint)."""
    from agntspace.automation.blueprints import BlueprintError

    cron = _cron(request)
    catalog = getattr(request.app.state, "blueprints", None)
    if catalog is None:
        raise HTTPException(status_code=503, detail="Blueprint catalog not initialized")
    values: dict[str, Any] = {
        "agent_key": agent_key,
        "task": task,
        "label": (label or "").strip(),
        "deliver_to": (deliver_to or "observations").strip() or "observations",
        "notify": _notify_mode(request, notify),
        "cap_week_usd": _cap(cap_week_usd),
        **_execution_values(
            execution_mode=execution_mode, target_id=target_id,
            selection_mode=selection_mode, project_id=project_id,
            share_project_memory=share_project_memory,
            share_chat_memory=share_chat_memory,
            allow_project_recall=allow_project_recall,
        ),
    }
    if (schedule or "").strip():
        values["time"] = schedule.strip()
        problem = validate_schedule(values["time"])
        if problem:
            raise HTTPException(status_code=422, detail={"error": "invalid_schedule", "message": problem})
    try:
        job = await catalog.instantiate(BLUEPRINT, values, cron=cron)
    except BlueprintError as e:
        raise HTTPException(status_code=422, detail={"error": "invalid_routine", "message": str(e)}) from e
    conv_id = routine_conversation_id(job["job_name"])
    memory = getattr(request.app.state, "memory", None)
    if memory is not None:
        try:
            await memory.set_conversation_agent(conv_id, agent_key)
            if hasattr(memory, "update_title"):
                await memory.update_title(conv_id, values["label"] or task[:60], source="auto")
        except Exception:
            log.debug("routine thread pre-bind failed", exc_info=True)
    return {"ok": True, **job, "conversation_id": conv_id, "agent_key": agent_key}


@router.post("/{name}/run")
async def run_routine_now(request: Request, name: str) -> dict:
    """Run one routine immediately (works on a disabled one; next_run is not advanced)."""
    await _find(request, name)
    try:
        return await _cron(request).run_job_now(name)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail={"error": "unknown_routine", "message": str(exc)}) from exc


@router.post("/{name}/enable")
async def enable_routine(request: Request, name: str) -> dict:
    await _find(request, name)
    await _cron(request).enable_job(name, True)
    return {"name": name, "enabled": True}


@router.post("/{name}/disable")
async def disable_routine(request: Request, name: str) -> dict:
    await _find(request, name)
    await _cron(request).enable_job(name, False)
    return {"name": name, "enabled": False}


@router.delete("/{name}")
async def delete_routine(request: Request, name: str) -> dict:
    """Remove the routine (its thread and history rows stay — they are the
    user's record of what ran)."""
    await _find(request, name)
    removed = await _cron(request).remove_job(name)
    if not removed:
        raise HTTPException(status_code=404, detail={"error": "unknown_routine", "message": name})
    return {"deleted": name}


@router.get("/{name}/history")
async def routine_history(request: Request, name: str, limit: int = 20) -> dict:
    """Run history, newest first — ``total`` is a COUNT(*), not the slice length (Rule 20)."""
    await _find(request, name)
    cron = _cron(request)
    rows = await cron.get_history(name, limit=max(1, min(int(limit), 200)))
    total = await cron.count_history(name) if hasattr(cron, "count_history") else len(rows)
    return {"items": rows, "total": total, "has_more": total > len(rows)}


# ── Drafts — teach-by-chat (A3 pass 3) ───────────────────────────────────


class DraftUpdate(BaseModel):
    name: str | None = None
    task: str | None = None
    schedule: str | None = None
    deliver_to: str | None = None
    notify: str | None = None
    steps: list[str] | None = None


class RoutineUpdate(BaseModel):
    task: str | None = None
    schedule: str | None = None
    label: str | None = None
    deliver_to: str | None = None
    notify: str | None = None
    # Dollars of LLM spend allowed in the last 7 days; 0 removes the cap.
    cap_week_usd: float | None = None
    execution_mode: Literal["native", "subscription"] | None = None
    target_id: str | None = None
    selection_mode: Literal["manual", "jev"] | None = None
    project_id: str | None = None
    share_project_memory: bool | None = None
    share_chat_memory: bool | None = None
    allow_project_recall: bool | None = None


def _drafts(request: Request):
    store = getattr(request.app.state, "routine_drafts", None)
    if store is None:
        raise HTTPException(status_code=503, detail="Routine drafts not initialized")
    return store


def _draft_or_404(request: Request, draft_id: str) -> dict:
    draft = _drafts(request).get(draft_id)
    if draft is None:
        raise HTTPException(status_code=404, detail={"error": "unknown_draft", "message": f"no draft {draft_id!r}"})
    return draft


async def _record_corrections(request: Request, *, agent_key: str, routine: str, changes: list[dict]) -> int:
    """The user's edits are training data (Rule 27): one row per changed
    field in the learner + one user_override event on the activity trail."""
    learning = getattr(request.app.state, "routine_learning", None)
    activity = getattr(request.app.state, "activity_logger", None)
    n = 0
    for change in changes:
        if learning is not None:
            try:
                await learning.record_correction(
                    agent_key, field=change["field"], before=change["before"], after=change["after"], routine=routine,
                )
            except Exception:
                log.debug("routine correction record failed", exc_info=True)
        n += 1
    if n and activity is not None:
        try:
            activity.log(
                category="user_override",
                action="routine_corrected",
                summary=f"User corrected a routine draft/routine for {agent_key}: " + ", ".join(c["field"] for c in changes),
                details={"agent_key": agent_key, "routine": routine, "changes": changes},
                importance="medium",
            )
        except Exception:
            log.debug("routine correction event failed", exc_info=True)
    return n


@router.get("/drafts")
async def list_drafts(request: Request) -> dict:
    """Every pending draft (bounded: all of them, true total)."""
    items = _drafts(request).list()
    return {"items": items, "total": len(items), "has_more": False}


@router.get("/drafts/{draft_id}")
async def get_draft(request: Request, draft_id: str) -> dict:
    return _draft_or_404(request, draft_id)


@router.put("/drafts/{draft_id}")
async def update_draft(request: Request, draft_id: str, body: DraftUpdate) -> dict:
    """Edit the draft's fields (the diff against the agent's original is
    recorded when the draft is SAVED, not on every keystroke)."""
    _draft_or_404(request, draft_id)
    if body.schedule is not None and body.schedule.strip():
        problem = validate_schedule(body.schedule)
        if problem:
            raise HTTPException(status_code=422, detail={"error": "invalid_schedule", "message": problem})
    updated = _drafts(request).update(
        draft_id, name=body.name, task=body.task, schedule=body.schedule, deliver_to=body.deliver_to,
        notify=_notify_mode(request, body.notify) if body.notify is not None else None, steps=body.steps,
    )
    if updated is None:
        raise HTTPException(status_code=404, detail={"error": "unknown_draft", "message": draft_id})
    return updated


@router.delete("/drafts/{draft_id}")
async def delete_draft(request: Request, draft_id: str) -> dict:
    """Discard a draft."""
    _draft_or_404(request, draft_id)
    if not _drafts(request).delete(draft_id):
        raise HTTPException(status_code=404, detail={"error": "unknown_draft", "message": draft_id})
    return {"deleted": draft_id}


def _user_confirmed(request: Request) -> bool:
    return request.headers.get("x-contract-confirmed", "").strip().lower() == "true"


async def _replay_recorded_draft(request: Request, draft: dict, steps: list[str]) -> dict:
    """The dry run of a RECORDED draft (bots B5 half 2): replay its steps on
    a screen leased to the draft's agent through the same act path the
    agent uses, stopping before any submit, secret field or step it cannot
    find. Gated as browser_act: a confirm tier answers 428 so the caller
    can ask the human (the retry carries ``X-Contract-Confirmed: true``,
    which lifts a confirmation only — a block stays 403)."""
    from agntspace.agent.current_agent import agent_scope
    from agntspace.api.routes.browser import _http_status_for
    from agntspace.integrations.browser_screens import ScreenPoolError
    from agntspace.security.middleware import ActionDenied, ConfirmationRequired, enforce

    pool = getattr(request.app.state, "browser", None)
    if pool is None:
        raise HTTPException(status_code=503, detail={"error": "browser_runtime_elsewhere", "message": "This process does not own the browser runtime; the web process does."})
    contract = getattr(request.app.state, "contract", None)
    if contract is not None:
        try:
            enforce(contract, "browser_act", integration="browser", skip_confirmation=_user_confirmed(request))
        except ActionDenied as e:
            raise HTTPException(status_code=403, detail=e.reason) from e
        except ConfirmationRequired as e:
            raise HTTPException(status_code=428, detail=e.reason) from e
    agent_key = str(draft.get("agent_key") or "main")
    try:
        with agent_scope(agent_key):
            screen = await pool.lease(agent_key, conversation_id=str(draft.get("conversation_id") or f"routine-draft-{draft['id']}"))
            result = await pool.replay_steps(screen, steps)
    except ScreenPoolError as exc:
        raise HTTPException(status_code=_http_status_for(exc.code), detail={"error": exc.code, "message": exc.detail}) from exc
    return {"draft_id": draft["id"], "screen": screen.to_dict(), **result}


@router.post("/drafts/{draft_id}/try")
async def try_draft(request: Request, draft_id: str) -> dict:
    """Run the draft ONCE now; the agent's reply posts into the thread the draft
    came from (or a draft thread). Nothing is scheduled. A RECORDED draft
    (proposed_by=recorder) is replayed step by step instead — a dry run."""
    draft = _draft_or_404(request, draft_id)
    steps = [str(s) for s in (draft.get("steps") or []) if str(s).strip()]
    if steps and str(draft.get("proposed_by") or "") == "recorder":
        return await _replay_recorded_draft(request, draft, steps)
    runner = getattr(request.app.state, "routine_runner", None)
    if runner is None:
        raise HTTPException(status_code=503, detail="Routine runner not initialized")
    if not str(draft.get("task") or "").strip():
        raise HTTPException(status_code=422, detail={"error": "empty_task", "message": "the draft has no task"})
    return await runner.run(
        agent_key=draft["agent_key"], task=draft["task"], label=draft.get("name") or "",
        job_name=f"draft-{draft_id}", conversation_id=draft.get("conversation_id") or f"routine-draft-{draft_id}",
    )


@router.post("/create-from-draft/{draft_id}")
async def create_routine_from_draft(request: Request, draft_id: str) -> dict:
    """Save a draft as a routine (confirm-tier create_automation, the same
    blueprint path as the form). The fields the user changed against the
    agent's draft become corrections the next draft and run read back."""
    draft = _draft_or_404(request, draft_id)
    orchestrator = getattr(request.app.state, "orchestrator", None)
    agent_key = str(draft.get("agent_key") or "").strip()
    agent_def = None
    try:
        agent_def = (orchestrator.agents or {}).get(agent_key) if orchestrator is not None else None
    except Exception:
        agent_def = None
    if agent_def is None or getattr(agent_def, "status", "active") != "active":
        raise HTTPException(status_code=404, detail={"error": "unknown_bot", "message": f"no active agent {agent_key!r}"})
    task = str(draft.get("task") or "").strip()
    if not task:
        raise HTTPException(status_code=422, detail={"error": "empty_task", "message": "the draft has no task"})
    if not str(draft.get("schedule") or "").strip():
        raise HTTPException(status_code=422, detail={"error": "missing_schedule", "message": "the draft has no schedule yet"})
    job = await _instantiate_routine(
        request, agent_key=agent_key, task=task, schedule=str(draft.get("schedule") or ""),
        label=str(draft.get("name") or ""), deliver_to=str(draft.get("deliver_to") or "observations"),
        notify=str(draft.get("notify") or ""),
    )
    changes = diff_draft(draft.get("agent_draft") or {}, draft)
    corrections = await _record_corrections(request, agent_key=agent_key, routine=job["job_name"], changes=changes)
    _drafts(request).delete(draft_id)
    return {**job, "draft_id": draft_id, "corrections": corrections}


@router.patch("/{name}")
async def edit_routine(request: Request, name: str, body: RoutineUpdate) -> dict:
    """Edit a saved routine's task / schedule / name / delivery. Each changed
    field is a correction the agent's next run reads back (Rule 27)."""
    current = await _find(request, name)
    cron = _cron(request)
    raw = next((j for j in await cron.list_jobs() if isinstance(j, dict) and j.get("name") == name), None)
    if raw is None:
        raise HTTPException(status_code=404, detail={"error": "unknown_routine", "message": name})
    args = dict(raw.get("action_args") or {})
    schedule = current["schedule"]
    if body.schedule is not None and body.schedule.strip():
        problem = validate_schedule(body.schedule)
        if problem:
            raise HTTPException(status_code=422, detail={"error": "invalid_schedule", "message": problem})
        schedule = body.schedule.strip()
    final = {
        "name": (body.label if body.label is not None else current["label"]).strip(),
        "task": (body.task if body.task is not None else current["task"]).strip(),
        "schedule": schedule,
        "deliver_to": (body.deliver_to if body.deliver_to is not None else current["deliver_to"]).strip() or "observations",
        "notify": _notify_mode(request, body.notify) if body.notify is not None else current["notify"],
    }
    if not final["task"]:
        raise HTTPException(status_code=422, detail={"error": "empty_task", "message": "task is required"})
    before = {
        "name": current["label"], "task": current["task"], "schedule": current["schedule"],
        "deliver_to": current["deliver_to"], "notify": current["notify"],
    }
    changes = diff_draft(before, final)
    args.update({"task": final["task"], "label": final["name"], "prompt": final["task"], "job_name": name, "notify": final["notify"]})
    if body.cap_week_usd is not None:
        # A spending limit is the user's setting, not a correction of the agent's work.
        args["cap_week_usd"] = _cap(body.cap_week_usd)
    if any(value is not None for value in (
        body.execution_mode, body.target_id, body.selection_mode, body.project_id,
        body.share_project_memory, body.share_chat_memory, body.allow_project_recall,
    )):
        args.update(_execution_values(
            execution_mode=body.execution_mode or current["execution_mode"],
            target_id=body.target_id if body.target_id is not None else current["target_id"],
            selection_mode=body.selection_mode or current["selection_mode"],
            project_id=body.project_id if body.project_id is not None else current["project_id"],
            share_project_memory=(body.share_project_memory if body.share_project_memory is not None else current["share_project_memory"]),
            share_chat_memory=(body.share_chat_memory if body.share_chat_memory is not None else current["share_chat_memory"]),
            allow_project_recall=(body.allow_project_recall if body.allow_project_recall is not None else current["allow_project_recall"]),
        ))
    await cron.add_job(name=name, schedule=final["schedule"], action=ACTION, action_args=args, deliver_to=final["deliver_to"])
    await _record_corrections(request, agent_key=current["agent_key"], routine=name, changes=changes)
    return {**(await _find(request, name)), "corrections": len(changes)}
