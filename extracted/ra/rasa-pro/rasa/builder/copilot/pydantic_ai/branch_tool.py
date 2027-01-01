"""The native ``create_branch`` tool for Copilot v2.

Moves the run onto a new branch of the agent, created from main, so the turn's
edits and its end-of-run commit land there instead of on main. Only offered to
runs on main whose client opted into branching.
"""

from __future__ import annotations

from pydantic_ai import Agent, ModelRetry, RunContext
from pydantic_ai.tools import ToolDefinition

from rasa.builder.copilot.constants import TOOL_CREATE_BRANCH, TOOL_DISCARD_CHANGES
from rasa.builder.copilot.pydantic_ai.run_context import CopilotRunContext
from rasa.builder.copilot.pydantic_ai.workspace import BranchOffError
from rasa.builder.workspace import DEFAULT_BRANCH

# Each refusal is a tool retry, and pydantic-ai ends the run once a tool has
# failed more often than this.
_BRANCH_TOOL_RETRIES = 3

_BRANCH_TOOL_DESCRIPTION = (
    "Create a git branch from main and work in it for the rest of "
    "the turn. The name is short kebab-case describing the change, for example "
    "'add-returns-flow'. Call it before you write, edit, delete or move any file."
)

_LEFTOVER_FILES_MESSAGE = (
    "Your stopped turn left files changed on this branch. Discard them with "
    f"{TOOL_DISCARD_CHANGES} before creating a branch, or keep them and keep "
    "working on this branch."
)


def register_branch_tool(agent: Agent[CopilotRunContext, str]) -> None:
    """Register the native ``create_branch`` tool on the agent.

    The tool is offered only while the run is on main. It refuses once the run
    changed files, and while a stopped previous turn's files are left changed:
    a new branch starts from main's last commit, so those files would stay
    behind on main, uncommitted, with no later turn told about them.

    The tool switches ``ctx.deps.workspace`` to the new branch and repoints
    ``ctx.deps.project_path`` and ``ctx.deps.git_service`` at its checkout, so
    every later file tool call, git operation and the end-of-run commit act on
    the new branch.
    """

    @agent.tool(
        name=TOOL_CREATE_BRANCH,
        description=_BRANCH_TOOL_DESCRIPTION,
        retries=_BRANCH_TOOL_RETRIES,
        prepare=_offer_when_branching,
    )
    async def create_branch(
        ctx: RunContext[CopilotRunContext],
        name: str,
    ) -> dict[str, str]:
        """Create a branch from main, switch to it, and report both."""
        workspace = ctx.deps.workspace
        if workspace is None:
            raise ModelRetry("Branching is not available in this session.")
        if ctx.deps.made_changes:
            raise ModelRetry(
                "Files were already changed on the current branch. Create the "
                "branch before changing files; keep working on this branch."
            )
        leftover_changes = ctx.deps.leftover_changes
        if leftover_changes is not None and leftover_changes.files:
            raise ModelRetry(_LEFTOVER_FILES_MESSAGE)
        base = workspace.branch
        try:
            branch = await workspace.branch_off(name)
        except BranchOffError as exc:
            raise ModelRetry(str(exc)) from exc
        ctx.deps.project_path = str(workspace.path)
        ctx.deps.git_service = workspace.project_generator.git_service
        return {"branch": branch, "base": base}


async def _offer_when_branching(
    ctx: RunContext[CopilotRunContext], tool_def: ToolDefinition
) -> ToolDefinition | None:
    """Offer the tool only to branching runs that are on main."""
    workspace = ctx.deps.workspace
    if workspace is not None and workspace.branch == DEFAULT_BRANCH:
        return tool_def
    return None
