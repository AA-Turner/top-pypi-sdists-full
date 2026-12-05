from __future__ import annotations

from collections.abc import Awaitable
from uuid import UUID

import httpx
from pydantic import BaseModel, ConfigDict

from mistralai.vibe_agents.agents_client import AgentsClient
from mistralai.vibe_agents.agents_client.api_models import AgentDetailResponse

from . import config


class ShutdownError(Exception):
    pass


class ShutdownResult(BaseModel):
    """What was shut down, so the caller can describe the consequence accurately.

    ``managed`` separates the two outcomes: a deployed agent loses the deployment the
    control plane built for it, while a self-hosted worker only loses its binding and
    keeps running until its operator stops the process.
    """

    model_config = ConfigDict(frozen=True)

    agent_name: str
    deployment_name: str
    managed: bool
    shared_worker: bool = False
    # False when a version the agent name does not resolve to was shut down: the default keeps serving the name.
    is_default: bool = True


async def shutdown(agent_name: str | None = None, *, agent_id: UUID | None = None) -> ShutdownResult:
    """Shut an agent down with the environment's control plane and API key. Not reversible.

    By name, it shuts down the version the name resolves to; by ``agent_id``, that version, default or not.
    """
    try:
        settings = config.load_deploy_settings()
    except config.SettingsError as exc:
        raise ShutdownError(str(exc)) from exc
    return await shutdown_agent(
        agent_name=agent_name,
        agent_id=agent_id,
        api_key=settings.api_key,
        server_url=settings.deploy_control_plane_url,
    )


async def shutdown_agent(
    *, agent_name: str | None = None, agent_id: UUID | None = None, api_key: str, server_url: str
) -> ShutdownResult:
    """Resolve the agent by name or by id, then shut it down. Not reversible.

    The name is the handle a human types and resolves to the default version; an id names one version, as
    ``agents serve --no-default`` and ``agents deploy --no-default`` print it. Both calls share one client so the
    lookup and the shutdown cannot disagree about which host they reached.
    """
    async with AgentsClient(base_url=server_url, api_key=api_key) as client:
        if agent_name is not None and agent_id is None:
            agent = await _look_up(
                client.get_agent_by_name(agent_name),
                label=agent_name,
                not_found=f"No agent named {agent_name} in this workspace.",
            )
        elif agent_id is not None and agent_name is None:
            agent = await _look_up(
                client.get_agent(agent_id),
                label=f"version {agent_id}",
                not_found=f"No open agent version {agent_id} in this workspace.",
            )
        else:
            raise ShutdownError("Name the agent, or give the ID of one of its versions, but not both.")
        agent_name = agent.agent_name

        if agent.source == "builtin":
            raise ShutdownError(f"Agent {agent_name} is a built-in agent and cannot be shut down.")

        try:
            await client.shutdown_agent(agent.agent_id)
        except httpx.HTTPStatusError as exc:
            # A 404 here means something shut the agent down between the lookup and this
            # call. Report it rather than claim credit for work another caller did.
            if exc.response.status_code == httpx.codes.NOT_FOUND:
                raise ShutdownError(f"Agent {agent_name} was already shut down.") from exc
            raise ShutdownError(_status_message(exc, agent_name)) from exc
        except httpx.HTTPError as exc:
            raise ShutdownError(f"Failed to shut down agent {agent_name}: {exc}") from exc

    return ShutdownResult(
        agent_name=agent.agent_name,
        deployment_name=agent.deployment_name,
        managed=agent.managed,
        shared_worker=agent.shared_worker,
        is_default=agent.is_default,
    )


async def _look_up(read: Awaitable[AgentDetailResponse], *, label: str, not_found: str) -> AgentDetailResponse:
    """The agent ``read`` returns, or a ShutdownError: ``not_found`` for a 404, else one that names ``label``."""
    try:
        return await read
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == httpx.codes.NOT_FOUND:
            raise ShutdownError(not_found) from exc
        raise ShutdownError(_status_message(exc, label)) from exc
    except httpx.HTTPError as exc:
        raise ShutdownError(f"Failed to look up agent {label}: {exc}") from exc


def _status_message(exc: httpx.HTTPStatusError, agent_name: str) -> str:
    # The control plane owns the reason, so surface its detail instead of restating it here.
    detail = exc.response.text.strip()
    message = f"Failed to shut down agent {agent_name} (HTTP {exc.response.status_code})"
    return f"{message}: {detail}" if detail else message
