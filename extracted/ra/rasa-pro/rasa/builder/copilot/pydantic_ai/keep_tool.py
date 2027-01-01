"""The native ``keep_changes`` tool.

A stopped turn is not committed, so the files it wrote stay changed until the
user decides on them. The next turn is told which files they are (see
:mod:`rasa.builder.copilot.pydantic_ai.leftover_changes`). When the user wants
them, this tool marks them as kept, and the end-of-run commit takes them.
"""

from __future__ import annotations

from pydantic_ai import Agent, ModelRetry, RunContext
from pydantic_ai.tools import ToolDefinition

from rasa.builder.copilot.constants import TOOL_KEEP_CHANGES
from rasa.builder.copilot.pydantic_ai.run_context import CopilotRunContext

_KEEP_TOOL_DESCRIPTION = (
    "Keep the files your stopped turn left changed, as they are now. They are "
    "committed when this turn ends. Call it only once the user has said to keep "
    "them or to continue that work."
)
_NOTHING_LEFT_MESSAGE = "No files are left changed by a stopped turn."


def register_keep_tool(agent: Agent[CopilotRunContext, str]) -> None:
    """Register the native ``keep_changes`` tool on the agent.

    The tool is offered only while ``ctx.deps.leftover_changes`` lists files
    and they were not kept yet. It sets ``ctx.deps.leftover_changes_kept``,
    which the end-of-run commit reads; it touches no file and runs no git
    command. Files discarded later in the run are dropped from
    ``leftover_changes`` as usual, so only the rest are committed.
    """

    @agent.tool(
        name=TOOL_KEEP_CHANGES,
        description=_KEEP_TOOL_DESCRIPTION,
        prepare=_offer_while_files_wait_for_a_decision,
        sequential=True,
    )
    async def keep_changes(ctx: RunContext[CopilotRunContext]) -> dict[str, list[str]]:
        """Mark the leftover files as kept and report them."""
        leftover_changes = ctx.deps.leftover_changes
        if leftover_changes is None or not leftover_changes.files:
            raise ModelRetry(_NOTHING_LEFT_MESSAGE)
        ctx.deps.leftover_changes_kept = True
        return {"kept": [file.path for file in leftover_changes.files]}


async def _offer_while_files_wait_for_a_decision(
    ctx: RunContext[CopilotRunContext], tool_def: ToolDefinition
) -> ToolDefinition | None:
    """Offer the tool only while a stopped turn's files are left and not kept."""
    leftover_changes = ctx.deps.leftover_changes
    if (
        leftover_changes is not None
        and leftover_changes.files
        and not ctx.deps.leftover_changes_kept
    ):
        return tool_def
    return None
