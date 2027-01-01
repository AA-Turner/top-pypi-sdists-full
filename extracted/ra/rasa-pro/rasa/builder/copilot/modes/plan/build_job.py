"""The job that builds an approved plan into a Mantle agent."""

import asyncio
from contextlib import suppress
from typing import ClassVar, Optional

import structlog
from pydantic import Field

from rasa.builder import config
from rasa.builder.branches import tag_version_unlocked
from rasa.builder.commit_authors import commit_info_for, studio_user_from_payload
from rasa.builder.copilot.modes.eval.cards import EvalOffer
from rasa.builder.copilot.modes.plan.build_steps import (
    VALIDATION_STEP_TITLE,
    BuildStepReporter,
)
from rasa.builder.copilot.modes.plan.models import BUILD_JOB_KIND, PlanStatus
from rasa.builder.copilot.modes.plan.store import (
    InvalidPlanTransitionError,
    PlanNotFoundError,
    SQLitePlanStore,
)
from rasa.builder.copilot.pydantic_ai.custom_events import CustomEventOutput
from rasa.builder.copilot.subagents.agent_build_plan import AgentBuildPlan
from rasa.builder.copilot.subagents.model_choice import ModelChoice
from rasa.builder.copilot.thread_history import persist_error_message_to_thread
from rasa.builder.exceptions import ValidationError
from rasa.builder.job_helpers import validate_project_for_generator
from rasa.builder.job_runner import (
    JobContext,
    JobFailedError,
    JobRecord,
    run_with_timeout,
)
from rasa.builder.models import JobStatus
from rasa.builder.project_generator.project_generator import ProjectGenerator
from rasa.builder.telemetry.langfuse_integration.langfuse_compat import observe
from rasa.builder.telemetry.langfuse_integration.plan_to_bot_langfuse_telemetry import (
    PlanToBotLangfuseTelemetry,
)
from rasa.builder.workspace import WorkspaceManager
from rasa.cli.scaffold import ProjectTemplateName

structlogger = structlog.get_logger()


class BuildDone(CustomEventOutput):
    """The "built" row: the agent a plan was built into, at its build commit.

    The plan stays out of the event's value; the text summarizes it for
    Copilot's history.
    """

    event_name: ClassVar[str] = "build_done"

    commit_sha: str
    plan: AgentBuildPlan = Field(exclude=True)

    def text(self) -> str:
        """Return the agent's name, its build commit and its skills."""
        skills = ", ".join(skill.name or skill.id for skill in self.plan.skills)
        return (
            f'Your agent "{self.plan.name}" is built (commit {self.commit_sha}). '
            f"Skills: {skills}."
        )


BUILD_TIMEOUT_SECONDS = 900.0

_VALIDATION_STEP_ID = "validation"
_COMMIT_STEP_ID = "commit"
_COMMIT_STEP_TITLE = "Committing the agent"

BUILD_FAILED_TEXT = "I could not build the agent. Start over to plan it again."
BUILD_INTERRUPTED_TEXT = (
    "The build stopped because the service restarted, so the plan failed."
)


class PlanBuildKind:
    """Runs the plan build as the job runner's ``build`` kind."""

    kind = BUILD_JOB_KIND
    writes_workspace = True

    def __init__(
        self, plan_store: SQLitePlanStore, workspace_manager: WorkspaceManager
    ) -> None:
        """Bind the kind to the plans it builds and the workspaces it writes to."""
        self._plan_store = plan_store
        self._workspace_manager = workspace_manager

    async def run(self, ctx: JobContext) -> None:
        """Build the plan into the main workspace of the job's agent."""
        try:
            workspace = self._workspace_manager.get_or_create(ctx.job.agent_id)
        except Exception:
            await _fail_plan_build(ctx, self._plan_store)
            raise
        await run_plan_to_bot_job(ctx, self._plan_store, workspace.project_generator)

    async def recover(self, ctx: JobContext) -> None:
        """Settle the plan of a build the service stopped mid-run.

        The plan becomes `built` when the agent's HEAD is past the template
        commit the build recorded, since the build's own commit is the only
        one after it, and the job writes the "built" row and sends
        `build_done` for that commit. Otherwise the plan becomes `failed`,
        with an error row in the job's thread, and the files the build did not
        commit are discarded. A plan that is already `built` or `failed` stays
        as it is.
        """
        store = self._plan_store
        plan_id = ctx.job.payload["plan_id"]
        record = await store.get_plan(plan_id)
        if record is None or record.status not in (
            PlanStatus.APPROVED,
            PlanStatus.BUILDING,
        ):
            return

        build_sha = await self._landed_build_commit(ctx.job)
        if build_sha:
            await store.set_status(plan_id, PlanStatus.BUILT)
            revision = await store.get_revision(plan_id, ctx.job.payload["revision"])
            if revision is not None:
                await _announce_build(
                    ctx, BuildDone(commit_sha=build_sha, plan=revision.plan)
                )
            return

        await store.set_status(plan_id, PlanStatus.FAILED)
        await persist_error_message_to_thread(BUILD_INTERRUPTED_TEXT, ctx.job.thread_id)
        workspace = self._workspace_manager.get_or_create(ctx.job.agent_id)
        await _discard_failed_build(
            ctx, workspace.project_generator, ctx.job.payload.get("template_commit")
        )

    async def _landed_build_commit(self, job: JobRecord) -> Optional[str]:
        template_commit = job.payload.get("template_commit")
        if not template_commit:
            return None
        try:
            workspace = self._workspace_manager.get_or_create(job.agent_id)
            git_service = workspace.project_generator.git_service
            head = await git_service.get_current_commit_sha()
        except Exception:
            structlogger.exception("plan_to_bot_job.recover_head_unreadable")
            return None
        return head if head and head != template_commit else None


@observe(
    name="copilot_v2_plan_builder run",
    capture_input=False,
    capture_output=False,
)
async def run_plan_to_bot_job(
    ctx: JobContext, store: SQLitePlanStore, project_generator: ProjectGenerator
) -> None:
    """Build a new Mantle agent from an approved agent build plan.

    The job scaffolds the Mantle template, and the builder subagent implements
    the approved plan in it. The build stops at validation: the builder never
    trains or loads an agent, since Studio trains the project files in its own
    model service.
    A build that passes validation is committed, so branches made from `main`
    start from the built agent. On success, the job writes the "built" row
    into the plan's thread and sends `build_done` with the build commit, then
    offers to evaluate the agent (`eval_offer`) when evaluations can run. On
    failure, it writes an error row instead and discards the files the build
    did not commit, so the agent stays at its template commit.

    The job sends `build_step` events for each tool call of the builder, for
    its own validation when the builder did not end on a passed one, and for
    the commit. A step that has no result when the build fails ends as an
    `error`.

    Args:
        ctx: The running `build` job. Its payload holds the `plan_id` and the
            `revision` the caller approved. The build uses that revision's
            plan even if a newer revision has since been added. The payload's
            optional `user_id` is the approving caller, recorded on the
            Langfuse trace. Its `thread_id` is the thread that gets the
            "built" row or the error row.
        store: The plan store that holds the plan and its approved revision.
        project_generator: Generator of the agent's project the plan is built
            into.

    Raises:
        JobFailedError: With the code `validation_failed` and the findings as
            its message when the agent fails validation, or with
            `build_timeout` when the builder takes too long.
        Exception: Any failure of the build, re-raised after the plan is
            marked failed and the error row is written, so the job runner
            records the job as failed and sends `job_failed`.
    """
    with PlanToBotLangfuseTelemetry.trace_attributes(
        plan_id=ctx.job.payload["plan_id"],
        revision=ctx.job.payload.get("revision"),
        job_id=ctx.job.id,
        thread_id=ctx.job.thread_id,
        user_id=ctx.job.payload.get("user_id"),
    ):
        await _run_plan_to_bot_job(ctx, store, project_generator)


async def _run_plan_to_bot_job(
    ctx: JobContext, store: SQLitePlanStore, project_generator: ProjectGenerator
) -> None:
    """Build the agent from the plan inside its Langfuse trace attributes."""
    from rasa.builder.copilot.subagents.builder.agent import build_from_plan

    plan_id = ctx.job.payload["plan_id"]
    steps = BuildStepReporter(ctx)
    template_commit: Optional[str] = None

    async with ctx.heartbeat():
        try:
            record = await store.get_plan(plan_id)
            approved_revision = await store.get_revision(
                plan_id, ctx.job.payload["revision"]
            )
            if record is None or approved_revision is None:
                raise RuntimeError(
                    f"Plan {plan_id!r} or its approved revision is missing."
                )
            PlanToBotLangfuseTelemetry.setup_plan_to_bot_trace(
                plan_id=plan_id,
                revision=approved_revision.revision,
                prompt=record.prompt,
                plan=approved_revision.plan,
                job_id=ctx.job.id,
                thread_id=ctx.job.thread_id,
            )
            await store.set_status(plan_id, PlanStatus.BUILDING)

            template_commit = await project_generator.init_from_template(
                ProjectTemplateName.MANTLE,
                builder_template=True,
                assistant_id=ctx.job.payload.get("assistant_id"),
            )
            await ctx.update_payload({"template_commit": template_commit})

            # The limit covers only the builder: validation and the commit run
            # after it and must not be cut off half way.
            validated = await run_with_timeout(
                build_from_plan(
                    approved_revision.plan,
                    project_generator,
                    ModelChoice.from_payload(ctx.job.payload),
                    event_stream_handler=steps,
                ),
                BUILD_TIMEOUT_SECONDS,
                JobFailedError("build_timeout", "The build took too long."),
            )
            # The builder writes the config files from the plan, without the
            # voice the template got; a restored voice is validated again.
            if await asyncio.to_thread(project_generator.add_voice_if_missing):
                validated = False
            if not validated:
                async with steps.step(_VALIDATION_STEP_ID, VALIDATION_STEP_TITLE):
                    await asyncio.to_thread(
                        validate_project_for_generator, project_generator
                    )

            async with steps.step(_COMMIT_STEP_ID, _COMMIT_STEP_TITLE):
                build_sha = await project_generator.git_service.commit_changes(
                    commit_info_for(
                        studio_user_from_payload(ctx.job.payload),
                        f"Build agent from plan {plan_id}",
                    )
                )
            # The build is already committed; the first publish then becomes v1.
            try:
                async with project_generator.git_service.git_operation():
                    await tag_version_unlocked(
                        project_generator.git_service,
                        build_sha,
                        published_by=ctx.job.payload.get("user_id"),
                    )
            except Exception as exc:
                structlogger.warning(
                    "plan_to_bot_job.version_tag_failed",
                    job_id=ctx.job.id,
                    error=str(exc),
                )
            await store.set_status(plan_id, PlanStatus.BUILT)

            build_done = BuildDone(commit_sha=build_sha, plan=approved_revision.plan)
            await _announce_build(ctx, build_done)
            PlanToBotLangfuseTelemetry.update_plan_to_bot_trace_output_success(
                build_done.text()
            )

        except ValidationError as exc:
            error_message = exc.get_error_message_with_logs()
            structlogger.debug(
                "plan_to_bot_job.validation_error",
                job_id=ctx.job.id,
                error=error_message,
            )
            PlanToBotLangfuseTelemetry.update_plan_to_bot_trace_output_failure(
                status=JobStatus.validation_error.value, error=error_message
            )
            await _discard_failed_build(ctx, project_generator, template_commit)
            await _fail_plan_build(ctx, store)
            raise JobFailedError("validation_failed", error_message) from exc

        except Exception as exc:
            structlogger.debug(
                "plan_to_bot_job.unexpected_error", job_id=ctx.job.id, error=str(exc)
            )
            PlanToBotLangfuseTelemetry.update_plan_to_bot_trace_output_failure(
                status=JobStatus.error.value, error=str(exc)
            )
            await _discard_failed_build(ctx, project_generator, template_commit)
            await _fail_plan_build(ctx, store)
            raise

        finally:
            await steps.fail_open_steps()


async def _fail_plan_build(ctx: JobContext, store: SQLitePlanStore) -> None:
    await _mark_plan_failed(store, ctx.job.payload["plan_id"])
    await persist_error_message_to_thread(BUILD_FAILED_TEXT, ctx.job.thread_id)


async def _mark_plan_failed(store: SQLitePlanStore, plan_id: str) -> None:
    # A missing or discarded plan cannot fail; the caller re-raises the
    # build's own error, which this must not replace.
    with suppress(InvalidPlanTransitionError, PlanNotFoundError):
        await store.set_status(plan_id, PlanStatus.FAILED)


async def _discard_failed_build(
    ctx: JobContext,
    project_generator: ProjectGenerator,
    template_commit: Optional[str],
) -> None:
    # Without a template commit the build never wrote files over a commit.
    # A failed discard must not replace the build's own error.
    if template_commit is None:
        return
    try:
        await project_generator.git_service.discard_uncommitted_changes()
    except Exception:
        structlogger.exception(
            "plan_to_bot_job.discard_failed_build_failed", job_id=ctx.job.id
        )


async def _announce_build(ctx: JobContext, build_done: BuildDone) -> None:
    """Write the "built" row, then offer to evaluate the built agent.

    The offer follows only when the builder can reach Studio's deployments
    (``MODEL_SERVICE_URL``): without it no evaluation can run.
    """
    await _announce_safely(ctx, build_done, "plan_to_bot_job.announce_build_failed")
    if config.MODEL_SERVICE_URL:
        await _announce_safely(
            ctx,
            EvalOffer.for_build(build_done.commit_sha, build_done.plan),
            "plan_to_bot_job.announce_eval_offer_failed",
        )


async def _announce_safely(
    ctx: JobContext, output: CustomEventOutput, failure_event: str
) -> None:
    # The plan is already built, so a failed announcement must not fail it.
    try:
        await ctx.announce(output)
    except Exception as exc:
        structlogger.warning(failure_event, job_id=ctx.job.id, error=str(exc))
