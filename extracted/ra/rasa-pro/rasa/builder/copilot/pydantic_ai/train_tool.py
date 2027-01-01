"""The native ``train_agent`` tool for Copilot v2.

Studio trains the agent after every run that commits. This tool covers a user
asking for training without a change: it only marks the run, and the end-of-run
commit hook then asks Studio to train the agent as it is.
"""

from __future__ import annotations

from pydantic_ai import Agent, RunContext

from rasa.builder.copilot.constants import TOOL_TRAIN_AGENT
from rasa.builder.copilot.pydantic_ai.run_context import CopilotRunContext

_TRAIN_TOOL_DESCRIPTION = (
    "Ask Studio to train the agent as it is now. Call it only when the user "
    "explicitly asks to train or retrain; Studio already trains after every "
    "change you make."
)

_TRAIN_REQUESTED = (
    "Training requested. Studio trains the agent when your reply ends and shows "
    "the status under the chat. Tell the user that; do not say training started "
    "or succeeded."
)


def register_train_tool(agent: Agent[CopilotRunContext, str]) -> None:
    """Register the native ``train_agent`` tool on the agent.

    The tool sets ``ctx.deps.train_requested``; the end-of-run commit hook turns
    it into a ``train_requested`` event when the run made no commit.
    """

    @agent.tool(name=TOOL_TRAIN_AGENT, description=_TRAIN_TOOL_DESCRIPTION)
    async def train_agent(ctx: RunContext[CopilotRunContext]) -> str:
        """Mark the run as asking Studio to train the agent."""
        ctx.deps.train_requested = True
        return _TRAIN_REQUESTED
