"""Plan mode's click actions: approve the plan, start over, and edit its text.

Studio sends each click as a chat run with ``state.action``. Code handles it
with no model call, and the user row that it writes is what Copilot reads in
the next turn. Only the Approve click approves a plan.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from http import HTTPStatus
from typing import Any, TypeVar

import structlog
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from rasa.builder.branches import branches_besides_main
from rasa.builder.commit_authors import author_payload
from rasa.builder.copilot.modes.plan.models import (
    BUILD_JOB_KIND,
    MAX_PLAN_TEXT_CHARS,
    USER_REVISION_SOURCE,
    AgentPlanRecord,
    PlanStatus,
)
from rasa.builder.copilot.modes.plan.store import (
    InvalidPlanTransitionError,
    SQLitePlanStore,
    StaleRevisionError,
)
from rasa.builder.copilot.pydantic_ai.actions import ActionRefused, ActionResult
from rasa.builder.copilot.pydantic_ai.custom_events import custom_event
from rasa.builder.copilot.pydantic_ai.run_context import CopilotRunContext
from rasa.builder.copilot.subagents.agent_build_plan import AgentBuildPlan
from rasa.builder.copilot.subagents.model_choice import ModelChoice
from rasa.builder.exceptions import AgentHasBranchesError
from rasa.builder.job_runner import JobRecord, JobRunner, JobRunningError
from rasa.builder.workspace import (
    WorkspaceManager,
    is_agent_empty,
    main_workspace_key,
)

APPROVE_PLAN_ACTION = "approve_plan"
DISCARD_PLAN_ACTION = "discard_plan"
SAVE_PLAN_TEXT_ACTION = "save_plan_text"
BUILD_JOB_STARTED_EVENT = "build_job_started"

structlogger = structlog.get_logger()


class _PlanAction(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    type: str
    plan_id: str


class _ApprovePlan(_PlanAction):
    revision: int


class _SavePlanText(_PlanAction):
    revision: int
    plan_text: str = Field(max_length=MAX_PLAN_TEXT_CHARS)


_ActionT = TypeVar("_ActionT", bound=_PlanAction)
_ActionHandler = Callable[[dict[str, Any], CopilotRunContext], Awaitable[ActionResult]]


class PlanActions:
    """Handles the plan's clicks for the agent's plan in the current chat."""

    def __init__(
        self,
        plan_store: SQLitePlanStore,
        job_runner: JobRunner,
        workspace_manager: WorkspaceManager,
    ) -> None:
        self.plan_store = plan_store
        self.job_runner = job_runner
        self.workspace_manager = workspace_manager
        self._handlers: dict[str, _ActionHandler] = {
            APPROVE_PLAN_ACTION: self._approve,
            DISCARD_PLAN_ACTION: self._discard,
            SAVE_PLAN_TEXT_ACTION: self._save_text,
        }

    def action_types(self) -> list[str]:
        """Return the click actions this class handles."""
        return list(self._handlers)

    async def handle(
        self, action: dict[str, Any], deps: CopilotRunContext
    ) -> ActionResult:
        """Handle one click while holding the agent's workspace.

        The claim is taken before the handler's state checks, so a click
        during a chat turn, a job, or another click gets ``job_running``
        instead of changing the plan under them.

        Raises:
            ActionRefused: 400 for a malformed action, 404 for a plan that is
                not in this chat, 409 when a job or chat turn holds the agent
                or the plan's state refuses the click.
        """
        handler = self._handlers.get(str(action.get("type")))
        if handler is None:
            raise ActionRefused(
                "unknown_action", "Unknown action.", status=HTTPStatus.BAD_REQUEST
            )
        if deps.agent_id is None:
            raise _plan_not_found()
        try:
            async with self.job_runner.claim_workspace(
                main_workspace_key(deps.agent_id)
            ):
                return await handler(action, deps)
        except JobRunningError as exc:
            raise ActionRefused(
                "job_running", "Another job is running for this agent."
            ) from exc

    async def _approve(
        self, raw_action: dict[str, Any], deps: CopilotRunContext
    ) -> ActionResult:
        """Approve the draft and start its build."""
        action = _parsed(_ApprovePlan, raw_action)
        record = await self._thread_plan(action.plan_id, deps)
        job = await self._start_build(action, record.agent_id, deps)
        structlogger.info(
            "agent_plan.action.build_started",
            plan_id=action.plan_id,
            job_id=job.id,
            thread_id=deps.request.thread_id,
        )
        return ActionResult(
            user_text=(
                f"Approved the plan (revision {action.revision}). The build started."
            ),
            events=[
                custom_event(
                    BUILD_JOB_STARTED_EVENT,
                    {"job_id": job.id, "kind": job.kind, "plan_id": action.plan_id},
                    agent_id=record.agent_id,
                    text="The build started.",
                )
            ],
        )

    async def _start_build(
        self, action: _ApprovePlan, agent_id: str, deps: CopilotRunContext
    ) -> JobRecord:
        main = self.workspace_manager.get_or_create(agent_id)
        if branches := await branches_besides_main(main):
            raise ActionRefused(
                "agent_has_branches", str(AgentHasBranchesError(branches))
            )
        if not await asyncio.to_thread(is_agent_empty, main):
            raise ActionRefused(
                "agent_not_empty", "The agent already has commits on `main`."
            )
        try:
            return await self.job_runner.start(
                BUILD_JOB_KIND,
                main_workspace_key(agent_id),
                deps.request.thread_id,
                {
                    "plan_id": action.plan_id,
                    "revision": action.revision,
                    "user_id": deps.user_id,
                    **author_payload(deps.commit_author),
                    "assistant_id": deps.assistant_id,
                    **ModelChoice.from_request(deps.request).to_payload(),
                },
                in_transaction=lambda conn, job: self.plan_store.approve_draft(
                    conn, action.plan_id, action.revision, job.id
                ),
            )
        except StaleRevisionError as exc:
            raise ActionRefused("stale_revision", str(exc)) from exc
        except InvalidPlanTransitionError as exc:
            raise _invalid_status(exc) from exc

    async def _discard(
        self, raw_action: dict[str, Any], deps: CopilotRunContext
    ) -> ActionResult:
        """Discard the plan, and let the user start over.

        A plan left approved or building by a build that stopped without
        failing it would otherwise hold the agent, with no way out.
        """
        action = _parsed(_PlanAction, raw_action)
        record = await self._thread_plan(action.plan_id, deps)
        try:
            await self.plan_store.set_status(
                action.plan_id, PlanStatus.DISCARDED, expected=record.status
            )
        except InvalidPlanTransitionError as exc:
            raise _invalid_status(exc) from exc
        if deps.user_id is not None:
            await self.plan_store.clear_plan_thread(
                record.agent_id, deps.user_id, deps.request.thread_id
            )
        return ActionResult(user_text="Started over.")

    async def _save_text(
        self, raw_action: dict[str, Any], deps: CopilotRunContext
    ) -> ActionResult:
        """Save the user's edit of the plan text as a new revision.

        The edit names the revision it was made on, so an edit of a revision
        that a newer one replaced is refused instead of overwriting it.
        """
        action = _parsed(_SavePlanText, raw_action)
        record = await self._thread_plan(action.plan_id, deps)
        plan = AgentBuildPlan.model_validate(
            {**record.latest_revision.plan.model_dump(), "plan_text": action.plan_text}
        )
        try:
            await self.plan_store.add_revision(
                action.plan_id,
                plan,
                source=USER_REVISION_SOURCE,
                base_revision=action.revision,
            )
        except StaleRevisionError as exc:
            raise ActionRefused(
                "stale_revision", "The plan changed while it was edited."
            ) from exc
        except InvalidPlanTransitionError as exc:
            raise _invalid_status(exc) from exc
        return ActionResult(user_text="Edited the plan text.")

    async def _thread_plan(
        self, plan_id: str, deps: CopilotRunContext
    ) -> AgentPlanRecord:
        """Return the plan if it is the agent's plan in this chat.

        The host already checked that the caller owns this chat, so a plan of
        this chat belongs to the caller.
        """
        record = await self.plan_store.get_plan(plan_id)
        if (
            record is None
            or record.agent_id != deps.agent_id
            or record.thread_id != deps.request.thread_id
        ):
            structlogger.info(
                "agent_plan.action.plan_not_found",
                plan_id=plan_id,
                thread_id=deps.request.thread_id,
            )
            raise _plan_not_found()
        return record


def _parsed(model: type[_ActionT], action: dict[str, Any]) -> _ActionT:
    try:
        return model.model_validate(action)
    except ValidationError as exc:
        raise ActionRefused(
            "invalid_request",
            f"Invalid {action.get('type')} action.",
            status=HTTPStatus.BAD_REQUEST,
        ) from exc


def _plan_not_found() -> ActionRefused:
    return ActionRefused(
        "plan_not_found", "The plan is not in this chat.", status=HTTPStatus.NOT_FOUND
    )


def _invalid_status(exc: InvalidPlanTransitionError) -> ActionRefused:
    return ActionRefused("invalid_status", str(exc))
