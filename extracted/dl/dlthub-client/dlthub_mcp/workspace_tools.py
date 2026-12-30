"""Workspace tools: the workspace that the agent reads, and the job run it runs in."""

from __future__ import annotations

# Python internals
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

# Current package
from dlthub_dlt_shim import Annotated
from dlthub_dlt_shim.mcp_context import TEnvironmentArgument, with_mcp_tool_telemetry
from dlthub_mcp._access import CONTEXT_READ
from dlthub_mcp._client import runtime, setting, tool, tool_error, workspace
from dlthub_sdk import JobRun, Sync, WorkspaceMember
from dlthub_sdk.errors import DlthubError

#: Default number of members, and the maximum.
MEMBERS = 50
MAX_MEMBERS = 200


@dataclass(frozen=True)
class WorkspaceInfo:
    """The workspace that the agent reads, as the runtime reports it.

    Attributes:
        id: The ID of the workspace. Every other tool addresses the workspace by
            this ID.
        name: Its name, which need not be unique.
        description: Free-text description, or ``None``.
        organization_id: The ID of the organization that owns the workspace.
        organization_name: The name of the organization, or ``None`` when the
            caller cannot read the organization. An API key usually has
            workspace scope, so ``None`` says nothing about whether the
            organization exists.
        dataplane_id: The data plane that holds the data and the job runs of this
            workspace.
        playground: Whether this is the personal workspace that the runtime
            created for the caller. A playground has one member and cannot be
            renamed.
        profiles: Profile names that the runtime offers, keyed by data access. A
            job takes its ``profile`` from these names.
        dashboard_url: The page of this workspace in the dltHub web app.
        caller_email: The email of the owner of the credential.
        caller_role: The role of the caller in this workspace.
        caller_organization_role: The role of the caller in the organization.
        members: The members of the workspace and their roles. Empty when the
            caller cannot list them.
        members_listed: Whether the caller can list ``members``. False means that
            the caller cannot list them, not that the workspace has no members.
        created_at: When the workspace was created.
    """

    id: str
    name: str
    description: str | None
    organization_id: str
    organization_name: str | None
    dataplane_id: str
    playground: bool
    profiles: Mapping[str, str]
    dashboard_url: str
    caller_email: str
    caller_role: str
    caller_organization_role: str
    members: tuple[WorkspaceMember, ...]
    members_listed: bool
    created_at: datetime


@with_mcp_tool_telemetry()
@tool
def dlthub_get_workspace(
    members: int = MEMBERS, environment: TEnvironmentArgument = None
) -> Annotated[WorkspaceInfo, CONTEXT_READ]:
    """Get the dltHub workspace of the credential, with its organization and members.

    The result also carries the workspace ID, data plane, profiles, dashboard URL
    and the roles of the caller. The tool makes several API calls. The organization
    name and the member list each need a role that can read them. Without that
    role, `organization_name` is null or `members_listed` is false.

    Args:
        members: Members to list, at most 200. With 0, the tool lists no members.
        environment: The environment whose remote workspace to read. The default
            is the environment of the active profile.

    Returns:
        The workspace, its organization, the caller's roles and its members.

    Raises:
        Exception: A ``ToolError`` when the credential reaches no workspace.
    """
    held = workspace()
    caller = held.me()

    organization_name = None
    try:
        organization_name = runtime().organizations.get(id=held.organization_id).name
    except DlthubError:
        # Workspace-scoped credentials are the norm, so this is expected.
        pass

    listed: tuple[WorkspaceMember, ...] = ()
    members_listed = False
    if members > 0:
        try:
            listed = tuple(held.members(limit=min(members, MAX_MEMBERS)))
            members_listed = True
        except DlthubError:
            pass

    return WorkspaceInfo(
        id=held.id,
        name=held.name,
        description=held.description,
        organization_id=held.organization_id,
        organization_name=organization_name,
        dataplane_id=held.dataplane_id,
        playground=held.is_playground,
        profiles=held.predefined_profiles,
        dashboard_url=held.dashboard_url,
        caller_email=caller.email,
        caller_role=caller.workspace_role,
        caller_organization_role=caller.organization_role,
        members=listed,
        members_listed=members_listed,
        created_at=held.created_at,
    )


@with_mcp_tool_telemetry()
@tool
def dlthub_get_current_job_run(
    environment: TEnvironmentArgument = None,
) -> Annotated[JobRun[Sync], CONTEXT_READ]:
    """Get the job run that this process runs in on the dltHub Runtime.

    `previous_job_run_id` is the upstream job run whose completion started it.
    Outside a job run on the runtime, the tool fails. `dlthub_get_job_run` reads
    any other job run.

    Args:
        environment: The environment whose remote workspace to read. The default
            is the environment of the active profile.

    Returns:
        The current job run.

    Raises:
        Exception: A ``ToolError`` when this process is not in a job run on the
            runtime.
    """
    job_run_id = setting("run_id")
    if not job_run_id:
        raise tool_error(
            "This process is not in a job run on the runtime: RUNTIME__RUN_ID is"
            " not set. Every job run on the runtime sets it. To list job runs, call"
            " dlthub_list_job_runs."
        )
    return workspace().job_runs.get(id=job_run_id)


__tools__ = (dlthub_get_workspace, dlthub_get_current_job_run)
