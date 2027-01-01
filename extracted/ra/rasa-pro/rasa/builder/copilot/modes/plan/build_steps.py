"""The steps of a build, sent as `build_step` events from the builder's tool calls."""

from __future__ import annotations

from collections.abc import AsyncIterable, AsyncIterator
from contextlib import asynccontextmanager
from enum import Enum
from typing import Any

import structlog
from pydantic import BaseModel, ConfigDict
from pydantic_ai import RunContext
from pydantic_ai.messages import (
    ERROR_OUTCOMES,
    AgentStreamEvent,
    FunctionToolCallEvent,
    FunctionToolResultEvent,
    ToolCallPart,
    ToolReturnPart,
)

from rasa.builder.copilot.constants import (
    TOOL_GET_PROJECT_FILE,
    TOOL_LIST_PROJECT_FILES,
    TOOL_READ_PROJECT_FILES,
    TOOL_UPDATE_MULTIPLE_FILES,
    TOOL_WRITE_PROJECT_FILE,
)
from rasa.builder.copilot.mcp_server.constants import (
    MCP_TOOL_EVALUATE_AGENT,
    MCP_TOOL_GET_EVALUATION_STATUS,
    MCP_TOOL_VALIDATE_SCENARIO,
)
from rasa.builder.copilot.pydantic_ai.run_context import CopilotRunContext
from rasa.builder.copilot.subagents.project_validation import VALIDATE_PROJECT_TOOL_NAME
from rasa.builder.job_runner import JobContext

structlogger = structlog.get_logger()

BUILD_STEP_EVENT = "build_step"
VALIDATION_STEP_TITLE = "Validating the agent"


class BuildStepStatus(str, Enum):
    """Where a build step is, in the values Studio's `buildStepSchema` parses."""

    ACTIVE = "active"
    SUCCESS = "success"
    ERROR = "error"


class BuildStep(BaseModel):
    """One step of a build; Studio replaces a step with a later one of its `id`."""

    model_config = ConfigDict(frozen=True)

    id: str
    title: str
    status: BuildStepStatus


class BuildStepReporter:
    """Log a `build_step` event for each tool call of the builder and its result.

    The job logs its own steps with :meth:`step`. The job log keeps the events,
    so a reader that connects later replays them.
    """

    def __init__(self, ctx: JobContext) -> None:
        """Report the steps into the log of the job behind *ctx*."""
        self._ctx = ctx
        self._open_titles: dict[str, str] = {}

    async def __call__(
        self,
        _run_ctx: RunContext[CopilotRunContext],
        events: AsyncIterable[AgentStreamEvent],
    ) -> None:
        """Log a step when a tool call starts and when its result arrives."""
        async for event in events:
            if isinstance(event, FunctionToolCallEvent):
                await self._start(event.tool_call_id, _step_title(event.part))
            elif isinstance(event, FunctionToolResultEvent):
                await self._finish(event.tool_call_id, _result_status(event.part))

    @asynccontextmanager
    async def step(self, step_id: str, title: str) -> AsyncIterator[None]:
        """Log a step for the block: `error` when it raises, `success` otherwise."""
        await self._start(step_id, title)
        try:
            yield
        except Exception:
            await self._finish(step_id, BuildStepStatus.ERROR)
            raise
        await self._finish(step_id, BuildStepStatus.SUCCESS)

    async def fail_open_steps(self) -> None:
        """Log every step that has no result yet as an `error`."""
        for step_id in list(self._open_titles):
            await self._finish(step_id, BuildStepStatus.ERROR)

    async def _start(self, step_id: str, title: str) -> None:
        self._open_titles[step_id] = title
        await self._emit(step_id, title, BuildStepStatus.ACTIVE)

    async def _finish(self, step_id: str, status: BuildStepStatus) -> None:
        title = self._open_titles.pop(step_id, None)
        if title is not None:
            await self._emit(step_id, title, status)

    async def _emit(self, step_id: str, title: str, status: BuildStepStatus) -> None:
        # pydantic-ai does not catch a failure of its stream handler, so a step
        # that cannot be logged would otherwise fail the build.
        step = BuildStep(id=step_id, title=title, status=status)
        try:
            await self._ctx.emit(BUILD_STEP_EVENT, step.model_dump(mode="json"))
        except Exception:
            structlogger.exception(
                "plan_to_bot_job.build_step_emit_failed",
                job_id=self._ctx.job.id,
                step_id=step_id,
            )


def _result_status(part: ToolReturnPart) -> BuildStepStatus:
    # A retried call (ModelRetry, invalid args) also arrives as a ToolReturnPart.
    if part.outcome in ERROR_OUTCOMES or _reports_failure(part):
        return BuildStepStatus.ERROR
    return BuildStepStatus.SUCCESS


def _reports_failure(part: ToolReturnPart) -> bool:
    # The tools report a failure in their return value, not as a retry, so the
    # model can act on it.
    return getattr(part.content, "success", True) is False or bool(
        getattr(part.content, "error", None)
    )


def _step_title(call: ToolCallPart) -> str:
    args = call.args_as_dict()
    file_path = args.get("file_path") or "a file"
    if call.tool_name == TOOL_WRITE_PROJECT_FILE:
        return f"Writing {file_path}"
    if call.tool_name == TOOL_GET_PROJECT_FILE:
        return f"Reading {file_path}"
    if call.tool_name == TOOL_UPDATE_MULTIPLE_FILES:
        return _written_files_title(args.get("files"))
    if call.tool_name == TOOL_LIST_PROJECT_FILES:
        return "Listing the project files"
    if call.tool_name == TOOL_READ_PROJECT_FILES:
        return "Reading the project files"
    if call.tool_name == VALIDATE_PROJECT_TOOL_NAME:
        return VALIDATION_STEP_TITLE
    if call.tool_name == MCP_TOOL_VALIDATE_SCENARIO:
        return f"Checking {args.get('scenario_path') or 'a scenario'}"
    if call.tool_name == MCP_TOOL_EVALUATE_AGENT:
        return "Starting the evaluation"
    if call.tool_name == MCP_TOOL_GET_EVALUATION_STATUS:
        return "Running the scenarios"
    return f"Running {call.tool_name}"


def _written_files_title(files: Any) -> str:
    if not isinstance(files, dict) or not files:
        return "Writing files"
    if len(files) == 1:
        return f"Writing {next(iter(files))}"
    return f"Writing {len(files)} files"
