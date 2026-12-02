"""Task delegation API endpoints."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from agntspace.api.routes.goals import invalidate_progress_summary_cache
from agntspace.infra.sync_offload import run_sync_service
from agntspace.learning.naming_corrections import record_title_correction
from agntspace.learning.task_corrections import record_task_project_correction
from agntspace.text.sections import extract_section

router = APIRouter(prefix="/tasks", tags=["tasks"])
log = logging.getLogger(__name__)


class TaskCreateRequest(BaseModel):
    title: str
    brief: str
    mode: str = "review"
    domain: str = "general"
    project: str | None = None  # Defaults to "personal" when omitted.
    assigned_agent: str | None = None  # Specialist key; surfaces in graph.
    due: str = ""  # Optional YYYY-MM-DD due date.
    priority: str = "normal"  # low | normal | high | urgent
    # Preset (daily, weekdays, weekly, monthly, yearly), an RFC-5545 rule, or "".
    recurrence: str = ""


class TaskBoardAnchor(BaseModel):
    slug: str
    project: str


class TaskStatusRequest(BaseModel):
    status: str
    before: TaskBoardAnchor | None = None


class TaskProgressRequest(BaseModel):
    note: str


class TaskAgentRequest(BaseModel):
    """B5: hand a task to another agent — the assignee moves, the log says why."""

    agent_key: str
    reason: str = ""


class TaskReassignRequest(BaseModel):
    project: str


class TaskRenameRequest(BaseModel):
    title: str


class TaskUpdateRequest(BaseModel):
    """Editable fields. Only provided (non-None) fields change.

    ``description`` replaces the ## Brief body; the rest are frontmatter
    fields validated by TaskService.update_fields (due = YYYY-MM-DD or ""
    to clear, priority/mode = closed enums, domain = free-form label).
    """
    description: str | None = None
    due: str | None = None
    priority: str | None = None
    mode: str | None = None
    domain: str | None = None
    # Preset, RFC-5545 rule, or "" to stop repeating. None leaves it unchanged.
    recurrence: str | None = None
    # Undo of a repeated completion restores the previous stamp. "" clears it.
    last_completed: str | None = None


class TaskFeedbackRequest(BaseModel):
    rating: str  # good | needs_improvement | redo
    note: str = ""


class TaskSummary(BaseModel):
    slug: str
    title: str
    status: str
    mode: str
    domain: str
    priority: str = "normal"
    project: str
    assigned_agent: str = ""
    delegated: str
    due: str
    # Stamped on the done transition (or recovered from the Progress Log for
    # legacy tasks); empty for non-done tasks. Lets clients date completions.
    completed: str = ""
    # RFC-5545 rule. Empty means the task does not repeat.
    recurrence: str = ""
    # Set when a repeating task is finished and rescheduled. Empty otherwise.
    last_completed: str = ""
    # The repeat in words ("weekly"), for clients that print it (the CLI).
    # Empty when the task does not repeat.
    repeats: str = ""
    updated_at: str = ""
    kanban_position: int = 0


class TaskDetail(BaseModel):
    slug: str
    content: str
    metadata: dict
    # The ``## Brief`` text, parsed by the section helper that also writes it
    # (text/sections.py). The tasks page parsed it itself with a regex whose
    # ``\s*`` ran past an EMPTY Brief into the next heading, so the box showed
    # "## Steps" — and saving it wrote that heading into the section.
    brief: str = ""


@router.get("")
async def list_tasks(
    request: Request,
    status: str | None = None,
    project: str | None = None,
) -> list[TaskSummary]:
    """List tasks across all projects (or a single project)."""
    from agntspace.tasks.recurrence import recurrence_label

    task_svc = request.app.state.task_service
    tasks = task_svc.list_tasks(status_filter=status, project=project)
    return [TaskSummary(**{**t, "repeats": recurrence_label(str(t.get("recurrence") or ""))}) for t in tasks]


@router.post("")
async def create_task(request: Request, body: TaskCreateRequest) -> dict:
    """Create a new delegated task inside a project.

    Defaults to the auto-created 'personal' project if no project slug is given.
    """
    task_svc = request.app.state.task_service
    try:
        path = await run_sync_service(task_svc.create_task,
            title=body.title,
            brief=body.brief,
            mode=body.mode,
            domain=body.domain,
            project=body.project,
            assigned_agent=body.assigned_agent,
            due=body.due,
            priority=body.priority,
            recurrence=body.recurrence,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    # Bumps tasks_total / tasks_active on the dashboard.
    invalidate_progress_summary_cache(request)
    return {"path": path, "slug": path.rsplit("/", 1)[-1].removesuffix(".md"),
            "project": path.split("/")[1], "status": "delegated"}


@router.get("/{slug}")
async def get_task(
    request: Request, slug: str, project: str | None = None
) -> TaskDetail:
    """Get a task by slug.

    An optional ``?project=`` scope resolves via a direct existence probe
    on ``projects/{project}/tasks/{slug}.md`` instead of the all-projects
    scan — cheaper, and unambiguous when two projects share a task slug.
    """
    task_svc = request.app.state.task_service
    doc = task_svc.get_task(slug, project=project)
    if not doc:
        raise HTTPException(status_code=404, detail=f"Task not found: {slug}")
    return TaskDetail(
        slug=slug,
        content=doc.content,
        metadata=doc.metadata,
        brief=extract_section(doc.content or "", "Brief"),
    )


def _status_payload(slug: str, result: dict | None) -> dict:
    """The status actually stored. A repeated completion is not the requested one."""
    data = result if isinstance(result, dict) else {}
    return {
        "slug": slug,
        "status": data.get("status") or "",
        "due": data.get("due") or "",
        "recurrence": data.get("recurrence") or "",
        "recurred": bool(data.get("recurred")),
        "last_completed": data.get("last_completed") or "",
        "title": data.get("title") or "",
    }


def _log_recurred(request: Request, slug: str, result: dict) -> None:
    if not result.get("recurred"):
        return
    activity = getattr(request.app.state, "activity_logger", None)
    if activity is None:
        return
    title = result.get("title") or slug
    activity.log(
        category="task",
        action="task_recurred",
        summary=f"Completed '{title}'. Next due {result.get('due') or ''}.",
        details={
            "slug": slug,
            "due": result.get("due") or "",
            "recurrence": result.get("recurrence") or "",
            "status": result.get("status") or "",
        },
        importance="medium",
    )


@router.patch("/{slug}/status")
async def update_task_status(
    request: Request, slug: str, body: TaskStatusRequest, project: str | None = None
) -> dict:
    """Update a task's status.

    The returned ``status`` is the status on disk. Finishing a repeating task
    schedules the next due date and leaves the task open (``recurred`` true).
    """
    task_svc = request.app.state.task_service
    try:
        if "before" in body.model_fields_set:
            result = await run_sync_service(
                task_svc.move_on_board, slug, body.status, project or "",
                before=body.before.model_dump() if body.before else None,
            )
        else:
            result = await run_sync_service(task_svc.update_status, slug, body.status, project)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    # Status flips change tasks_done / tasks_active / tasks_blocked counts.
    invalidate_progress_summary_cache(request)
    payload = _status_payload(slug, result)
    _log_recurred(request, slug, payload)
    return payload


@router.put("/{slug}/project")
async def reassign_task(
    request: Request, slug: str, body: TaskReassignRequest, project: str | None = None
) -> dict:
    """Move a task to a different project. Records a user_override event.

    An optional ``?project=`` scope names the task's CURRENT project, same as
    on get_task/delete_task. Two projects may legitimately hold a task with
    the same slug, and the unscoped all-projects scan resolves such a slug
    arbitrarily — which project it lands on decides whether this is a real
    move or a no-op. Pass the scope whenever the caller knows it.
    """
    task_svc = request.app.state.task_service
    current = await run_sync_service(task_svc.get_task, slug, project)
    title = str((current.metadata if current is not None else {}).get("title") or slug)
    try:
        old_project, new_path = await run_sync_service(
            task_svc.reassign_project, slug, body.project, project,
        )
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    # The move can rename the task's slug: the destination project may already
    # hold one with this slug (same-named tasks are allowed), in which case the
    # service suffixes it. Report the slug that actually exists now — echoing
    # the requested one would hand the client a 404 on its next call.
    new_slug = new_path.rsplit("/", 1)[-1].removesuffix(".md")
    new_project = new_path.split("/", 2)[1]

    if old_project != new_project:
        db = getattr(request.app.state, "db", None)
        if db is not None:
            try:
                await record_task_project_correction(
                    db, title=title, old_project=old_project, preferred_project=new_project,
                )
            except Exception:  # noqa: BLE001 - learning cannot undo a completed move
                log.debug("task project correction could not be recorded", exc_info=True)

    activity = getattr(request.app.state, "activity_logger", None)
    if activity and old_project != body.project:
        activity.log(
            category="user_override",
            action="task_reassigned",
            summary=f"User moved task '{slug}' from '{old_project}' to '{body.project}'",
            details={
                "slug": new_slug,
                "previous_slug": slug,
                "from": old_project,
                "to": body.project,
            },
            importance="medium",
        )
    return {"slug": new_slug, "project": body.project, "path": new_path}


@router.put("/{slug}/agent")
async def hand_over_task(
    request: Request, slug: str, body: TaskAgentRequest, project: str | None = None
) -> dict:
    """Hand a task to another agent (bots B5, 2026-09-06). ``assigned_agent``
    moves; the progress log records the hand-over. Unknown or inactive agent
    → 404 with a reason (Rule 26)."""
    key = (body.agent_key or "").strip()
    orchestrator = getattr(request.app.state, "orchestrator", None)
    agents = getattr(orchestrator, "agents", {}) if orchestrator is not None else {}
    agent_def = agents.get(key)
    if not key or agent_def is None or getattr(agent_def, "status", "active") != "active":
        raise HTTPException(
            status_code=404,
            detail={"reason": "unknown_agent" if agent_def is None else "inactive_agent", "agent_key": key,
                    "agents": sorted(k for k, a in agents.items() if getattr(a, "status", "active") == "active")},
        )
    task_svc = request.app.state.task_service
    try:
        previous, path = await run_sync_service(
            task_svc.reassign_agent, slug, key, by="user", reason=(body.reason or "").strip(), current_project=project,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"slug": slug, "assigned_agent": key, "previous_agent": previous, "name": agent_def.name, "path": path}


@router.put("/{slug}")
async def update_task(
    request: Request, slug: str, body: TaskUpdateRequest, project: str | None = None
) -> dict:
    """Update a task's editable fields (description, due, priority, mode, domain).

    A no-op payload (no fields set) is honest: confirm the task exists,
    then return success. Mirrors GoalsRoutes update_goal which always
    surfaces 404 for unknown slugs regardless of payload shape.
    """
    task_svc = request.app.state.task_service
    has_field_edit = any(
        v is not None
        for v in (
            body.due, body.priority, body.mode, body.domain,
            body.recurrence, body.last_completed,
        )
    )
    try:
        if body.description is not None:
            await run_sync_service(task_svc.update_brief, slug, body.description, project)
        if has_field_edit:
            await run_sync_service(
                task_svc.update_fields,
                slug,
                due=body.due,
                priority=body.priority,
                mode=body.mode,
                domain=body.domain,
                recurrence=body.recurrence,
                last_completed=body.last_completed,
                project=project,
            )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if body.description is None and not has_field_edit:
        # Empty payload — confirm task exists so the client gets a real 404
        # instead of a confusing 200 for a slug that doesn't resolve.
        if task_svc.get_task(slug, project=project) is None:
            raise HTTPException(status_code=404, detail=f"Task not found: {slug}")
    return {"slug": slug, "status": "updated"}


@router.post("/{slug}/rename")
async def rename_task(
    request: Request, slug: str, body: TaskRenameRequest, project: str | None = None
) -> dict:
    """Rename a task: rewrite title and move file if the slug changes."""
    task_svc = request.app.state.task_service
    current = await run_sync_service(task_svc.get_task, slug, project)
    old_title = str((current.metadata if current is not None else {}).get("title") or slug)
    try:
        result = await run_sync_service(task_svc.rename_task, slug, body.title, project)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if result["slug"] != slug:
        db = getattr(request.app.state, "db", None)
        if db is not None:
            try:
                await record_title_correction(
                    db, kind="task", old_title=old_title, preferred_title=body.title,
                )
            except Exception:  # noqa: BLE001 - learning cannot undo a completed rename
                log.debug("task naming correction could not be recorded", exc_info=True)

    activity = getattr(request.app.state, "activity_logger", None)
    if activity and result["slug"] != slug:
        activity.log(
            category="user_override",
            action="task_renamed",
            summary=f"User renamed task '{slug}' → '{result['slug']}' ('{body.title}')",
            details={"old_slug": slug, "new_slug": result["slug"], "project": result["project"]},
            importance="medium",
        )
    return result


@router.post("/{slug}/progress")
async def add_progress(
    request: Request, slug: str, body: TaskProgressRequest, project: str | None = None
) -> dict:
    """Add a progress note to a task."""
    task_svc = request.app.state.task_service
    # Off the event loop (the write is synchronous) and 404 on an unknown slug
    # — `add_progress` -> `_append_progress` raises FileNotFoundError, which
    # this route used to let become a 500. Matches every sibling route here.
    try:
        await run_sync_service(task_svc.add_progress, slug, body.note, project)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"slug": slug, "status": "ok"}


@router.delete("/{slug}")
async def delete_task(
    request: Request, slug: str, project: str | None = None
) -> dict:
    """Delete a task permanently.

    An optional ``?project=`` scope resolves via a direct existence probe
    (see get_task) — a scoped delete can never remove a same-slug task
    from a different project.
    """
    task_svc = request.app.state.task_service
    try:
        project = await run_sync_service(task_svc.delete_task, slug, project)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    activity = getattr(request.app.state, "activity_logger", None)
    if activity:
        activity.log(
            category="user",
            action="task_deleted",
            summary=f"User deleted task '{slug}' from project '{project}'",
            details={"slug": slug, "project": project},
            importance="medium",
        )
    # Task removal changes tasks_total.
    invalidate_progress_summary_cache(request)
    return {"slug": slug, "project": project, "status": "deleted"}


@router.post("/{slug}/feedback")
async def set_feedback(
    request: Request, slug: str, body: TaskFeedbackRequest, project: str | None = None
) -> dict:
    """Set feedback on a completed task. Triggers trust update."""
    task_svc = request.app.state.task_service
    trust_svc = request.app.state.trust_service

    try:
        feedback = await run_sync_service(task_svc.set_feedback, slug, body.rating, body.note, project)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    # Feed trust engine
    trust_result = await run_sync_service(trust_svc.record_feedback, 
        domain=feedback["domain"],
        rating=feedback["rating"],
    )

    # The old fire-and-forget SkillSchool.refine_from_feedback hook was dead
    # three ways over (it received a trust DOMAIN as a skill name, read
    # system/skills/custom/ while approvals land in private/, and swallowed
    # every exception) — removed 2026-09-02 (A3) rather than kept as a
    # green wrapper over a no-op.

    _log_recurred(request, slug, feedback)
    return {
        "slug": slug,
        "rating": body.rating,
        "trust_update": trust_result,
        "status": feedback.get("status") or "",
        "due": feedback.get("due") or "",
        "recurrence": feedback.get("recurrence") or "",
        "recurred": bool(feedback.get("recurred")),
        "last_completed": feedback.get("last_completed") or "",
    }
