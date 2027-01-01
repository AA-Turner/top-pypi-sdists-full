"""What every subagent is: a named pydantic-ai agent built one way."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, TypeVar

from pydantic import BaseModel, ConfigDict

try:
    from pydantic_ai import Agent
    from pydantic_ai.agent.abstract import AgentRetries
    from pydantic_ai.capabilities import AgentCapability
    from pydantic_ai.settings import ModelSettings
    from pydantic_ai.toolsets import AbstractToolset
    from pydantic_ai.usage import UsageLimits
except ImportError as exc:
    raise ImportError(
        "pydantic-ai-slim is required for Copilot v2. "
        "Install with: pip install rasa-pro[copilot-v2]"
    ) from exc

from rasa.builder.copilot.pydantic_ai.config import PydanticAIConfig
from rasa.builder.copilot.pydantic_ai.instrumentation import build_instrumentation
from rasa.builder.copilot.pydantic_ai.secret_references import (
    build_secret_references_capability,
)

OutputT = TypeVar("OutputT")
DepsT = TypeVar("DepsT")


class SubagentProfile(BaseModel):
    """What every subagent declares about itself.

    ``name`` and ``description`` become the pydantic-ai agent's own, so traces
    and any later delegation tool identify the subagent by them.
    """

    model_config = ConfigDict(frozen=True)

    name: str
    description: str
    request_limit: int

    def usage_limits(self) -> UsageLimits:
        """Return the request budget for one run of this subagent."""
        return UsageLimits(request_limit=self.request_limit)


def build_subagent_agent(
    profile: SubagentProfile,
    *,
    output_type: type[OutputT],
    deps_type: type[DepsT] = type(None),  # type: ignore[assignment]
    system_prompt: str | Sequence[str] = (),
    instructions: str | None = None,
    output_retries: int | None = None,
    tool_retries: int | None = None,
    capabilities: Sequence[AgentCapability[Any]] = (),
    toolsets: Sequence[AbstractToolset[Any]] = (),
) -> Agent[DepsT, OutputT]:
    """Build a subagent's agent with the shared model, instrumentation and timeout.

    Args:
        profile: The subagent's name, description and request budget.
        output_type: What one run of the subagent returns.
        deps_type: The run dependencies its tools read, if any.
        system_prompt: A prompt stored in the run's message history. Use it only
            for a subagent that replays histories saved with it.
        instructions: The subagent's instructions, sent on every request and not
            stored in the message history.
        output_retries: How many times an invalid output is retried.
        tool_retries: How many failed calls in a row a tool gets before the run
            fails.
        capabilities: The subagent's own capabilities; instrumentation and the
            replacement of secrets in model requests are added.
        toolsets: Toolsets besides the tools registered on the agent, such as
            the builder's MCP server.
    """
    config = PydanticAIConfig()
    return Agent(
        config.model_name,
        # Every run passes its own model, so no provider client is built here.
        defer_model_check=True,
        name=profile.name,
        description=profile.description,
        deps_type=deps_type,
        output_type=output_type,
        system_prompt=system_prompt,
        instructions=instructions,
        model_settings=ModelSettings(timeout=config.stream_event_timeout),
        retries=_retries(output_retries, tool_retries),
        # A valid output ends the run without running the other tool calls of
        # the same response; the library's default runs them.
        end_strategy="early",
        toolsets=toolsets,
        capabilities=[
            *capabilities,
            build_instrumentation(),
            build_secret_references_capability(),
        ],
    )


def _retries(
    output_retries: int | None, tool_retries: int | None
) -> AgentRetries | None:
    retries: AgentRetries = {}
    if output_retries is not None:
        retries["output"] = output_retries
    if tool_retries is not None:
        retries["tools"] = tool_retries
    return retries or None
