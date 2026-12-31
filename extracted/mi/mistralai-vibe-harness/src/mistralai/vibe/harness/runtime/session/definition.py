"""Serializable declarations and references for rebuilding a Session's resources."""

from typing import Literal, Self

from pydantic import Field, model_validator

from ...app_server.session.models.configuration import (
    AgentHarnessState,
    McpSourceConfiguration,
    MistralConnectorConfiguration,
    SandboxHarnessState,
)
from ..model import RuntimeModel

type SessionHookPoint = Literal[
    "pre_agent_turn",
    "pre_llm_call",
    "post_llm_call",
    "post_compaction",
    "post_agent_turn",
    "pre_tool_call",
    "post_tool_call",
]


class SessionCapabilityDefinition(RuntimeModel):
    binding_id: str = Field(min_length=1)
    source_id: str | None = Field(default=None, min_length=1)
    kind: Literal["tool", "hook", "callback"]
    tool_name: str | None = None
    hook_key: str | None = None
    hook_point: SessionHookPoint | None = None

    @model_validator(mode="after")
    def validate_kind_fields(self) -> Self:
        if self.kind == "tool" and self.tool_name is not None:
            return self
        if self.kind == "hook" and self.hook_key is not None and self.hook_point is not None:
            return self
        if self.kind == "callback":
            return self
        raise ValueError(f"Capability {self.binding_id!r} has incomplete {self.kind!r} fields")


class SessionConnectorDefinition(RuntimeModel):
    connector_name: str = Field(min_length=1)
    run_as: Literal["auto", "deployment"] | None = None
    auto_auth: bool = True
    credentials_name: str | None = None
    allow_mcp_ui: bool = False
    gateway: bool = Field(default=False, exclude_if=lambda gateway: not gateway)


class SessionConnectorDiscovery(RuntimeModel):
    """The connector set resolved per Session instead of named at build time.

    Present when the Agent selected every connector its user can use. The
    connectors themselves are not listed here because they are not known until a
    Session runs; only the filters that narrow the discovered set are durable.
    """

    exclude: tuple[str, ...] = ()
    max_connectors: int | None = Field(default=None, ge=1)
    auto_auth: bool = True
    allow_mcp_ui: bool = False


class SessionSubagentConnectors(RuntimeModel):
    """Connector resources a named child layer selected, keyed like the child catalog.

    The public child configuration records only the connector policy. An authored
    every-connector selection keeps its filters, and named connectors keep their own
    settings, here.
    """

    resources: tuple[SessionConnectorDefinition, ...] = ()
    discovery: SessionConnectorDiscovery | None = None
    subagents: dict[str, "SessionSubagentConnectors"] = Field(default_factory=dict)


class SessionDefinition(RuntimeModel):
    capability_provider_id: str | None = Field(default=None, min_length=1)
    agent_config: AgentHarnessState
    sandbox: SandboxHarnessState | None = None
    capabilities: tuple[SessionCapabilityDefinition, ...] = ()
    mcps: dict[str, McpSourceConfiguration] = Field(default_factory=dict)
    connectors: MistralConnectorConfiguration | None = None
    connector_resources: tuple[SessionConnectorDefinition, ...] = ()
    connector_discovery: SessionConnectorDiscovery | None = None
    subagent_connectors: dict[str, SessionSubagentConnectors] = Field(default_factory=dict)
    session_id: str | None = None

    def for_session(self, session_id: str) -> Self:
        return self.model_copy(update={"session_id": session_id})

    def with_agent_config(self, config: AgentHarnessState) -> Self:
        """This definition with ``config``, and the MCP servers and connectors it declares."""
        return self.model_copy(
            update={"agent_config": config, "mcps": config.mcps, "connectors": config.connectors}
        )

    def with_runtime_sandbox(
        self, *, sandbox: SandboxHarnessState | None, workdir: str | None
    ) -> Self:
        # The bound configuration shares every value it does not replace with this one, often a
        # worker's own definition that every Session opens from. Runtime code replaces configuration
        # values whole and never changes them in place, so sharing is safe; a deep copy of a large
        # tool or connector catalog would cost milliseconds of a Workflow task on every open.
        return self.model_copy(
            update={
                "sandbox": sandbox,
                "agent_config": self.agent_config.model_copy(
                    update={"sandbox": sandbox, "workdir": workdir}
                ),
            }
        )
