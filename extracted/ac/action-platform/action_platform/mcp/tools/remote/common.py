"""What the remote tools share: the argument types and how a project or an app is found from what an agent passes."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from action_platform.mcp import schemas
from action_platform.remote.catalog import (
    find_app,
    in_organization,
    org_of,
    organization_for,
    project_of,
)
from action_platform.remote.resources import IdentityClient

AppId = Annotated[str, Field(description="App id from apps_list")]
ProjectId = Annotated[
    str,
    Field(description="Project id or slug from projects_list; apps live in projects"),
]
SessionId = Annotated[
    str | None,
    Field(
        description="Expected: your own agent session, from agent_sessions_create; the platform adds this action to its timeline. Without it the platform uses your newest open session on the app (what a Claude Code hook opens), and with no open session the action is recorded on none. One session per agent, never a shared one"
    ),
]
OrgId = Annotated[
    str | None,
    Field(
        description="Organization id or slug; needed only when the token spans every organization (see organizations_whoami)"
    ),
]


def in_session(session_id: str | None) -> dict[str, str]:
    """The keyword a client call takes for the agent session, only when there is one."""
    return {"session_id": session_id} if session_id else {}


__all__ = [
    "AppId",
    "OrgId",
    "ProjectId",
    "SessionId",
    "app_in_project",
    "in_organization",
    "in_session",
    "org_of",
    "organization_for",
    "project_of",
]


def app_in_project(
    remote: IdentityClient,
    app_id: str,
    names: bool = False,
    shows: str = "apps_list",
    archived: schemas.ArchivedFilter = "exclude",
) -> tuple[schemas.ProjectRow, schemas.AppRef]:
    """(project, app) for an app id from apps_list, which is the registry id the workspace tools use; with `names`, the app's name too."""
    return find_app(remote, app_id, names, shows, archived)
