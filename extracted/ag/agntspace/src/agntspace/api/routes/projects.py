"""Project management API endpoints."""

from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel

from agntspace.api.routes.goals import invalidate_progress_summary_cache
from agntspace.infra.path_security import PathEscape, confine_or_403, safe_filename
from agntspace.infra.sync_offload import run_sync_service
from agntspace.learning.naming_corrections import record_title_correction
from agntspace.learning.project_association_corrections import (
    ProjectAssociationValidationError,
    delete_project_association_corrections,
    merge_project_association_corrections,
    normalize_project_association_updates,
    record_project_association_corrections,
    rename_project_association_corrections,
)
from agntspace.projects.merge import merge_projects
from agntspace.projects.service import (
    ClusterExistsError,
    ClusterNotFoundError,
    ProjectExistsError,
    ProjectMergeError,
    project_slug_from_path,
)

log = logging.getLogger(__name__)

router = APIRouter(prefix="/projects", tags=["projects"])


class ProjectCreateRequest(BaseModel):
    title: str
    description: str = ""
    target_date: str = ""
    related_goals: list[str] = []
    assigned_agents: list[str] = []
    linked_kbs: list[str] = []
    cluster: str = ""
    parent: str = ""


class ClusterCreateRequest(BaseModel):
    title: str
    description: str = ""


class ClusterUpdateRequest(BaseModel):
    title: str | None = None
    description: str | None = None
    color: str | None = None


class ClusterOrderRequest(BaseModel):
    slugs: list[str]


class ProjectClusterRequest(BaseModel):
    """``cluster`` empty or null removes the project from every cluster."""

    cluster: str | None = None


class ProjectMergeRequest(BaseModel):
    """Fold ``source`` into ``into``. ``into`` survives; ``source`` is removed."""

    source: str
    into: str


class ProjectRenameRequest(BaseModel):
    title: str


class ProjectUpdateRequest(BaseModel):
    title: str | None = None
    description: str | None = None
    target_date: str | None = None
    related_goals: list[str] | None = None
    assigned_agents: list[str] | None = None
    linked_kbs: list[str] | None = None
    # None leaves the sub-project link alone. "" clears it.
    parent: str | None = None
    # A card slug in Contacts. None leaves it alone; "" clears it.
    client: str | None = None


def _parent_failure(exc: ValueError) -> HTTPException:
    """Map a parent-link refusal to a code plus a sentence."""
    code = str(exc)
    text = {
        "project_parent_self": "A project cannot be its own sub-project.",
        "project_parent_missing": "That parent project does not exist.",
        "project_parent_nested": (
            "A sub-project cannot contain another sub-project. Pick a top-level project."
        ),
        "project_parent_has_children": (
            "This project already has sub-projects, so it cannot become one."
        ),
    }.get(code)
    if text is None:
        return HTTPException(
            status_code=400,
            detail={"error": "invalid_project", "message": code},
        )
    status = 409 if code == "project_parent_has_children" else 400
    return HTTPException(status_code=status, detail={"error": code, "message": text})


class StatusRequest(BaseModel):
    status: str


class MilestoneRequest(BaseModel):
    milestone: str


class LogRequest(BaseModel):
    note: str


@router.get("")
async def list_projects(request: Request, status: str | None = None) -> list[dict]:
    """List all projects."""
    svc = request.app.state.project_service
    # Off-loop: list_projects walks projects/, parses each PROJECT.md
    # frontmatter, and stats it — synchronous filesystem I/O. Running it via
    # to_thread keeps this route responsive even when the event loop is under
    # pressure from a background graph build.
    return await asyncio.to_thread(svc.list_projects, status_filter=status)


@router.post("")
async def create_project(request: Request, body: ProjectCreateRequest) -> dict:
    """Create a new project and name it: the response carries its ``slug``.

    The slug is what lets a caller OPEN what it just made — the projects
    page opens the new project's panel from it. Until 2026-09-25 this
    returned only ``{path, status}``, so the page closed its form onto an
    empty workspace, and every other creator re-derived the slug its own
    way (or, in WikiPage's case, read a ``slug`` that was never sent).

    A name whose project already exists is refused with 409 and the
    EXISTING project's slug, title and status, so the caller can offer it —
    create never overwrites (it used to replace that project's PROJECT.md
    wholesale). A name with no letter or digit is a 400.
    """
    svc = request.app.state.project_service
    title = body.title.strip()
    try:
        allowed_values = await asyncio.to_thread(
            _project_association_allowed_values, request.app.state,
        )
        associations = normalize_project_association_updates(
            {
                "related_goals": body.related_goals,
                "assigned_agents": body.assigned_agents,
                "linked_kbs": body.linked_kbs,
            },
            allowed_values=allowed_values,
        )
    except ProjectAssociationValidationError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_project_association", "field": exc.field,
                    "message": str(exc)},
        ) from exc
    try:
        path = await run_sync_service(svc.create_project,
            title=title,
            description=body.description,
            target_date=body.target_date,
            related_goals=associations["related_goals"],
            assigned_agents=associations["assigned_agents"],
            linked_kbs=associations["linked_kbs"],
            cluster=body.cluster,
            parent=body.parent.strip(),
        )
    except ProjectExistsError as exc:
        raise HTTPException(
            status_code=409,
            detail={
                "error": "project_exists",
                "message": (
                    f'A project named "{exc.title}" already exists. Nothing '
                    "was created or changed — open that one, or choose "
                    "another name."
                ),
                "slug": exc.slug,
                "title": exc.title,
                "status": exc.status,
            },
        ) from exc
    except ClusterNotFoundError as exc:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "cluster_not_found",
                "message": (
                    f'No cluster "{exc.slug}". Nothing was created. '
                    "Create the cluster first, or leave the project ungrouped."
                ),
                "slug": exc.slug,
            },
        ) from exc
    except ValueError as exc:
        if str(exc).startswith("project_parent_"):
            raise _parent_failure(exc) from exc
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_title", "message": str(exc)},
        ) from exc
    slug = project_slug_from_path(path)
    # New active project bumps projects_active on the dashboard.
    invalidate_progress_summary_cache(request)
    # Rule 13 with the detail only this handler has: WHICH project. The
    # classification row for this path would log a bare "User created a
    # project", so it is told not to log a second copy.
    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        request.state.activity_recorded = True
        try:
            activity.log(
                category="user",
                action="project_created",
                summary=f"User created project '{title}' ({slug})",
                details={"slug": slug, "title": title, "path": path, "parent": body.parent.strip()},
                importance="medium",
            )
            activity.record_user_activity("api")
        except Exception:  # noqa: BLE001
            log.debug("project_created event failed", exc_info=True)
    return {
        "slug": slug,
        "title": title,
        "path": path,
        "status": "active",
        "parent": body.parent.strip(),
    }


@router.get("/linkable")
async def list_linkable(request: Request) -> dict:
    """List goals, subagents, and KBs that can be linked to projects."""

    def _compute() -> dict:
        # All three calls do synchronous filesystem walks (goals dir, agent
        # defs, KB folders). Run them off the event loop so this route stays
        # responsive under background-build pressure.
        goals = []
        try:
            goals = [
                {"slug": g["slug"], "title": g["title"], "status": g["status"]}
                for g in request.app.state.coach.list_goals()
            ]
        except Exception:
            pass

        agents = []
        try:
            agents = request.app.state.orchestrator.list_agents()
        except Exception:
            pass

        kbs = []
        try:
            kbs = request.app.state.kb_service.list_kbs()
        except Exception:
            pass

        return {"goals": goals, "agents": agents, "kbs": kbs}

    return await asyncio.to_thread(_compute)


def _project_association_allowed_values(state) -> dict[str, set[str]]:  # noqa: ANN001
    """Resolve current association registries; omit unavailable registries."""
    allowed: dict[str, set[str]] = {}
    try:
        allowed["related_goals"] = {
            str(item["slug"]) for item in state.coach.list_goals() if item.get("slug")
        }
    except Exception:  # noqa: BLE001 — unavailable registry means syntax-only validation
        pass
    try:
        allowed["assigned_agents"] = {
            str(item["key"]) for item in state.orchestrator.list_agents() if item.get("key")
        }
    except Exception:  # noqa: BLE001 — unavailable registry means syntax-only validation
        pass
    try:
        allowed["linked_kbs"] = {
            str(item["slug"]) for item in state.kb_service.list_kbs() if item.get("slug")
        }
    except Exception:  # noqa: BLE001 — unavailable registry means syntax-only validation
        pass
    return allowed


def _record_project_activity(
    request: Request,
    *,
    action: str,
    summary: str,
    details: dict,
    importance: str = "medium",
) -> None:
    """Rule 13: the handler names the cluster or project. The generic
    ``/api/projects`` row would call a cluster create "User created a project".
    """
    activity = getattr(request.app.state, "activity_logger", None)
    if activity is None:
        return
    request.state.activity_recorded = True
    try:
        activity.log(
            category="user",
            action=action,
            summary=summary,
            details=details,
            importance=importance,
        )
        activity.record_user_activity("api")
    except Exception:  # noqa: BLE001
        log.debug("%s event failed", action, exc_info=True)


@router.get("/clusters")
async def list_clusters(request: Request) -> list[dict]:
    """List project clusters in display order."""
    svc = request.app.state.project_service
    return await asyncio.to_thread(svc.list_clusters)


@router.post("/clusters")
async def create_cluster(request: Request, body: ClusterCreateRequest) -> dict:
    """Create a cluster. A reused name is 409 and changes nothing."""
    svc = request.app.state.project_service
    title = body.title.strip()
    try:
        slug = await run_sync_service(
            svc.create_cluster, title=title, description=body.description,
        )
    except ClusterExistsError as exc:
        raise HTTPException(
            status_code=409,
            detail={
                "error": "cluster_exists",
                "message": (
                    f'A cluster named "{exc.title}" already exists. Nothing '
                    "was created or changed."
                ),
                "slug": exc.slug,
                "title": exc.title,
            },
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_title", "message": str(exc)},
        ) from exc
    _record_project_activity(
        request,
        action="project_cluster_created",
        summary=f"User created project cluster '{title}' ({slug})",
        details={"slug": slug, "title": title},
    )
    return {
        "slug": slug,
        "title": title,
        "path": f"projects/_clusters/{slug}.md",
        "status": "active",
    }


@router.put("/clusters/order")
async def reorder_clusters(request: Request, body: ClusterOrderRequest) -> dict:
    """Set cluster display order. The body lists every cluster slug once."""
    svc = request.app.state.project_service
    try:
        await run_sync_service(svc.reorder_clusters, body.slugs)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "reorder_mismatch", "message": str(exc)},
        ) from exc
    _record_project_activity(
        request,
        action="project_cluster_reordered",
        summary="User reordered project clusters",
        details={"slugs": list(body.slugs)},
        importance="low",
    )
    return {"status": "reordered", "slugs": list(body.slugs)}


@router.put("/clusters/{slug}")
async def update_cluster(request: Request, slug: str, body: ClusterUpdateRequest) -> dict:
    """Rename a cluster's title, description, or color. The slug does not change."""
    svc = request.app.state.project_service
    try:
        await run_sync_service(
            svc.update_cluster,
            slug,
            title=body.title,
            description=body.description,
            color=body.color,
        )
    except ClusterNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail={
                "error": "cluster_not_found",
                "message": f"Cluster not found: {exc.slug}",
                "slug": exc.slug,
            },
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_cluster", "message": str(exc)},
        ) from exc
    _record_project_activity(
        request,
        action="project_cluster_updated",
        summary=f"User updated project cluster '{slug}'",
        details={
            "slug": slug,
            "title": body.title,
            "description": body.description,
            "color": body.color,
        },
    )
    return {"slug": slug, "status": "updated"}


@router.delete("/clusters/{slug}")
async def delete_cluster(request: Request, slug: str) -> dict:
    """Delete a cluster. Projects in it stay, ungrouped."""
    svc = request.app.state.project_service
    try:
        cleared = await run_sync_service(svc.delete_cluster, slug)
    except ClusterNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail={
                "error": "cluster_not_found",
                "message": f"Cluster not found: {exc.slug}",
                "slug": exc.slug,
            },
        ) from exc
    _record_project_activity(
        request,
        action="project_cluster_deleted",
        summary=f"User deleted project cluster '{slug}'",
        details={"slug": slug, "projects_unassigned": cleared},
    )
    return {"slug": slug, "status": "deleted", "projects_unassigned": cleared}


@router.post("/merge")
async def merge_project(request: Request, body: ProjectMergeRequest) -> dict:
    """Fold one project into another, including its ledger.

    Transactions, line items, project budgets, and merchant default
    projects move onto ``into``. So do tasks, files, wiki pages, kanban
    boards, and focus sessions. ``source`` is removed. The project page
    sends the open project as ``source`` and the project chosen under
    "Merge this project into" as ``into``, then opens the survivor.

    Ledger rows are retagged before files move. A retry after a partial
    failure does not move a row twice and does not append the description
    twice.
    """
    svc = request.app.state.project_service
    try:
        result = await merge_projects(
            projects=svc,
            source=body.source,
            into=body.into,
            ledger=getattr(request.app.state, "finance_ledger", None),
            merchants=getattr(request.app.state, "merchant_resolver", None),
            kanban=getattr(request.app.state, "kanban", None),
            focus=getattr(request.app.state, "focus_service", None),
        )
    except ProjectMergeError as exc:
        status = 404 if exc.reason == "not_found" else 400
        raise HTTPException(
            status_code=status,
            detail={"error": exc.reason, "message": str(exc), "slug": exc.slug},
        ) from exc
    db = getattr(request.app.state, "db", None)
    if db is not None:
        try:
            await merge_project_association_corrections(
                db, source_slug=result["source"], into_slug=result["into"],
            )
        except Exception:  # noqa: BLE001 — merge already completed
            log.warning("project association corrections did not merge", exc_info=True)
    _record_project_activity(
        request,
        action="project_merged",
        summary=(
            f"User merged project '{result['source_title']}' "
            f"into '{result['into_title']}'"
        ),
        details={
            "source": result["source"],
            "into": result["into"],
            "transactions": result["transactions"],
            "line_items": result["line_items"],
            "budgets": result["budgets"],
            "budgets_combined": result["budgets_combined"],
            "budget_conflicts": result["budget_conflicts"],
            "merchants": result["merchants"],
            "mirrors_updated": result["mirrors_updated"],
            "mirrors_failed": result["mirrors_failed"],
            "files_moved": result["files_moved"],
            "tasks_renamed": result["tasks_renamed"],
            "kanban_boards": result["kanban_boards"],
            "focus_sessions": result["focus_sessions"],
        },
        importance="high",
    )
    if result["transactions"] or result["line_items"] or result["budgets"] or result["merchants"]:
        try:
            from agntspace.api.routes.finance import invalidate_finance_summary_cache
            invalidate_finance_summary_cache(request)
        except Exception:  # noqa: BLE001
            log.debug("finance summary cache invalidation failed", exc_info=True)
    return {"ok": True, **result}


@router.put("/{slug}/cluster")
async def assign_project_cluster(
    request: Request, slug: str, body: ProjectClusterRequest,
) -> dict:
    """Move a project into a cluster, or clear it when ``cluster`` is empty."""
    svc = request.app.state.project_service

    def _assign() -> tuple[str, bool]:
        before = svc.get_project(slug)
        if before is None:
            raise FileNotFoundError(f"Project not found: {slug}")
        previous = str(before.metadata.get("cluster") or "")
        stored_slug = svc.set_project_cluster(slug, body.cluster)
        return stored_slug, stored_slug != previous

    try:
        stored, changed = await run_sync_service(_assign)
    except ClusterNotFoundError as exc:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "cluster_not_found",
                "message": (
                    f'No cluster "{exc.slug}". The project was not moved.'
                ),
                "slug": exc.slug,
            },
        ) from exc
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail={"error": "project_not_found", "message": str(exc)},
        ) from exc
    # An unchanged assignment is not a move. Skip the generic row too, or the
    # activity log would say the user moved a project they left where it was.
    if getattr(request.app.state, "activity_logger", None) is not None:
        request.state.activity_recorded = True
    if changed:
        _record_project_activity(
            request,
            action="project_cluster_assigned",
            summary=(
                f"User moved project '{slug}' into cluster '{stored}'"
                if stored
                else f"User removed project '{slug}' from its cluster"
            ),
            details={"project": slug, "cluster": stored},
        )
    return {"slug": slug, "cluster": stored, "status": "assigned"}


@router.get("/{slug}")
async def get_project(request: Request, slug: str) -> dict:
    """Get a project's full detail."""
    svc = request.app.state.project_service
    detail = svc.get_project_detail(slug)
    if not detail:
        raise HTTPException(status_code=404, detail=f"Project not found: {slug}")
    return detail


@router.put("/{slug}")
async def update_project(request: Request, slug: str, body: ProjectUpdateRequest) -> dict:
    """Update a project's fields."""
    svc = request.app.state.project_service
    existing = svc.get_project_detail(slug)
    if not existing:
        raise HTTPException(status_code=404, detail=f"Project not found: {slug}")

    new_parent = body.parent.strip() if body.parent is not None else None
    old_parent = str(existing.get("parent") or "")
    parent_changes = new_parent is not None and new_parent != old_parent
    if parent_changes:
        try:
            svc.validate_parent(slug, new_parent or "")
        except ValueError as exc:
            raise _parent_failure(exc) from exc

    new_client = body.client.strip() if body.client is not None else None
    old_client = str(existing.get("client") or "")
    client_changes = new_client is not None and new_client != old_client
    client_title = ""
    if client_changes and new_client:
        people = getattr(request.app.state, "people", None)
        if people is None:
            raise HTTPException(
                status_code=503,
                detail={"error": "project_client_unavailable",
                        "message": "Contacts are not available, so a client cannot be checked."},
            )
        client_title = await asyncio.to_thread(people.card_title, new_client) or ""
        if not client_title:
            raise HTTPException(
                status_code=400,
                detail={"error": "project_client_missing",
                        "message": f"No card {new_client!r} in Contacts. Choose a card or create one first."},
            )

    association_updates = {
        field: value
        for field, value in (
            ("related_goals", body.related_goals),
            ("assigned_agents", body.assigned_agents),
            ("linked_kbs", body.linked_kbs),
        )
        if value is not None
    }
    try:
        allowed_values = await asyncio.to_thread(
            _project_association_allowed_values, request.app.state,
        )
        association_updates = normalize_project_association_updates(
            association_updates, allowed_values=allowed_values,
        )
    except ProjectAssociationValidationError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_project_association", "field": exc.field,
                    "message": str(exc)},
        ) from exc

    fields_set = any(
        value is not None
        for value in (
            body.title, body.description, body.target_date,
            body.related_goals, body.assigned_agents, body.linked_kbs,
        )
    ) or client_changes
    if fields_set:
        await run_sync_service(svc.update_project,
            slug=slug,
            title=body.title,
            description=body.description,
            target_date=body.target_date,
            related_goals=association_updates.get("related_goals"),
            assigned_agents=association_updates.get("assigned_agents"),
            linked_kbs=association_updates.get("linked_kbs"),
            client=new_client if client_changes else None,
        )
    if parent_changes:
        await run_sync_service(svc.set_parent, slug, new_parent or "")

    # Emit user_override events when linking fields change — so the agent sees
    # the user manually adjusted associations it may have proposed.
    activity = getattr(request.app.state, "activity_logger", None)
    if activity and parent_changes:
        try:
            activity.log(
                category="user",
                action="project_parent_changed",
                summary=(
                    f"User set project '{slug}' parent to "
                    f"'{new_parent or 'none'}'"
                ),
                details={"slug": slug, "parent": new_parent or "", "previous": old_parent},
                importance="medium",
            )
        except Exception:  # noqa: BLE001
            log.debug("project_parent_changed event failed", exc_info=True)
    if activity and client_changes:
        try:
            activity.log(
                category="user",
                action="project_client_changed",
                summary=(
                    f"User set the client of project '{slug}' to '{client_title}'"
                    if new_client else f"User cleared the client of project '{slug}'"
                ),
                details={"slug": slug, "client": new_client or "", "previous": old_client},
                importance="medium",
            )
        except Exception:  # noqa: BLE001
            log.debug("project_client_changed event failed", exc_info=True)
    for field, new_val in (
        ("related_goals", association_updates.get("related_goals")),
        ("assigned_agents", association_updates.get("assigned_agents")),
        ("linked_kbs", association_updates.get("linked_kbs")),
    ):
        if new_val is None:
            continue
        old_val = list(existing.get(field, []) or [])
        added = [x for x in new_val if x not in old_val]
        removed = [x for x in old_val if x not in new_val]
        if not added and not removed:
            continue
        db = getattr(request.app.state, "db", None)
        if db is not None:
            try:
                await record_project_association_corrections(
                    db,
                    project_slug=slug,
                    changes=[
                        *({"field": field, "value": value, "preference": "included"}
                          for value in added),
                        *({"field": field, "value": value, "preference": "excluded"}
                          for value in removed),
                    ],
                )
            except Exception:  # noqa: BLE001 — learning must not undo the edit
                log.debug("project association correction could not be recorded", exc_info=True)
        if activity:
            activity.log(
                category="user_override",
                action="project_associations_changed",
                summary=(
                    f"User changed {field} on project '{slug}': "
                    f"{len(added)} added, {len(removed)} removed"
                ),
                details={
                    "project": slug,
                    "field": field,
                    "added_count": len(added),
                    "removed_count": len(removed),
                },
                importance="medium",
            )
    result = {"slug": slug, "status": "updated"}
    if new_parent is not None:
        result["parent"] = new_parent
    return result


@router.get("/{slug}/tasks")
async def list_project_tasks(request: Request, slug: str) -> list[dict]:
    """List all tasks filed under a project."""
    task_svc = request.app.state.task_service
    return task_svc.list_tasks(project=slug)


@router.patch("/{slug}/status")
async def update_status(request: Request, slug: str, body: StatusRequest) -> dict:
    """Update a project's status."""
    svc = request.app.state.project_service
    try:
        await run_sync_service(svc.update_status, slug, body.status)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    # Active → completed/archived (or back) changes projects_active count.
    invalidate_progress_summary_cache(request)
    return {"slug": slug, "status": body.status}


@router.post("/{slug}/milestones")
async def add_milestone(request: Request, slug: str, body: MilestoneRequest) -> dict:
    """Add a milestone to a project."""
    svc = request.app.state.project_service
    if not svc.get_project(slug):
        raise HTTPException(status_code=404, detail=f"Project not found: {slug}")
    await run_sync_service(svc.add_milestone, slug, body.milestone)
    return {"slug": slug, "status": "milestone_added"}


@router.post("/{slug}/log")
async def add_log_entry(request: Request, slug: str, body: LogRequest) -> dict:
    """Add a log entry to a project."""
    svc = request.app.state.project_service
    if not svc.get_project(slug):
        raise HTTPException(status_code=404, detail=f"Project not found: {slug}")
    await run_sync_service(svc.add_log, slug, body.note)
    return {"slug": slug, "status": "logged"}


@router.post("/{slug}/rename")
async def rename_project(request: Request, slug: str, body: ProjectRenameRequest) -> dict:
    """Rename a project: move its folder, update title, rewrite task refs."""
    svc = request.app.state.project_service
    current = await run_sync_service(svc.get_project, slug)
    old_title = str((current.metadata if current is not None else {}).get("title") or slug)
    try:
        result = await run_sync_service(svc.rename_project, slug, body.title)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    activity = getattr(request.app.state, "activity_logger", None)
    if result["slug"] != slug:
        db = getattr(request.app.state, "db", None)
        if db is not None:
            try:
                await record_title_correction(
                    db, kind="project", old_title=old_title, preferred_title=body.title,
                )
                await rename_project_association_corrections(
                    db, old_slug=slug, new_slug=result["slug"],
                )
            except Exception:  # noqa: BLE001 — learning must not undo a completed rename
                log.debug("project naming correction could not be recorded", exc_info=True)
        if activity:
            activity.log(
                category="user_override",
                action="project_renamed",
                summary=f"User renamed project '{slug}' → '{result['slug']}' ('{body.title}')",
                details={"old_slug": slug, "new_slug": result["slug"], "tasks_updated": result.get("tasks_updated", 0)},
                importance="medium",
            )
    return {"slug": result["slug"], "tasks_updated": result.get("tasks_updated", 0)}


@router.get("/{slug}/output")
async def list_output_files(request: Request, slug: str) -> list[dict]:
    """List files in a project's output/ directory."""
    svc = request.app.state.project_service
    if not svc.get_project(slug):
        raise HTTPException(status_code=404, detail=f"Project not found: {slug}")
    return svc.list_output_files(slug)


@router.get("/{slug}/output/{filename}")
async def download_output_file(request: Request, slug: str, filename: str) -> FileResponse:
    """Download a file from a project's output/ directory."""
    svc = request.app.state.project_service
    if not svc.get_project(slug):
        raise HTTPException(status_code=404, detail=f"Project not found: {slug}")

    out_dir = svc._resolve(f"projects/{slug}/output")  # noqa: SLF001
    file_path = out_dir / filename

    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail=f"File not found: {filename}")

    # Security: ensure the resolved path is inside the output dir
    confine_or_403(file_path, out_dir)

    return FileResponse(
        path=str(file_path),
        filename=filename,
        media_type="application/octet-stream",
    )


class IngestOutputRequest(BaseModel):
    filename: str
    kb: str


@router.post("/{slug}/output/ingest")
async def ingest_output_file(request: Request, slug: str, body: IngestOutputRequest) -> dict:
    """Copy an output file's companion .md into a KB inbox for ingestion."""
    import shutil

    svc = request.app.state.project_service
    if not svc.get_project(slug):
        raise HTTPException(status_code=404, detail=f"Project not found: {slug}")

    out_dir = svc._resolve(f"projects/{slug}/output")  # noqa: SLF001
    # The filename names a file IN this project's output dir — a bare name,
    # not a path. Without this, `../` or an absolute path read (and rewrote
    # the `ingested:` flag on) any file on disk (measured 2026-09-25).
    try:
        safe_name = safe_filename(body.filename)
    except PathEscape as exc:
        raise HTTPException(status_code=400, detail="filename must be a bare name (no path separators)") from exc
    source = out_dir / safe_name

    # Prefer companion .md for ingestion
    if source.suffix != ".md":
        companion = source.with_suffix(source.suffix + ".md")
        if companion.exists():
            source = companion
    if not source.exists():
        raise HTTPException(status_code=404, detail=f"File not found: {body.filename}")

    kb_inbox = svc._resolve(f"knowledge/{body.kb}/inbox")  # noqa: SLF001
    if not kb_inbox.parent.exists():
        raise HTTPException(status_code=404, detail=f"Knowledge base '{body.kb}' does not exist")
    kb_inbox.mkdir(parents=True, exist_ok=True)

    dest = kb_inbox / source.name
    shutil.copy2(str(source), str(dest))

    # Flip ingested flag on the companion (safe_name is already confined)
    companion_path = out_dir / (safe_name + ".md") if not safe_name.endswith(".md") else out_dir / safe_name
    if companion_path.exists():
        try:
            from agntspace.vault.reader import set_frontmatter_field

            text = await asyncio.to_thread(companion_path.read_text, encoding="utf-8")
            text = set_frontmatter_field(text, "ingested", True)
            await asyncio.to_thread(companion_path.write_text, text, encoding="utf-8")
        except Exception:
            pass

    return {"ingested": True, "kb": body.kb, "file": source.name}


@router.delete("/{slug}")
async def delete_project(request: Request, slug: str) -> dict:
    """Delete a project."""
    svc = request.app.state.project_service
    if not svc.get_project(slug):
        raise HTTPException(status_code=404, detail=f"Project not found: {slug}")
    await run_sync_service(svc.delete_project, slug)
    db = getattr(request.app.state, "db", None)
    if db is not None:
        try:
            await delete_project_association_corrections(db, project_slug=slug)
        except Exception:  # noqa: BLE001 — deletion already completed
            log.warning("project association corrections did not delete", exc_info=True)
    # Project removal changes projects_active.
    invalidate_progress_summary_cache(request)
    return {"slug": slug, "status": "deleted"}
