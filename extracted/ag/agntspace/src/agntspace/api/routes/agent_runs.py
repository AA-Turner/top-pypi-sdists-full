"""Agent runs API — observability for coding agents running on the platform.

Coding agents (and the runners that host them) POST typed events to
``/events``; the dashboard at ``/agent-runs`` and the ``agntspace runs`` CLI
read the rest. Zero LLM involvement on every path.

Errors carry a stable ``code`` in ``detail`` (``unknown_run``,
``invalid_status``, ``batch_too_large`` …) so a reporting agent can tell a
payload it must fix from a server it should retry.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, SecretStr

from agntspace.agent_runs.github_app import AppError
from agntspace.agent_runs.model import RUN_STATUSES, EventError
from agntspace.agent_runs.service import RunNotFoundError

log = logging.getLogger(__name__)

router = APIRouter(prefix="/agent-runs", tags=["agent-runs"])


class EventBatch(BaseModel):
    events: list[Any]


class CiRunTarget(BaseModel):
    repo: str


class CiSettings(BaseModel):
    repos: list[str]
    wsl_distro: str = "auto"
    disabled: dict[str, list[str]] | None = None


class AppConnection(BaseModel):
    app_id: str
    installations: list[str]
    private_key: SecretStr = SecretStr("")


def _svc(request: Request):  # noqa: ANN202
    svc = getattr(request.app.state, "agent_run_service", None)
    if svc is None:
        raise HTTPException(
            status_code=503,
            detail={"code": "service_unavailable", "message": "Agent runs service is not available"},
        )
    return svc


def _not_found(run_id: str) -> HTTPException:
    return HTTPException(status_code=404, detail={"code": "unknown_run", "message": f"No agent run {run_id!r}"})


@router.post("/events")  # ui-exempt:observability — coding agents and their runners report telemetry here, not people
async def ingest_events(request: Request, body: EventBatch) -> dict:
    """Apply a batch of run/step/log/heartbeat events atomically."""
    try:
        result = await _svc(request).ingest(body.events)
        source = getattr(request.app.state, "ci_source", None)
        if getattr(source, "learning", None):
            for event, row in zip(body.events, result["results"], strict=False):
                if event.get("type") == "run.started" and event.get("repo") and event.get("agent") != "local-check":
                    try:
                        advice = await source.brief(str(event["repo"]), str(event.get("title", "")))
                        if advice:
                            row["guidance"] = advice
                    except Exception:
                        log.warning("Learning brief unavailable for a started run", exc_info=True)
        return result
    except EventError as exc:
        status = 404 if exc.code == "unknown_run" else 422
        raise HTTPException(status_code=status, detail={"code": exc.code, "message": str(exc)}) from exc


@router.get("/overview")
async def overview(request: Request, recent_limit: int = 20) -> dict:
    """Workers, active runs (with steps + log tail) and recent history."""
    return await _svc(request).overview(recent_limit=max(1, min(recent_limit, 100)))


@router.get("/workers")
async def list_workers(request: Request) -> dict:
    return {"items": await _svc(request).list_workers()}


@router.get("")
async def list_runs(
    request: Request, status: str | None = None, active: bool | None = None, limit: int = 20, offset: int = 0,
) -> dict:
    """Runs newest first — ``{items, total, has_more}``."""
    if status is not None and status not in RUN_STATUSES:
        raise HTTPException(
            status_code=422,
            detail={"code": "invalid_status", "message": f"status must be one of {', '.join(RUN_STATUSES)}"},
        )
    return await _svc(request).list_runs(status=status, active=active, limit=limit, offset=offset)


@router.get("/ci")
async def ci_state(request: Request) -> dict:
    """GitHub Actions runs and jobs per repository, plus this PC's runner slots."""
    src = getattr(request.app.state, "ci_source", None)
    if src is None:
        raise HTTPException(
            status_code=503,
            detail={"code": "service_unavailable", "message": "The GitHub Actions source runs only in the web process"},
        )
    snap = src.snapshot()
    # A runner read that failed explains itself (Rule 26): why, and what to do.
    from agntspace.automation.remediation import annotate_remediation

    catalog = getattr(request.app.state, "remediation_catalog", None)
    annotate_remediation(
        snap.get("local_unread") or [],
        catalog,
        signal_keys=("reason",),
        error_keys=("error",),
    )
    control = getattr(request.app.state, "ci_control", None)
    snap["paused"] = await control.paused() if control is not None else []
    # So does a GitHub read that failed (2026-12-05): the page showed only the raw
    # message, once per read, with nothing the user could do. Copies, because the
    # snapshot's repository states are the poller's own and keep no explanation.
    repos = []
    for st in snap.get("repos") or []:
        errors = {
            part: {**e, "reason": f"ci_github:{e.get('code') or 'github_error'}"}
            for part, e in (st.get("errors") or {}).items()
        }
        annotate_remediation(list(errors.values()), catalog, signal_keys=("reason",), error_keys=("message",))
        repos.append({**st, "errors": errors})
    snap["repos"] = repos
    return snap


@router.get("/ci/jobs/{job}/code")
async def ci_job_code(request: Request, job: str, repo: str = "") -> dict:
    """What one running job executes now: its step, that step's code, and its runner's log where it can be read.

    ``job`` is GitHub's job id, or the name of the runner it is on.
    """
    src = getattr(request.app.state, "ci_source", None)
    if src is None:
        raise HTTPException(
            status_code=503,
            detail={"code": "service_unavailable", "message": "The GitHub Actions source runs only in the web process"},
        )
    hits = src.running_jobs(job, repo)
    if not hits:
        raise HTTPException(status_code=404, detail={"code": "job_not_running", "message": "No running job has this id or runner"})
    if len(hits) > 1:
        raise HTTPException(
            status_code=409,
            detail={"code": "job_ambiguous", "message": "More than one running job matches; use the job id",
                    "job_ids": [h[2]["id"] for h in hits]},
        )
    out = await src.running_code(*hits[0])
    # A part that could not be read explains itself (Rule 26). The other reasons are plain facts the page words.
    from agntspace.automation.remediation import annotate_remediation

    failed = [m for m in (out["code_missing"], out["log_missing"]) if m and ":" in m["reason"]]
    annotate_remediation(
        failed, getattr(request.app.state, "remediation_catalog", None), signal_keys=("reason",), error_keys=("message",),
    )
    return out


@router.get("/ci/kpi-history")
async def ci_kpi_history(request: Request, repo: str = "", days: int = 90) -> dict:
    """The CI KPIs kept per local day: ``{repos: [{repo, items, total, has_more, window}]}``."""
    from agntspace.agent_runs.ci_store import MAX_HISTORY_DAYS, kpi_history

    store = getattr(request.app.state, "ci_store", None)
    if store is None:
        raise HTTPException(
            status_code=503,
            detail={"code": "service_unavailable", "message": "The KPI history is kept by the web process only"},
        )
    if days < 1 or days > MAX_HISTORY_DAYS:
        raise HTTPException(
            status_code=422,
            detail={"code": "invalid_days", "message": f"days must be between 1 and {MAX_HISTORY_DAYS}"},
        )
    return await kpi_history(store, getattr(request.app.state, "ci_source", None), repo=repo.strip(), days=days)


def _lessons_source(request: Request) -> Any:
    src = getattr(request.app.state, "ci_source", None)
    if src is None:
        raise HTTPException(
            status_code=503,
            detail={"code": "service_unavailable", "message": "Lessons are read by the web process only"},
        )
    return src


@router.get("/ci/lessons/match")
async def ci_lesson_match(request: Request, repo: str, error: str) -> dict:
    """The one lesson of a repository that names this failure text, with its prevention rule.

    Asked at the moment a check fails (``agntspace runs check --show-lesson``, a git hook), so the
    lesson reaches the agent or person when it applies and costs nothing when it does not.
    """
    return await _lessons_source(request).serve_lesson_match(repo, error[:2000])


@router.get("/ci/lessons/live")
async def ci_lessons_live(request: Request, repo: str, limit: int = 0, max_chars: int = 0) -> dict:  # arch:bounded-by-domain — the block has its own fixed budget and reports what it left out (live_classes, left_out, without_rule)
    """The lesson classes that keep coming back now, one prevention rule each, within a fixed size."""
    from agntspace.agent_runs.repeats import LIVE_CHARS_MAX, LIVE_LESSONS_MAX

    if limit < 0 or limit > 50 or max_chars < 0 or max_chars > 20_000:
        raise HTTPException(
            status_code=422,
            detail={"code": "invalid_budget", "message": "limit must be 0 to 50 and max_chars 0 to 20000 (0 = the default)"},
        )
    return await _lessons_source(request).serve_lessons_live(repo, limit=limit or LIVE_LESSONS_MAX, max_chars=max_chars or LIVE_CHARS_MAX)


@router.get("/ci/lessons/served")
async def ci_lessons_served(request: Request, repo: str, days: int = 30) -> dict:
    """How often lessons were served (at a failure, in the live list), and whether a served lesson's
    class was recorded again afterwards: ``{asked, matched, items, total, has_more}``."""
    if days < 1 or days > 3660:
        raise HTTPException(
            status_code=422,
            detail={"code": "invalid_days", "message": "days must be between 1 and 3660"},
        )
    return await _lessons_source(request).lessons_served(repo, days)


class LessonReview(BaseModel):
    repo: str
    case: str
    revision: str
    version: int = Field(ge=0)
    category: str = ""
    cause: str = ""
    rule: str = ""
    trigger: str = ""
    required: str = ""
    retire: bool = False
    profile: str = "paths"
    ci_job: str = ""
    ci_step: str = ""
    avoid: str = ""
    maintenance: int = Field(default=0, ge=0, le=100000)
    merge_into: str = ""
    merge_version: int = 0


class LessonCheck(BaseModel):
    adoption: str = ""
    seconds: float = Field(default=0, ge=0, le=3600)
    agent: str = ""
    session: str = ""
    terms: list[str] = Field(default_factory=list, max_length=256)
    candidate: LessonReview | None = None
    tree: str = ""
    receipt: str = ""
    results: dict[str, str] = Field(default_factory=dict)
    preview: bool = False
    repo: str
    task: str = ""
    paths: list[str] | None = Field(default=None, max_length=10000)


def _learning_source(request: Request, repo: str) -> tuple[Any, str]:
    src = _lessons_source(request)
    name = next((r for r in src.configured_repos() if r.lower() == repo.lower()), None)
    if not name or not src.learning or not src.enabled(name, "lessons"):
        raise HTTPException(409, detail={"code": "learning_off", "message":
            "Enable monitoring and Draft lessons for this repository in Settings > Integrations > GitHub."})
    return src, name


class RegistryEdit(BaseModel):
    repo: str
    uid: str = ""
    version: int = Field(default=0, ge=0)
    title: str = Field(min_length=1, max_length=1000)
    instruction: str = Field(min_length=1, max_length=30000)


@router.get("/ci/learning/lessons")
async def learning_lessons(request: Request, repo: str, query: str = "", offset: int = 0, uid: str = "") -> dict:
    import asyncio

    src, name = _learning_source(request, repo)
    if offset < 0:
        raise HTTPException(422, detail="Invalid offset")
    try:
        result = await asyncio.to_thread(src.learning.registry.browse, name, query, offset, uid)
        result["sync_error"] = bool(src.repos.get(name, {}).get("registry_error"))
        return result
    except ValueError as exc:
        raise HTTPException(404, detail=str(exc)) from exc


@router.get("/ci/learning/lessons/publication")
async def preview_lesson_publication(request: Request, repo: str) -> dict:
    import asyncio

    import httpx

    from agntspace.agent_runs.ci_source import GitHubError
    from agntspace.agent_runs.lesson_publication import prepare

    src, name = _learning_source(request, repo)
    state = src.repos.get(name, {})
    stats = state.get("lessons") or {}
    if (not stats or state.get("registry_error") or "lessons" in state.get("errors", {})
            or stats.get("skipped_files") or stats.get("entries_capped")):
        raise HTTPException(409, detail="Wait for a complete GitHub lesson import before reviewing.")
    try:
        plan = await prepare(src.learning.registry, name, src._fetch)
        return await asyncio.to_thread(plan.review)
    except (ValueError, GitHubError) as exc:
        raise HTTPException(409, detail=str(exc)) from exc
    except (KeyError, TypeError, httpx.HTTPError) as exc:
        raise HTTPException(502, detail="Could not verify the GitHub mirror. Retry the preview.") from exc


@router.put("/ci/learning/lessons")
async def edit_learning_lesson(request: Request, body: RegistryEdit) -> dict:
    import asyncio

    src, name = _learning_source(request, body.repo)
    try:
        row = await asyncio.to_thread(src.learning.registry.edit, name, body.uid, body.version,
                                      body.title, body.instruction)
        return {"id": row["id"], "version": row["version"]}
    except ValueError as exc:
        raise HTTPException(409, detail={"code": "lesson_conflict", "message": str(exc)}) from exc


@router.get("/ci/learning")
async def learning_dashboard(request: Request, repo: str, compare: bool = False, remedy: str = "") -> dict:
    src, name = _learning_source(request, repo)
    if remedy:
        import asyncio
        import re

        from agntspace.agent_runs import learning_remedy, learning_replay

        lesson = (await asyncio.to_thread(src.learning.read, name)).get(remedy)
        if not lesson or lesson["state"] in {"retired", "reopened"} or not src.enabled(name, "investigate"):
            raise HTTPException(409, detail="Choose an active reviewed rule with inspection enabled.")
        evidence = lesson["evidence"]
        replay = learning_replay.backtest(src.learning.samples.get(name, []), remedy, evidence, lesson, fixtures=True)
        bundle = learning_remedy.generate(remedy, lesson, replay)
        latest = src.learning.pending.get(name, {}).get(remedy) or evidence
        head, recovery = latest.get("head"), latest.get("recovery_head")
        if head and recovery and recovery != head and all(re.fullmatch("[0-9a-f]{40}", s) for s in (head, recovery)):
            try:
                data = await src._fetch(f"repos/{name}/compare/{head}...{recovery}")
                bundle["recovery_patch"] = learning_remedy.recovery_patch(data, latest.get("files", []))
            except Exception:
                bundle["warning"] = "Could not read the recovery comparison."
        return bundle
    sources = tuple(r for r in src.configured_repos() if src.enabled(r, "lessons")
                    and src.enabled(r, "investigate")) if compare and src.enabled(name, "investigate") else ()
    result = await src.learning.dashboard(name, sources)
    lessons = src.repos.get(name, {}).get("lessons") or {}
    result["unparsed"] = bool(lessons.get("files") and not lessons.get("entries"))
    result["inspecting"] = src.enabled(name, "investigate")
    return result


@router.put("/ci/learning")
async def review_lesson(request: Request, body: LessonReview) -> dict:
    src, name = _learning_source(request, body.repo)
    try:
        saved = await src.learning.review(name, body.case, body.revision, body.version, body.model_dump(), body.retire)
    except ValueError as exc:
        raise HTTPException(422, detail={"code": "lesson_review", "message": str(exc)}) from exc
    src.wake()
    return saved


@router.post("/ci/learning/check")
async def check_lesson(request: Request, body: LessonCheck) -> dict:
    src, name = _learning_source(request, body.repo)
    if body.agent:
        try:
            return await src.learning.offer(name, body.agent, body.session, body.terms)
        except ValueError as exc:
            raise HTTPException(422, detail=str(exc)) from exc
    if body.candidate:
        from agntspace.agent_runs.continuous import validate
        from agntspace.agent_runs.learning_replay import backtest

        candidate = body.candidate
        row = src.learning.pending.get(name, {}).get(candidate.case)
        if (not body.preview or not src.enabled(name, "investigate") or candidate.repo != name
                or not row or candidate.revision != row["revision"]):
            raise HTTPException(409, detail="Refresh the finding before replay.")
        try:
            rule = validate(candidate.model_dump(), src.learning.now().date().isoformat())
        except ValueError as exc:
            raise HTTPException(422, detail=str(exc)) from exc
        return backtest(src.learning.samples.get(name, []), candidate.case, row, rule)
    if body.paths is not None and not body.preview:
        try:
            return await src.learning.preflight(name, body.paths, body.tree, body.receipt, body.results, body.adoption, body.seconds)
        except ValueError as exc:
            raise HTTPException(422, detail={"code": "check_changed", "message": str(exc)}) from exc
    items = await src.brief(name, body.task, body.paths, preview=body.preview)
    return {"repo": name, "items": items, "blocked": any(i["result"] == "blocked" for i in items)}


@router.get("/ci/github-app")
async def github_status(request: Request) -> dict:
    src = _lessons_source(request)
    return {
        **src.github_app.status(), "chosen": src.configured_repos(),
        "disabled": src.disabled_features(), "wsl_distro": src.configured_distro(),
        "fallback": "token" if src.snapshot()["token_saved"] else "gh",
    }


@router.put("/ci/github-app")
async def github_connect(request: Request, body: AppConnection) -> dict:
    src = _lessons_source(request)
    try:
        result = await src.github_app.connect(body.app_id, body.installations, body.private_key.get_secret_value())
    except AppError as exc:
        raise HTTPException(status_code=422, detail={"code": "github_app", "message": str(exc)}) from exc
    src.reset_auth()
    return result


@router.delete("/ci/github-app")
async def github_disconnect(request: Request) -> dict:
    src = _lessons_source(request)
    await src.github_app.disconnect()
    src.reset_auth()
    return {"disconnected": True}


@router.get("/ci/repo-choices")
async def ci_repo_choices(request: Request) -> dict:
    """Repositories to offer in Sources: this machine's runners' and the GitHub account's."""
    src = getattr(request.app.state, "ci_source", None)
    if src is None:
        raise HTTPException(status_code=503, detail={"code": "service_unavailable", "message": "No GitHub Actions source"})
    return await src.repo_choices()


@router.put("/ci/settings")
async def ci_settings(request: Request, body: CiSettings) -> dict:
    """Which repositories to watch and which WSL distribution holds the runner slots."""
    src = getattr(request.app.state, "ci_source", None)
    if src is None:
        raise HTTPException(status_code=503, detail={"code": "service_unavailable", "message": "No GitHub Actions source"})
    try:
        if body.disabled is not None:
            return src.save_settings(repos=body.repos, wsl_distro=body.wsl_distro.strip(), disabled=body.disabled)
        return src.save_settings(repos=body.repos, wsl_distro=body.wsl_distro.strip())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"code": "invalid_settings", "message": str(exc)}) from exc


def _ci_control(request: Request):  # noqa: ANN202
    control = getattr(request.app.state, "ci_control", None)
    if control is None:
        raise HTTPException(
            status_code=503,
            detail={"code": "service_unavailable", "message": "Pausing runs is available only in the web process"},
        )
    return control


_CI_CONTROL_STATUS = {  # arch:deterministic — HTTP status per pause/resume refusal code
    "bad_repo": 422, "unknown_run": 404, "github_not_found": 404, "run_finished": 409, "not_paused": 409,
    "still_stopping": 409, "github_conflict": 409, "github_not_connected": 409, "github_forbidden": 403,
    "github_rate_limited": 429, "service_unavailable": 503,
}


async def _control_run(request: Request, verb: str, run_id: int, repo: str) -> dict:
    """Run one pause / resume / dismiss and record it for the agent (Rule 13)."""
    from agntspace.agent_runs.ci_control import CiControlError
    from agntspace.machines.github import GitHubError

    control = _ci_control(request)
    try:
        run = await getattr(control, verb)(repo, run_id)
    except (CiControlError, GitHubError) as exc:
        status = _CI_CONTROL_STATUS.get(exc.code, 502)
        raise HTTPException(status_code=status, detail={"code": exc.code, "message": str(exc)}) from exc
    title = run.get("title") or run.get("name") or f"run {run_id}"
    summary = {
        "pause": f"User paused the GitHub Actions run {title!r} in {run.get('repo') or repo}",
        "resume": f"User resumed the GitHub Actions run {title!r} in {run.get('repo') or repo}",
        "dismiss": f"User dismissed the paused GitHub Actions run {title!r} in {run.get('repo') or repo}",
    }[verb]
    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(
                category="user", action=f"ci_run_{verb}", summary=summary, importance="medium",
                details={"repo": run.get("repo") or repo, "run_id": run_id, "title": title,
                         "prs": run.get("prs") or [], "branch": run.get("branch")},
            )
            request.state.activity_recorded = True
        except Exception:  # noqa: BLE001
            log.debug("ci run activity event failed", exc_info=True)
    return {"run": run}


@router.post("/ci/runs/{run_id}/pause")
async def pause_ci_run(request: Request, run_id: int, body: CiRunTarget) -> dict:
    """Cancel a queued or running GitHub Actions run and keep it in the paused list."""
    return await _control_run(request, "pause", run_id, body.repo)


@router.post("/ci/runs/{run_id}/resume")
async def resume_ci_run(request: Request, run_id: int, body: CiRunTarget) -> dict:
    """Run again the jobs a paused run did not finish, and drop it from the paused list."""
    return await _control_run(request, "resume", run_id, body.repo)


@router.post("/ci/runs/{run_id}/dismiss")
async def dismiss_ci_run(request: Request, run_id: int, body: CiRunTarget) -> dict:
    """Drop a paused run from the list without running it again."""
    return await _control_run(request, "dismiss", run_id, body.repo)


@router.get("/{run_id}")
async def get_run(request: Request, run_id: str) -> dict:
    try:
        return {"run": await _svc(request).get_run(run_id)}
    except RunNotFoundError as exc:
        raise _not_found(run_id) from exc


@router.get("/{run_id}/logs")
async def get_logs(
    request: Request, run_id: str, step_id: str | None = None, after_id: int = 0, limit: int = 500,
) -> dict:
    """Log lines after ``after_id`` — poll with ``next_after_id`` to tail."""
    try:
        return await _svc(request).get_logs(run_id, step_id=step_id, after_id=after_id, limit=limit)
    except RunNotFoundError as exc:
        raise _not_found(run_id) from exc


@router.post("/{run_id}/cancel")
async def cancel_run(request: Request, run_id: str) -> dict:
    """Ask the run's agent to stop (immediate when nobody is running it)."""
    try:
        return {"run": await _svc(request).request_cancel(run_id)}
    except RunNotFoundError as exc:
        raise _not_found(run_id) from exc
    except EventError as exc:
        raise HTTPException(status_code=409, detail={"code": exc.code, "message": str(exc)}) from exc
