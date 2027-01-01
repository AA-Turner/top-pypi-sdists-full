"""Plan mode: Copilot asks questions and plans a new agent in the chat.

Plan mode is a Copilot capability. It is active in every run whose agent is
empty (:meth:`PlanMode.is_active`). In such a run Copilot cannot change files or
create branches. Its tools end the turn with a card: the questions, a started
planning or revision job, or the request to approve the plan.
"""

from __future__ import annotations

import uuid
from collections.abc import Awaitable
from typing import Annotated, Any, ClassVar

from pydantic import BaseModel, Field, ValidationError, model_validator
from pydantic_ai import ModelRetry, RunContext, ToolOutput
from pydantic_ai.capabilities import AbstractCapability
from pydantic_ai.tools import SystemPromptFunc, ToolDefinition

from rasa.builder.copilot.constants import (
    TOOL_CREATE_BRANCH,
    TOOL_DELETE_PROJECT_FILES,
    TOOL_EDIT_PROJECT_FILE,
    TOOL_MOVE_PROJECT_FILE,
    TOOL_UPDATE_MULTIPLE_FILES,
    TOOL_WRITE_PROJECT_FILE,
)
from rasa.builder.copilot.modes.plan.actions import PlanActions
from rasa.builder.copilot.modes.plan.models import (
    PLAN_REVISION_JOB_KIND,
    PLANNING_JOB_KIND,
    AgentPlanRecord,
    PlanStatus,
)
from rasa.builder.copilot.modes.plan.store import SQLitePlanStore
from rasa.builder.copilot.pydantic_ai.actions import ActionResult
from rasa.builder.copilot.pydantic_ai.custom_events import CustomEventOutput
from rasa.builder.copilot.pydantic_ai.persisted_messages import trailing_user_text
from rasa.builder.copilot.pydantic_ai.run_context import CopilotRunContext
from rasa.builder.copilot.pydantic_ai.types import RunHost, RunRequest
from rasa.builder.copilot.subagents.model_choice import ModelChoice
from rasa.builder.job_runner import JobRecord, JobRunner, JobRunningError
from rasa.builder.workspace import WorkspaceManager, main_workspace_key

ASK_QUESTIONS_TOOL = "ask_questions"
START_PLANNING_TOOL = "start_planning"
REVISE_PLAN_TOOL = "revise_plan"
CONFIRM_APPROVAL_TOOL = "confirm_approval"
MAX_QUESTIONS = 5

_TOOLS_HIDDEN_IN_PLAN_MODE = frozenset(
    {
        TOOL_WRITE_PROJECT_FILE,
        TOOL_UPDATE_MULTIPLE_FILES,
        TOOL_EDIT_PROJECT_FILE,
        TOOL_DELETE_PROJECT_FILES,
        TOOL_MOVE_PROJECT_FILE,
        TOOL_CREATE_BRANCH,
    }
)
_OUTPUT_TOOLS = frozenset(
    {ASK_QUESTIONS_TOOL, START_PLANNING_TOOL, REVISE_PLAN_TOOL, CONFIRM_APPROVAL_TOOL}
)
# Each refusal is a tool retry, and pydantic-ai ends the run once a tool has
# failed more often than this.
_PLANNING_TOOL_RETRIES = 3
_JOB_RUNS_HINT = "A job runs for this agent. Tell the user to wait until it ends."
_START_OVER_HINT = (
    "The build of this chat's plan failed. Tell the user to select Start over "
    "to plan the agent again."
)

PLAN_MODE_INSTRUCTIONS = f"""\
You are in plan mode: the agent is empty, and you help the user plan it before \
anything is built. You cannot change files or create branches in plan mode.

- Ask first. When you need answers to plan well, call `{ASK_QUESTIONS_TOOL}` once \
with at most {MAX_QUESTIONS} questions. Give each question options and, when you \
have one, your recommended option. The questions end your turn.
- The user picks options, answers in their own words, or skips. Their reply \
arrives as the next user message. After a skip, use your recommended options.
- An answer alone does not start a plan. When you know enough, call \
`{START_PLANNING_TOOL}` with a short brief of the agent and the user's answers. \
The call ends your turn, and the plan arrives later in this chat as a "plan \
ready" message.
- To change the plan in this chat, call `{REVISE_PLAN_TOOL}` with the change the \
user asked for. The call ends your turn, and the new revision arrives later.
- Trust this run's agent state over older turns: the agent is empty now, even \
when the history talks about earlier plans or builds.
- Never say that a plan is approved or that a build started. Only the user's \
click on Approve approves a plan. When the user approves the plan in words, call \
`{CONFIRM_APPROVAL_TOOL}`: it shows the Approve button and ends your turn.
"""


class PlanAnswers(BaseModel):
    """The user's answers to a questions card, as the card sends them.

    ``answers`` maps a question id to the picked option ids, or to the text the
    user typed. ``skipped`` is true when the user skipped the questions.
    """

    question_set_id: str
    answers: dict[str, list[str] | str] = {}
    skipped: bool = False


class QuestionOption(BaseModel):
    """One answer the user can pick."""

    id: str
    label: str


class Question(BaseModel):
    """One multiple-choice question for the user."""

    id: str = Field(description="A short, stable key for the question.")
    text: str
    options: list[QuestionOption]
    multiple: bool = Field(
        default=False, description="Whether the user may pick more than one option."
    )
    recommended: list[str] = Field(
        default=[],
        description=(
            "The ids of the options you recommend. At most one unless "
            "`multiple` is true."
        ),
    )

    @model_validator(mode="after")
    def _recommend_own_options(self) -> Question:
        if not self.multiple and len(self.recommended) > 1:
            raise ValueError(
                f"Question '{self.id}' is single choice but recommends "
                f"{len(self.recommended)} options."
            )
        option_ids = {option.id for option in self.options}
        if unknown := [
            option_id for option_id in self.recommended if option_id not in option_ids
        ]:
            raise ValueError(
                f"Question '{self.id}' recommends unknown options {unknown}."
            )
        return self

    def recommended_labels(self) -> list[str]:
        """Return the labels of the recommended options, in option order."""
        return [
            option.label for option in self.options if option.id in self.recommended
        ]


class QuestionSet(CustomEventOutput):
    """The questions that one ``ask_questions`` call shows."""

    event_name: ClassVar[str] = "questions"

    question_set_id: str
    questions: list[Question]

    def text(self) -> str:
        """Return the questions and their recommendations as chat history."""
        lines = ["Copilot asked:"]
        for number, question in enumerate(self.questions, start=1):
            line = f"{number}. {question.text}"
            if labels := question.recommended_labels():
                line += f" Recommended: {', '.join(labels)}."
            lines.append(line)
        return "\n".join(lines)


class ApprovalRequest(CustomEventOutput):
    """The confirm card for a plan that the user approved in words."""

    event_name: ClassVar[str] = "approval_requested"

    plan_id: str
    revision: int

    def text(self) -> str:
        """Return the question the card asks."""
        return f"Ready to build revision {self.revision}?"


class PlanJobStarted(CustomEventOutput):
    """The card for a planning or revision job that started in this chat."""

    event_name: ClassVar[str] = "plan_job_started"

    job_id: str
    kind: str

    def text(self) -> str:
        """Return what the job does."""
        if self.kind == PLANNING_JOB_KIND:
            return "Planning started."
        return "Revising the plan."


async def ask_questions(
    questions: Annotated[list[Question], Field(min_length=1, max_length=MAX_QUESTIONS)],
) -> QuestionSet:
    """Ask the user multiple-choice questions about the agent to plan.

    This ends your turn. The answers arrive as the next user message.
    """
    return QuestionSet(question_set_id=uuid.uuid4().hex, questions=questions)


class PlanMode(AbstractCapability[CopilotRunContext]):
    """Copilot's plan mode for an empty agent.

    Register the capability itself with the runtime: the runtime finds its
    run mode, custom event outputs and action handlers by their members. Outside plan
    mode it adds nothing to a run. Its click actions live in :class:`PlanActions`.
    """

    mode_name: ClassVar[str] = "plan_mode"
    skips_classifier: ClassVar[bool] = True

    def __init__(
        self,
        plan_store: SQLitePlanStore,
        job_runner: JobRunner,
        workspace_manager: WorkspaceManager,
    ) -> None:
        self.plan_store = plan_store
        self.job_runner = job_runner
        self.workspace_manager = workspace_manager
        self._actions = PlanActions(plan_store, job_runner, workspace_manager)

    @classmethod
    def get_serialization_name(cls) -> str | None:
        """Opt out of spec serialization: the capability holds live services."""
        return None

    def is_active(self, request: RunRequest, host: RunHost) -> bool:
        """Return whether the run plans an empty agent."""
        return host.agent_empty

    def action_types(self) -> list[str]:
        """Return the plan's click actions: approve, start over, edit the text."""
        return self._actions.action_types()

    async def handle_action(
        self, action: dict[str, Any], deps: CopilotRunContext
    ) -> ActionResult:
        """Handle one plan click with no model call, or raise ``ActionRefused``."""
        return await self._actions.handle(action, deps)

    def get_instructions(self) -> SystemPromptFunc[CopilotRunContext]:
        """Return the plan mode instructions, given only to plan-mode runs."""

        def plan_mode_instructions(ctx: RunContext[CopilotRunContext]) -> str | None:
            return (
                PLAN_MODE_INSTRUCTIONS
                if ctx.deps.is_mode_active(self.mode_name)
                else None
            )

        return plan_mode_instructions

    async def before_run(self, ctx: RunContext[CopilotRunContext]) -> None:
        """Make the run's thread the user's plan thread for the agent.

        A thread stays the plan thread while it holds an unfinished plan, so
        the user can always find the way back to that plan.
        """
        deps = ctx.deps
        if not (deps.is_mode_active(self.mode_name) and deps.agent_id and deps.user_id):
            return
        unfinished = await self.plan_store.list_unfinished_plans(deps.agent_id)
        if any(plan.thread_id != deps.request.thread_id for plan in unfinished):
            return
        await self.plan_store.set_plan_thread(
            deps.agent_id, deps.user_id, deps.request.thread_id
        )

    async def prepare_tools(
        self, ctx: RunContext[CopilotRunContext], tool_defs: list[ToolDefinition]
    ) -> list[ToolDefinition]:
        """Hide the file changes and branching in plan mode."""
        if not ctx.deps.is_mode_active(self.mode_name):
            return tool_defs
        return [
            tool for tool in tool_defs if tool.name not in _TOOLS_HIDDEN_IN_PLAN_MODE
        ]

    async def prepare_output_tools(
        self, ctx: RunContext[CopilotRunContext], tool_defs: list[ToolDefinition]
    ) -> list[ToolDefinition]:
        """Offer the output tools only in plan mode, and confirm only for a draft.

        The confirm card needs a draft in this chat and no running job, so a
        job that a tool starts hides it for the rest of the run.
        """
        if not ctx.deps.is_mode_active(self.mode_name):
            hidden = _OUTPUT_TOOLS
        elif await self._can_confirm_approval(ctx.deps):
            hidden = frozenset()
        else:
            hidden = frozenset({CONFIRM_APPROVAL_TOOL})
        return [tool for tool in tool_defs if tool.name not in hidden]

    def custom_event_output_types(self) -> list[ToolOutput[Any]]:
        """Return the output tools that end a run with a plan mode custom event.

        Starting a job ends the run too: a model told only to end its turn can
        answer with nothing, and the retry that pydantic-ai sends for an empty
        answer then reads to it like a new request.
        """
        return [
            ToolOutput(ask_questions, name=ASK_QUESTIONS_TOOL),
            ToolOutput(
                self._start_planning,
                name=START_PLANNING_TOOL,
                max_retries=_PLANNING_TOOL_RETRIES,
            ),
            ToolOutput(
                self._revise_plan,
                name=REVISE_PLAN_TOOL,
                max_retries=_PLANNING_TOOL_RETRIES,
            ),
            ToolOutput(self._confirm_approval, name=CONFIRM_APPROVAL_TOOL),
        ]

    async def _start_planning(
        self, ctx: RunContext[CopilotRunContext], brief: str, answers: str = ""
    ) -> PlanJobStarted:
        """Start planning the new agent in the background.

        This ends your turn. The plan arrives later in this chat.

        Args:
            brief: A short description of the agent the user wants.
            answers: The user's answers to your questions, as readable text.
        """
        deps = ctx.deps
        agent_id, user_id = _caller_of(deps)
        await self._refuse_while_a_job_runs(agent_id)
        chat_plan = await self.plan_store.get_thread_plan(
            agent_id, deps.request.thread_id
        )
        if chat_plan is not None:
            raise ModelRetry(
                _START_OVER_HINT
                if chat_plan.status == PlanStatus.FAILED
                else f"This chat already has a plan: use {REVISE_PLAN_TOOL} to "
                f"change it."
            )
        if await self.plan_store.list_unfinished_plans(agent_id):
            raise ModelRetry(
                "Another chat holds this agent's plan. Ask the user to continue "
                "in that chat."
            )
        job = await _start_job_or_retry(
            self.job_runner.start(
                PLANNING_JOB_KIND,
                main_workspace_key(agent_id),
                deps.request.thread_id,
                {
                    "brief": brief,
                    "answers": _answers_text(deps, answers),
                    "user_id": user_id,
                    **ModelChoice.from_request(deps.request).to_payload(),
                },
            )
        )
        return PlanJobStarted(job_id=job.id, kind=job.kind)

    async def _revise_plan(
        self, ctx: RunContext[CopilotRunContext], feedback: str
    ) -> PlanJobStarted:
        """Revise this chat's draft plan in the background.

        This ends your turn. The new revision arrives later in this chat.

        Args:
            feedback: The change the user asked for, in their words.
        """
        deps = ctx.deps
        agent_id, user_id = _caller_of(deps)
        await self._refuse_while_a_job_runs(agent_id)
        draft = await self._thread_draft(agent_id, deps.request.thread_id)
        if draft is None:
            raise ModelRetry(
                f"This chat has no draft plan to revise. If its build failed, tell "
                f"the user to select Start over; else call {START_PLANNING_TOOL}."
            )
        job = await _start_job_or_retry(
            self.job_runner.start(
                PLAN_REVISION_JOB_KIND,
                main_workspace_key(agent_id),
                deps.request.thread_id,
                {
                    "plan_id": draft.plan_id,
                    "feedback": feedback,
                    "user_id": user_id,
                    **ModelChoice.from_request(deps.request).to_payload(),
                },
            )
        )
        return PlanJobStarted(job_id=job.id, kind=job.kind)

    async def _confirm_approval(
        self, ctx: RunContext[CopilotRunContext]
    ) -> ApprovalRequest:
        """Ask the user to confirm the approval they gave in words, and end the turn.

        It shows the plan's Approve button. It approves nothing.
        """
        agent_id, _ = _caller_of(ctx.deps)
        draft = await self._thread_draft(agent_id, ctx.deps.request.thread_id)
        if draft is None:
            raise ModelRetry("This chat has no draft plan to approve.")
        return ApprovalRequest(
            plan_id=draft.plan_id, revision=draft.latest_revision.revision
        )

    async def _refuse_while_a_job_runs(self, agent_id: str) -> None:
        # Checked before the plan, whose hints would send the user to Start over.
        if await self.job_runner.active_job(main_workspace_key(agent_id)):
            raise ModelRetry(_JOB_RUNS_HINT)

    async def _can_confirm_approval(self, deps: CopilotRunContext) -> bool:
        if deps.agent_id is None:
            return False
        if await self.job_runner.active_job(main_workspace_key(deps.agent_id)):
            return False
        return (
            await self._thread_draft(deps.agent_id, deps.request.thread_id) is not None
        )

    async def _thread_draft(
        self, agent_id: str, thread_id: str
    ) -> AgentPlanRecord | None:
        record = await self.plan_store.get_thread_plan(agent_id, thread_id)
        return record if record and record.status == PlanStatus.DRAFT else None


def _caller_of(deps: CopilotRunContext) -> tuple[str, str]:
    if deps.agent_id is None or deps.user_id is None:
        raise ModelRetry("Planning is not available in this session.")
    return deps.agent_id, deps.user_id


def _answers_text(deps: CopilotRunContext, model_answers: str) -> str:
    """Return the card's readable answers, else the answers the model passed.

    The questions card sends its answers as the user's message, so that text is what
    the user picked. After a skip the model passes its recommendations.
    """
    if deps.request.plan_answers is None:
        return model_answers
    try:
        plan_answers = PlanAnswers.model_validate(deps.request.plan_answers)
    except ValidationError:
        return model_answers
    if plan_answers.skipped:
        return model_answers
    return trailing_user_text(deps.request.messages) or model_answers


async def _start_job_or_retry(job_start: Awaitable[JobRecord]) -> JobRecord:
    try:
        return await job_start
    except JobRunningError as exc:
        raise ModelRetry(_JOB_RUNS_HINT) from exc
