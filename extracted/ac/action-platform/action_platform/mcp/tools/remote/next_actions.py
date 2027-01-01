"""Where an app stands in the flow, read from the platform, and the tools that move it on."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any, TypeVar
from zoneinfo import ZoneInfo

from action_platform.core.exception import ActionPlatformError
from action_platform.core.flow import stages
from action_platform.core.release.tags import normalize_tag
from action_platform.mcp import catalog, schemas
from action_platform.mcp.annotations import READ_ONLY, tool
from action_platform.mcp.tools.remote.common import AppId, app_in_project, org_of
from action_platform.remote.resources import (
    AgentsClient,
    DeploymentsClient,
    GovernanceClient,
    IdentityClient,
    ProjectsClient,
)


class Client(
    AgentsClient, DeploymentsClient, GovernanceClient, IdentityClient, ProjectsClient
):
    """The clients these tools call: agents, deployments, governance, identity, projects."""


T = TypeVar("T")

WEEK = timedelta(days=7)


def active(freeze: Any, now: datetime) -> bool:
    """Whether an enabled freeze window holds at `now`, a wall-clock time in the organization's time zone."""
    if not freeze.enabled:
        return False

    start = freeze.starts_at.replace(tzinfo=None)
    end = freeze.ends_at.replace(tzinfo=None)

    if freeze.repeat == "weekly" and now >= start:
        shift = ((now - start) // WEEK) * WEEK
        start, end = start + shift, end + shift

    return start <= now <= end


def reaches(freeze: Any, project_id: str, app_id: str) -> bool:
    return freeze.project_id in (None, project_id) and (
        not freeze.app_ids or app_id in freeze.app_ids
    )


def released_before(date: str | None, moment: datetime) -> bool:
    """Whether a release dated `date` came out before `moment`; an undated release counts as older."""
    if not date:
        return True

    try:
        return datetime.fromisoformat(date.replace("Z", "+00:00")) < moment
    except ValueError:
        return True


def register(mcp: Any, remote: Client) -> None:
    @tool(mcp, annotations=READ_ONLY)
    def next_actions(id: AppId) -> schemas.NextActions:
        """Where the app stands in the flow (issue, branch, pull request, release, readiness, deploy) and the tools to call next, each with a reason. Reads the checkout's branch, the pull requests, the newest release, its readiness per scope, the deployments, the freezes, the pending approvals, the caller's open agent sessions and the integration check; a fact the caller may not read is named under `unknown` and left out. `rules` names, one line each, a platform rule the next step would break: no open session of the caller's own, work on main, master or develop, a branch off the flow, an app that is not integrated (each missing piece with its tool), a release not yet deployed (readiness, then a deploy naming its scope). Never writes."""
        unknown: list[str] = []

        def read(name: str, fn: Callable[[], T], fallback: T) -> T:
            try:
                return fn()
            except ActionPlatformError:
                unknown.append(name)

                return fallback

        project, app = app_in_project(remote, id)
        organization = org_of(project)
        detail = remote.app(id)
        pulls = read(
            "pull_requests",
            lambda: remote.pull_requests(project.id, app.id, None, 20, organization),
            None,
        )
        releases = read("releases", lambda: remote.releases(id), [])
        newest = next(
            (r for r in releases if r.latest), releases[0] if releases else None
        )
        merged = (
            sorted(
                (p for p in pulls.items if p.state == "merged" and p.merged_at),
                key=lambda p: p.merged_at,
                reverse=True,
            )
            if pulls
            else []
        )
        opened = (
            next(
                (
                    p
                    for p in pulls.items
                    if p.state == "open" and p.head == detail.branch
                ),
                None,
            )
            if pulls
            else None
        )
        unreleased = bool(merged) and (
            newest is None or released_before(newest.date, merged[0].merged_at)
        )
        deployed = None
        blocked: tuple[str, ...] = ()

        if newest is not None:
            summary = read(
                "deployments",
                lambda: remote.deployments(project.id, app.id).summary,
                None,
            )

            if summary is not None:
                deployed = bool(summary) and all(
                    normalize_tag(s.live_version or "") == normalize_tag(newest.tag)
                    for s in summary
                )

            rows = read(
                "readiness",
                lambda: remote.readiness(
                    project.id, app.id, normalize_tag(newest.tag), organization
                ),
                [],
            )
            blocked = tuple(r.stage for r in rows if r.verdict == "blocked")

        freezes = read("freezes", lambda: remote.freezes(organization), None)
        held: tuple[str, ...] = ()

        if freezes is not None:
            now = datetime.now(ZoneInfo(freezes.timezone)).replace(tzinfo=None)
            held = tuple(
                f.name
                for f in freezes.items
                if reaches(f, project.id, app.id) and active(f, now)
            )

        requests = read(
            "approvals",
            lambda: remote.approvals("pending", project.id, organization),
            None,
        )
        waiting = tuple(
            r.title
            for r in (requests.items if requests else [])
            if (r.app or {}).get("id") in (app.id, id)
        )
        sessions = read(
            "agent_sessions",
            lambda: remote.agent_sessions(
                project.id, app.id, "open", "me", 1, organization
            ),
            None,
        )
        integration = read(
            "integration",
            lambda: remote.integration(project.id, app.id, organization),
            None,
        )
        facts = stages.Facts(
            branch=detail.branch,
            default_branch=detail.default_branch or None,
            clean=detail.clean,
            pull_request=opened.number if opened else None,
            pull_request_state="open" if opened else None,
            unreleased_merge=unreleased,
            last_release=newest.tag if newest else detail.latest_tag,
            deployed=deployed,
            blocked=blocked,
            frozen=held,
            waiting=waiting,
            session_open=bool(sessions.items) if sessions is not None else None,
            missing=tuple(
                stages.Piece(c.id, c.tool, c.fix or c.detail, c.phase == "setup")
                for c in (integration.checks if integration else [])
                if c.status == "missing" and c.tool
            ),
        )
        served = {t.name for t in catalog.registered(mcp)}
        found = stages.assess(facts, served)

        return schemas.NextActions(
            stage=found.stage.value,
            summary=found.summary,
            actions=[
                schemas.NextAction(tool=a.tool, reason=a.reason) for a in found.actions
            ],
            also=[s.value for s in found.also],
            facts={
                "branch": facts.branch,
                "default_branch": facts.default_branch,
                "clean": facts.clean,
                "pull_request": facts.pull_request,
                "unreleased_merge": facts.unreleased_merge,
                "last_release": facts.last_release,
                "deployed": facts.deployed,
                "blocked_scopes": list(facts.blocked),
                "freezes": list(facts.frozen),
                "waiting_approvals": list(facts.waiting),
                "session_open": facts.session_open,
                "integrated": integration.integrated if integration else None,
                "missing": [p.id for p in facts.missing],
            },
            unknown=unknown,
            rules=found.rules,
        )
