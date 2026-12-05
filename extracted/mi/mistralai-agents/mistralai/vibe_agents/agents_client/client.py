from collections.abc import Collection
from http import HTTPMethod
from typing import Literal
from urllib.parse import quote
from uuid import UUID

import httpx

from mistralai.vibe_agents._http import _InternalHTTPClient
from mistralai.vibe_agents.agents_client._registration import _register_agent
from mistralai.vibe_agents.agents_client.api_models import (
    AgentDetailResponse,
    ChannelsInput,
    ConnectorInput,
    ConnectorSelectionInput,
    CreateManagedAgentRequest,
    HarnessConfigInput,
    ListAgentsResponse,
    ManagedAgentResponse,
    PlainMCPServerInput,
    RegisterAgentRequest,
    RegisterAgentResponse,
    SandboxConfigInput,
    SecretBindingInput,
    SessionInputSchemas,
    SkillInput,
)
from mistralai.vibe_agents.agents_client.errors import AgentsAPIError
from mistralai.vibe_agents.agents_client.must_understand import (
    agent_settings_request,
    must_understand_request,
    warn_about_ignored_settings,
)
from mistralai.vibe_agents.session_workflow.agent_settings import AgentSettings
from mistralai.vibe_agents.session_workflow.controller_info import ControllerInfo
from mistralai.vibe_agents.session_workflow.inputs import SubagentPolicy


class AgentsClient(_InternalHTTPClient):
    """Client for the Agents API."""

    async def create_managed_agent(
        self,
        *,
        agent_name: str,
        workflow_name: str,
        github_url: str | None,
        revision: str | None = None,
        working_dir: str | None = None,
        dockerfile_path: str | None = None,
        is_hardened: bool = True,
        description: str | None = None,
        harness_config: HarnessConfigInput | None = None,
        skills: list[SkillInput] | None = None,
        connectors: list[ConnectorInput] | None = None,
        secret_bindings: list[SecretBindingInput] | None = None,
        connector_selection: ConnectorSelectionInput | None = None,
        session_input_schemas: SessionInputSchemas | None = None,
        default_subagent_policy: SubagentPolicy | None = None,
        sandbox_config: SandboxConfigInput | None = None,
        mcp_servers: list[PlainMCPServerInput] | None = None,
        sdk_version: str | None = None,
        allow_unsupported_settings: Collection[str] = (),
        has_code: bool = True,
        channels: ChannelsInput | None = None,
        non_default: bool = False,
        agent_settings: AgentSettings | None = None,
    ) -> ManagedAgentResponse:
        """Deploy an Agent. The control plane decides where it runs and says so in ``hosting``.

        ``has_code=False`` says the configuration sent is the whole Agent, so it can run without a build.
        With ``agent_settings``, the request sends them in configuration version 2 instead of the version 1
        configuration fields; send them only to a controller that lists ``agent_config_version_2``.
        """
        body = CreateManagedAgentRequest(
            agent_name=agent_name,
            workflow_name=workflow_name,
            github_url=github_url,
            revision=revision,
            working_dir=working_dir,
            dockerfile_path=dockerfile_path,
            is_hardened=is_hardened,
            description=description,
            harness_config=harness_config,
            skills=skills or [],
            connectors=connectors or [],
            secret_bindings=secret_bindings or [],
            connector_selection=connector_selection,
            session_input_schemas=session_input_schemas,
            default_subagent_policy=default_subagent_policy,
            sandbox_config=sandbox_config,
            mcp_servers=mcp_servers or [],
            sdk_version=sdk_version,
            has_code=has_code,
            channels=channels,
            default=not non_default,
        )
        if agent_settings is None:
            payload, headers = must_understand_request(body, allow_unsupported=allow_unsupported_settings)
        else:
            payload, headers = agent_settings_request(
                body, agent_settings, allow_unsupported=allow_unsupported_settings
            )
        response = await self.make_request(HTTPMethod.POST, "/agents", json=payload, headers=headers)
        await AgentsAPIError.raise_for_status(response)
        warn_about_ignored_settings(response, agent_has_code=has_code)
        return ManagedAgentResponse.model_validate(response.json())

    async def get_controller_info(self) -> ControllerInfo | None:
        """The controller's version and features, or None for a controller older than the route (a 404)."""
        response = await self.make_request(HTTPMethod.GET, "/controller")
        if response.status_code == httpx.codes.NOT_FOUND:
            return None
        await AgentsAPIError.raise_for_status(response)
        return ControllerInfo.model_validate(response.json())

    async def get_agent(self, agent_id: UUID) -> AgentDetailResponse:
        response = await self.make_request(HTTPMethod.GET, f"/agents/{agent_id}")
        await AgentsAPIError.raise_for_status(response)
        return AgentDetailResponse.model_validate(response.json())

    async def get_agent_by_name(self, agent_name: str) -> AgentDetailResponse:
        """Resolve an agent by the name a human types, whatever page it would list on."""
        response = await self.make_request(HTTPMethod.GET, f"/agents/by-name/{quote(agent_name, safe='')}")
        await AgentsAPIError.raise_for_status(response)
        return AgentDetailResponse.model_validate(response.json())

    async def list_agents(
        self, *, limit: int = 200, cursor: str | None = None, include_shutdown: bool = False
    ) -> ListAgentsResponse:
        """One page of the agents this API key's workspace can reach, built-in ones included.

        Pass ``include_shutdown=True`` to also get shut-down agents, flagged with
        ``shutdown=True`` and their ``active_session_count``, so sessions a retired
        agent still holds are visible.
        """
        params: dict[str, str | int] = {"limit": limit}
        if cursor is not None:
            params["cursor"] = cursor
        if include_shutdown:
            params["include_shutdown"] = "true"
        response = await self.make_request(HTTPMethod.GET, "/agents", params=params)
        await AgentsAPIError.raise_for_status(response)
        return ListAgentsResponse.model_validate(response.json())

    async def shutdown_agent(self, agent_id: UUID) -> None:
        """Shut an agent down permanently, whether it is deployed or self-hosted.

        A deployed agent also loses its managed deployment. A self-hosted worker keeps
        running until its operator stops it; only its catalog binding is removed.
        """
        response = await self.make_request(HTTPMethod.DELETE, f"/agents/{agent_id}")
        await AgentsAPIError.raise_for_status(response)

    async def delete_managed_agent(self, agent_id: UUID) -> None:
        """Deprecated alias for :meth:`shutdown_agent`, which also covers self-hosted agents."""
        await self.shutdown_agent(agent_id)

    async def register_agent(
        self,
        *,
        agent_name: str,
        workflow_name: str,
        deployment_name: str | None = None,
        session_input_schemas: SessionInputSchemas | None = None,
        default_subagent_policy: SubagentPolicy | None = None,
        description: str | None = None,
        harness_config: HarnessConfigInput | None = None,
        sandbox_config: SandboxConfigInput | None = None,
        skills: list[SkillInput] | None = None,
        connectors: list[ConnectorInput] | None = None,
        connector_selection: ConnectorSelectionInput | None = None,
        mcp_servers: list[PlainMCPServerInput] | None = None,
        makes_own_sandbox: bool = False,
        content_encryption: Literal["partial"] | None = None,
        code_version: str | None = None,
        code_version_source: Literal["explicit", "computed"] | None = None,
        allow_unsupported_settings: Collection[str] = (),
        channels: ChannelsInput | None = None,
        non_default: bool = False,
        agent_settings: AgentSettings | None = None,
    ) -> RegisterAgentResponse:
        """Register a self-hosted Agent. ``agent_settings`` as in ``create_managed_agent``."""
        return await _register_agent(
            self,
            RegisterAgentRequest(
                default=not non_default,
                agent_name=agent_name,
                workflow_name=workflow_name,
                deployment_name=deployment_name,
                session_input_schemas=session_input_schemas,
                default_subagent_policy=default_subagent_policy,
                description=description,
                harness_config=harness_config,
                sandbox_config=sandbox_config,
                skills=skills or [],
                connectors=connectors or [],
                connector_selection=connector_selection,
                mcp_servers=mcp_servers or [],
                makes_own_sandbox=makes_own_sandbox,
                content_encryption=content_encryption,
                code_version=code_version,
                code_version_source=code_version_source,
                channels=channels,
            ),
            allow_unsupported_settings=allow_unsupported_settings,
            agent_settings=agent_settings,
        )
