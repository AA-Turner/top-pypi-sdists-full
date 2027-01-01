"""The job that evaluates the agent and fixes what fails."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Optional

import structlog

from rasa.builder.agent_id import restore_committed_agent_id
from rasa.builder.agent_skills import list_agent_skills
from rasa.builder.commit_authors import (
    StudioUser,
    commit_info_for,
    studio_user_from_payload,
)
from rasa.builder.copilot.mcp_server.models import EvaluateAgentResponse
from rasa.builder.copilot.modes.eval import sessions
from rasa.builder.copilot.modes.eval._scenario_changes import (
    ScenarioRestoreError,
    undo_disallowed_scenario_changes,
)
from rasa.builder.copilot.modes.eval._scenario_skills import (
    skills_that_may_get_scenarios,
)
from rasa.builder.copilot.modes.eval.cards import (
    EvalDone,
    EvalOffer,
    OfferedSkill,
    TestAgentOffer,
)
from rasa.builder.copilot.modes.eval.models import (
    EVAL_BATCH_STARTED_EVENT,
    EVAL_JOB_KIND,
)
from rasa.builder.copilot.modes.eval.selection import runnable_paths
from rasa.builder.copilot.modes.plan.build_steps import (
    VALIDATION_STEP_TITLE,
    BuildStepReporter,
)
from rasa.builder.copilot.pydantic_ai.remote_eval import RemoteEvalTarget
from rasa.builder.copilot.subagents.evaluation import (
    EvaluationBrief,
    EvaluationReport,
    SkillToEvaluate,
)
from rasa.builder.copilot.subagents.model_choice import ModelChoice
from rasa.builder.copilot.thread_history import persist_error_message_to_thread
from rasa.builder.copilot_workspace import BranchingWorkspace
from rasa.builder.eval_batches import batch_scenario_paths, repoint_batch_scenarios
from rasa.builder.exceptions import ValidationError
from rasa.builder.job_helpers import validate_project_for_generator
from rasa.builder.job_runner import JobContext, JobFailedError, run_with_timeout
from rasa.builder.project_generator.project_generator import ProjectGenerator
from rasa.builder.workspace import Workspace, WorkspaceManager

structlogger = structlog.get_logger()

_NOTHING_TO_RERUN_NOTE = (
    "None of the selected scenario files can run any more: they were renamed, "
    "removed or have errors. Fix them, then ask Copilot to run them again."
)

EVAL_TIMEOUT_SECONDS = 1800.0

EVAL_FAILED_TEXT = "I could not evaluate the agent, so I changed nothing."
SCENARIOS_NOT_RESTORED_TEXT = (
    "I could not put back the scenario files the evaluation changed, so I "
    "changed nothing, the fixes included. Run the evaluation again."
)
EVAL_INTERRUPTED_TEXT = (
    "The evaluation stopped because the service restarted, so I changed nothing."
)
SESSION_LOST_MESSAGE = (
    "The evaluation lost its Studio session. Select the button again to start it."
)

_VALIDATION_STEP_ID = "validation"
_COMMIT_STEP_ID = "commit"
_COMMIT_STEP_TITLE = "Committing the scenarios and fixes"
_COMMIT_MESSAGE = "Add evaluation scenarios and fix what failed"
_SELECTED_COMMIT_MESSAGE = "Fix what failed in the selected evaluation scenarios"
_DROPPED_SCENARIOS_NOTE = (
    "The evaluation may not add these scenario files, so I removed them and "
    "left their results out: {paths}."
)


class EvaluationKind:
    """Runs the evaluator subagent as the job runner's ``evaluation`` kind."""

    kind = EVAL_JOB_KIND
    writes_workspace = True

    def __init__(self, workspace_manager: WorkspaceManager) -> None:
        """Bind the kind to the workspaces it writes to."""
        self._workspace_manager = workspace_manager

    async def run(self, ctx: JobContext) -> None:
        """Evaluate the job's branch, commit the scenarios and fixes, report.

        The job works on the branch it was started for, `main` or another.
        It writes the "evaluated" row and sends `eval_done`, then offers
        to test the agent when the batch met the pass threshold, or else to
        re-run evaluations or test the agent. A failure up to the commit writes
        an error row and discards the files it did not commit, so the branch
        stays as it was. A failure to announce after the commit only logs, since the
        commit already holds the work.

        Raises:
            JobFailedError: With `session_lost` when the Studio session was not
                kept (the builder restarted since the click), `eval_timeout`
                when the evaluator takes too long, `validation_failed` when
                its changes leave a project that fails validation, or
                `scenarios_not_restored` when the scenario files it must not
                change could not be put back.
            Exception: Any other failure, re-raised after the error row is
                written, so the job runner records the job as failed.
        """
        target = sessions.take(ctx.job.payload.get("session_key"))
        if target is None:
            raise JobFailedError("session_lost", SESSION_LOST_MESSAGE)
        workspace = self._workspace_of(ctx)
        project_generator = workspace.project_generator
        steps = BuildStepReporter(ctx)
        async with ctx.heartbeat():
            try:
                skills = await asyncio.to_thread(_agent_skills, project_generator)
                brief = await _brief(
                    project_generator, skills, ctx.job.payload.get("scenario_paths")
                )
                report = await self._evaluate(ctx, workspace, brief, target, steps)
                undone = await undo_disallowed_scenario_changes(
                    project_generator.git_service,
                    Path(project_generator.project_folder),
                    keep_new_scenarios=any(
                        skill.may_add_scenarios for skill in brief.skills
                    ),
                )
                commit_sha = await _commit_changes(
                    project_generator,
                    report,
                    steps,
                    studio_user_from_payload(ctx.job.payload),
                    _commit_message(brief.scenario_paths),
                )
            except ValidationError as exc:
                await _discard_changes(ctx, project_generator)
                await persist_error_message_to_thread(
                    EVAL_FAILED_TEXT, ctx.job.thread_id
                )
                raise JobFailedError(
                    "validation_failed", exc.get_error_message_with_logs()
                ) from exc
            except ScenarioRestoreError as exc:
                structlogger.exception(
                    "eval_job.scenarios_not_restored", job_id=ctx.job.id
                )
                await _discard_changes(ctx, project_generator)
                await persist_error_message_to_thread(
                    SCENARIOS_NOT_RESTORED_TEXT, ctx.job.thread_id
                )
                raise JobFailedError(
                    "scenarios_not_restored", SCENARIOS_NOT_RESTORED_TEXT
                ) from exc
            except Exception:
                await _discard_changes(ctx, project_generator)
                await persist_error_message_to_thread(
                    EVAL_FAILED_TEXT, ctx.job.thread_id
                )
                raise
            finally:
                await steps.fail_open_steps()
            # The commit is on the branch now, so nothing after it may discard.
            await _repoint_moved_scenarios(project_generator, report, undone.moved_back)
            await _announce(
                ctx,
                await _evaluated_row(
                    project_generator, report, undone.dropped, commit_sha
                ),
                project_generator,
                skills,
                brief.scenario_paths,
            )

    async def recover(self, ctx: JobContext) -> None:
        """Discard what an evaluation the service stopped left uncommitted.

        The job commits only at its end, so a stopped one never landed a
        commit, and its Studio session is gone with the process.
        """
        await persist_error_message_to_thread(EVAL_INTERRUPTED_TEXT, ctx.job.thread_id)
        await _discard_changes(ctx, self._workspace_of(ctx).project_generator)

    def _workspace_of(self, ctx: JobContext) -> Workspace:
        """Return the checkout of the branch the job evaluates."""
        return self._workspace_manager.get_or_create(ctx.job.agent_id, ctx.job.branch)

    async def _evaluate(
        self,
        ctx: JobContext,
        workspace: Workspace,
        brief: EvaluationBrief,
        target: RemoteEvalTarget,
        steps: BuildStepReporter,
    ) -> EvaluationReport:
        from rasa.builder.copilot.subagents.evaluator.agent import evaluate_and_fix

        # The limit covers only the evaluator: validation and the commit run
        # after it and must not be cut off half way.
        return await run_with_timeout(
            evaluate_and_fix(
                brief,
                BranchingWorkspace(workspace, self._workspace_manager),
                ctx.job.agent_id,
                target,
                ModelChoice.from_payload(ctx.job.payload),
                event_stream_handler=steps,
                on_batch_started=lambda run_id: _report_batch_start(ctx, run_id),
            ),
            EVAL_TIMEOUT_SECONDS,
            JobFailedError("eval_timeout", "The evaluation took too long."),
        )


def _agent_skills(project_generator: ProjectGenerator) -> list[OfferedSkill]:
    """Return the skills of the agent that load, by id and display name."""
    response = list_agent_skills(Path(project_generator.project_folder))
    return [
        OfferedSkill(id=skill.id, name=skill.name or skill.id)
        for skill in response.skills
        if skill.error is None
    ]


async def _brief(
    project_generator: ProjectGenerator,
    skills: list[OfferedSkill],
    scenario_paths: Optional[list[str]],
) -> EvaluationBrief:
    """Return the evaluator's brief, marking the skills it may write scenarios for.

    A run of selected scenarios writes none, so it skips the git history check
    and marks no skill.
    """
    if scenario_paths is None:
        may_add = await skills_that_may_get_scenarios(
            project_generator, [skill.id for skill in skills]
        )
    else:
        may_add = set()
    return EvaluationBrief(
        skills=[
            SkillToEvaluate(
                id=skill.id, name=skill.name, may_add_scenarios=skill.id in may_add
            )
            for skill in skills
        ],
        scenario_paths=scenario_paths,
    )


async def _repoint_moved_scenarios(
    project_generator: ProjectGenerator,
    report: EvaluationReport,
    moved_back: dict[str, str],
) -> None:
    """Point the batch at the original paths of the renamed files moved back.

    Otherwise "run the ones that failed last time" would look for a file that
    is gone. The commit has landed by then, so a failure only logs.
    """
    batch_id = None if report.result is None else report.result.experiment_timestamp
    if not moved_back or batch_id is None:
        return
    try:
        await asyncio.to_thread(
            repoint_batch_scenarios,
            Path(project_generator.project_folder),
            batch_id,
            moved_back,
        )
    except OSError as exc:
        structlogger.warning("eval_job.moved_scenarios_not_repointed", error=str(exc))


async def _evaluated_row(
    project_generator: ProjectGenerator,
    report: EvaluationReport,
    dropped: list[str],
    commit_sha: Optional[str],
) -> EvalDone:
    """Return the "evaluated" row, without the results of scenarios dropped.

    A scenario file the job dropped is not committed, so its result would
    count a file that does not exist. The row comes after the commit, so a
    failure to read the batch only logs and keeps every result.
    """
    if not dropped:
        return EvalDone.from_batch(report.summary, report.result, commit_sha)
    try:
        batch = await asyncio.to_thread(
            _without_results_of,
            Path(project_generator.project_folder),
            report.result,
            set(dropped),
        )
    except OSError as exc:
        structlogger.warning("eval_job.dropped_results_kept", error=str(exc))
        batch = report.result
    note = _DROPPED_SCENARIOS_NOTE.format(paths=", ".join(dropped))
    return EvalDone.from_batch(f"{report.summary}\n\n{note}", batch, commit_sha)


def _without_results_of(
    project_folder: Path,
    batch: Optional[EvaluateAgentResponse],
    dropped: set[str],
) -> Optional[EvaluateAgentResponse]:
    """Return *batch* without the results of the scenario files in *dropped*."""
    if batch is None or batch.experiment_timestamp is None:
        return batch
    paths = batch_scenario_paths(project_folder, batch.experiment_timestamp)
    return batch.model_copy(
        update={
            "scenario_results": [
                result
                for result in batch.scenario_results or []
                if result.scenario_slug is None
                or paths.get(result.scenario_slug) not in dropped
            ]
        }
    )


def _commit_message(scenario_paths: Optional[list[str]]) -> str:
    """Return the commit message, which lists the scenarios of a selected run."""
    if scenario_paths is None:
        return _COMMIT_MESSAGE
    # A line break in a file name would start a line of its own, such as a
    # forged trailer.
    listed = "\n".join(f"- {' '.join(path.splitlines())}" for path in scenario_paths)
    return f"{_SELECTED_COMMIT_MESSAGE}\n\nScenarios run:\n{listed}"


async def _commit_changes(
    project_generator: ProjectGenerator,
    report: EvaluationReport,
    steps: BuildStepReporter,
    author: Optional[StudioUser],
    message: str,
) -> Optional[str]:
    """Commit the scenarios and fixes, and return the commit, or None for none.

    The commit is written as `author`, the user who started the evaluation.
    A project the evaluator did not leave valid is validated again here, and a
    failure raises :class:`ValidationError` before anything is committed.
    """
    git_service = project_generator.git_service
    if not report.project_valid:
        async with steps.step(_VALIDATION_STEP_ID, VALIDATION_STEP_TITLE):
            await asyncio.to_thread(validate_project_for_generator, project_generator)
    head_before = await git_service.get_current_commit_sha()
    await restore_committed_agent_id(git_service, project_generator.project_folder)
    async with steps.step(_COMMIT_STEP_ID, _COMMIT_STEP_TITLE):
        commit_sha = await git_service.commit_changes(commit_info_for(author, message))
    return commit_sha if commit_sha != head_before else None


async def _announce(
    ctx: JobContext,
    done: EvalDone,
    project_generator: ProjectGenerator,
    skills: list[OfferedSkill],
    scenario_paths: Optional[list[str]],
) -> None:
    """Write the "evaluated" row, then the offer that follows it.

    A batch that met the pass threshold is followed by the offer to test the
    agent; any other outcome, a batch that never completed included, by the
    offer to re-run the same scenarios. A selected scenario that no longer
    exists is left out of that offer, since the click would refuse it; the job
    puts back deleted ones, so only a selected path that was never committed
    can be missing. When no selected scenario is left, the "evaluated" row says
    so and no offer follows, so the click never widens to every scenario. The
    changes are committed, so a failed announcement only logs.
    """
    rerun_paths: Optional[list[str]] = None
    nothing_to_rerun = False
    try:
        if not done.meets_threshold:
            rerun_paths = await asyncio.to_thread(
                runnable_paths, Path(project_generator.project_folder), scenario_paths
            )
            nothing_to_rerun = rerun_paths == []
    except Exception as exc:
        # The "evaluated" row still goes out; only the re-run offer is lost.
        nothing_to_rerun = True
        structlogger.warning(
            "eval_job.rerun_paths_failed", job_id=ctx.job.id, error=str(exc)
        )
    try:
        if rerun_paths == []:
            done = done.model_copy(
                update={"summary": f"{done.summary}\n\n{_NOTHING_TO_RERUN_NOTE}"}
            )
        await ctx.announce(done)
        if done.meets_threshold:
            await ctx.announce(TestAgentOffer())
        elif not nothing_to_rerun:
            head_sha = await project_generator.git_service.get_current_commit_sha()
            await ctx.announce(EvalOffer.for_rerun(head_sha, skills, rerun_paths))
    except Exception as exc:
        structlogger.warning(
            "eval_job.announce_failed", job_id=ctx.job.id, error=str(exc)
        )


async def _report_batch_start(ctx: JobContext, run_id: str) -> None:
    """Send `eval_batch_started`, so Studio can follow the batch's runs.

    The event is logged with the job, so a reload during the batch finds it.
    A failure only logs: the evaluation goes on without the live card.
    """
    try:
        await ctx.emit(EVAL_BATCH_STARTED_EVENT, {"run_id": run_id})
    except Exception as exc:
        structlogger.warning(
            "eval_job.batch_start_not_sent", job_id=ctx.job.id, error=str(exc)
        )


async def _discard_changes(
    ctx: JobContext, project_generator: ProjectGenerator
) -> None:
    # A failed discard must not replace the job's own error.
    try:
        await project_generator.git_service.discard_uncommitted_changes()
    except Exception:
        structlogger.exception("eval_job.discard_changes_failed", job_id=ctx.job.id)
