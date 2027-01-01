"""The native tools that tell Copilot which deployment of the agent runs.

``get_agent_status`` answers "is my agent running, and on which commit?" and
``list_deployments`` lists all of the agent's deployments. Both read the model
service with the user's Studio session and compare each deployed commit with
the workspace's HEAD, so Copilot can say when tests would run an older agent.

They read only ``GET /bot?agent=``: never a deployment's logs, which hold user
text. Lease holders are only matched against this session's holder, so other
sessions never show up in a result.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional, Sequence, Tuple, Union

import structlog
from pydantic import BaseModel, ConfigDict
from pydantic_ai import Agent, RunContext

from rasa.builder.copilot.constants import (
    TOOL_GET_AGENT_STATUS,
    TOOL_LIST_DEPLOYMENTS,
    TOOL_TRAIN_AGENT,
)
from rasa.builder.copilot.deployment import (
    ModelServiceAccess,
    commits_behind_head,
    commits_missing_from_head,
    copilot_deployment_id,
    copilot_lease_holder,
    deployed_commit,
    has_uncommitted_changes,
    head_commit,
)
from rasa.builder.copilot.pydantic_ai.run_context import CopilotRunContext
from rasa.builder.runtime.client import RuntimeClient
from rasa.builder.runtime.errors import (
    RuntimeAuthError,
    RuntimeClientError,
    RuntimeUnavailable,
)
from rasa.builder.runtime.models import DeploymentSummary, LeaseSummary

structlogger = structlog.get_logger()

_RUNNING = "running"
_QUEUED = "queued"

_GET_AGENT_STATUS_DESCRIPTION = (
    "Check the deployment the user's agent runs on, the one Agent Preview and "
    "the tests use: its status (running, queued or stopped), its commit, and "
    "whether it is stale, that is behind or off the branch's latest commit. "
    "Call it before you run tests or report their results, and when the user "
    "asks whether the agent runs or what is deployed. When it is stale, tell the "
    "user the tests would run an older version of the agent. When "
    "newer_deploy_pending is true, the latest commit is being deployed and Agent "
    "Preview switches to it once it runs. When none runs or it is stopped, say "
    f"so and offer to deploy it again with {TOOL_TRAIN_AGENT}."
)
_LIST_DEPLOYMENTS_DESCRIPTION = (
    "List every deployment of the agent with its status, its commit, whether it "
    "is stale, how many of the branch's commits it lacks (behind_head) and how "
    "many commits it has that the branch lacks (not_on_branch). Call a "
    "deployment older only when not_on_branch is 0; otherwise it runs another "
    "branch's changes. Call it when the user asks what is deployed, or when "
    f"{TOOL_GET_AGENT_STATUS} points you here."
)

NOT_AVAILABLE = (
    "Deployment information is not available here: this chat has no Studio "
    "session for the model service. Do not guess whether the agent runs."
)
NO_DEPLOYMENT = "No deployment for this agent is running."
NO_DEPLOYMENT_OF_THIS_CHAT = (
    "Neither this chat nor Studio's preview has a deployment of this agent. "
    f"Other deployments of it exist; call {TOOL_LIST_DEPLOYMENTS} to see them."
)
_AUTH_REJECTED = (
    "The model service did not accept the Studio session, so the deployments "
    "cannot be read. Ask the user to reload Studio."
)
_UNAVAILABLE = (
    "The model service cannot be reached right now, so it is unknown whether "
    "the agent runs."
)
_UNREADABLE = "The deployments could not be read: {error}"

_CommitDistance = Tuple[Optional[int], Optional[int]]


class DeploymentState(BaseModel):
    """One deployment of the agent, compared with the workspace's HEAD.

    ``behind_head`` counts the branch's commits the deployment lacks, and
    ``not_on_branch`` the deployed commits the branch lacks, as when the
    deployment is another branch's. A deployment of another branch that is
    ahead of this one is stale, but not older. ``stale`` and both counts are
    None when the deployed commit is unknown, or git cannot place it in the
    workspace.
    """

    model_config = ConfigDict(frozen=True)

    deployment_id: str
    kind: Optional[str] = None
    status: str
    commit: Optional[str] = None
    stale: Optional[bool] = None
    behind_head: Optional[int] = None
    not_on_branch: Optional[int] = None
    used_by_this_session: bool = False


class AgentDeploymentStatus(DeploymentState):
    """The deployment ``get_agent_status`` picked, with the workspace's state.

    ``newer_deploy_pending`` tells that the picked deployment is not of HEAD,
    and this session holds a deployment of HEAD that is starting, or running
    while Agent Preview still uses the older one.
    """

    branch_head: Optional[str] = None
    uncommitted_changes: Optional[bool] = None
    newer_deploy_pending: bool = False


def register_status_tools(agent: Agent[CopilotRunContext, str]) -> None:
    """Register the native ``get_agent_status`` and ``list_deployments`` tools."""

    @agent.tool(name=TOOL_GET_AGENT_STATUS, description=_GET_AGENT_STATUS_DESCRIPTION)
    async def get_agent_status(
        ctx: RunContext[CopilotRunContext],
    ) -> Union[AgentDeploymentStatus, str]:
        """Report the deployment the agent runs on for this chat."""
        return await _agent_status(ctx.deps)

    @agent.tool(name=TOOL_LIST_DEPLOYMENTS, description=_LIST_DEPLOYMENTS_DESCRIPTION)
    async def list_deployments(
        ctx: RunContext[CopilotRunContext],
    ) -> Union[List[DeploymentState], str]:
        """List every deployment of the agent."""
        return await _deployment_states(ctx.deps)


async def _agent_status(deps: CopilotRunContext) -> Union[AgentDeploymentStatus, str]:
    """Return the status of the deployment this chat's agent runs on, or why not."""
    deployments = await _read_deployments(deps)
    if isinstance(deployments, str):
        return deployments
    if not deployments:
        return NO_DEPLOYMENT
    project = _project(deps)
    head = await head_commit(project) if project else None
    holder = copilot_lease_holder(deps.request.thread_id)
    now = datetime.now(timezone.utc)
    picked = _pick_for_chat(deps, deployments, head, now)
    if picked is None:
        return NO_DEPLOYMENT_OF_THIS_CHAT
    state = await _compare(picked, project, holder, now)
    status = AgentDeploymentStatus(
        **state.model_dump(),
        branch_head=head,
        uncommitted_changes=await has_uncommitted_changes(project) if project else None,
        newer_deploy_pending=_newer_deploy_pending(
            deployments, holder, now, picked, head
        ),
    )
    structlogger.info(
        "copilot.status_tools.agent_status",
        deployment_id=status.deployment_id,
        status=status.status,
        stale=status.stale,
    )
    return status


async def pick_chat_deployment(
    deps: CopilotRunContext,
) -> Union[DeploymentSummary, str]:
    """Return the deployment this chat's agent runs on, or a message saying why not.

    The pick is the one ``get_agent_status`` reports: the one Studio named,
    then this session's leased deployment, then HEAD's.
    """
    deployments = await _read_deployments(deps)
    if isinstance(deployments, str):
        return deployments
    if not deployments:
        return NO_DEPLOYMENT
    project = _project(deps)
    head = await head_commit(project) if project else None
    now = datetime.now(timezone.utc)
    picked = _pick_for_chat(deps, deployments, head, now)
    return picked or NO_DEPLOYMENT_OF_THIS_CHAT


async def _deployment_states(
    deps: CopilotRunContext,
) -> Union[List[DeploymentState], str]:
    """Return every deployment of the agent compared with HEAD, or why not."""
    deployments = await _read_deployments(deps)
    if isinstance(deployments, str):
        return deployments
    if not deployments:
        return NO_DEPLOYMENT
    project = _project(deps)
    holder = copilot_lease_holder(deps.request.thread_id)
    now = datetime.now(timezone.utc)
    states = list(
        await asyncio.gather(
            *(_compare(deployment, project, holder, now) for deployment in deployments)
        )
    )
    structlogger.info(
        "copilot.status_tools.deployments_listed",
        deployment_count=len(states),
        running_count=sum(state.status == _RUNNING for state in states),
        stale_count=sum(state.stale is True for state in states),
    )
    return states


async def _read_deployments(
    deps: CopilotRunContext,
) -> Union[List[DeploymentSummary], str]:
    """Return the agent's deployments, or a message the model can relay instead."""
    if deps.model_service is None or not deps.agent_id:
        return NOT_AVAILABLE
    try:
        return await _list_agent_deployments(deps.model_service, deps.agent_id)
    except RuntimeClientError as exc:
        structlogger.info(
            "copilot.status_tools.list_failed", error_type=type(exc).__name__
        )
        return _failure_message(exc)


async def _list_agent_deployments(
    model_service: ModelServiceAccess, agent_id: str
) -> List[DeploymentSummary]:
    async with RuntimeClient(model_service.url, model_service.authorization) as client:
        return await client.list_deployments(agent_id)


def _failure_message(exc: RuntimeClientError) -> str:
    """Return what to tell the model; runtime error messages carry no credential."""
    if isinstance(exc, RuntimeAuthError):
        return _AUTH_REJECTED
    if isinstance(exc, RuntimeUnavailable):
        return _UNAVAILABLE
    return _UNREADABLE.format(error=exc)


def _pick_for_chat(
    deps: CopilotRunContext,
    deployments: Sequence[DeploymentSummary],
    head: Optional[str],
    now: datetime,
) -> Optional[DeploymentSummary]:
    head_id = (
        copilot_deployment_id(deps.agent_id, head) if deps.agent_id and head else None
    )
    return _pick_deployment(
        deployments,
        copilot_lease_holder(deps.request.thread_id),
        now,
        _studio_deployment_id(deps),
        head_id,
    )


def _pick_deployment(
    deployments: Sequence[DeploymentSummary],
    holder: str,
    now: datetime,
    studio_deployment_id: Optional[str],
    head_deployment_id: Optional[str],
) -> Optional[DeploymentSummary]:
    """Pick the deployment this chat's agent runs on.

    The one Studio named for the turn comes first: Agent Preview and the tests
    use it. Then this session's leased deployment, the running one while a
    newer one is still starting. Last, the deployment of HEAD, which is stopped
    once this session's lease ran out.
    """
    by_id = {deployment.deployment_id: deployment for deployment in deployments}
    if studio_deployment_id and studio_deployment_id in by_id:
        return by_id[studio_deployment_id]
    leased = [d for d in deployments if _is_held_by(d, holder, now)]
    for status in (_RUNNING, _QUEUED):
        for deployment in leased:
            if deployment.status == status:
                return deployment
    if leased:
        return leased[0]
    if head_deployment_id and head_deployment_id in by_id:
        return by_id[head_deployment_id]
    return None


def _newer_deploy_pending(
    deployments: Sequence[DeploymentSummary],
    holder: str,
    now: datetime,
    picked: DeploymentSummary,
    head: Optional[str],
) -> bool:
    if head is None or _deployment_commit(picked) == head:
        return False
    return any(
        deployment.status in (_RUNNING, _QUEUED)
        and _deployment_commit(deployment) == head
        and _is_held_by(deployment, holder, now)
        for deployment in deployments
    )


async def _compare(
    deployment: DeploymentSummary,
    project: Optional[Path],
    holder: str,
    now: datetime,
) -> DeploymentState:
    """Return ``deployment``'s state, with its distance from HEAD."""
    commit = _deployment_commit(deployment)
    behind_head, not_on_branch = await _distance_from_head(project, commit)
    return DeploymentState(
        deployment_id=deployment.deployment_id,
        kind=deployment.kind,
        status=deployment.status,
        commit=commit,
        stale=_is_stale((behind_head, not_on_branch)),
        behind_head=behind_head,
        not_on_branch=not_on_branch,
        used_by_this_session=_is_held_by(deployment, holder, now),
    )


def _deployment_commit(deployment: DeploymentSummary) -> Optional[str]:
    return deployment.commit or deployed_commit(deployment.deployment_id)


async def _distance_from_head(
    project: Optional[Path], commit: Optional[str]
) -> _CommitDistance:
    """Count the commits HEAD has beyond ``commit``, and ``commit`` beyond HEAD."""
    if project is None or commit is None:
        return None, None
    behind_head, not_on_branch = await asyncio.gather(
        commits_behind_head(project, commit),
        commits_missing_from_head(project, commit),
    )
    return behind_head, not_on_branch


def _is_stale(distance: _CommitDistance) -> Optional[bool]:
    if any(count for count in distance):
        return True
    if all(count == 0 for count in distance):
        return False
    return None


def _is_held_by(deployment: DeploymentSummary, holder: str, now: datetime) -> bool:
    """Tell whether ``holder`` has a lease on ``deployment`` that has not expired.

    The model service can still list a lease that ran out on the deployment it
    stopped; that deployment is no longer this session's.
    """
    return any(
        lease.holder == holder and not _has_expired(lease, now)
        for lease in deployment.leases
    )


def _has_expired(lease: LeaseSummary, now: datetime) -> bool:
    expires_at = lease.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    return expires_at <= now


def _studio_deployment_id(deps: CopilotRunContext) -> Optional[str]:
    return deps.remote_eval.deployment_id if deps.remote_eval else None


def _project(deps: CopilotRunContext) -> Optional[Path]:
    return Path(deps.project_path) if deps.project_path else None
