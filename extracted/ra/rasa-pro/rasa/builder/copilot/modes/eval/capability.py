"""Eval mode: Copilot evaluates the agent's scenarios and fixes what fails.

Eval mode's card offers the evaluation after a build or an earlier evaluation,
and the click starts the evaluation job (:class:`EvalActions`), which runs the
evaluator subagent. When the user asks for an evaluation in words, the chat
model calls the ``run_evaluations`` tool instead, which starts the same job and
ends the turn with the same ``eval_job_started`` event. So Studio shows the
same progress and result cards either way.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any, Optional

from pydantic import BaseModel
from pydantic_ai import ModelRetry, RunContext, ToolOutput
from pydantic_ai.capabilities import AbstractCapability
from pydantic_ai.tools import SystemPromptFunc, ToolDefinition
from pydantic_ai.toolsets import AgentToolset, FunctionToolset

from rasa.builder.copilot.mcp_server.tools.scenario import ScenarioType
from rasa.builder.copilot.modes.eval.actions import (
    EvalActions,
    start_evaluation,
    workspace_key_of,
)
from rasa.builder.copilot.modes.eval.cards import EvalJobStarted
from rasa.builder.copilot.modes.plan.capability import PlanMode
from rasa.builder.copilot.pydantic_ai.actions import ActionRefused, ActionResult
from rasa.builder.copilot.pydantic_ai.file_tools import project_path_of
from rasa.builder.copilot.pydantic_ai.run_context import CopilotRunContext
from rasa.builder.eval_scenarios import list_eval_scenarios
from rasa.builder.job_runner import JobRunner, JobRunningError
from rasa.builder.workspace import WorkspaceManager

RUN_EVALUATIONS_TOOL = "run_evaluations"
LIST_SCENARIOS_TOOL = "list_scenarios"
# Each refusal is a tool retry, and pydantic-ai ends the run once a tool has
# failed more often than this.
_RUN_EVALUATIONS_RETRIES = 3
_AGENT_BUSY_HINT = (
    "A job or another chat turn is working on this branch. Tell the user to "
    "ask for the evaluation again once it ends."
)
# Refusals of named scenarios the model can fix itself in a retry; any other
# is for the user.
_SELECTION_REFUSAL_HINTS = {
    "unknown_scenarios": (
        f"Call `{LIST_SCENARIOS_TOOL}` and pass the paths it returns exactly."
    ),
    "too_many_scenarios": "Ask the user which scenarios to run.",
    "duplicate_scenario_names": (
        "Pass only one of the files that share a file name, and tell the user "
        "the other needs an evaluation of its own."
    ),
}
_WRITE_SCENARIOS_HINT = (
    "Ask the user whether you should write new scenarios, and for which skills. "
    "If they say yes, write them, then tell the user to ask for the run once "
    "training finishes."
)
_UNDEPLOYED_CHANGES_HINT = (
    "You changed the agent in this turn, and evaluations test the agent deployed "
    "in Agent Preview, which does not have those changes yet. Do not call "
    f"`{RUN_EVALUATIONS_TOOL}` again in this turn. Tell the user that Studio "
    "trains the changes when your reply ends, and to ask for the evaluation "
    "again once training finishes."
)

EVAL_MODE_INSTRUCTIONS = f"""\
# Evaluations

When the user asks to run, rerun or test the evaluations, call \
`{RUN_EVALUATIONS_TOOL}`. It starts an evaluation in the background that runs \
the scenario files under `eval/scenarios/` as they are against the agent \
deployed in Agent Preview, and fixes what fails. It writes new scenarios only \
for skills that have none; once any scenario was deleted, only for skills \
added since, and never for built-in skills (`builtin_*`). To cover another \
skill, write its scenarios yourself. The call ends your turn, and the user \
sees the progress and the results in this chat.

The scenario files are the user's. When the user asks to add, change, \
shorten, merge or delete scenarios, make those changes to the files yourself \
in this turn, before anything else. The evaluation never makes them for you. \
`scenario_paths` only picks which files run: it never stands in for deleting \
or changing a file. After you changed files in a turn, do not call \
`{RUN_EVALUATIONS_TOOL}` in that turn: the deployed agent gets your changes \
only after training. Say what you changed and tell the user to ask for the \
run once training finishes.

To run only some scenarios, call `{LIST_SCENARIOS_TOOL}`, which lists the \
agent's scenarios with their path, name and type, and pass the paths of the \
ones the user asked for as `scenario_paths`. Match them by name, or by type \
when the user asks for a kind of scenario. When you pick scenarios by type, \
tell the user about scenarios that have no type, since they match no type. \
To run the scenarios that failed last time, pass `failed_last_run` instead: \
the evaluation finds them in its last results.
"""


class ScenarioListing(BaseModel):
    """One scenario file as ``list_scenarios`` returns it."""

    path: str
    name: Optional[str]
    type: Optional[ScenarioType]
    error: Optional[str]


async def list_scenarios(ctx: RunContext[CopilotRunContext]) -> list[ScenarioListing]:
    """List the agent's evaluation scenarios with their path, name and type.

    A scenario with an ``error`` cannot run until the error is fixed.
    """
    scenarios = await asyncio.to_thread(list_eval_scenarios, Path(project_path_of(ctx)))
    return [
        ScenarioListing(
            path=scenario.path,
            name=scenario.name,
            type=scenario.type,
            error=scenario.error,
        )
        for scenario in scenarios.scenarios
    ]


class EvalMode(AbstractCapability[CopilotRunContext]):
    """Copilot's eval mode: the click and the chat tools that evaluate the agent.

    Register the capability itself with the runtime, which finds its action
    handlers and custom event outputs by their members.
    """

    def __init__(self, job_runner: JobRunner, workspace_manager: WorkspaceManager):
        self.job_runner = job_runner
        self.workspace_manager = workspace_manager
        self._actions = EvalActions(job_runner, workspace_manager)

    @classmethod
    def get_serialization_name(cls) -> str | None:
        """Opt out of spec serialization: the capability holds live services."""
        return None

    def action_types(self) -> list[str]:
        """Return eval mode's click actions."""
        return self._actions.action_types()

    async def handle_action(
        self, action: dict[str, Any], deps: CopilotRunContext
    ) -> ActionResult:
        """Handle one eval click with no model call, or raise ``ActionRefused``."""
        return await self._actions.handle(action, deps)

    def get_toolset(self) -> AgentToolset[CopilotRunContext]:
        """Return the read tool that lists the agent's scenarios."""
        return FunctionToolset([list_scenarios])

    async def prepare_tools(
        self, ctx: RunContext[CopilotRunContext], tool_defs: list[ToolDefinition]
    ) -> list[ToolDefinition]:
        """Offer ``list_scenarios`` only in a run that can evaluate the agent."""
        if _can_evaluate(ctx.deps):
            return tool_defs
        return [tool for tool in tool_defs if tool.name != LIST_SCENARIOS_TOOL]

    def get_instructions(self) -> SystemPromptFunc[CopilotRunContext]:
        """Return the evaluation instructions, given only to runs that can evaluate."""

        def eval_mode_instructions(ctx: RunContext[CopilotRunContext]) -> str | None:
            return EVAL_MODE_INSTRUCTIONS if _can_evaluate(ctx.deps) else None

        return eval_mode_instructions

    async def prepare_output_tools(
        self, ctx: RunContext[CopilotRunContext], tool_defs: list[ToolDefinition]
    ) -> list[ToolDefinition]:
        """Offer ``run_evaluations`` only in a run that can evaluate the agent."""
        if _can_evaluate(ctx.deps):
            return tool_defs
        return [tool for tool in tool_defs if tool.name != RUN_EVALUATIONS_TOOL]

    def custom_event_output_types(self) -> list[ToolOutput[Any]]:
        """Return the output tool that starts an evaluation and ends the run.

        Starting the job ends the run, as plan mode's job tools do, so the
        turn writes nothing after the job took over the branch.
        """
        return [
            ToolOutput(
                self._run_evaluations,
                name=RUN_EVALUATIONS_TOOL,
                max_retries=_RUN_EVALUATIONS_RETRIES,
            )
        ]

    async def _run_evaluations(
        self,
        ctx: RunContext[CopilotRunContext],
        scenario_paths: Optional[list[str]] = None,
        failed_last_run: bool = False,
    ) -> EvalJobStarted:
        """Evaluate the agent in the background and fix what fails.

        This ends your turn. The progress and the results arrive later in this
        chat. With neither argument, every scenario runs.

        Args:
            ctx: The chat's run context.
            scenario_paths: Run only these scenarios, by their paths from
                `list_scenarios`.
            failed_last_run: Run only the scenarios that failed in the last
                finished evaluation.
        """
        deps = ctx.deps
        if deps.agent_id is None:
            raise ModelRetry("No agent to evaluate. Tell the user that.")
        # A turn that changed files commits them when it ends. That commit is
        # not deployed yet, and it must not race the job's own writes on the branch.
        if deps.made_changes:
            raise ModelRetry(_UNDEPLOYED_CHANGES_HINT)
        try:
            # This run holds the workspace with every other chat run, and the
            # job would commit or discard what they write, so it takes the
            # workspace from them first.
            async with self.job_runner.claim_workspace_from_chat_run(
                workspace_key_of(deps)
            ):
                started = await start_evaluation(
                    self.job_runner,
                    self.workspace_manager,
                    deps,
                    scenario_paths,
                    failed_last_run,
                )
        except ActionRefused as exc:
            hint = "Tell the user that."
            if scenario_paths:
                hint = _SELECTION_REFUSAL_HINTS.get(exc.code, hint)
            elif exc.code in {"scenarios_deleted", "no_scenarios"}:
                hint = _WRITE_SCENARIOS_HINT
            raise ModelRetry(f"{exc.message} {hint}") from exc
        except JobRunningError as exc:
            raise ModelRetry(_AGENT_BUSY_HINT) from exc
        job = started.job
        return EvalJobStarted(
            job_id=job.id, kind=job.kind, branch=job.branch, note=started.note
        )


def _can_evaluate(deps: CopilotRunContext) -> bool:
    """Return whether the run may start an evaluation of the branch it is on.

    Evaluations need a Mantle agent with a Studio deployment, so a run planning
    an empty agent has none.
    """
    return (
        deps.agent_id is not None
        and deps.remote_eval is not None
        and deps.uses_mantle_layout
        and not deps.is_mode_active(PlanMode.mode_name)
    )
