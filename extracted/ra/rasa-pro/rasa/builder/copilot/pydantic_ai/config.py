from __future__ import annotations

from dataclasses import dataclass, field

from rasa.builder import config as builder_config
from rasa.builder.copilot.registry import ComponentId, current_registry


@dataclass(frozen=True)
class PydanticAIConfig:
    """Runtime settings for Copilot v2."""

    model_name: str = field(
        default_factory=lambda: current_registry().assigned_id(ComponentId.AGENT)
    )
    max_model_requests: int = builder_config.COPILOT_MAX_AGENT_STEPS
    # Read when the config is created, not when this module is imported: a
    # service that adds the builder to its own app applies its timeout later.
    stream_event_timeout: float = field(
        default_factory=lambda: builder_config.COPILOT_V2_STREAM_EVENT_TIMEOUT
    )
    mcp_protocol: str = builder_config.MCP_SERVER_PROTOCOL
    mcp_host: str = builder_config.MCP_SERVER_HOST
    mcp_port: int = builder_config.MCP_SERVER_PORT
    mcp_path: str = "/mcp"

    @property
    def mcp_url(self) -> str:
        """Return the MCP streamable-HTTP endpoint URL.

        The scheme is driven by ``MCP_SERVER_PROTOCOL`` (default ``http``).
        The MCP server is a co-located loopback service, so ``http`` is the
        expected default; override to ``https`` via env when the server is
        fronted with TLS.
        """
        return f"{self.mcp_protocol}://{self.mcp_host}:{self.mcp_port}{self.mcp_path}"
