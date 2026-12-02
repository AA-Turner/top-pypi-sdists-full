"""Subagent orchestration API endpoints."""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from agntspace.agent.definitions import build_agent_md, create_agent_definition
from agntspace.infra.sync_offload import run_sync_service

log = logging.getLogger(__name__)

router = APIRouter(prefix="/orchestrator", tags=["orchestrator"])


class DispatchRequest(BaseModel):
    agent_name: str
    task: str
    context: str = ""


class AgentSaveRequest(BaseModel):
    name: str
    role: str
    personality: str = ""
    capabilities: str = ""
    boundaries: str = ""
    skills: list[str] = []
    # None = not sent by the client. On create the roster's `user_bot_defaults`
    # decide the tier; on update the file's current tier is kept.
    access: str | None = None
    status: str = "active"
    # Module memberships (wiki, finance, journal, …) — drives the per-module
    # agent cards. None = leave the file's current value untouched (older UI
    # builds don't send it); [] = explicitly clear.
    modules: list[str] | None = None
    # None preserves the current backend for older clients on PUT; POST uses native.
    execution_backend: Literal["native", "codex", "claude-code"] | None = None


# ── Known issues (from action plan) ──


def _get_known_issues(request: Request) -> dict[str, list[dict]]:
    """Load active issues per agent from the action plan. Returns {agent_key: [issues]}."""
    vault = getattr(request.app.state, "vault", None)
    if not vault:
        return {}
    if hasattr(vault, "paths") and vault.paths:
        plan_path = vault.paths.resolve("system/logs/simulation/action-plan.json")
    else:
        vault_dir = getattr(vault, "_vault_dir", None)
        if not vault_dir:
            return {}
        plan_path = Path(vault_dir) / "system" / "logs" / "simulation" / "action-plan.json"
    if not plan_path.exists():
        return {}
    try:
        items = json.loads(plan_path.read_text(encoding="utf-8"))
    except Exception:
        return {}

    # Only show unresolved items (pending, info, applied, needs_retry)
    active_statuses = {"pending", "info", "applied", "needs_retry"}
    by_agent: dict[str, list[dict]] = {}
    for item in items:
        if item.get("status") not in active_statuses:
            continue
        key = item.get("agent_key", "")
        if not key:
            continue
        by_agent.setdefault(key, []).append({
            "id": item.get("id"),
            "what": item.get("what", item.get("problem", "")),
            "severity": item.get("severity", "warn"),
            "fix_type": item.get("fix_type", ""),
            "status": item.get("status"),
        })
    return by_agent


# ── List / detail ──


def _agent_model_info(request: Request, key: str, model_tier: str) -> dict:
    """Per-agent model view for the roster: what the user assigned (may be
    "" = auto) and what a dispatch would actually resolve to right now, with
    the router's reason code. Fails soft to empty strings when the router
    isn't wired (tests, embedded use) — the UI renders "unknown", never a
    fabricated model name (Rule 16).
    """
    router = getattr(request.app.state, "model_router", None)
    if router is None or not hasattr(router, "explain_for_agent"):
        return {
            "assigned_model": "", "effective_model": "",
            "routed_to": "", "routing_reason": "",
        }
    try:
        info = router.explain_for_agent(key, model_tier)
    except Exception:
        return {
            "assigned_model": "", "effective_model": "",
            "routed_to": "", "routing_reason": "",
        }
    return {
        "assigned_model": info.get("assigned", ""),
        "effective_model": info.get("model", ""),
        "routed_to": info.get("routed_to", ""),
        "routing_reason": info.get("reason", ""),
    }


@router.get("/agents")
async def list_agents(request: Request) -> list[dict]:
    """List all available subagents with known issues from action plan."""
    orchestrator = request.app.state.orchestrator
    agents = orchestrator.list_agents()
    issues_map = _get_known_issues(request)
    for agent in agents:
        agent["known_issues"] = issues_map.get(agent["key"], [])
        agent.update(
            _agent_model_info(request, agent["key"], agent.get("model_tier", "capable"))
        )
    return agents


# ── Agent sync (hybrid upgrade of shipped agent definitions) ────────────
#
# Registered BEFORE GET /agents/{key} so `sync` isn't swallowed as a key.
# All agents are strategy-tier (no meta overwrite) — see AgentSync docstring.

def _build_agent_sync(request: Request):  # noqa: ANN202
    from agntspace.setup.init import _find_defaults_dir as _find_app_defaults
    from agntspace.skills.sync import AgentSync
    settings = request.app.state.settings
    return AgentSync(
        agents_dir=settings.vault_dir / "system" / "agents",
        defaults_dir=_find_app_defaults() / "vault" / "agents",
    )


@router.get("/agents/sync/status")
async def agent_sync_status(request: Request) -> dict:
    """Cheap status read for the sync dashboard."""
    try:
        sync = _build_agent_sync(request)
    except FileNotFoundError:
        return {"shipped_count": 0, "tracked": 0, "pending_count": 0, "pending_paths": []}
    return sync.status()


@router.get("/agents/sync/pending")
async def agent_sync_pending(request: Request) -> list[dict]:
    """List pending agent upgrades with full shipped+vault content for diffing."""
    try:
        sync = _build_agent_sync(request)
    except FileNotFoundError:
        return []
    return [
        {
            "path": p.path,
            "shipped_hash": p.shipped_hash,
            "accepted_hash": p.accepted_hash,
            "vault_hash": p.vault_hash,
            "shipped_content": p.shipped_content,
            "vault_content": p.vault_content,
            "classification": p.classification,
            "vault_edited": p.vault_edited,
        }
        for p in sync.list_pending()
    ]


@router.post("/agents/sync/run")
async def agent_sync_run(request: Request) -> dict:
    """Force an immediate sync pass (normally runs at boot)."""
    try:
        sync = _build_agent_sync(request)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    report = sync.sync_on_boot()
    # Reload orchestrator's agent catalog so changes take effect without restart.
    try:
        request.app.state.orchestrator.load_agents()
    except Exception:
        pass
    return {
        "summary": report.summary(),
        "created": report.created,
        "overwritten_meta": report.overwritten_meta,
        "upgraded_clean": report.upgraded_clean,
        "skipped_user_edit": report.skipped_user_edit,
        "pending": report.pending,
    }


class AgentSyncDecisionRequest(BaseModel):
    path: str


@router.post("/agents/sync/accept")
async def agent_sync_accept(request: Request, body: AgentSyncDecisionRequest) -> dict:
    """User accepts the shipped version for a single pending path."""
    try:
        sync = _build_agent_sync(request)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    ok = sync.accept_upgrade(body.path)
    if not ok:
        raise HTTPException(status_code=404, detail=f"No pending upgrade for {body.path}")
    try:
        request.app.state.orchestrator.load_agents()
    except Exception:
        pass
    return {"status": "accepted", "path": body.path}


@router.post("/agents/sync/keep-mine")
async def agent_sync_keep_mine(request: Request, body: AgentSyncDecisionRequest) -> dict:
    """User chooses to keep their vault edit; manifest is pinned to it."""
    try:
        sync = _build_agent_sync(request)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    ok = sync.keep_mine(body.path)
    if not ok:
        raise HTTPException(status_code=404, detail=f"No pending upgrade for {body.path}")
    return {"status": "kept", "path": body.path}


@router.get("/agents/{key}")
async def get_agent(request: Request, key: str) -> dict:
    """Get a single subagent's details with known issues."""
    orchestrator = request.app.state.orchestrator
    agents = orchestrator.agents
    agent_def = agents.get(key)
    if not agent_def:
        raise HTTPException(status_code=404, detail=f"Subagent not found: {key}")
    issues_map = _get_known_issues(request)
    return {
        "key": key,
        "name": agent_def.name,
        "role": agent_def.role,
        "personality": agent_def.personality,
        "capabilities": agent_def.capabilities,
        "boundaries": agent_def.boundaries,
        "skills": agent_def.skills,
        "access": agent_def.access,
        "status": agent_def.status,
        "allowed_tools": agent_def.allowed_tools,
        "effective_tools": sorted(orchestrator.get_allowed_tools(key)),
        "known_issues": issues_map.get(key, []),
        "modules": agent_def.modules,
        "model_tier": agent_def.model_tier,
        "origin": agent_def.origin,
        "roster_group": agent_def.roster_group,
        "execution_backend": agent_def.execution_backend,
        **_agent_model_info(request, key, agent_def.model_tier),
    }


# ── Create / update / delete ──


async def _sync_agent_routines(request: Request) -> None:
    """Frontmatter ``routines:`` → cron jobs after any agent write (A3)."""
    cron = getattr(request.app.state, "cron", None)
    if cron is None:
        return
    try:
        from agntspace.automation.routines import sync_agent_routines

        await sync_agent_routines(request.app.state.orchestrator, cron)
    except Exception:
        log.debug("routine frontmatter sync after agent write failed", exc_info=True)


@router.put("/agents/{key}")
async def save_agent(request: Request, key: str, body: AgentSaveRequest) -> dict:
    """Update an existing subagent definition (writes back to vault .md file).

    Merge-preserving: frontmatter keys the editor form does NOT manage
    (model_tier, type, team, workflows, allowed_tools, modules, …) are read
    from the existing file and carried through — a UI save must never
    silently strip fields the form doesn't render.
    """
    writer = request.app.state.vault_writer
    orchestrator = request.app.state.orchestrator

    existing_meta: dict = {}
    try:
        doc = request.app.state.vault.read(f"system/agents/{key}.md")
        if isinstance(doc.metadata, dict):
            existing_meta = doc.metadata
    except Exception:
        existing_meta = {}

    content = _build_agent_md(body, existing_meta=existing_meta)
    # The route's contract-middleware classification is `delegate_task`;
    # without naming it here the VaultWriter runtime guard raises inside
    # the http-* scope (case 3) and the save 500s on every real request.
    await writer.awrite(f"system/agents/{key}.md", content, contract_action="delegate_task")
    orchestrator.load_agents()
    await _sync_agent_routines(request)
    return {"status": "updated", "key": key}


@router.post("/agents")
async def create_agent(request: Request, body: AgentSaveRequest) -> dict:
    """Create a new agent (subagent definition) from Name + Job + how it works.

    Shares `create_agent_definition` with the `create_agent` agent tool and
    the CLI, so the key derivation, the duplicate check, the roster defaults
    and the ``origin: user`` stamp cannot drift between surfaces (Rule 8/25).
    """
    result = await create_agent_definition(
        orchestrator=request.app.state.orchestrator,
        writer=request.app.state.vault_writer,
        name=body.name,
        role=body.role,
        personality=body.personality,
        capabilities=body.capabilities,
        boundaries=body.boundaries,
        skills=body.skills,
        access=body.access or "",
        status=body.status,
        modules=body.modules,
        execution_backend=body.execution_backend or "native",
        contract_action="delegate_task",
    )
    if not result.get("ok"):
        reason = result.get("reason", "")
        status = {"invalid_name": 400, "invalid_job": 400, "duplicate": 409}.get(reason, 503)
        raise HTTPException(status_code=status, detail={"reason": reason, "message": result.get("message", "")})
    return {"status": "created", **result}


@router.delete("/agents/{key}")
async def delete_agent(request: Request, key: str) -> dict:
    """Delete a subagent definition."""
    orchestrator = request.app.state.orchestrator
    if key not in orchestrator.agents:
        raise HTTPException(status_code=404, detail=f"Subagent not found: {key}")

    vault = request.app.state.vault
    if hasattr(vault, "paths") and vault.paths:
        agent_path = vault.paths.resolve(f"system/agents/{key}.md")
    else:
        agent_path = vault._vault_dir / "system" / "agents" / f"{key}.md"  # noqa: SLF001
    if agent_path.is_file():
        agent_path.unlink()
    orchestrator.load_agents()
    await _sync_agent_routines(request)
    return {"status": "deleted", "key": key}


# ── Dispatch / reload ──


@router.post("/dispatch")
async def dispatch_task(request: Request, body: DispatchRequest) -> dict:
    """Dispatch a task to a specific subagent."""
    orchestrator = request.app.state.orchestrator
    try:
        result = await orchestrator.dispatch(
            agent_name=body.agent_name,
            task=body.task,
            context=body.context,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "agent_name": result.agent_name,
        "content": result.content,
        "input_tokens": result.input_tokens,
        "output_tokens": result.output_tokens,
    }


@router.post("/reload")
async def reload_agents(request: Request) -> dict:
    """Reload subagent definitions from vault."""
    orchestrator = request.app.state.orchestrator
    agents = orchestrator.load_agents()
    return {"reloaded": len(agents), "agents": list(agents.keys())}


# ── Available skills (for the editor's skill picker) ──


@router.get("/available-skills")
async def list_available_skills(request: Request) -> list[dict]:
    """List all skills that can be assigned to subagents."""
    skills = request.app.state.skills
    return [
        {
            "name": s.name,
            "title": s.title,
            "description": s.description,
            "category": s.category,
            "triggers": s.triggers,
        }
        for s in skills.skills.values()
        if s.status == "active"
    ]


# ── Visualization data ──


@router.get("/stats")
async def get_agent_stats(request: Request) -> list[dict]:
    """Per-agent dispatch statistics for visualization."""
    orchestrator = request.app.state.orchestrator
    return await orchestrator.get_agent_stats()


@router.get("/dispatch-log")
async def get_dispatch_log(
    request: Request, limit: int = 50, agent: str | None = None,
) -> dict:
    """Recent dispatch history.

    Rule 20 shape: ``{items, total, has_more}``. ``items`` is the post-
    LIMIT slice; ``total`` is the true count for the same filter; UI
    consumers MUST source counts from ``total``.
    """
    orchestrator = request.app.state.orchestrator
    items = await orchestrator.get_dispatch_log(limit=limit, agent_key=agent)
    total = await orchestrator.count_dispatch_log(agent_key=agent)
    return {
        "items": items,
        "total": total,
        "has_more": len(items) < total,
    }


@router.get("/active")
async def get_active_dispatches(request: Request) -> dict:
    """Currently running dispatches."""
    orchestrator = request.app.state.orchestrator
    return orchestrator.get_active_dispatches()


# ── Helpers ──


def _build_agent_md(body: AgentSaveRequest, existing_meta: dict | None = None) -> str:
    """Render an agent definition from an editor request — thin wrapper over
    `agent.definitions.build_agent_md` (the create path, the tool and the CLI
    render through the same function). `existing_meta` (on PUT) carries every
    key the form does not manage; a missing `access` keeps the file's tier.
    """
    return build_agent_md(
        name=body.name,
        role=body.role,
        status=body.status,
        access=body.access or (existing_meta or {}).get("access") or "read-only",
        skills=body.skills,
        personality=body.personality,
        capabilities=body.capabilities,
        boundaries=body.boundaries,
        modules=body.modules,
        execution_backend=(
            body.execution_backend
            or (existing_meta or {}).get("execution_backend")
            or "native"
        ),
        existing_meta=existing_meta,
    )


# ── Workflow execution (supervisor-driven) ──


class WorkflowRunRequest(BaseModel):
    context: str = ""


# Match ``goal:<slug>`` or ``goal=<slug>`` in the workflow context so a
# workflow run invoked against a specific goal can feed per-goal
# bookkeeping + Bayesian trust on completion. Slug format matches the
# one used by CoachService.create_goal (lowercase, alnum + hyphen).
_GOAL_IN_CONTEXT_RE = re.compile(r"\bgoal\s*[:=]\s*([a-z0-9][a-z0-9-]{0,80})\b", re.IGNORECASE)


def _extract_goal_slug(context: str) -> str:
    """Return the goal slug referenced in the workflow context, or empty string."""
    if not context:
        return ""
    m = _GOAL_IN_CONTEXT_RE.search(context)
    return m.group(1).lower() if m else ""


def _latest_dispatch_outcome(execution) -> dict:
    """Walk step_results newest-first and return the first parseable
    ``dispatch-outcome`` block. Empty dict when none present — the caller
    falls open to "no Bayesian signal this run", which is fine: a workflow
    that didn't produce a structured outcome shouldn't move the posterior.
    """
    from agntspace.coach.dispatch_outcome import parse_dispatch_outcome
    for r in reversed(execution.step_results):
        parsed = parse_dispatch_outcome(r.content or "")
        if parsed:
            return parsed
    return {}


@router.post("/workflow/{workflow_id}")
async def run_workflow(request: Request, workflow_id: str, body: WorkflowRunRequest | None = None) -> dict:
    """Execute a workflow through the supervisor.

    The supervisor adaptively decides step order, feedback loops, parallelism,
    and skips based on results from each step.

    **Per-goal Bayesian feed (2026-04-19)**: when ``context`` references a
    specific goal via ``goal:<slug>`` and any step produced a structured
    ``dispatch-outcome`` block (see ``goal-pursue`` skill), this endpoint
    records a pursuit attempt on the goal and feeds the outcome into the
    per-goal Bayesian trust posterior — same semantics as the
    heartbeat-driven ``_wq_pursue_goal`` path, so whether pursuit is
    driven implicitly (heartbeat) or explicitly (this workflow) both
    accumulate evidence on the same posterior.
    """
    supervisor = getattr(request.app.state, "supervisor", None)
    if not supervisor:
        raise HTTPException(status_code=503, detail="Workflow supervisor not initialized")

    # Resolve workflow definition from UI-registered workflows
    workflow_defs = getattr(request.app.state, "workflow_defs", {})
    workflow = workflow_defs.get(workflow_id)
    if not workflow:
        # Phase 2 of main-agent-orchestrator rule (2026-04-28): the user
        # asked for a workflow that doesn't exist. Surface it as a
        # capability miss + decision row before raising the 404 so the
        # gap shows up in /decisions and the activity feed.
        from agntspace.activity.capability_miss import record_capability_miss
        try:
            await record_capability_miss(
                getattr(request.app.state, "activity_logger", None),
                getattr(request.app.state, "decisions", None),
                kind="workflow",
                target=workflow_id,
                available=list(workflow_defs.keys()),
                requested_by="run_workflow_route",
                fallback_action="returned 404 to caller — no fallback",
            )
        except Exception:  # noqa: BLE001 — observability must never break the request
            pass
        raise HTTPException(status_code=404, detail=f"Unknown workflow: {workflow_id}")

    context = body.context if body else ""
    goal_slug = _extract_goal_slug(context)

    execution = await supervisor.execute(workflow, context=context)

    # Post-execution: feed structured outcome to per-goal Bayesian trust.
    # Fail-open — a broken feed must not corrupt the HTTP response.
    bayesian_feed: dict = {"attempted": False}
    if goal_slug:
        parsed = _latest_dispatch_outcome(execution)
        if parsed.get("outcome"):
            outcome = parsed["outcome"]
            coach = getattr(request.app.state, "coach", None)
            trust_svc = getattr(request.app.state, "trust_service", None)
            bayesian_feed = {
                "attempted": True,
                "goal_slug": goal_slug,
                "outcome": outcome,
                "pursuit_recorded": False,
                "trust_signal_sent": False,
            }
            if coach is not None:
                # record_pursuit_attempt writes to goals/<slug>.md with
                # contract_action="create_task". The workflow HTTP route
                # only pre-authorized "delegate_task" (that's what the
                # user triggered), so the bookkeeping write gets blocked
                # by the VaultWriter runtime guard. Mark "create_task"
                # authorized in THIS correlation scope — this is internal
                # bookkeeping on a resource the user already owns, not a
                # privilege escalation. Live-verified as the blocking
                # cause of an aborted Bayesian feed on 2026-04-19 (run 6).
                from agntspace.activity.decisions import (
                    mark_actions_authorized,
                )
                mark_actions_authorized(["create_task"])
                try:
                    coach.record_pursuit_attempt(
                        goal_slug,
                        succeeded=(outcome == "keep"),
                        cost=0.0,  # Cost lives in cost_tracker already
                        outcome=outcome,
                        hypothesis=parsed.get("hypothesis", ""),
                        action=parsed.get("action", ""),
                        observation=parsed.get("observation", ""),
                        metric_delta=parsed.get("metric_delta", ""),
                        reason=parsed.get("reason", ""),
                    )
                    bayesian_feed["pursuit_recorded"] = True
                except FileNotFoundError:
                    # Goal referenced in context doesn't exist — not an error,
                    # workflow may be targeting an ad-hoc question.
                    bayesian_feed["pursuit_recorded"] = False
                except Exception as exc:  # pragma: no cover
                    bayesian_feed["pursuit_error"] = str(exc)[:200]
            if trust_svc is not None and coach is not None and bayesian_feed["pursuit_recorded"]:
                rating = {
                    "keep": "good",
                    "discard": "needs_improvement",
                    "crash": "redo",
                }.get(outcome)
                if rating:
                    try:
                        g_status = coach.get_pursuit_status(goal_slug)
                        goal_domain = g_status.get("domain") or "general"
                        await run_sync_service(trust_svc.record_feedback, 
                            goal_domain, rating, goal_key=goal_slug,
                        )
                        bayesian_feed["trust_signal_sent"] = True
                        bayesian_feed["trust_domain"] = goal_domain
                        bayesian_feed["trust_rating"] = rating
                    except Exception as exc:  # pragma: no cover
                        bayesian_feed["trust_error"] = str(exc)[:200]

    return {
        "workflow_id": execution.workflow_id,
        "status": execution.status,
        "total_iterations": execution.total_iterations,
        "steps_executed": len(execution.step_results),
        "results": [
            {
                "step_id": r.step_id,
                "agent": r.agent_key,
                "content": r.content[:500],
                "tokens": r.input_tokens + r.output_tokens,
                "duration_ms": r.duration_ms,
                "iteration": r.iteration,
            }
            for r in execution.step_results
        ],
        "supervisor_log": execution.supervisor_log,
        "bayesian_feed": bayesian_feed,
    }


def _catalog(request: Request):
    catalog = getattr(request.app.state, "workflow_catalog", None)
    if catalog is None:
        raise HTTPException(status_code=503, detail="Workflow catalog not initialized")
    return catalog


@router.get("/workflows")
async def list_workflows(request: Request) -> dict:
    """Every workflow the catalog loaded — shipped and user-authored — in the
    FULL shape (steps with description / skills / tools / critique / model,
    origin, and per-workflow warnings such as a step naming an agent that is
    not installed). Rule-20 shape; bounded by the files on disk."""
    return _catalog(request).list_public()


class WorkflowCreate(BaseModel):
    id: str = Field(..., description="Lowercase letters, digits, hyphens; must not shadow a shipped workflow")
    name: str
    description: str = ""
    icon: str = ""
    supervisor: str = Field(..., description="Agent key of the supervisor that runs it")
    steps: list[dict] = Field(..., description="[{id, agent_key, label, description?, skills?, tools?, critique?, model?}]")


@router.post("/workflows")
async def create_workflow(request: Request, body: WorkflowCreate) -> dict:
    """Author a team workflow (bots B4): validated against the catalog's
    schema (every error at once), written to the vault at
    agntspace/system/workflows/<id>.yaml, and loaded immediately. A shipped
    id cannot be shadowed. The file is the user's — editable by hand too."""
    from agntspace.agent.workflow_catalog import workflow_to_yaml

    catalog = _catalog(request)
    doc = body.model_dump()
    errors = catalog.validate_user_doc(doc)
    if errors:
        raise HTTPException(status_code=422, detail={"error": "invalid_workflow", "errors": errors})
    path = catalog.user_path(doc["id"])
    if path is None:
        raise HTTPException(status_code=503, detail={"error": "no_vault", "message": "No vault to write the workflow into."})
    # Refuse an id that already belongs to a USER workflow rather than
    # overwriting its file (a shipped-id collision was already 422'd by
    # validate_user_doc above). The file's existence IS the overwrite
    # condition, independent of load state; the name is a nicety for the card.
    if path.exists():
        prior = catalog.get(doc["id"])
        raise HTTPException(
            status_code=409,
            detail={
                "reason": "workflow_exists",
                "id": doc["id"],
                "name": prior.name if prior is not None else doc["id"],
            },
        )
    writer = getattr(request.app.state, "writer", None)
    rel = f"system/workflows/{doc['id']}.yaml"
    if writer is not None:
        await writer.awrite(rel, workflow_to_yaml(doc), contract_action="write_vault")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(workflow_to_yaml(doc), encoding="utf-8")
    catalog.load()
    wf = catalog.get(doc["id"])
    if wf is None:
        raise HTTPException(status_code=500, detail={"error": "not_loaded", "message": "The file was written but did not load; see the server log."})
    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(category="user", action="workflow_created", summary=f"User authored workflow {wf.id} ({len(wf.steps)} steps, supervisor {wf.supervisor})",
                         details={"workflow": wf.id, "supervisor": wf.supervisor, "steps": [s.id for s in wf.steps]}, importance="medium")
        except Exception:  # noqa: BLE001
            log.debug("workflow_created event failed", exc_info=True)
    return {"ok": True, "workflow": catalog.public(wf)}


@router.delete("/workflows/{workflow_id}")
async def delete_workflow(request: Request, workflow_id: str) -> dict:
    """Remove a USER workflow (its file moves to the vault trash — never unlinked). Shipped ones are not deletable."""
    catalog = _catalog(request)
    wf = catalog.get(workflow_id)
    if wf is None:
        raise HTTPException(status_code=404, detail={"error": "unknown_workflow", "message": f"No workflow {workflow_id!r}."})
    if wf.origin != "user":
        raise HTTPException(status_code=409, detail={"error": "shipped_workflow", "message": "Shipped workflows are not deletable; author your own with another id."})
    path = catalog.user_path(workflow_id)
    if path is not None and path.exists():
        from agntspace.vault.file_ops import trash_managed_path

        root = Path(getattr(request.app.state.settings, "root_dir", path.parents[3]))
        # a move into agntspace/.trash with a manifest — restorable, never unlink;
        # confined to the ONE subtree this route owns
        trash_managed_path(root, path.relative_to(root).as_posix(), within="agntspace/system/workflows")
    catalog.load()
    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(category="user", action="workflow_deleted", summary=f"User removed workflow {workflow_id}", details={"workflow": workflow_id}, importance="medium")
        except Exception:  # noqa: BLE001
            log.debug("workflow_deleted event failed", exc_info=True)
    return {"ok": True, "deleted": workflow_id}
