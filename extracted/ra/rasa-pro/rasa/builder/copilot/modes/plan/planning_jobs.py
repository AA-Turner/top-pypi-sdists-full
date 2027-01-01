"""Planning and plan revision jobs, which run the planner outside the chat turn.

A chat turn ends with its HTTP connection and Copilot's tools time out after
45 seconds, so the planner runs as a job. Each job saves its plan, writes a
"plan ready" row whose text summarizes the plan for Copilot, and sends
``plan_ready``. A failed job also writes an error row into its thread.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Awaitable, ClassVar, TypeVar

import structlog
from pydantic import Field

from rasa.builder.copilot.modes.plan.models import (
    PLAN_REVISION_JOB_KIND,
    PLANNER_REVISION_SOURCE,
    PLANNING_JOB_KIND,
    AgentPlanRecord,
    PlanStatus,
)
from rasa.builder.copilot.modes.plan.store import (
    InvalidPlanTransitionError,
    OpenPlanExistsError,
    PlanNotFoundError,
    SQLitePlanStore,
    StaleRevisionError,
    new_plan_id,
)
from rasa.builder.copilot.pydantic_ai.custom_events import CustomEventOutput
from rasa.builder.copilot.subagents.agent_build_plan import AgentBuildPlan
from rasa.builder.copilot.subagents.model_choice import ModelChoice
from rasa.builder.copilot.thread_history import persist_error_message_to_thread
from rasa.builder.job_runner import JobContext, JobFailedError, run_with_timeout

structlogger = structlog.get_logger()


class PlanReady(CustomEventOutput):
    """The "plan ready" card: a plan revision for the user to review.

    The plan itself stays out of the event's value; Studio reads it through
    the plan routes. The text summarizes it for Copilot's history.
    """

    event_name: ClassVar[str] = "plan_ready"

    plan_id: str
    revision: int
    plan: AgentBuildPlan = Field(exclude=True)

    def text(self) -> str:
        """Return the plan's name, skills and integrations as one sentence."""
        skills = ", ".join(skill.name or skill.id for skill in self.plan.skills)
        integrations = ", ".join(
            integration.name for integration in self.plan.integrations
        )
        return (
            f'Plan "{self.plan.name}" (revision {self.revision}) is ready. '
            f"Skills: {skills}. Integrations: {integrations or 'none'}."
        )


PLANNING_TIMEOUT_SECONDS = 300.0
PLANNING_FAILED_TEXT = "I could not finish the plan. Ask me to try again."
PLANNING_INTERRUPTED_TEXT = (
    "Planning stopped because the service restarted. Ask me to plan again."
)

_PlannerResult = TypeVar("_PlannerResult")


class _PlannerKind(ABC):
    """Runs the planner, saves its plan, and reports the result in the thread.

    The planner writes no files, so the chat goes on while it runs.
    """

    kind: str
    writes_workspace = False

    def __init__(self, plan_store: SQLitePlanStore) -> None:
        """Bind the kind to the store that keeps the plans."""
        self._plan_store = plan_store

    async def run(self, ctx: JobContext) -> None:
        """Save the planner's plan and announce it, or write an error row."""
        try:
            record = await self._save_plan(ctx)
        except Exception:
            await persist_error_message_to_thread(
                PLANNING_FAILED_TEXT, ctx.job.thread_id
            )
            raise
        await _announce_plan(ctx, record)

    async def recover(self, ctx: JobContext) -> None:
        """Announce a plan the job saved before the restart, or write an error row.

        A job that the restart cut off after its announcement is left as it is.
        """
        if await ctx.has_emitted(PlanReady.event_name):
            return
        record = await self._saved_plan(ctx)
        if record is None:
            await persist_error_message_to_thread(
                PLANNING_INTERRUPTED_TEXT, ctx.job.thread_id
            )
            return
        await _announce_plan(ctx, record)

    @abstractmethod
    async def _save_plan(self, ctx: JobContext) -> AgentPlanRecord:
        """Run the planner and save its plan, raising when the job must fail."""

    @abstractmethod
    async def _saved_plan(self, ctx: JobContext) -> AgentPlanRecord | None:
        """Return the plan the job saved, read from what its payload recorded."""

    async def _save_planner_history(
        self, ctx: JobContext, plan_id: str, messages_json: bytes
    ) -> None:
        # The plan is already saved, so a lost history must not fail the job.
        # The next revision still gets the current plan in its prompt.
        try:
            await self._plan_store.set_messages(plan_id, messages_json)
        except Exception:
            structlogger.exception(
                "planning_job.planner_history_write_failed", job_id=ctx.job.id
            )


class PlanningKind(_PlannerKind):
    """Plans a new agent as the job runner's ``planning`` kind.

    The payload holds ``brief``, the user's description of the agent, and
    ``answers``, the user's answers to Copilot's questions as readable text
    (empty when the user skipped them).
    """

    kind = PLANNING_JOB_KIND

    async def _save_plan(self, ctx: JobContext) -> AgentPlanRecord:
        from rasa.builder.copilot.subagents.planner import agent as planner

        payload = ctx.job.payload
        plan_id = new_plan_id()
        plan, messages_json = await _run_planner(
            planner.create_plan(
                _planning_prompt(payload["brief"], payload["answers"]),
                ModelChoice.from_payload(payload),
                plan_id,
                payload.get("user_id"),
            )
        )
        await ctx.update_payload({"plan_id": plan_id})
        try:
            record = await self._plan_store.create_plan(
                plan_id, ctx.job.agent_id, payload["brief"], plan, ctx.job.thread_id
            )
        except OpenPlanExistsError as exc:
            raise _open_plan_exists() from exc
        await self._save_planner_history(ctx, plan_id, messages_json)
        return record

    async def _saved_plan(self, ctx: JobContext) -> AgentPlanRecord | None:
        plan_id = ctx.job.payload.get("plan_id")
        if plan_id is None:
            return None
        return await self._plan_store.get_plan(plan_id)


class PlanRevisionKind(_PlannerKind):
    """Revises a draft plan as the job runner's ``plan_revision`` kind.

    The payload holds ``plan_id`` and ``feedback``, the change the user asked
    for. The job fails with ``plan_not_open`` unless the plan is a draft of the
    job's agent in the job's thread.
    """

    kind = PLAN_REVISION_JOB_KIND

    async def _save_plan(self, ctx: JobContext) -> AgentPlanRecord:
        from rasa.builder.copilot.subagents.planner import agent as planner

        plan_id = ctx.job.payload["plan_id"]
        record = await self._open_draft(ctx, plan_id)
        await ctx.update_payload({"base_revision": record.latest_revision.revision})
        plan, messages_json = await _run_planner(
            planner.refine_plan(
                ctx.job.payload["feedback"],
                await self._plan_store.get_messages(plan_id),
                record.latest_revision.plan,
                ModelChoice.from_payload(ctx.job.payload),
                plan_id,
                ctx.job.payload.get("user_id"),
            )
        )
        try:
            updated = await self._plan_store.add_revision(
                plan_id,
                plan,
                source=PLANNER_REVISION_SOURCE,
                base_revision=record.latest_revision.revision,
            )
        except StaleRevisionError as exc:
            raise JobFailedError(
                "stale_revision", "The plan changed while it was being revised."
            ) from exc
        except (InvalidPlanTransitionError, PlanNotFoundError) as exc:
            raise _plan_not_open() from exc
        await self._save_planner_history(ctx, plan_id, messages_json)
        return updated

    async def _saved_plan(self, ctx: JobContext) -> AgentPlanRecord | None:
        # The stale-revision check puts the job's revision right after its base.
        plan_id = ctx.job.payload.get("plan_id")
        base_revision = ctx.job.payload.get("base_revision")
        if plan_id is None or base_revision is None:
            return None
        revision = await self._plan_store.get_revision(plan_id, base_revision + 1)
        if revision is None or revision.source != PLANNER_REVISION_SOURCE:
            return None
        return await self._plan_store.get_plan(plan_id)

    async def _open_draft(self, ctx: JobContext, plan_id: str) -> AgentPlanRecord:
        record = None
        if ctx.job.thread_id is not None:
            record = await self._plan_store.get_thread_plan(
                ctx.job.agent_id, ctx.job.thread_id
            )
        if (
            record is None
            or record.plan_id != plan_id
            or record.status != PlanStatus.DRAFT
        ):
            raise _plan_not_open()
        return record


def _open_plan_exists() -> JobFailedError:
    return JobFailedError("open_plan_exists", "The thread already has an open plan.")


def _plan_not_open() -> JobFailedError:
    return JobFailedError(
        "plan_not_open", "The plan is not an open draft in this thread."
    )


async def _run_planner(
    planner_call: Awaitable[_PlannerResult],
) -> _PlannerResult:
    # The limit covers only the model call: a cancelled store write could
    # still commit on its worker thread after the job reports a timeout.
    return await run_with_timeout(
        planner_call,
        PLANNING_TIMEOUT_SECONDS,
        JobFailedError("planning_timeout", "Planning took too long."),
    )


def _planning_prompt(brief: str, answers: str) -> str:
    if not answers:
        return brief
    return f"{brief}\n\nAnswers to your questions:\n{answers}"


async def _announce_plan(ctx: JobContext, record: AgentPlanRecord) -> None:
    revision = record.latest_revision
    plan_ready = PlanReady(
        plan_id=record.plan_id, revision=revision.revision, plan=revision.plan
    )
    await ctx.announce(plan_ready)
