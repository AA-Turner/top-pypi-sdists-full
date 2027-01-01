"""
Agent management and execution models for xpander.ai SDK.

This module contains data models and methods for managing and executing
agents in the xpander.ai Backend-as-a-Service platform.
"""

import asyncio
from datetime import datetime
import heapq
import re
from typing import Any, Callable, Dict, List, Optional, Type, TypeVar, Union
from httpx import HTTPStatusError
from loguru import logger
from pydantic import ConfigDict, Field, computed_field, field_validator
from strands import tool as strands_tool
from xpander_sdk.consts.api_routes import APIRoute
from xpander_sdk.core.xpander_api_client import APIClient
from xpander_sdk.exceptions.module_exception import ModuleException
from xpander_sdk.models.configuration import Configuration
from xpander_sdk.models.frameworks import (
    normalize_harness_cli,
    normalize_permission_mode,
)
from xpander_sdk.models.frameworks import AgnoSettings, Framework
from xpander_sdk.models.notifications import NotificationSettings
from xpander_sdk.models.orchestrations import OrchestrationNode, WorkflowRunsAs, WorkflowRunTracking
from xpander_sdk.models.principal import Principal
from xpander_sdk.modules.agents.utils.generic import get_db_schema_name
from xpander_sdk.modules.knowledge_bases.models.knowledge_bases import (
    KnowledgeBaseSearchResult,
)
from xpander_sdk.modules.tools_repository.models.mcp import MCPServerDetails
from xpander_sdk.models.shared import (
    LLMModelT,
    OutputFormat,
    ThinkMode,
    XPanderSharedModel,
)
from xpander_sdk.models.user import User
from xpander_sdk.modules.agents.models.agent import (
    AccessScope,
    AgentAccessScope,
    AgentDeploymentType,
    AgentGraphItem,
    AgentGraphItemType,
    AgentInstructions,
    AgentOutput,
    AgentSourceNode,
    AgentStatus,
    AgentType,
    DatabaseConnectionString,
    LLMReasoningEffort,
    StreamingSpecResponse,
    TaskLevelStrategies,
)
from xpander_sdk.models.generic import LLMCredentials
from xpander_sdk.modules.agents.models.knowledge_bases import AgentKnowledgeBase
from xpander_sdk.modules.knowledge_bases.knowledge_bases_module import KnowledgeBases
from xpander_sdk.modules.brain.brain_module import Brain
from xpander_sdk.modules.brain.models.brain import AgentBrains, BrainItem, Collection
from xpander_sdk.modules.knowledge_bases.sub_modules.knowledge_base import KnowledgeBase
from xpander_sdk.modules.tasks.models.task import AgentExecutionInput, AttachmentRef
from xpander_sdk.modules.tasks.sub_modules.task import Task
from xpander_sdk.modules.tools_repository.models.tool_invocation_result import (
    ToolInvocationResult,
)
from xpander_sdk.modules.tools_repository.sub_modules.tool import Tool
from xpander_sdk.modules.tools_repository.tools_repository_module import ToolsRepository
from xpander_sdk.modules.tools_repository.utils.schemas import build_model_from_schema
from xpander_sdk.utils.cache import (
    agent_payload_cache,
    backend_config_cache,
    scope_token,
)
from xpander_sdk.utils.event_loop import run_sync
from xpander_sdk.utils.tools import get_openai_agents_sdk_tools


class AgentGraph(XPanderSharedModel):
    """
    Model representing the graph structure of an agent's execution flow.

    Attributes:
        items (List[AgentGraphItem]): List of all items in the agent's execution graph.

    Methods:
        __init__: Initialize with a list of graph items.
        get_graph_item: Retrieve a specific graph item by attribute.
    """

    items: List[AgentGraphItem] = []

    def __init__(self, graph: list[AgentGraphItem]):
        """
        Initialize the agent graph with provided graph items.

        Args:
            graph (list[AgentGraphItem]): List of graph item definitions.
        """
        super().__init__()
        self.items = [AgentGraphItem(**item) for item in graph]

    def get_graph_item(self, attr: str, value: str):
        """
        Retrieve a specific item from the agent's graph based on a matching attribute.

        Args:
            attr (str): Attribute name to match.
            value (str): Value of the attribute to find.

        Returns:
            Optional[AgentGraphItem]: The graph item if found, otherwise None.
        """
        for gi in self.items:
            if getattr(gi, attr, None) == value:
                return gi
        return None

    @computed_field
    @property
    def sub_agents(self) -> List[str]:
        """
        Retrieve the list of sub-agent IDs associated with this agent.

        This property returns the IDs of all agents that are nested under the current agent.
        A sub-agent is identified when the `type` of the graph item matches `AgentGraphItemType.AGENT`.

        Returns:
            List[str]:
                A list of unique string IDs representing the agents nested under this agent.
        """
        return [gi.item_id for gi in self.items if gi.type == AgentGraphItemType.AGENT]


T = TypeVar("T", bound="Agent")


def _sync_select_one(engine: Any) -> None:
    from sqlalchemy import text

    with engine.connect() as conn:
        conn.execute(text("select 1"))


async def _db_refuses_login(engine: Any, *, async_db: bool) -> bool:
    """One `select 1` through the pooled engine: True only when Postgres refuses the login (a reset password).

    Any other outcome, including other errors, is False so the caller keeps its old behaviour."""
    from xpander_sdk.utils.db import is_db_auth_error

    try:
        if async_db:
            from sqlalchemy import text

            async with engine.connect() as conn:
                await conn.execute(text("select 1"))
        else:
            await asyncio.to_thread(_sync_select_one, engine)
        return False
    except Exception as e:
        return is_db_auth_error(e)


def _forget_connection_string(agent: Any) -> None:
    """Drop the agent's connection string from the Agent object and from backend_config_cache."""
    try:
        agent._connection_string = None
    except Exception:
        pass
    configuration = getattr(agent, "configuration", None)
    if configuration is not None:
        backend_config_cache.invalidate(f"agent_db:{scope_token(configuration)}:{agent.id}")


def _target_id(item: Any, item_id: Optional[str], kind: type, label: str) -> str:
    """The id of a brain or collection given as an instance or an id."""
    if item is not None:
        if not isinstance(item, kind):
            raise TypeError(f"Expected '{label}' to be an instance of {kind.__name__}.")
        return item.id
    if not item_id:
        raise ValueError(f"You must provide either a {label} or a {label}_id.")
    return item_id


class Agent(XPanderSharedModel):
    """
        Main class for managing agent configuration and execution in xpander.ai.

        This class captures the complete state and configuration of an agent within
    the xpander.ai platform, including handling task creation, tool invocation,
    and knowledge base interactions.

        Attributes:
            configuration: Optional[Configuration]
            id: str
            organization_id: str
            name: str
            description: Optional[str]
            unique_name: str
            origin_template: Optional[str]
            environment_id: str
            tools: Optional[ToolsRepository]
            icon: Optional[str]
            source_nodes: Optional[List[AgentSourceNode]]
            access_scope: Optional[AgentAccessScope]
            instructions: Optional[AgentInstructions]
            framework: Framework
            graph: Optional[AgentGraph]
            status: Optional[AgentStatus]
            knowledge_bases: Optional[List[AgentKnowledgeBase]] (deprecated: use the brain)
            company_brain_enabled: Optional[bool]
            version: Optional[int]
            created_by: Optional[str]
            using_nemo: Optional[bool]
            model_provider: str
            model_name: str
            llm_reasoning_effort: Optional[LLMReasoningEffort] = LLMReasoningEffort.Medium
            deep_planning: Optional[bool] = True
            enforce_deep_planning: Optional[bool] = True
            use_agent_gateway: Optional[bool] = True
            llm_api_base: Optional[str]
            llm_extra_headers: Optional[Dict[str,str]]
            webhook_url: Optional[str]
            created_at: Optional[datetime]
            type: Optional[AgentType]
            output_format: Optional[OutputFormat]
            output_schema: Optional[Dict]
            llm_credentials: Optional[LLMCredentials]
            expected_output: Optional[str]
            agno_settings: Optional[AgnoSettings]
            orchestration_nodes: Optional[List[OrchestrationNode]] = []
            run_tracking: Optional[WorkflowRunTracking] = None
            runs_as: Optional[WorkflowRunsAs] = None
            notification_settings: Optional[NotificationSettings] = {}
            task_level_strategies: Optional[TaskLevelStrategies] = None
            use_oidc_pre_auth: Optional[bool] = False
            pre_auth_audiences: Optional[List[str]] = []
            use_oidc_pre_auth_token_for_llm: Optional[bool] = False
            oidc_pre_auth_token_mcp_audience: Optional[bool] = False
            oidc_pre_auth_token_llm_audience: Optional[str] = None
            api_callers_name_end_user: Optional[bool] = False
            workspace_tools_enabled: Optional[bool] = True
            live_surface_sharing_enabled: Optional[bool] = True
            required_secrets: List[Dict] = []

        Example:
            >>> agent = Agent(id="agent123", name="Example Agent")
    """

    configuration: Optional[Configuration] = None
    id: str
    organization_id: str
    name: str
    description: Optional[str] = None
    unique_name: str
    origin_template: Optional[str] = None
    environment_id: str = None
    # One runtime environment (toolchain layer) for this agent's turns; None = default. Not environment_id (Locations).
    runtime_environment_id: Optional[str] = None
    tools: Optional[ToolsRepository] = None
    icon: Optional[str] = "🚀"
    deployment_type: Optional[AgentDeploymentType] = AgentDeploymentType.Serverless
    source_nodes: Optional[List[AgentSourceNode]] = []
    access_scope: AccessScope = AgentAccessScope.Organizational
    instructions: Optional[AgentInstructions] = AgentInstructions(
        role=[], goal=[], general=""
    )
    framework: Framework  # agents framework
    graph: Optional[AgentGraph] = None
    # Agent type: "omni" (developed soon) vs "custom" (all agents today).
    is_omni: Optional[bool] = False
    # Resolved enabled-skills subset (name/description/version), embedded by the
    # backend in the agent payload so it can be injected into the agent's context.
    skills: Optional[List[Dict]] = []
    # Inheritance-flattened env spec + hash, resolved at read time for the fleet. Computed, not persisted.
    runtime_environment: Optional[Dict] = None
    status: Optional[AgentStatus] = AgentStatus.ACTIVE
    # Deprecated: knowledge bases are replaced by the Company Brain (see aget_brains).
    knowledge_bases: Optional[List[AgentKnowledgeBase]] = []
    # Company Brain on/off for this agent; set by aget_brains() (payloads may omit it)
    company_brain_enabled: Optional[bool] = True
    version: Optional[int] = 1
    created_by: Optional[str] = None
    using_nemo: Optional[bool] = False
    use_agent_gateway: Optional[bool] = False
    model_provider: str
    model_name: str
    llm_reasoning_effort: Optional[LLMReasoningEffort] = LLMReasoningEffort.Medium
    deep_planning: Optional[bool] = True
    enforce_deep_planning: Optional[bool] = True
    llm_api_base: Optional[str] = None
    llm_extra_headers: Optional[Dict[str, str]] = {}
    webhook_url: Optional[str] = None
    created_at: Optional[datetime] = None
    type: Optional[AgentType] = None
    output_format: Optional[OutputFormat] = OutputFormat.Markdown
    voice_id: Optional[str] = None
    output_schema: Optional[Dict] = None

    llm_credentials: Optional[LLMCredentials] = None
    expected_output: Optional[str] = ""
    agno_settings: Optional[AgnoSettings] = AgnoSettings()
    orchestration_nodes: Optional[List[OrchestrationNode]] = []
    run_tracking: Optional[WorkflowRunTracking] = None
    runs_as: Optional[WorkflowRunsAs] = None
    notification_settings: Optional[NotificationSettings] = {}
    task_level_strategies: Optional[TaskLevelStrategies] = None
    use_oidc_pre_auth: Optional[bool] = False
    pre_auth_audiences: Optional[List[str]] = []
    use_oidc_pre_auth_token_for_llm: Optional[bool] = False
    oidc_pre_auth_token_llm_audience: Optional[str] = None
    oidc_pre_auth_token_mcp_audience: Optional[str] = None
    # API and webhook callers may name the run's end user (an external user, or a member a verified OIDC bearer proves)
    api_callers_name_end_user: Optional[bool] = False
    can_self_schedule: Optional[bool] = True
    can_archive_conversations: Optional[bool] = True
    max_self_schedules: Optional[int] = Field(default=3, ge=1, le=1000)
    use_dynamic_tools: Optional[bool] = False
    workspace_tools_enabled: Optional[bool] = True
    live_surface_sharing_enabled: Optional[bool] = True
    is_autonomous: Optional[bool] = False
    discoverable: Optional[bool] = True
    with_auto_context_management: Optional[bool] = True
    developer_access: Optional[bool] = True
    should_stage_before_publish: Optional[bool] = False
    # Declared secret needs, kept as wire dicts; parse entries with RequiredSecret when needed.
    required_secrets: List[Dict] = Field(default_factory=list)

    _connection_string: Optional[DatabaseConnectionString] = None
    # the framework the agent was loaded with; the build forces Agno on `framework`
    _stored_framework: Optional[Framework] = None

    model_config = ConfigDict(arbitrary_types_allowed=True)

    @field_validator("required_secrets", mode="before")
    @classmethod
    def _required_secrets_null_is_empty(cls, value):
        """Read a null wire value as no declared secrets."""
        return [] if value is None else value

    def model_post_init(self, context):
        """
        Post-initialization hook for the model.

        This method sets the current agent in the global state and then calls the
        parent class's `model_post_init` method.

        Parameters:
            context (Any): Context object provided during model initialization.

        Returns:
            Any: The result from the superclass `model_post_init` method.

        Note:
            This method uses `self.configuration.state.agent = self` to register the current agent
            in the global state.

        Powered by xpander.ai
        """
        self.configuration.state.agent = self
        return super().model_post_init(context)

    @computed_field
    @property
    def mcp_servers(self) -> List[MCPServerDetails]:
        """
        List MCP server details configured in the agent's graph.

        Returns:
            List[MCPServerDetails]: Details of MCP servers configured for this agent.
        """
        return [
            (
                MCPServerDetails(**gi.settings.mcp_settings)
                if isinstance(gi.settings.mcp_settings, dict)
                else gi.settings.mcp_settings
            )
            for gi in self.graph.items
            if gi.type == AgentGraphItemType.MCP
        ]

    @computed_field
    @property
    def output(self) -> AgentOutput:
        """
        Construct the output settings for this agent.

        Returns:
            AgentOutput: Output configuration based on schema and format.
        """
        return AgentOutput(
            output_schema=(
                build_model_from_schema(
                    model_name="StructuredOutput",
                    schema=self.output_schema,
                    inject_workspace_path=False,
                )
                if self.output_schema and self.output_format == OutputFormat.Json
                else None
            ),
            is_markdown=self.output_format == OutputFormat.Markdown,
            use_json_mode=self.output_format == OutputFormat.Json,
        )

    @classmethod
    async def aload(
        cls: Type[T],
        agent_id: str,
        configuration: Optional[Configuration] = None,
        version: Optional[int] = None,
    ) -> T:
        """
        Asynchronously load an agent's configuration and settings by ID.

        Args:
            agent_id (str): Unique identifier of the agent.
            configuration (Optional[Configuration]): SDK configuration to use.
            version (Optional[int]): Specific agent version to load.

        Returns:
            T: Loaded agent object.

        Example:
            >>> agent = await Agent.aload(agent_id="agent123")
        """
        try:
            client = APIClient(configuration=configuration)
            headers = {}
            if version:
                headers["x-agent-version"] = str(version)

            # short-TTL cache: the payload is mutable state (tool attach/detach must reach the next task);
            # scope from the client's EFFECTIVE config so a None configuration never collides across tenants
            response_data: dict = await agent_payload_cache.get_or_fetch(
                f"agent:{scope_token(client.configuration)}:{agent_id}:v{version or 'latest'}",
                lambda: client.make_request(
                    path=APIRoute.GetAgent.format(agent_id=agent_id), headers=headers
                ),
            )
            agent = cls.model_validate(
                {
                    **response_data,
                    "graph": None,
                    "tools": None,
                    "configuration": configuration or Configuration(),
                }
            )
            agent.graph = AgentGraph(response_data.get("graph", []))
            agent.tools = ToolsRepository(
                configuration=agent.configuration,
                tools=response_data.get("tools", []),
                agent_graph=agent.graph,
            )

            if agent.tools.should_sync_local_tools():
                asyncio.create_task(
                    agent.sync_local_tools(tools=agent.tools.get_local_tools_for_sync())
                )

            return agent
        except HTTPStatusError as e:
            raise ModuleException(
                status_code=e.response.status_code, description=e.response.text
            )
        except Exception as e:
            raise ModuleException(
                status_code=500, description=f"Failed to load agent - {str(e)}"
            )

    @classmethod
    def load(
        cls: Type[T],
        agent_id: str,
        configuration: Optional[Configuration] = None,
        version: Optional[int] = None,
    ) -> T:
        """
        Synchronously load an agent's configuration using its unique ID.

        Args:
            agent_id (str): Unique identifier of the agent.
            configuration (Optional[Configuration]): SDK configuration to use.
            version (Optional[int]): Specific agent version to load.

        Returns:
            T: Loaded agent object.

        Example:
            >>> agent = Agent.load(agent_id="agent123")
        """
        return run_sync(
            cls.aload(agent_id=agent_id, configuration=configuration, version=version)
        )

    async def aget_connection_string(self):
        """
        Asynchronously retrieve the agent's connection string from the platform.

        Returns:
            DatabaseConnectionString: The connection string details.
        """
        try:
            if self._connection_string:
                return self._connection_string

            client = APIClient(configuration=self.configuration)
            # Cross-instance cache (in addition to the per-instance
            # self._connection_string above) — a fresh Agent per task otherwise
            # re-fetches the same agent's connection string.
            connection_string = await backend_config_cache.get_or_fetch(
                f"agent_db:{scope_token(self.configuration)}:{self.id}",
                lambda: client.make_request(
                    path=APIRoute.GetAgentConnectionString.format(agent_id=self.id)
                ),
            )
            self._connection_string = DatabaseConnectionString(**connection_string)
            return self._connection_string
        except HTTPStatusError as e:
            raise ModuleException(
                status_code=e.response.status_code, description=e.response.text
            )
        except Exception as e:
            raise ModuleException(
                status_code=500,
                description=f"Failed to get agent connection string - {str(e)}",
            )

    def get_connection_string(self):
        """
        Synchronously retrieve the agent's connection string from the platform.

        Returns:
            DatabaseConnectionString: The connection string details.

        Example:
            >>> connection_string = agent.get_connection_string()
        """
        return run_sync(self.aget_connection_string())

    async def aget_streaming_spec(self) -> StreamingSpecResponse:
        """
        Asynchronously get the streaming spec for this agent.

        Returns:
            StreamingSpecResponse: The streaming spec containing URL and API key.
        """
        try:
            client = APIClient(configuration=self.configuration)
            # Cached: per-agent streaming spec is static config.
            response_data: dict = await backend_config_cache.get_or_fetch(
                f"streaming_spec:{scope_token(self.configuration)}:{self.id}",
                lambda: client.make_request(
                    path=APIRoute.GetStreamingSpec.format(agent_id=self.id)
                ),
            )
            return StreamingSpecResponse(**response_data)
        except HTTPStatusError as e:
            raise ModuleException(
                status_code=e.response.status_code, description=e.response.text
            )
        except Exception as e:
            raise ModuleException(
                status_code=500,
                description=f"Failed to get streaming spec - {str(e)}",
            )

    def get_streaming_spec(self) -> StreamingSpecResponse:
        """
        Synchronously get the streaming spec for this agent.

        Returns:
            StreamingSpecResponse: The streaming spec containing URL and API key.

        Example:
            >>> spec = agent.get_streaming_spec()
            >>> print(spec.streaming_url, spec.api_key)
        """
        return run_sync(self.aget_streaming_spec())

    async def acreate_task(
        self,
        prompt: Optional[str] = "",
        existing_task_id: Optional[str] = None,
        file_urls: Optional[List[str]] = [],
        user_details: Optional[User] = None,
        principal: Optional[Principal] = None,
        agent_version: Optional[str] = None,
        tool_call_payload_extension: Optional[dict] = None,
        source: Optional[str] = "sdk",
        worker_id: Optional[str] = None,
        run_locally: Optional[bool] = False,
        output_format: Optional[OutputFormat] = None,
        output_schema: Optional[Dict] = None,
        events_streaming: Optional[bool] = False,
        additional_context: Optional[str] = None,
        instructions_override: Optional[str] = None,
        test_run_node_id: Optional[str] = None,
        user_oidc_token: Optional[str] = None,
        expected_output: Optional[str] = None,
        mcp_servers: Optional[List[MCPServerDetails]] = [],
        triggering_agent_id: Optional[str] = None,
        title: Optional[str] = None,
        think_mode: Optional[ThinkMode] = ThinkMode.Default,
        disable_attachment_injection: Optional[bool] = False,
        return_metrics: Optional[bool] = False,
        user_tokens: Optional[Dict] = None,
        llm_model_provider: Optional[str] = None,
        llm_model_name: Optional[str] = None,
        llm_reasoning_effort: Optional[LLMReasoningEffort] = None,
        harness_cli: Optional[str] = None,
        tool_call_limit: Optional[int] = None,
        attachments: Optional[List[AttachmentRef]] = None,
        permission_mode: Optional[str] = None,
    ) -> Task:
        """
        Asynchronously create a new task and link it to this agent.

        Args:
            prompt (Optional[str]): Task initiation prompt.
            existing_task_id (Optional[str]): Existing task id if exists.
            file_urls (Optional[List[str]]): URLs of files related to the task.
            user_details (Optional[User]): User linked to this task context.
            principal (Optional[Principal]): Typed caller identity behind the task.
            agent_version (Optional[str]): Optional agent version to use.
            tool_call_payload_extension (Optional[dict]): Extend payload with additional information.
            source (Optional[str]): Origin or source of the request. default = "sdk".
            worker_id (Optional[str]): Worker identifier if applicable.
            run_locally (Optional[bool]): Indicates if task should run locally.
            output_format (Optional[OutputFormat]): Format for output response.
            output_schema (Optional[Dict]): Schema defining structure of output.
            events_streaming (Optional[bool]): Flag idicating for events are required for this task.
            additional_context (Optional[str]): Additional context to be passed to the agent.
            instructions_override (Optional[str]): Additional instructions to be appended to the agent's system prompt.
            test_run_node_id (Optional[str]): Internal test purpose workflow node id to execute.
            user_oidc_token (Optional[str]): OIDC Token to be used for pre-auth.
            expected_output (Optional[str]): Expected output of the execution.
            mcp_servers (Optional[List[MCPServerDetails]]): Optional list of mcp servers to use.
            triggering_agent_id (Optional[str]): Optional triggering agent id.
            title (Optional[str]): Optional task title.
            think_mode (Optional[ThinkMode]): Optional task think mode, defaults to "default".
            disable_attachment_injection (Optional[bool]): Optional selection if to disable attachment injection to the context window.
            return_metrics (Optional[bool]): Optional selection if to return metrics report. Available only for Workflow -> Agent invocation
            user_tokens (Optional[Dict]): User tokens to be passed and injected for MCP Auth.
            llm_model_provider (Optional[str]): Override the agent's configured LLM provider for this task only (e.g. ``"openai"``, ``"anthropic"``). Defaults to the agent's settings when not set.
            llm_model_name (Optional[str]): Override the agent's configured model name for this task only (e.g. ``"gpt-5"``). Defaults to the agent's settings when not set.
            llm_reasoning_effort (Optional[LLMReasoningEffort]): Override the agent's
                reasoning effort for this task only. Defaults to the agent's settings
                when not set.
            harness_cli (Optional[str]): Harness agents only: the CLI this
                conversation runs on (``"claude-code"`` / ``"codex"``). Read on the
                conversation's first task; later tasks inherit it. Ignored for other
                frameworks.
            permission_mode (Optional[str]): Harness agents only: ``"full"`` runs every
                tool. ``"gated"`` waits for a person: Claude Code and OpenCode hold
                the first shell command, file change and web call of a run; Codex holds
                the first shell command and file change; the built-in runner asks only
                by a tool's own rule, as most other tools do. ``"limited"`` holds the same today. Unset
                inherits the conversation's mode, else the agent's default. Ignored for
                other frameworks.
            tool_call_limit (Optional[int]): Cap tool calls for this task only. Defaults
                to the agent's settings when not set.

        Returns:
            Task: Created Task object linked to this agent.
        """
        try:

            headers = {}
            if agent_version:
                headers["x-agent-version"] = str(agent_version)

            client = APIClient(configuration=self.configuration)
            created_task = await client.make_request(
                path=APIRoute.TaskCrud.format(agent_or_task_id=self.id),
                method="POST",
                headers=headers,
                payload={
                    "id": existing_task_id,
                    "input": AgentExecutionInput(
                        text=prompt,
                        files=file_urls,
                        attachments=attachments or [],
                        user=user_details,
                        principal=principal,
                    ).to_request_dict(),
                    "payload_extension": tool_call_payload_extension,
                    "source": source,
                    "worker_id": worker_id,
                    "output_format": output_format,
                    "output_schema": output_schema,
                    "run_locally": run_locally,
                    "events_streaming": events_streaming,
                    "additional_context": additional_context,
                    "instructions_override": instructions_override,
                    "test_run_node_id": test_run_node_id,
                    "user_oidc_token": user_oidc_token,
                    "expected_output": expected_output,
                    "mcp_servers": [server.model_dump() for server in mcp_servers],
                    "triggering_agent_id": triggering_agent_id,
                    "title": title,
                    "think_mode": think_mode.value,
                    "disable_attachment_injection": disable_attachment_injection,
                    "user_tokens": user_tokens,
                    "return_metrics": return_metrics,
                    "llm_model_provider": llm_model_provider,
                    "llm_model_name": llm_model_name,
                    "llm_reasoning_effort": llm_reasoning_effort,
                    "harness_cli": normalize_harness_cli(harness_cli),
                    "permission_mode": normalize_permission_mode(permission_mode),
                    "tool_call_limit": tool_call_limit,
                },
            )
            return Task(**created_task, configuration=self.configuration)
        except Exception as e:
            if isinstance(e, HTTPStatusError):
                raise ModuleException(e.response.status_code, e.response.text)
            raise ModuleException(500, f"Failed to create task - {str(e)}")

    def create_task(self, *args, **kwargs) -> Task:
        """
        Synchronously create a new task for this agent.

        Args:
            *args, **kwargs: Arguments matching acreate_task.

        Returns:
            Task: Created Task object linked to this agent.

        Example:
            >>> task = agent.create_task(prompt="Analyze data files")
        """
        return run_sync(self.acreate_task(*args, **kwargs))

    async def ainvoke_tool(
        self,
        tool: Tool,
        payload: Any,
        payload_extension: Optional[Dict] = {},
        task_id: Optional[str] = None,
        tool_call_id: Optional[str] = None,
    ) -> ToolInvocationResult:
        """
        Asynchronously invoke a specific tool linked to the agent.

        Args:
            tool (Tool): Tool to be invoked during the execution.
            payload (Any): Data payload to be passed to the tool.
            payload_extension (Optional[Dict]): Optional payload extensions.
            task_id (Optional[str]): Related task ID if linked.
            tool_call_id (Optional[str]): Optional tool call identifier.

        Returns:
            ToolInvocationResult: Result object with execution details.
        """
        return await tool.ainvoke(
            agent_id=self.id,
            payload=payload,
            agent_version=self.version,
            payload_extension=payload_extension,
            task_id=task_id,
            tool_call_id=tool_call_id,
        )

    def invoke_tool(self, *args, **kwargs) -> ToolInvocationResult:
        """
        Synchronously invoke a specific tool linked to the agent.

        Args:
            *args, **kwargs: Arguments matching ainvoke_tool.

        Returns:
            ToolInvocationResult: Result object with execution details.

        Example:
            >>> result = agent.invoke_tool(my_tool, payload={"data": "value"})
        """
        return run_sync(self.ainvoke_tool(*args, **kwargs))

    async def aget_knowledge_bases(self) -> List[KnowledgeBase]:
        """
        Asynchronously retrieve all linked knowledge bases for this agent.

        Deprecated: knowledge bases are replaced by the Company Brain; use
        `aget_brains()` for what the agent reads.

        Returns:
            List[KnowledgeBase]: List of linked knowledge bases.

        Example:
            >>> knowledge_bases = await agent.aget_knowledge_bases()
        """
        # the agent runtime still reads its knowledge bases: no deprecation warning here
        kb_modules = KnowledgeBases(configuration=self.configuration, _warn=False)
        tasks = [
            kb_modules.aget(knowledge_base_id=kb.id) for kb in self.knowledge_bases
        ]
        return await asyncio.gather(*tasks)

    def get_knowledge_bases(self) -> List[KnowledgeBase]:
        """
        Synchronously retrieve all linked knowledge bases for this agent.

        Deprecated: use `get_brains()`.

        Returns:
            List[KnowledgeBase]: List of linked knowledge bases.

        Example:
            >>> knowledge_bases = agent.get_knowledge_bases()
        """
        return run_sync(self.aget_knowledge_bases())

    # ---- Company Brain --------------------------------------------------------------------

    def _brain(self) -> Brain:
        return Brain(configuration=self.configuration)

    async def aget_brains(self) -> AgentBrains:
        """
        What this agent reads: the Company Brain toggle, its attached brains and collections.

        The brain answers as the owner of the configured API key, who must be
        able to see this agent. Also refreshes `company_brain_enabled`.

        Returns:
            AgentBrains: `company`, `brains` (brain ids) and `collections`.

        Example:
            >>> brains = await agent.aget_brains()
            >>> print(brains.company, brains.brains, brains.collections)
        """
        attached = await self._brain().aget_agent_brains(self.id)
        self.company_brain_enabled = attached.company
        return attached

    def get_brains(self) -> AgentBrains:
        """Synchronous `aget_brains`."""
        return run_sync(self.aget_brains())

    async def aset_brains(
        self,
        *,
        company: Optional[bool] = None,
        brains: Optional[List[str]] = None,
        collections: Optional[List[str]] = None,
    ) -> AgentBrains:
        """
        Set what this agent reads; saved right away (no `save()` needed).

        Args:
            company (Optional[bool]): Company Brain on or off; None keeps it.
            brains (Optional[List[str]]): Specific brain ids, replacing the
                current list; None keeps it.
            collections (Optional[List[str]]): Collection ids attached straight
                to the agent, replacing the current list; None keeps it.

        Returns:
            AgentBrains: What the agent reads now.
        """
        attached = await self._brain().aset_agent_brains(
            self.id, company=company, brains=brains, collections=collections
        )
        self.company_brain_enabled = attached.company
        return attached

    def set_brains(
        self,
        *,
        company: Optional[bool] = None,
        brains: Optional[List[str]] = None,
        collections: Optional[List[str]] = None,
    ) -> AgentBrains:
        """Synchronous `aset_brains`."""
        return run_sync(
            self.aset_brains(company=company, brains=brains, collections=collections)
        )

    async def aset_company_brain(self, enabled: bool) -> AgentBrains:
        """Turn the Company Brain on or off for this agent; saved right away."""
        return await self.aset_brains(company=enabled)

    def set_company_brain(self, enabled: bool) -> AgentBrains:
        """Synchronous `aset_company_brain`."""
        return run_sync(self.aset_company_brain(enabled))

    async def aattach_brain(
        self, brain: Optional[BrainItem] = None, brain_id: Optional[str] = None
    ) -> AgentBrains:
        """
        Attach a specific brain to this agent, if not attached yet; saved right away.

        Reads the current attachments and writes them back with this one added
        (the API has no atomic attach): concurrent changes to the same agent
        can overwrite each other. The same holds for the other attach/detach helpers.

        Args:
            brain (Optional[BrainItem]): A brain from `Brain.list_brains()`.
            brain_id (Optional[str]): Or its id.
        """
        brain_id = _target_id(brain, brain_id, BrainItem, "brain")
        current = await self.aget_brains()
        if brain_id in current.brains:
            return current
        return await self.aset_brains(
            company=current.company, brains=[*current.brains, brain_id]
        )

    def attach_brain(
        self, brain: Optional[BrainItem] = None, brain_id: Optional[str] = None
    ) -> AgentBrains:
        """Synchronous `aattach_brain`."""
        return run_sync(self.aattach_brain(brain=brain, brain_id=brain_id))

    async def adetach_brain(
        self, brain: Optional[BrainItem] = None, brain_id: Optional[str] = None
    ) -> AgentBrains:
        """Detach a specific brain from this agent; saved right away."""
        brain_id = _target_id(brain, brain_id, BrainItem, "brain")
        current = await self.aget_brains()
        if brain_id not in current.brains:
            return current
        return await self.aset_brains(
            company=current.company,
            brains=[b for b in current.brains if b != brain_id],
        )

    def detach_brain(
        self, brain: Optional[BrainItem] = None, brain_id: Optional[str] = None
    ) -> AgentBrains:
        """Synchronous `adetach_brain`."""
        return run_sync(self.adetach_brain(brain=brain, brain_id=brain_id))

    async def aattach_collection(
        self,
        collection: Optional[Collection] = None,
        collection_id: Optional[str] = None,
    ) -> AgentBrains:
        """
        Attach a collection straight to this agent, if not attached yet; saved right away.

        This is the brain's equivalent of `attach_knowledge_base`: the agent
        reads the collection's documents through the brain.

        Args:
            collection (Optional[Collection]): A collection from `Brain.list_collections()`.
            collection_id (Optional[str]): Or its id.
        """
        collection_id = _target_id(collection, collection_id, Collection, "collection")
        current = await self.aget_brains()
        if collection_id in current.collections:
            return current
        return await self.aset_brains(
            company=current.company,
            brains=current.brains,
            collections=[*current.collections, collection_id],
        )

    def attach_collection(
        self,
        collection: Optional[Collection] = None,
        collection_id: Optional[str] = None,
    ) -> AgentBrains:
        """Synchronous `aattach_collection`."""
        return run_sync(
            self.aattach_collection(collection=collection, collection_id=collection_id)
        )

    async def adetach_collection(
        self,
        collection: Optional[Collection] = None,
        collection_id: Optional[str] = None,
    ) -> AgentBrains:
        """Detach a collection from this agent; saved right away."""
        collection_id = _target_id(collection, collection_id, Collection, "collection")
        current = await self.aget_brains()
        if collection_id not in current.collections:
            return current
        return await self.aset_brains(
            company=current.company,
            brains=current.brains,
            collections=[c for c in current.collections if c != collection_id],
        )

    def detach_collection(
        self,
        collection: Optional[Collection] = None,
        collection_id: Optional[str] = None,
    ) -> AgentBrains:
        """Synchronous `adetach_collection`."""
        return run_sync(
            self.adetach_collection(collection=collection, collection_id=collection_id)
        )

    async def sync_local_tools(self, tools: List[Tool]):
        """
        Asynchronously sync local tools with the backend graph representation.

        Args:
            tools (List[Tool]): List of local tools to sync.
        """
        try:
            client = APIClient(configuration=self.configuration)
            response_data: dict = await client.make_request(
                path=APIRoute.SyncLocalTools.format(agent_id=self.id),
                method="PATCH",
                payload=[
                    tool.model_dump(exclude={"fn", "schema", "configuration"})
                    for tool in tools
                ],
            )
            self.graph = AgentGraph(response_data.get("graph", []))

            # set all local tools as synced
            for tool in tools:
                tool.is_synced = True
        except Exception as e:
            logger.warning(f"Failed to sync local tools - {str(e)}")

    async def aget_db(self, async_db: Optional[bool] = True):
        """
        Asynchronously retrieve the db for this agent.

        Args:
            async_db (Optional[bool]): Should return async database client.

        Returns:
            AsyncPostgresDb|PostgresDb: Initialized (async?) db (Agno PG) for agent sessions.

        Raises:
            NotImplementedError: If the framework does not support storage.
            ImportError: If required dependencies are missing.
            ValueError: If the connection string for storage is invalid.
        """
        framework = Framework.Agno  # will be removed
        if self.framework != framework:
            raise NotImplementedError(
                f"Storage for framework '{self.framework}' is not supported."
            )

        if not self.agno_settings.session_storage:
            raise LookupError("Session storage is not enabled for this agent.")

        try:
            from agno.db.postgres import AsyncPostgresDb, PostgresDb
        except ImportError as e:
            raise ImportError(
                "The 'agno' extras must be installed to use this db. "
                "Run `pip install xpander-sdk[agno]`."
            ) from e

        schema = get_db_schema_name(agent_id=self.id)

        client_type = AsyncPostgresDb if async_db else PostgresDb

        # A database whose password was reset refuses the connection string this process cached (on the
        # Agent and in backend_config_cache for 60s). Then drop that string and its engine and ask the
        # platform once more; any other failure keeps the behaviour it had.
        for attempt in (1, 2):
            connection_string = await self.aget_connection_string()
            if not connection_string or not connection_string.connection_uri.uri:
                raise ValueError("Invalid connection string provided for Agno db.")

            db_url = connection_string.connection_uri.uri.replace(
                "postgresql", "postgresql+psycopg" + ("_async" if async_db else "")
            )

            # Reuse a shared pooled engine (pool_pre_ping + pool_recycle) across tasks
            # instead of letting agno build a fresh default-pool engine per db.
            try:
                from xpander_sdk.utils.db import get_or_create_engine

                engine = get_or_create_engine(db_url, async_engine=bool(async_db))
            except Exception as e:
                # Degrade to agno's own engine so a registry bug can't break task startup.
                logger.warning(
                    f"Shared db engine unavailable, falling back to db_url - {str(e)}"
                )
                return client_type(
                    db_schema=schema,
                    db_url=db_url,
                )

            if attempt == 1 and await _db_refuses_login(engine, async_db=bool(async_db)):
                logger.warning(
                    f"Agent {self.id} db refused its stored credentials; dropping the cached connection "
                    "string and asking the platform once more"
                )
                from xpander_sdk.utils.db import discard_engine

                discard_engine(db_url, async_engine=bool(async_db))
                _forget_connection_string(self)
                continue

            return client_type(
                db_schema=schema,
                db_engine=engine,
            )

        raise ValueError("Invalid connection string provided for Agno db.")  # pragma: no cover  (the loop always returns)

    def get_db(self) -> Any:
        """
        Synchronously retrieve the db for this agent.

        Returns:
            Any: Initialized db for agent sessions.

        Example:
            >>> db = agent.get_db()
        """
        return run_sync(self.aget_db(async_db=False))

    @computed_field
    @property
    def search_knowledge(self) -> bool:
        """
        Check if any knowledge bases are linked to this agent.

        Returns:
            bool: True if one or more knowledge bases are linked, otherwise False.
        """
        return len(self.knowledge_bases) != 0

    @computed_field
    @property
    def is_a_team(self) -> bool:
        """
        Check if this agent run in Team mode

        Returns:
            bool: True if has sub agents, otherwise False.
        """
        return self.graph.sub_agents and len(self.graph.sub_agents) != 0

    def knowledge_bases_retriever(
        self,
    ) -> Callable[[str, Optional[Any], int], asyncio.Future]:
        """
        Retrieve callable to perform search within linked knowledge bases.

        Returns:
            Callable[[str, Optional[Any], int], asyncio.Future]: Function to execute a search query.
        """

        def search(
            query: str, agent: Optional[Any] = None, num_documents: int = 5, **kwargs
        ) -> Optional[List[dict]]:
            """
            Perform search across all linked knowledge bases for a query.

            Args:
                query (str): Search query string.
                agent (Optional[Any]): Optional agent context to refine query.
                num_documents (int): Number of top documents to retrieve.

            Returns:
                Optional[List[dict]]: Top matching documents from knowledge bases.
            """
            try:
                num_documents = num_documents or 10
                all_results: List[KnowledgeBaseSearchResult] = []
                # Retrieve all the agent's knowledge bases
                agents_kbs = self.get_knowledge_bases()

                # Launch concurrent searches
                for kb in agents_kbs:
                    all_results.extend(
                        kb.search(search_query=query, top_k=num_documents)
                    )

                # Sort by score descending and return top N
                sorted_results = heapq.nlargest(
                    num_documents, all_results, key=lambda x: x.score
                )

                return [result.model_dump() for result in sorted_results]

            except Exception as e:
                logger.error(f"Error during vector database search: {str(e)}")
                return []

        return search

    @computed_field
    @property
    def is_active(self) -> bool:
        """
        Check if the agent is active.

        Returns:
            bool: True if the agent is active, False if not.
        """
        return self.status == AgentStatus.ACTIVE

    async def aget_user_sessions(self, user_id: str):
        """
        Asynchronously retrieve all user sessions associated with this agent.

        This method loads all saved session records linked to the specified user ID from
        the agent's db. It is only supported for agents using the Agno framework
        with session storage enabled.

        Args:
            user_id (str): Identifier of the user whose sessions are to be retrieved.

        Returns:
            Any: A list of session records associated with the user.

        Raises:
            NotImplementedError: If the agent framework does not support session storage.
            LookupError: If session storage is not enabled for this agent.
            ImportError: If required dependencies for Agno storage are not installed.
            ValueError: If the agent connection string is invalid.

        Example:
            >>> sessions = await agent.aget_user_sessions(user_id="user_123")
        """
        db = await self.aget_db(async_db=True)
        from agno.db import SessionType

        sessions = await db.get_sessions(
            user_id=user_id,
            limit=50,
            session_type=SessionType.TEAM if self.is_a_team else SessionType.AGENT,
        )
        return sessions

    def get_user_sessions(self, user_id: str):
        """
        Synchronously retrieve all user sessions associated with this agent.

        This method wraps the asynchronous `aget_user_sessions` method and returns the result
        in a synchronous context. It loads session data for a given user ID from the agent's db.

        Args:
            user_id (str): Identifier of the user whose sessions are to be retrieved.

        Returns:
            Any: A list of sessions related to the given user.

        Example:
            >>> sessions = agent.get_user_sessions(user_id="user_123")
        """
        return run_sync(self.aget_user_sessions(user_id=user_id))

    async def aget_session(self, session_id: str):
        """
        Asynchronously retrieve a single session by its session ID.

        This method accesses the agent's db and loads the session record
        corresponding to the given session ID. It is only supported for agents using
        the Agno framework with session storage enabled.

        Args:
            session_id (str): Unique identifier of the session to retrieve.

        Returns:
            Any: A single session record if found, or None if the session does not exist.

        Raises:
            NotImplementedError: If the agent framework does not support session storage.
            LookupError: If session storage is not enabled for this agent.
            ImportError: If required dependencies for Agno storage are not installed.
            ValueError: If the agent connection string is invalid.

        Example:
            >>> session = await agent.aget_session(session_id="sess_456")
        """
        db = await self.aget_db(async_db=True)
        from agno.db import SessionType

        return await db.get_session(
            session_id=session_id,
            session_type=SessionType.TEAM if self.is_a_team else SessionType.AGENT,
        )

    def get_session(self, session_id: str):
        """
        Synchronously retrieve a single session by its session ID.

        This method wraps the asynchronous `aget_session` and returns the result
        in a synchronous context. It retrieves the session record from the agent's
        db using the given session ID.

        Args:
            session_id (str): Unique identifier of the session to retrieve.

        Returns:
            Any: A single session record if found, or None if the session does not exist.

        Example:
            >>> session = agent.get_session(session_id="sess_456")
        """
        return run_sync(self.aget_session(session_id=session_id))

    async def adelete_session(self, session_id: str):
        """
        Asynchronously delete a session by its session ID.

        This method removes a specific session record from the agent's db
        based on the provided session ID. It is only supported for agents using the
        Agno framework with session storage enabled.

        Args:
            session_id (str): Unique identifier of the session to delete.

        Raises:
            NotImplementedError: If the agent framework does not support session storage.
            LookupError: If session storage is not enabled for this agent.
            ImportError: If required dependencies for Agno storage are not installed.
            ValueError: If the agent connection string is invalid.

        Example:
            >>> await agent.adelete_session(session_id="sess_456")
        """
        db = await self.aget_db(async_db=True)
        await db.delete_session(session_id=session_id)

    def delete_session(self, session_id: str):
        """
        Synchronously delete a session by its session ID.

        This method wraps the asynchronous `adelete_session` and removes the session
        record from the agent's db in a synchronous context.

        Args:
            session_id (str): Unique identifier of the session to delete.

        Example:
            >>> agent.delete_session(session_id="sess_456")
        """
        return run_sync(self.adelete_session(session_id=session_id))

    def attach_knowledge_base(
        self,
        knowledge_base: Optional[KnowledgeBase] = None,
        knowledge_base_id: Optional[str] = None,
    ) -> None:
        """
        Attach a knowledge base to the agent if it is not already linked.

        Deprecated: knowledge bases are replaced by the Company Brain; use
        `attach_collection` / `attach_brain` (saved right away) instead.

        This method ensures that a knowledge base is associated with the agent, either
        via a `KnowledgeBase` instance or a raw ID. It avoids duplicate links by checking
        for existing associations.

        Args:
            knowledge_base (Optional[KnowledgeBase]): The KnowledgeBase instance to attach.
            knowledge_base_id (Optional[str]): The unique identifier of the knowledge base.

        Raises:
            ValueError: If neither a knowledge base nor an ID is provided.
            TypeError: If a provided knowledge base is not a valid `KnowledgeBase` instance.

        Example:
            >>> agent.attach_knowledge_base(knowledge_base_id="kb_12345")
            >>> agent.attach_knowledge_base(knowledge_base=my_kb_instance)

        Note:
            This change only affects the runtime instance of the agent.
            To persist changes, an explicit save or sync must be called.
        """
        if not knowledge_base and not knowledge_base_id:
            raise ValueError(
                "You must provide either a knowledge_base instance or a knowledge_base_id."
            )

        if knowledge_base:
            if not isinstance(knowledge_base, KnowledgeBase):
                raise TypeError(
                    "Expected 'knowledge_base' to be an instance of KnowledgeBase."
                )
            knowledge_base_id = knowledge_base.id

        if not any(kb.id == knowledge_base_id for kb in self.knowledge_bases):
            self.knowledge_bases.append(AgentKnowledgeBase(id=knowledge_base_id))

    @computed_field
    @property
    def strands_tools(self) -> List[Any]:
        tools = []
        for _tool in self.tools.list:

            def make_tool(_tool_def: Tool):
                async def invoke(payload: dict):
                    return await _tool_def.ainvoke(
                        task_id=(
                            self.configuration.state.task.id
                            if self.configuration.state.task
                            else None
                        ),
                        agent_id=self.id,
                        agent_version=self.version,
                        payload=payload,
                        configuration=_tool.configuration,
                    )

                return invoke

            tools.append(
                strands_tool(
                    func=make_tool(_tool),
                    name=_tool.id,
                    description=_tool.description,
                    inputSchema={
                        "json": {
                            "type": "object",
                            "properties": {"payload": _tool.parameters},
                            "required": ["payload"],
                        }
                    },
                )
            )

        return tools

    @computed_field
    @property
    def sanitized_name(self) -> str:
        # Replace invalid characters with underscores
        sanitized = re.sub(r"[^A-Za-z0-9_]", "_", self.name)

        # If the first character is invalid, prefix with underscore
        if not re.match(r"[A-Za-z_]", sanitized):
            sanitized = "_" + sanitized

        # Prevent empty result
        if not sanitized:
            sanitized = "_agent"

        return sanitized

    @computed_field
    @property
    def openai_agents_sdk_tools(self) -> List[Any]:
        return get_openai_agents_sdk_tools(self)
