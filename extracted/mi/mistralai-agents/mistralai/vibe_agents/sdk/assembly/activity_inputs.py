"""What a Workflow activity of an authored tool, Hook or connector gets from the Session's definition.

Each activity gets only what rebuilding and calling its row reads, never the whole definition: the
definition holds the agent's instructions and every tool, and an activity's input repeats in the
Session's history at each call. A field a reader needs must be on its input type, so the worker
cannot read a default in place of the Session's value.
"""

from collections.abc import Sequence

from pydantic import BaseModel, ConfigDict, Field

from mistralai.vibe.harness.app_server.session import HookDefinition, ToolDefinition
from mistralai.vibe.harness.runtime.capabilities import MistralConnectorConfiguration
from mistralai.vibe.harness.runtime.configuration import build_capability_configuration_from_agent_config
from mistralai.vibe.harness.runtime.hosts.workflows.harness_definition import (
    WorkflowCapabilityDefinition,
    WorkflowConnectorDefinition,
    WorkflowConnectorDiscovery,
    WorkflowHarnessDefinition,
)
from mistralai.vibe_agents.sdk.assembly import effective_settings
from mistralai.vibe_agents.sdk.assembly.connectors import UnifiedSearchConnector
from mistralai.vibe_agents.session_workflow.agent_settings import AgentSettings


class _AuthoredCallableInput(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    capability_provider_id: str = Field(min_length=1)
    session_id: str | None
    binding_id: str = Field(min_length=1)
    settings: AgentSettings
    """What ``experimental.agent_settings(ctx)`` returns: ``effective_settings.of_definition`` of the Session."""


class ToolActivityInput(_AuthoredCallableInput):
    """What the activity of one authored tool call reads."""

    tool: ToolDefinition


class HookActivityInput(_AuthoredCallableInput):
    """What the activity of one Hook or guardrail call reads."""

    hook: HookDefinition
    max_iterations: int | None


type CallableActivityInput = ToolActivityInput | HookActivityInput


class ConnectorActivityInput(BaseModel):
    """What the MCP and connector activities read: the connector declarations, never a tool or Hook row."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    connectors: MistralConnectorConfiguration | None
    connector_resources: tuple[WorkflowConnectorDefinition, ...]
    connector_discovery: WorkflowConnectorDiscovery | None
    credential_connector_names: tuple[str, ...]
    session_id: str | None
    """The Session a gateway connector call names in its request `_meta`."""
    unified_search_connectors: tuple[UnifiedSearchConnector, ...] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    """The connectors a unified search call searches, as the Workflow read them from the Session: set only on such a
    call. The activity's connector resource is new, so it could only list the user's catalog, not what the Session
    mounted."""


def declared_rows(
    definition: WorkflowHarnessDefinition,
) -> tuple[dict[str, ToolDefinition], dict[str, HookDefinition]]:
    """The tools and the Hooks, guardrails included, that ``definition``'s own layer declares, by binding id.

    A row the layer does not declare belongs to another agent of the tree and is never bound here.
    """

    config = definition.agent_config
    tools = {tool.binding_reference.id: tool for tool in config.tools}
    hooks = {hook.binding_reference.id: hook for hook in (*config.guardrails, *config.hooks)}
    return tools, hooks


def missing_activity_input(
    definition: WorkflowHarnessDefinition, capability: WorkflowCapabilityDefinition
) -> ValueError:
    """The error for a bound tool or Hook row that ``callable_activity_inputs`` gave no input."""

    if definition.capability_provider_id is None:
        return ValueError(
            "Workflow Harness definition has no capability provider ID; "
            "deploy the Workflow again before executing capabilities"
        )
    return ValueError(
        f"Capability {capability.binding_id!r} of kind {capability.kind!r} names no {capability.kind} "
        "its agent declares; deploy the Workflow again before executing capabilities"
    )


def callable_activity_inputs(definition: WorkflowHarnessDefinition) -> dict[str, CallableActivityInput]:
    """The activity input of each active tool and Hook row of ``definition``, by binding id.

    A row the definition's own layer does not declare belongs to another agent of the tree and gets
    none. A definition with no capability provider id has no input, as no worker can rebuild its rows.
    """

    provider = definition.capability_provider_id
    if provider is None:
        return {}
    config = definition.agent_config
    tools, hooks = declared_rows(definition)
    settings = effective_settings.of_definition(definition)
    inputs: dict[str, CallableActivityInput] = {}
    for row in definition.capabilities:
        binding_id = row.binding_id
        if row.kind == "tool" and (tool := tools.get(binding_id)) is not None:
            inputs[binding_id] = ToolActivityInput(
                capability_provider_id=provider,
                session_id=definition.session_id,
                binding_id=binding_id,
                settings=settings,
                tool=tool,
            )
        elif row.kind == "hook" and (hook := hooks.get(binding_id)) is not None:
            inputs[binding_id] = HookActivityInput(
                capability_provider_id=provider,
                session_id=definition.session_id,
                binding_id=binding_id,
                settings=settings,
                hook=hook,
                max_iterations=config.max_iterations,
            )
    return inputs


def connector_activity_input(
    definition: WorkflowHarnessDefinition, credential_connector_names: Sequence[str] = ()
) -> ConnectorActivityInput:
    """The connector activities' input for ``definition``'s own layer."""

    return ConnectorActivityInput(
        connectors=build_capability_configuration_from_agent_config(definition.agent_config).connectors,
        connector_resources=definition.connector_resources,
        connector_discovery=definition.connector_discovery,
        credential_connector_names=tuple(credential_connector_names),
        session_id=definition.session_id,
    )


__all__ = [
    "CallableActivityInput",
    "ConnectorActivityInput",
    "HookActivityInput",
    "ToolActivityInput",
    "callable_activity_inputs",
    "connector_activity_input",
    "declared_rows",
    "missing_activity_input",
]
