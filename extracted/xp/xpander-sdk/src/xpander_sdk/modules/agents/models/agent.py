"""
Agent models and configuration classes for the xpander.ai SDK.

This module contains all data models and enums related to agent creation,
configuration, and management within the xpander.ai Backend-as-a-Service platform.
"""

from dataclasses import dataclass
from enum import Enum
import re
from typing import Annotated, Dict, List, Literal, Optional, Type
from pydantic import BaseModel, BeforeValidator, computed_field, field_validator

from xpander_sdk.models.orchestrations import (
    DuplicationPreventionSettings,
    OrchestrationIterativeStrategy,
    OrchestrationRetryStrategy,
    OrchestrationStopStrategy,
)
from xpander_sdk.models.shared import XPanderSharedModel
from xpander_sdk.modules.tools_repository.models.mcp import MCPServerDetails


class AgentDeploymentType(str, Enum):
    """
    Enumeration of supported deployment types for agents.

    Values:
        Serverless: Serverless agent.
        Container: Containerized agent.
    """

    Serverless = "serverless"
    Container = "container"


class AgentStatus(str, Enum):
    """
    Enumeration of possible agent statuses.

    Values:
        DRAFT: Agent is in a draft state and not yet active.
        ACTIVE: Agent is active and operational, ready to handle tasks.
        INACTIVE: Agent is inactive and not operational.
    """

    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"


class AgentInstructions(BaseModel):
    """
    Model for agent instructions and configuration.

    This model defines the instructions and goals that guide an agent's behavior,
    including role definitions, goals, and general guidance.

    Attributes:
        role (List[str]): List of role-specific instructions for the agent.
        goal (List[str]): List of goals the agent should achieve.
        general (str): General instructions or description for the agent.
        dynamic_prompt_enabled (Optional[bool]): Whether the dynamic prompt code runs
            at prompt-build time.
        dynamic_prompt_code (Optional[str]): User Python defining
            ``xpander_dynamic_prompt() -> str``; its returned string is added to
            the system prompt. Mirrors ``AIAgentInstructions`` in xpander_dev_utils.
        dynamic_prompt_position (Optional[Literal]): Where the returned string is
            placed relative to the system prompt: ``"before"`` or ``"after"``.
    """

    role: List[str] = []
    goal: List[str] = []
    general: str = ""
    dynamic_prompt_enabled: Optional[bool] = False
    dynamic_prompt_code: Optional[str] = None
    dynamic_prompt_position: Optional[Literal["before", "after"]] = "after"

    @computed_field
    @property
    def description(self) -> str:
        """
        Get the general description of the agent.

        Returns:
            str: The general instructions/description.
        """
        return self.general

    def _blocks(self, with_description: bool = False) -> str:
        """Render only the non-empty instruction blocks, so a consolidated single-field agent doesn't emit empty <instructions>/<goals> wrappers."""
        parts: List[str] = []
        if with_description and self.general:
            parts.append(f"        <description>\n            {self.description}\n        </description>")
        if self.role:
            parts.append(f"        <instructions>\n            {self.role}\n        </instructions>")
        if self.goal:
            parts.append(f"        <goals>\n            {self.goal_str}\n        </goals>")
        return ("\n" + "\n".join(parts) + "\n        ") if parts else ""

    @computed_field
    @property
    def instructions(self) -> str:
        """
        Get the role-specific instructions for the agent.

        Returns:
            List[str]: List of role instructions.
        """
        return self._blocks()

    @computed_field
    @property
    def full(self) -> str:
        """
        Get the role-specific instructions for the agent.

        Returns:
            List[str]: List of role instructions.
        """
        return self._blocks(with_description=True)

    @computed_field
    @property
    def goal_str(self) -> str:
        """
        Get goals as a newline-separated string.

        Returns:
            str: Goals joined with newlines, or empty string if no goals.
        """
        return "\n".join(self.goal) if self.goal and isinstance(self.goal, list) else ""


class SourceNodeType(str, Enum):
    """
    Enumeration of source node types for agent graphs.

    Values:
        WORKBENCH: Workbench-based source node.
        SDK: SDK-based source node.
        TASK: Task-based source node.
        ASSISTANT: Assistant-based source node.
        WEBHOOK: Webhook-triggered source node.
        MCP: Model Context Protocol source node.
        A2A: Agent-to-Agent communication source node.
        TELEGRAM: Telegram bots integration.
        SLACK: Slackbots integration.
        EMAIL: Inbound email trigger source node.
        API: REST API / SDK task trigger source node.
        SURFACE_APP: A Surface App button run (attended; the clicker is the principal).
    """

    WORKBENCH = "workbench"
    SDK = "sdk"
    TASK = "task"
    ASSISTANT = "assistant"
    WEBHOOK = "webhook"
    MCP = "mcp"
    A2A = "a2a"
    TELEGRAM = "telegram"
    SLACK = "slack"
    EMAIL = "email"
    API = "api"
    SURFACE_APP = "surface_app"


class AgentSourceNode(BaseModel):
    """
    Model for agent source nodes in the execution graph.

    Attributes:
        id (Optional[str]): Unique identifier for the source node.
        type (SourceNodeType): Type of the source node.
        targets (Optional[List[str]]): List of target node IDs.
        metadata (Optional[Dict]): Additional metadata for the source node.
    """

    id: Optional[str] = None
    type: SourceNodeType
    targets: Optional[list[str]] = None
    metadata: Optional[Dict] = {}


class AgentAccessScope(str, Enum):
    """
    Enumeration of agent access scopes.

    Values:
        Personal: Agent is accessible only to the creator.
        Organizational: Agent is accessible to the entire organization.
        Project: Agent is accessible to the members of its project.
    """

    Personal = "personal"
    Organizational = "organizational"
    Project = "project"


def _known_access_scope(value: object) -> object:
    """Read an unknown scope as unset, so a newer platform scope never fails loading."""
    if isinstance(value, str) and value not in AgentAccessScope._value2member_map_:
        return None
    return value


AccessScope = Annotated[
    Optional[AgentAccessScope], BeforeValidator(_known_access_scope)
]


class AgentGraphItemType(str, Enum):
    """
    Enumeration of agent graph item types.

    Values:
        SOURCE_NODE: Entry point for agent execution.
        AGENT: Standard agent node.
        WORKFLOW: Workflow node.
        TOOL: Tool or function node.
        HUMAN_IN_THE_LOOP: Human approval/interaction node.
        SLEEP: Allow the agent to sleep between iterations.
        CUSTOM_AGENT: Custom agent implementation.
        STORAGE: Data storage node.
        CODING_AGENT: Specialized coding agent.
        MCP: Model Context Protocol node.
        LOCAL_DB: Local DB
        SKILLS: Skills list
        A2A: A remote A2A agent from the Skills Registry.
    """

    SOURCE_NODE = "source_node"
    AGENT = "agent"
    WORKFLOW = "workflow"
    TOOL = "tool"
    HUMAN_IN_THE_LOOP = "human_in_the_loop"
    SLEEP = "xpsleep-agent-delay"
    CUSTOM_AGENT = "custom_agent"
    STORAGE = "storage"
    CODING_AGENT = "coding_agent"
    MCP = "mcp"
    LOCAL_DB = "local_db"
    SKILLS = "skills"
    A2A = "a2a"


class AgentGraphItemSubType(str, Enum):
    """
    Enumeration of agent graph item subtypes.

    Values:
        SDK: SDK-based implementation.
        TASK: Task-based implementation.
        ASSISTANT: Assistant-based implementation.
        WEBHOOK: Webhook-triggered implementation.
        OPERATION: Operation-based tool.
        CUSTOM_FUNCTION: Custom function tool.
        LOCAL_TOOL: Local tool implementation.
    """

    # Source node subtypes
    SDK = "sdk"
    TASK = "task"
    ASSISTANT = "assistant"
    WEBHOOK = "webhook"

    # Tool subtypes
    OPERATION = "operation"
    CUSTOM_FUNCTION = "custom_function"
    LOCAL_TOOL = "local_tool"


class AgentGraphItemAdvancedFilteringOption(BaseModel):
    """
    Model for advanced filtering options in agent graph items.

    Attributes:
        returnables (Optional[List[str]]): List of returnable fields.
        searchables (Optional[List[str]]): List of searchable fields.
        globally_enabled (Optional[bool]): Whether filtering is globally enabled.
    """

    returnables: Optional[List[str]] = None
    searchables: Optional[List[str]] = None
    globally_enabled: Optional[bool] = False


class AgentGraphItemSchema(BaseModel):
    """
    Model for defining input/output schemas for agent graph items.

    Attributes:
        input (Optional[dict]): Input schema definition.
        output (Optional[dict]): Output schema definition.
    """

    input: Optional[dict] = None
    output: Optional[dict] = None


class AgentHITLType(str, Enum):
    """
    Enumeration of Human-in-the-Loop integration types.

    Values:
        SLACK: Slack integration for human approval.
    """

    SLACK = "slack"


class AgentToolApprovalApprovers(BaseModel):
    """Who may authorize a gated tool call: named people, named groups, or both."""

    user_ids: Optional[List[str]] = None
    group_ids: Optional[List[str]] = None


class AgentGraphItemHITLSettings(BaseModel):
    """
    Model for Human-in-the-Loop settings in agent graph items.

    Attributes:
        title (Optional[str]): Title for the HITL request.
        description (Optional[str]): Description of what requires approval.
        recipients (Optional[List[str]]): List of recipient IDs for approval requests.
        hitl_type (Optional[AgentHITLType]): Type of HITL integration.
        slack_app (Optional[str]): Slack app identifier for notifications.
        should_approve_with_current_user (Optional[bool]): Whether to auto-approve with current user.
        approve_once_per_run (Optional[bool]): One approval covers the tool for the rest of the task.
        tool_names (Optional[List[str]]): MCP only - gate just these of the server's tools,
            by unprefixed name. None or an empty list gates every tool the server exposes.
    """

    title: Optional[str] = None
    description: Optional[str] = None
    recipients: Optional[List[str]] = None
    hitl_type: Optional[AgentHITLType] = None
    slack_app: Optional[str] = None
    should_approve_with_current_user: Optional[bool] = True
    enabled: Optional[bool] = False
    approvers: Optional[AgentToolApprovalApprovers] = None
    on_deny: Optional[str] = "continue"
    allowed_scopes: Optional[List[str]] = None
    approve_once_per_run: Optional[bool] = False
    timeout_seconds: Optional[int] = None
    channels: Optional[List[str]] = None
    tool_names: Optional[List[str]] = None


class AgentGraphItemA2ARegistrySettings(BaseModel):
    """
    Model for a remote A2A agent attached from the Skills Registry.

    Attributes:
        registry_id (str): The id of the A2A registry entry the graph item calls.
    """

    registry_id: str


class AgentGraphItemCodingAgentSettings(BaseModel):
    """
    Model for coding agent specific settings.

    Attributes:
        type (Optional[Literal["codex"]]): Type of coding agent, defaults to "codex".
    """

    type: Optional[Literal["codex"]] = "codex"


class AgentGraphItemSkillsSettings(BaseModel):
    enabled_skills: Optional[List[str]] = []


class AgentGraphItemSettings(BaseModel):
    """
    Comprehensive settings model for agent graph items.

    This model consolidates all possible settings for different types of
    agent graph items, including instructions, schemas, and specialized configurations.

    Attributes:
        instructions (Optional[str]): Specific instructions for this graph item.
        description (Optional[str]): Description of the graph item's purpose.
        schemas (Optional[AgentGraphItemSchema]): Input/output schemas.
        advanced_filtering_options (Optional[AgentGraphItemAdvancedFilteringOption]): Advanced filtering settings.
        hitl_options (Optional[AgentGraphItemHITLSettings]): Human-in-the-loop settings.
        coding_agent_settings (Optional[AgentGraphItemCodingAgentSettings]): Coding agent specific settings.
        mcp_settings (Optional[MCPServerDetails]): Model Context Protocol settings.
        skills_settings (Optional[AgentGraphItemSkillsSettings]): Optional skills settings.
        a2a_settings (Optional[AgentGraphItemA2ARegistrySettings]): The A2A registry entry of an a2a item.
    """

    instructions: Optional[str] = None
    description: Optional[str] = None
    schemas: Optional[AgentGraphItemSchema] = None
    advanced_filtering_options: Optional[AgentGraphItemAdvancedFilteringOption] = None
    hitl_options: Optional[AgentGraphItemHITLSettings] = None
    coding_agent_settings: Optional[AgentGraphItemCodingAgentSettings] = None
    mcp_settings: Optional[MCPServerDetails] = None
    skills_settings: Optional[AgentGraphItemSkillsSettings] = None
    a2a_settings: Optional[AgentGraphItemA2ARegistrySettings] = None


class AgentGraphItem(BaseModel):
    """
    Model representing a single item in an agent's execution graph.

    This model defines a node in the agent's execution graph, including its
    configuration, connections, and processing settings.

    Attributes:
        id (Optional[str]): Unique identifier for the graph item.
        item_id (str): Reference ID for the underlying item.
        name (Optional[str]): Human-readable name for the graph item.
        type (AgentGraphItemType): Type of the graph item.
        sub_type (Optional[AgentGraphItemSubType]): Subtype for more specific categorization.
        targets (List[str]): List of target graph item IDs for execution flow.
        settings (Optional[AgentGraphItemSettings]): Configuration settings for the item.
        is_first (Optional[bool]): Whether this is the first item in the execution graph.
    """

    id: Optional[str] = None
    item_id: str
    name: Optional[str] = None
    type: AgentGraphItemType
    sub_type: Optional[AgentGraphItemSubType] = None
    targets: List[str]
    settings: Optional[AgentGraphItemSettings] = None
    is_first: Optional[bool] = False


class LLMReasoningEffort(str, Enum):
    Low = "low"
    Medium = "medium"
    High = "high"
    XHigh = "xhigh"


class AgentType(str, Enum):
    """
    Enumeration of agent types.

    Values:
        Manager: Agent that manages and coordinates other agents.
        Regular: Standard agent for individual task execution.
        A2A: Retired; kept so agents stored with it still load.
        Curl: Retired; kept so agents stored with it still load.
        Orchestration: marks the agent as an Orchestration object.
    """

    Manager = "manager"
    Regular = "regular"
    A2A = "a2a"
    Curl = "curl"
    Orchestration = "orchestration"


@dataclass
class ConnectionURIResponse:
    """
    Data class for database connection URI responses.

    Attributes:
        uri (str): The database connection URI string.
    """

    uri: str


class StreamingSpecResponse(BaseModel):
    """
    Response model for the streaming spec check.

    Attributes:
        url (Optional[str]): The streaming URL for the agent, or None if not available.
        api_key (Optional[str]): API key to authenticate with the container's /invoke endpoint.
    """

    url: Optional[str] = None
    api_key: Optional[str] = None


class DatabaseConnectionString(BaseModel):
    """
    Model for database connection string configuration.

    Attributes:
        id (str): Unique identifier for the connection.
        name (str): Human-readable name for the connection.
        organization_id (Optional[str]): Organization ID associated with the connection.
        connection_uri (Optional[ConnectionURIResponse]): Connection URI details.
    """

    id: str
    name: str
    organization_id: Optional[str] = None
    connection_uri: Optional[ConnectionURIResponse] = None


class AgentOutput(BaseModel):
    """
    Model for agent output configuration and formatting.

    Attributes:
        output_schema (Optional[Type[BaseModel]]): Pydantic model for structured output validation.
        is_markdown (Optional[bool]): Whether output should be formatted as Markdown.
        use_json_mode (Optional[bool]): Whether to use JSON mode for output formatting.
    """

    output_schema: Optional[Type[BaseModel]] = None
    is_markdown: Optional[bool] = False
    use_json_mode: Optional[bool] = False


ENV_NAME_PATTERN = re.compile(r"^[A-Z_][A-Z0-9_]*$")


class SecretKind(str, Enum):
    """
    Enumeration of how a required secret reaches the agent runtime.

    Values:
        EnvSecret: Injected as an environment variable.
        EnvFile: Written to a file whose path is exposed through the environment.
        Credential: A vendor credential bound per user or shared by the organization.
        OAuth: A token an OAuth connection saved to the vault.
    """

    EnvSecret = "env_secret"
    EnvFile = "env_file"
    Credential = "credential"
    OAuth = "oauth"


class SecretVendor(str, Enum):
    """
    Enumeration of vendors a credential-kind required secret can target.

    Values:
        GitHub: GitHub personal access token.
        GitLab: GitLab personal access token.
        Bitbucket: Bitbucket access token.
        Generic: Any other token or key.
    """

    GitHub = "github"
    GitLab = "gitlab"
    Bitbucket = "bitbucket"
    Generic = "generic"


class RequiredSecretScope(str, Enum):
    """
    Enumeration of who supplies a required secret.

    Values:
        Shared: One organization-level value serves every user of the agent.
        PerUser: Each user binds their own value.
    """

    Shared = "shared"
    PerUser = "per_user"


class RequiredSecret(XPanderSharedModel):
    """
    One secret an agent declares it needs, by env name; never carries a value.

    Attributes:
        env_name (str): Environment variable name, upper snake case.
        kind (SecretKind): How the value reaches the runtime.
        vendor (Optional[SecretVendor]): Vendor for credential-kind secrets.
        description (Optional[str]): Human-readable purpose.
        required (bool): Whether the agent refuses to run without it.
        scope (RequiredSecretScope): Shared across the organization or per user.
    """

    env_name: str
    kind: SecretKind = SecretKind.EnvSecret
    vendor: Optional[SecretVendor] = None
    description: Optional[str] = None
    required: bool = True
    scope: RequiredSecretScope = RequiredSecretScope.Shared

    @field_validator("env_name")
    @classmethod
    def _validate_env_name(cls, value: str) -> str:
        if not ENV_NAME_PATTERN.fullmatch(value):
            raise ValueError(
                "env_name must be an upper-case env var name such as GITHUB_TOKEN"
            )
        return value


class TaskLevelStrategies(XPanderSharedModel):
    """
    Configuration object for task-level execution strategies.

    This model groups optional strategy configurations that control how a task is
    executed and managed over time, including retries, iterative execution,
    stopping conditions, and daily run limits.

    Attributes:
        retry_strategy:
            Optional retry policy configuration that defines how the task should
            behave when execution fails (e.g., max attempts, backoff rules).

        iterative_strategy:
            Optional iterative execution configuration for tasks that may run in
            repeated cycles/steps until completion or a stop condition is met.

        stop_strategy:
            Optional stopping policy configuration that defines when the task
            should stop running (e.g., timeout, max iterations, success criteria).

        max_runs_per_day:
            Optional limit on how many times the task is allowed to run within a
            24-hour period. If not set, no explicit daily limit is enforced.

        agentic_context_enabled:
            if agentic memory is enabled and accesible to the executor.

        slackbot_formatting_instructions:
            Optional SlackBot formatting instructions

        no_model:
            The workflow runs with no model: a run that has a step needing one is refused,
            and no step calls a model.
    """

    retry_strategy: Optional[OrchestrationRetryStrategy] = None
    iterative_strategy: Optional[OrchestrationIterativeStrategy] = None
    stop_strategy: Optional[OrchestrationStopStrategy] = None
    max_runs_per_day: Optional[int] = None
    agentic_context_enabled: Optional[bool] = False
    duplication_prevention: Optional[DuplicationPreventionSettings] = None
    slackbot_formatting_instructions: Optional[str] = None
    no_model: Optional[bool] = False
