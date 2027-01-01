"""
xpander.ai SDK - Backend-as-a-Service for AI Agents.

This SDK provides comprehensive tools for building, deploying, and managing AI agents
with xpander.ai's Backend-as-a-Service infrastructure. It includes modules for agent
management, task execution, tools repository, knowledge bases, and event handling.

Main Components:
    - Agents: Create and manage AI agents
    - Tasks: Handle task execution and management
    - ToolsRepository: Manage agent tools and integrations
    - Brain: Ask the Company Brain and manage collections, documents and brains
    - KnowledgeBases: Deprecated, replaced by Brain
    - Events: Event-driven programming with decorators

For more information, visit: https://xpander.ai
"""

__version__ = "2.2.6"

# Backend-related imports
from .modules.backend.backend_module import Backend
from .modules.backend.decorators.on_auth_event import on_auth_event

# Agent-related imports
from .modules.agents.agents_module import Agents, Agent, AgentsListItem
from .modules.agents.models.agent import AgentDeploymentType

# Task-related imports
from .modules.tasks.tasks_module import Tasks, Task, TasksListItem, AgentExecutionStatus
from .modules.tasks.sub_modules.task import TaskUpdateEvent
from .models.events import TaskUpdateEventType
from .modules.events.events_module import Events
from xpander_sdk.modules.events.decorators.on_task import on_task
from xpander_sdk.modules.events.decorators.on_boot import on_boot
from xpander_sdk.modules.events.decorators.on_shutdown import on_shutdown
from xpander_sdk.modules.events.decorators.on_tool import (
    on_tool_before,
    on_tool_after,
    on_tool_error,
)

# Tools and repository imports
from .modules.tools_repository.tools_repository_module import ToolsRepository, Tool
from .modules.tools_repository.models.tool_invocation_result import ToolInvocationResult
from .modules.tools_repository.utils.schemas import build_model_from_schema
from .models.principal import Principal, PrincipalKind
from .models.user import User
from xpander_sdk.modules.tools_repository.decorators.register_tool import register_tool
from xpander_sdk.modules.tools_repository.models.mcp import (
    MCPServerDetails,
    MCPServerType,
    MCPServerAuthType,
    MCPServerSSOTokenMode,
    MCPServerTransport,
)

# Company Brain imports
from xpander_sdk.modules.brain.brain_module import Brain
from xpander_sdk.modules.brain.models.brain import (
    AgentBrains,
    BrainAskResult,
    BrainConflict,
    BrainDocument,
    BrainItem,
    BrainReadResult,
    Citation,
    Collection,
    Passage,
)

# Knowledge base imports (deprecated: use Brain)
from xpander_sdk.modules.knowledge_bases.knowledge_bases_module import (
    KnowledgeBase,
    KnowledgeBases,
)

# Configuration and shared models
from .models.configuration import Configuration
from .models.shared import OutputFormat, Tokens

# Plan enforcement constant
from .modules.events.events_module import MAX_PLAN_RETRIES
from .utils.answer_guards import PROMISE_CONTINUATION_NUDGE, is_promise_only_answer

# Exceptions
from .exceptions.module_exception import ModuleException, ProviderUnreachableError

__all__ = [
    # xpander.ai Backend
    "Backend",
    "on_auth_event",
    # Agent management
    "Agents",
    "Agent",
    "AgentsListItem",
    "AgentExecutionStatus",
    "AgentDeploymentType",
    # Task management
    "Tasks",
    "Task",
    "TasksListItem",
    "TaskUpdateEvent",
    "TaskUpdateEventType",
    "Events",
    "on_task",
    "on_boot",
    "on_shutdown",
    # Tools and repository
    "ToolsRepository",
    "Tool",
    "ToolInvocationResult",
    "MCPServerDetails",
    "MCPServerType",
    "MCPServerAuthType",
    "MCPServerSSOTokenMode",
    "MCPServerTransport",
    "register_tool",
    "build_model_from_schema",
    "on_tool_before",
    "on_tool_after",
    "on_tool_error",
    # Company Brain
    "Brain",
    "AgentBrains",
    "BrainAskResult",
    "BrainConflict",
    "BrainDocument",
    "BrainItem",
    "BrainReadResult",
    "Citation",
    "Collection",
    "Passage",
    # Knowledge bases (deprecated: use Brain)
    "KnowledgeBases",
    "KnowledgeBase",
    # Configuration and shared
    "Configuration",
    "OutputFormat",
    "Principal",
    "PrincipalKind",
    "User",
    "Tokens",
    # Plan enforcement
    "MAX_PLAN_RETRIES",
    "PROMISE_CONTINUATION_NUDGE",
    "is_promise_only_answer",
    # Exceptions
    "ModuleException",
    "ProviderUnreachableError",
]
