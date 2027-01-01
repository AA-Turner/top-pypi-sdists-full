"""Keep what an agent run has produced so far, to save a turn the user stopped.

A cancelled run's history lacks the response still streaming and the results of
running tool calls, since pydantic-ai adds those only once they finish.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass, field
from typing import Any

try:
    from pydantic_ai.messages import (
        FunctionToolResultEvent,
        ModelMessage,
        ModelRequest,
        ModelRequestPart,
        ModelResponse,
        TextPart,
        ThinkingPart,
        ToolCallPart,
        ToolReturnPart,
    )
    from pydantic_ai.result import AgentStream
    from pydantic_ai.run import AgentRun
except ImportError as exc:
    raise ImportError(
        "pydantic-ai-slim is required for Copilot. "
        "Install with: pip install rasa-pro[copilot-v2]"
    ) from exc

from rasa.builder.copilot.pydantic_ai.skills import is_skill_load_part

# The saved result of a tool call that was still running when the user stopped.
STOPPED_TOOL_RETURN = "Stopped by the user before this finished."


@dataclass
class RunProgress:
    """What one agent run has produced so far, filled in by the run's stream."""

    agent_run: AgentRun[Any, Any] | None = None
    model_stream: AgentStream[Any, Any] | None = None
    tool_results: dict[str, ToolReturnPart] = field(default_factory=dict)

    def watch(self, node_stream: object) -> None:
        """Note the current node's stream; only a model request streams text."""
        self.model_stream = (
            node_stream if isinstance(node_stream, AgentStream) else None
        )

    def observe(self, event: object) -> None:
        """Keep the result of a finished tool call."""
        if isinstance(event, FunctionToolResultEvent):
            self.tool_results[event.tool_call_id] = event.part

    def messages_at_stop(
        self, output_tool_names: Collection[str] = frozenset()
    ) -> list[ModelMessage]:
        """Return the run's messages as far as the user saw them.

        Adds the partial streaming response and a result for each unanswered
        tool call: its own if it finished, else :data:`STOPPED_TOOL_RETURN`.
        Output tools and skill loads get no stand-in.

        Args:
            output_tool_names: The run's output tools.

        Returns:
            The messages to save, or an empty list when the run never started.
        """
        if self.agent_run is None:
            return []
        messages = list(self.agent_run.new_messages())
        partial_response = self._partial_response(messages)
        if partial_response is not None:
            messages.append(partial_response)
        returns = self._returns_for_unanswered_calls(messages, output_tool_names)
        if returns:
            messages.append(ModelRequest(parts=returns))
        return messages

    def _partial_response(
        self, messages: Sequence[ModelMessage]
    ) -> ModelResponse | None:
        """Return the text and reasoning streamed so far of an unfinished response.

        Tool calls are left out: the user sees one only once it runs.
        """
        if self.model_stream is None or (
            messages and isinstance(messages[-1], ModelResponse)
        ):
            return None
        parts = [
            part
            for part in self.model_stream.response.parts
            if isinstance(part, (TextPart, ThinkingPart))
        ]
        return ModelResponse(parts=parts) if parts else None

    def _returns_for_unanswered_calls(
        self, messages: Sequence[ModelMessage], output_tool_names: Collection[str]
    ) -> list[ModelRequestPart]:
        """Return a result for each tool call that has none in ``messages``."""
        answered = {
            part.tool_call_id
            for message in messages
            for part in message.parts
            if isinstance(part, ToolReturnPart)
        }
        returns: list[ModelRequestPart] = []
        for message in messages:
            if not isinstance(message, ModelResponse):
                continue
            for part in message.parts:
                if not isinstance(part, ToolCallPart) or part.tool_call_id in answered:
                    continue
                result = self.tool_results.get(part.tool_call_id)
                if result is not None:
                    returns.append(result)
                elif not (
                    part.tool_name in output_tool_names or is_skill_load_part(part)
                ):
                    returns.append(
                        ToolReturnPart(
                            tool_name=part.tool_name,
                            content=STOPPED_TOOL_RETURN,
                            tool_call_id=part.tool_call_id,
                        )
                    )
        return returns
