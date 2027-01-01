from __future__ import annotations

from pydantic_ai import Agent, RunContext

from rasa.builder.copilot import file_operations
from rasa.builder.copilot.constants import (
    COPILOT_DEFAULT_ALLOWED_FILE_EXTENSIONS_CSV,
    TOOL_DELETE_PROJECT_FILES,
    TOOL_EDIT_PROJECT_FILE,
    TOOL_GET_PROJECT_FILE,
    TOOL_LIST_PROJECT_FILES,
    TOOL_MOVE_PROJECT_FILE,
    TOOL_READ_PROJECT_FILES,
    TOOL_UPDATE_MULTIPLE_FILES,
    TOOL_WRITE_PROJECT_FILE,
)
from rasa.builder.copilot.mcp_server.models import (
    DeleteFilesResponse,
    FileContentResponse,
    FileListResponse,
    ReadFilesResponse,
    UpdateFilesResponse,
    WriteFileResponse,
)
from rasa.builder.copilot.pydantic_ai.run_context import CopilotRunContext


def register_file_tools(agent: Agent[CopilotRunContext, str]) -> None:
    """Register native project file read/write tools on the agent.

    These are thin adapters over the existing agent-SDK file implementations.
    The in-process MCP server intentionally exposes no generic file read/write
    tools (external IDEs bring their own), so v2 registers them natively here.
    Successful writes flip ``ctx.deps.made_changes`` so the runtime knows a
    commit is due. The tools that write, edit, delete or move run one at a time,
    so two calls in one response never change the same file at once.
    """

    @agent.tool(
        name=TOOL_LIST_PROJECT_FILES,
        description="List all files in the bot project as a directory tree.",
    )
    async def list_project_files(
        ctx: RunContext[CopilotRunContext],
    ) -> FileListResponse:
        """List all files in the bot project as a directory tree."""
        return await file_operations.list_files(project_path_of(ctx))

    @agent.tool(
        name=TOOL_READ_PROJECT_FILES,
        description="Read all bot project files with their complete contents.",
    )
    async def read_project_files(
        ctx: RunContext[CopilotRunContext],
        exclude_docs: bool = True,
        allowed_extensions: str = COPILOT_DEFAULT_ALLOWED_FILE_EXTENSIONS_CSV,
    ) -> ReadFilesResponse:
        """Read all bot project files with their complete contents."""
        return await file_operations.read_assistant_files(
            project_path_of(ctx), exclude_docs, allowed_extensions
        )

    @agent.tool(
        name=TOOL_GET_PROJECT_FILE,
        description="Get the content of a specific file in the bot project.",
    )
    async def get_project_file(
        ctx: RunContext[CopilotRunContext],
        file_path: str,
    ) -> FileContentResponse:
        """Get the content of a specific file in the bot project."""
        return await file_operations.get_file_content(project_path_of(ctx), file_path)

    @agent.tool(
        name=TOOL_WRITE_PROJECT_FILE,
        description="Write or overwrite a file in the bot project.",
        sequential=True,
    )
    async def write_project_file(
        ctx: RunContext[CopilotRunContext],
        file_path: str,
        content: str,
    ) -> WriteFileResponse:
        """Write or overwrite a file in the bot project."""
        result = await file_operations.write_file(
            project_path_of(ctx), file_path, content
        )
        if result.success:
            ctx.deps.made_changes = True
        return result

    @agent.tool(
        name=TOOL_UPDATE_MULTIPLE_FILES,
        description="Write multiple files in a single coordinated operation.",
        sequential=True,
    )
    async def update_multiple_files(
        ctx: RunContext[CopilotRunContext],
        files: dict[str, str],
    ) -> UpdateFilesResponse:
        """Write multiple files in a single coordinated operation."""
        result = await file_operations.update_files(project_path_of(ctx), files)
        if result.updated:
            ctx.deps.made_changes = True
        return result

    @agent.tool(
        name=TOOL_EDIT_PROJECT_FILE,
        description=(
            "Replace exact text in an existing project file and leave the rest "
            "untouched. Prefer this over rewriting a whole file."
        ),
        sequential=True,
    )
    async def edit_project_file(
        ctx: RunContext[CopilotRunContext],
        file_path: str,
        old_string: str,
        new_string: str,
        replace_all: bool = False,
    ) -> WriteFileResponse:
        """Replace exact text in an existing project file.

        Args:
            ctx: The run context.
            file_path: Relative path of the file to edit.
            old_string: Text to replace, copied exactly from the file including
                whitespace and indentation. It must occur once unless
                replace_all is set.
            new_string: Text to put in its place.
            replace_all: Replace every occurrence instead of exactly one.
        """
        result = await file_operations.edit_file(
            project_path_of(ctx), file_path, old_string, new_string, replace_all
        )
        if result.success:
            ctx.deps.made_changes = True
        return result

    @agent.tool(
        name=TOOL_DELETE_PROJECT_FILES,
        description=(
            "Delete project files or whole folders, such as a skill folder. "
            "Nothing is deleted if any path is refused."
        ),
        sequential=True,
    )
    async def delete_project_files(
        ctx: RunContext[CopilotRunContext],
        paths: list[str],
    ) -> DeleteFilesResponse:
        """Delete project files or folders.

        Args:
            ctx: The run context.
            paths: Relative paths of the files or folders to delete.
        """
        result = await file_operations.delete_paths(project_path_of(ctx), paths)
        if result.success or result.deleted:
            ctx.deps.made_changes = True
        return result

    @agent.tool(
        name=TOOL_MOVE_PROJECT_FILE,
        description=(
            "Move or rename a project file or folder, such as a skill folder. "
            "The new path must not exist yet."
        ),
        sequential=True,
    )
    async def move_project_file(
        ctx: RunContext[CopilotRunContext],
        old_path: str,
        new_path: str,
    ) -> WriteFileResponse:
        """Move or rename a project file or folder.

        Args:
            ctx: The run context.
            old_path: Relative path of the file or folder to move.
            new_path: Relative path to move it to.
        """
        result = await file_operations.move_path(
            project_path_of(ctx), old_path, new_path
        )
        if result.success:
            ctx.deps.made_changes = True
        return result


def project_path_of(ctx: RunContext[CopilotRunContext]) -> str:
    """Return the current run's server-resolved project path.

    The web layer always injects the project path, so this is only ``None`` for a
    misconfigured run; raising makes that surface as a clear ``RUN_ERROR`` instead
    of silently operating on the wrong directory.
    """
    project_path = ctx.deps.project_path
    if project_path is None:
        raise RuntimeError("Copilot v2 run is missing a project path.")
    return project_path
