"""Evaluator subagent: runs an agent's scenarios and fixes what fails.

Runs once, headless, against the agent's Studio deployment: it keeps no chat
history and makes no git commits. It writes scenarios for the given skills
that may get them, runs the scenarios once through the builder's MCP
evaluation tools, and fixes the causes of the failed runs in the project
files. It does not run the scenarios again: the deployment holds the agent as
it was, so a fix only counts once Studio has trained it, and its caller offers
the next run.

The batch outcome comes from the evaluation tools' own results, never from the
model's summary of them.
"""

from __future__ import annotations

import asyncio
import uuid
from typing import Any, Awaitable, Callable, TypeVar

import structlog
from pydantic import BaseModel
from pydantic import ValidationError as PydanticValidationError

try:
    from pydantic_ai import Agent, RunContext
    from pydantic_ai.agent.abstract import EventStreamHandler
    from pydantic_ai.mcp import CallToolFunc, MCPToolset, ToolResult
    from pydantic_ai.tools import ToolDefinition
    from pydantic_ai.toolsets import AbstractToolset
except ImportError as exc:
    raise ImportError(
        "pydantic-ai-slim is required for Copilot v2. "
        "Install with: pip install rasa-pro[copilot-v2]"
    ) from exc

from rasa.builder.copilot.mcp_server.constants import (
    MCP_TOOL_EVALUATE_AGENT,
    MCP_TOOL_GET_EVALUATION_STATUS,
    MCP_TOOL_VALIDATE_SCENARIO,
    REMOTE_EVAL_MAX_SCENARIOS,
)
from rasa.builder.copilot.mcp_server.models import (
    EvaluateAgentResponse,
    EvaluationStatusResponse,
)
from rasa.builder.copilot.pydantic_ai.config import PydanticAIConfig
from rasa.builder.copilot.pydantic_ai.document_search import (
    register_document_search_tools,
)
from rasa.builder.copilot.pydantic_ai.file_tools import register_file_tools
from rasa.builder.copilot.pydantic_ai.mcp_calls import (
    MCP_TOOL_MAX_RETRIES,
    call_mcp_tool_for_agent,
)
from rasa.builder.copilot.pydantic_ai.prompt_loader import (
    MANTLE_SYSTEM_PROMPT,
    SECRET_REFERENCES_GUIDANCE,
)
from rasa.builder.copilot.pydantic_ai.remote_eval import RemoteEvalTarget
from rasa.builder.copilot.pydantic_ai.run_context import CopilotRunContext
from rasa.builder.copilot.pydantic_ai.skills import (
    register_skill_tools,
    skill_capabilities,
)
from rasa.builder.copilot.pydantic_ai.types import RunRequest
from rasa.builder.copilot.pydantic_ai.workspace import CopilotWorkspace
from rasa.builder.copilot.skill_catalog import CopilotSkill, get_skill_catalog
from rasa.builder.copilot.subagents.base import SubagentProfile, build_subagent_agent
from rasa.builder.copilot.subagents.evaluation import (
    EvaluationBrief,
    EvaluationReport,
)
from rasa.builder.copilot.subagents.model_choice import ModelChoice
from rasa.builder.copilot.subagents.project_validation import (
    ProjectValidation,
    register_project_validation,
)

structlogger = structlog.get_logger()

_FULL_RUN_STEPS = """
# Task
You evaluate a Mantle agent that is deployed in Agent Preview, and fix what fails. The skills to cover are in the user message as JSON. Nobody answers questions during this task: decide yourself, and never wait for the user.
1. Read each skill's skill.md, memory.yml and tools, and the scenarios already under eval/scenarios/. Keep the existing scenarios as they are, so this evaluation compares with the last one: do not rename, move or delete any scenario file. Write new ones only for a skill that has none and whose may_add_scenarios is true: one happy_path scenario per skill, plus one sad_path or edge_case scenario for a skill with a real failure path. Write none for a skill whose may_add_scenarios is false, even when it has none: scenarios were deleted after it was added, and they may have been its own, or it is a built-in skill. Keep at most {max_scenarios} scenarios in all. If eval/conftest.yml is missing, write it with the models the simulating-evaluating instructions show.
2. Call validate_scenario for every scenario file and fix it until it passes.
3. Call evaluate_agent once with every scenario, run_count 1, and no experiment_timestamp. Then call get_evaluation_status with the returned experiment_timestamp until its status is complete.
""".format(max_scenarios=REMOTE_EVAL_MAX_SCENARIOS)  # noqa: E501

_SELECTED_RUN_STEPS = """
# Task
You evaluate a Mantle agent that is deployed in Agent Preview, and fix what fails. The user message lists the agent's skills and, in scenario_paths, the scenario files to run, as JSON. Nobody answers questions during this task: decide yourself, and never wait for the user.
1. Read the listed scenario files, and the skill.md, memory.yml and tools of the skills they exercise. Write no new scenarios, and change no scenario file that is not listed. Do not rename, move or delete the listed scenario files. If eval/conftest.yml is missing, write it with the models the simulating-evaluating instructions show.
2. Call validate_scenario for each listed scenario file and fix it until it passes.
3. Call evaluate_agent once with exactly the listed scenario files, run_count 1, and no experiment_timestamp. Then call get_evaluation_status with the returned experiment_timestamp until its status is complete.
"""  # noqa: E501

_FIX_STEPS = """4. If the evaluation cannot run (the deployment is not running, the session expired, another batch is running) or returns not_found, stop and say why. Do not retry it.
5. For each failed run, read its run file under eval/results/, find the cause and its bucket as the fix loop describes, and apply the fix yourself. This replaces "propose the fix and wait": do not ask, fix. Change a scenario only when it, not the agent, is wrong. For a Tool cause, change nothing and name the tool.
6. Call validate_project after your fixes and fix every finding.
Do not run the evaluation again: the deployment does not have your fixes until Studio trains them.
Finish with a short report for the user. This report format replaces the reply rules above: no opening sentence and no status line. When a scenario failed, the report is only this list, with nothing before or after it:
Failures changes:
- <Bucket> - <short name of the cause>: <what failed, naming the user turn>. <What you changed for it in a skill, agent.yml or a scenario>.
Write one bullet per cause, not per scenario, and do not repeat how many scenarios passed or add a status line. When every scenario passed, say in a few lines what each scenario showed. Never name deployments or files under eval/results/.
"""  # noqa: E501

_NO_CLOSING_LINE = """Add no closing line.
"""

_HELD_BACK_SKILLS_STEP = """Add no closing line, except this one: if any skill whose may_add_scenarios is false has no scenario, end the report with this line, even after the failures list: "No scenarios cover <skill names>. Ask me to write them if you want them evaluated." Name the skills by their name, not their id, and leave out built-in skills, whose id starts with builtin_.
"""  # noqa: E501

EVALUATOR_TASK_INSTRUCTIONS = _FULL_RUN_STEPS + _FIX_STEPS + _HELD_BACK_SKILLS_STEP
EVALUATOR_SELECTION_TASK_INSTRUCTIONS = (
    _SELECTED_RUN_STEPS + _FIX_STEPS + _NO_CLOSING_LINE
)


def _evaluator_instructions(task_instructions: str) -> str:
    return (
        MANTLE_SYSTEM_PROMPT
        + "\n"
        + task_instructions
        + "\n\n"
        + SECRET_REFERENCES_GUIDANCE
    )


EVALUATOR_INSTRUCTIONS = _evaluator_instructions(EVALUATOR_TASK_INSTRUCTIONS)
EVALUATOR_SELECTION_INSTRUCTIONS = _evaluator_instructions(
    EVALUATOR_SELECTION_TASK_INSTRUCTIONS
)

EVALUATOR_PROFILE = SubagentProfile(
    name="copilot_v2_evaluator",
    description=(
        "Writes evaluation scenarios for a deployed Mantle agent, runs them and "
        "fixes what fails."
    ),
    # One batch is polled every 30 seconds until it completes.
    request_limit=80,
)

# Copilot skills in the evaluator's instructions from the start. Their
# ``tools:`` must be tools this agent has.
EVALUATOR_SKILL_NAMES = ("simulating-evaluating", "testing-debugging")
# Copilot skills the evaluator loads when a fix needs them.
EVALUATOR_ON_DEMAND_SKILL_NAMES = ("building-skills",)

EVALUATOR_MCP_TOOL_NAMES = frozenset(
    {
        MCP_TOOL_VALIDATE_SCENARIO,
        MCP_TOOL_EVALUATE_AGENT,
        MCP_TOOL_GET_EVALUATION_STATUS,
    }
)


BatchStartedCallback = Callable[[str], Awaitable[None]]


class EvaluationRecorder:
    """Calls the MCP server for the run's agent and keeps the completed batch.

    ``evaluate_agent`` returns a complete batch directly when it runs in the
    foreground; against a deployment it starts the batch and
    ``get_evaluation_status`` returns it once complete. *on_batch_started*
    gets the batch's ``experiment_timestamp`` once, when the batch starts.
    With *scenario_paths*, every ``evaluate_agent`` call runs exactly those
    files, whatever paths the model passed.
    """

    def __init__(
        self,
        on_batch_started: BatchStartedCallback | None = None,
        scenario_paths: list[str] | None = None,
    ) -> None:
        self.result: EvaluateAgentResponse | None = None
        self._on_batch_started = on_batch_started
        self._batch_started = False
        self._scenario_paths = scenario_paths

    async def call_tool(
        self,
        ctx: RunContext[CopilotRunContext],
        call_tool: CallToolFunc,
        name: str,
        tool_args: dict[str, Any],
    ) -> ToolResult:
        """Call *name* for the run's agent and record a completed batch it returns."""
        if name == MCP_TOOL_EVALUATE_AGENT and self._scenario_paths is not None:
            tool_args = {**tool_args, "scenario_paths": list(self._scenario_paths)}
        tool_result = await call_mcp_tool_for_agent(ctx, call_tool, name, tool_args)
        await self._report_batch_start(name, tool_result)
        completed = _completed_batch(name, tool_result)
        if completed is not None:
            self.result = completed
        return tool_result

    async def _report_batch_start(self, name: str, tool_result: object) -> None:
        if self._batch_started or self._on_batch_started is None:
            return
        batch_id = _started_batch_id(name, tool_result)
        if batch_id is not None:
            self._batch_started = True
            await self._on_batch_started(batch_id)


def _started_batch_id(name: str, tool_result: object) -> str | None:
    """Return the batch an ``evaluate_agent`` result started, if it started one."""
    if name != MCP_TOOL_EVALUATE_AGENT:
        return None
    response = _read_tool_result(EvaluateAgentResponse, name, tool_result)
    if response is None or response.error is not None:
        return None
    return response.experiment_timestamp


def _completed_batch(name: str, tool_result: object) -> EvaluateAgentResponse | None:
    """Return the completed batch in an evaluation tool's result, if it holds one."""
    if name == MCP_TOOL_EVALUATE_AGENT:
        response = _read_tool_result(EvaluateAgentResponse, name, tool_result)
        return response if response is not None and _is_complete(response) else None
    if name == MCP_TOOL_GET_EVALUATION_STATUS:
        status = _read_tool_result(EvaluationStatusResponse, name, tool_result)
        if status is None or status.status != "complete" or status.result is None:
            return None
        return status.result if _is_complete(status.result) else None
    return None


_ToolResultModel = TypeVar("_ToolResultModel", bound=BaseModel)


def _read_tool_result(
    model: type[_ToolResultModel], name: str, tool_result: object
) -> _ToolResultModel | None:
    """Return *tool_result* read as *model*, or None when it is not one."""
    if not isinstance(tool_result, dict):
        return None
    try:
        return model.model_validate(tool_result)
    except PydanticValidationError:
        structlogger.warning("evaluator.unreadable_tool_result", tool_name=name)
        return None


def _is_complete(response: EvaluateAgentResponse) -> bool:
    return response.status == "complete" and response.scenario_results is not None


def _offers_evaluation_tool(
    ctx: RunContext[CopilotRunContext], tool_def: ToolDefinition
) -> bool:
    return tool_def.name in EVALUATOR_MCP_TOOL_NAMES


def _evaluation_toolset(
    recorder: EvaluationRecorder,
) -> AbstractToolset[CopilotRunContext]:
    """Return the MCP server's evaluation tools, called through *recorder*."""
    config = PydanticAIConfig()
    return MCPToolset(
        config.mcp_url,
        max_retries=MCP_TOOL_MAX_RETRIES,
        read_timeout=config.stream_event_timeout,
        process_tool_call=recorder.call_tool,
    ).filtered(_offers_evaluation_tool)


def _evaluator_skills() -> tuple[tuple[CopilotSkill, ...], tuple[CopilotSkill, ...]]:
    """Return the evaluator's Copilot skills: those it starts with, and on demand.

    A skill missing from the catalog (for example one that failed to load) is
    logged and left out, so the evaluation still runs without it.
    """
    catalog = get_skill_catalog()
    return (
        catalog.get_present(EVALUATOR_SKILL_NAMES),
        catalog.get_present(EVALUATOR_ON_DEMAND_SKILL_NAMES),
    )


def _build_agent(
    validation: ProjectValidation,
    recorder: EvaluationRecorder,
    skills: tuple[CopilotSkill, ...] = (),
    on_demand_skills: tuple[CopilotSkill, ...] = (),
    instructions: str = EVALUATOR_INSTRUCTIONS,
) -> Agent[CopilotRunContext, str]:
    """Construct the evaluator agent.

    Its ``validate_project`` tool and its output validator share *validation*,
    and its MCP evaluation tools report completed batches to *recorder*.
    *skills* are part of its instructions; *on_demand_skills* it loads by name.
    """
    agent: Agent[CopilotRunContext, str] = build_subagent_agent(
        EVALUATOR_PROFILE,
        deps_type=CopilotRunContext,
        output_type=str,
        instructions=instructions,
        capabilities=[
            *skill_capabilities(skills, defer_loading=False),
            *skill_capabilities(on_demand_skills),
        ],
        toolsets=[_evaluation_toolset(recorder)],
    )
    register_file_tools(agent)
    register_document_search_tools(agent)
    register_skill_tools(agent)
    register_project_validation(agent, validation)
    return agent


async def evaluate_and_fix(
    brief: EvaluationBrief,
    workspace: CopilotWorkspace,
    agent_id: str,
    remote_eval: RemoteEvalTarget,
    model_choice: ModelChoice,
    event_stream_handler: EventStreamHandler[CopilotRunContext] | None = None,
    on_batch_started: BatchStartedCallback | None = None,
) -> EvaluationReport:
    """Run the evaluator once: write or take scenarios, run them, fix what failed.

    Args:
        brief: The skills the scenarios must cover, and the scenario files
            to run when only some run.
        workspace: The checkout of the branch to evaluate. The evaluator
            reads and writes files under its folder and commits nothing, and
            its calls to the MCP server name its branch.
        agent_id: The agent the MCP server's evaluation tools act on.
        remote_eval: The Studio deployment to evaluate and the session that
            reaches it.
        model_choice: The model and thinking setting the user picked.
        event_stream_handler: Gets every event of the run, tool calls and
            their results included.
        on_batch_started: Gets the ``experiment_timestamp`` of the batch once
            the evaluation tools started it.

    Returns:
        The model's report, the batch the evaluation tools completed, if any,
        and whether the project passed validation at the end of the run.
    """
    # Off the event loop: the first call reads the packaged skills from disk.
    skills, on_demand_skills = await asyncio.to_thread(_evaluator_skills)
    project_generator = workspace.project_generator
    validation = ProjectValidation(project_generator)
    recorder = EvaluationRecorder(on_batch_started, brief.scenario_paths)
    agent = _build_agent(
        validation,
        recorder,
        skills,
        on_demand_skills,
        EVALUATOR_INSTRUCTIONS
        if brief.scenario_paths is None
        else EVALUATOR_SELECTION_INSTRUCTIONS,
    )
    deps = CopilotRunContext(
        request=RunRequest(
            thread_id="agent-evaluation",
            run_id=uuid.uuid4().hex,
            messages=(),
        ),
        project_path=str(project_generator.project_folder),
        agent_id=agent_id,
        workspace=workspace,
        uses_mantle_layout=True,
        skills=(*skills, *on_demand_skills),
        remote_eval=remote_eval,
    )
    result = await agent.run(
        brief.model_dump_json(),
        deps=deps,
        model=model_choice.model(),
        model_settings=model_choice.model_settings(),
        usage_limits=EVALUATOR_PROFILE.usage_limits(),
        event_stream_handler=event_stream_handler,
    )
    return EvaluationReport(
        summary=result.output,
        result=recorder.result,
        project_valid=validation.passed(deps),
    )
