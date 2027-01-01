"""Eval mode's click: "Yes, run evaluations" starts an evaluation job.

Studio sends the click as a chat run with ``state.action``. Code handles it
with no model call. The evaluation runs on the run's branch, `main` unless
Studio named another, against the deployment Studio named in the click's
headers. When that is a Copilot deployment (``<agent>-copilot-<sha>``), the
deployed commit must be the branch's HEAD. The click is refused while the
branch has commits the deployment lacks, since the scenarios would test an
older agent. It is also refused for a deployment of a commit that HEAD does
not contain, or that git cannot find, since the scenarios would test another
branch's agent under this branch's name. Studio can send one: the deployment
it sends is the one Agent Preview shows, and a training that started on one
branch still finishes and shows its deployment after the chat has switched
to another. Any other deployment, such as one from Studio's git training,
names no workspace commit this can compare, so the click trusts Studio to
have sent the current one.

The click is also refused while the branch has uncommitted changes: the job
commits everything it leaves on success and discards it on failure, so it
would either take those changes into its own commit or delete them.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from http import HTTPStatus
from pathlib import Path
from typing import Any, Optional

import structlog

from rasa.builder.commit_authors import author_payload
from rasa.builder.copilot.mcp_server.tools.remote_eval import (
    commits_missing_from_head,
    deployed_commit,
    has_uncommitted_changes,
    undeployed_commit_count,
)
from rasa.builder.copilot.modes.eval import sessions
from rasa.builder.copilot.modes.eval._scenario_skills import (
    every_scenario_was_deleted,
    has_only_built_in_skills_and_no_scenarios,
)
from rasa.builder.copilot.modes.eval.cards import EvalJobStarted
from rasa.builder.copilot.modes.eval.models import (
    EVAL_JOB_KIND,
    EVAL_JOB_STARTED_EVENT,
    RUN_EVALUATIONS_ACTION,
)
from rasa.builder.copilot.modes.eval.selection import (
    ScenarioSelection,
    select_scenarios,
)
from rasa.builder.copilot.pydantic_ai.actions import ActionRefused, ActionResult
from rasa.builder.copilot.pydantic_ai.custom_events import custom_event
from rasa.builder.copilot.pydantic_ai.remote_eval import RemoteEvalTarget
from rasa.builder.copilot.pydantic_ai.run_context import CopilotRunContext
from rasa.builder.copilot.subagents.model_choice import ModelChoice
from rasa.builder.job_runner import (
    JobRecord,
    JobRunner,
    JobRunningError,
    WorkspaceKey,
)
from rasa.builder.project_generator.project_generator import ProjectGenerator
from rasa.builder.workspace import DEFAULT_BRANCH, WorkspaceManager, is_agent_empty

structlogger = structlog.get_logger()

# The user rows say what the click asks for, so Copilot's chat model reads that
# in the history; Studio's button labels are shorter. Studio writes the same
# texts in ACTION_TEXT, RERUN_EVALUATIONS_TEXT and RERUN_SELECTED_TEXT of
# web-client/src/features/copilot/chat/useSendMessage.ts, so change both together.
RUN_EVALUATIONS_USER_TEXT = "Run the evaluations and fix whatever fails."
RERUN_EVALUATIONS_USER_TEXT = (
    "Run the evaluations again and update the skills and scenarios to fix whatever "
    "still fails."
)
RERUN_SELECTED_USER_TEXT = (
    "Run the selected scenarios again and update the skills and scenarios to fix "
    "whatever still fails."
)
NO_DEPLOYMENT_MESSAGE = (
    "Agent Preview has no running agent to evaluate. Train the agent, then try "
    "again."
)
OUTDATED_DEPLOYMENT_MESSAGE = (
    "Agent Preview has not trained the latest changes yet. Try again once "
    "training finishes."
)
OTHER_VERSION_DEPLOYMENT_MESSAGE = (
    "Agent Preview is running a version of the agent that is not this branch's. "
    "Train this branch, then try again."
)
_BRANCH_BUSY_MESSAGE = "A job or another chat turn is working on this branch."
SCENARIOS_DELETED_MESSAGE = (
    "Every evaluation scenario of this agent was deleted, so there is nothing "
    "to evaluate. Ask Copilot to write new scenarios first."
)
NO_SCENARIOS_MESSAGE = (
    "This agent has no evaluation scenarios, and evaluations write none for "
    "built-in skills, so there is nothing to evaluate. Ask Copilot to write "
    "scenarios first."
)
UNCOMMITTED_CHANGES_MESSAGE = (
    "The agent has changes that are not committed. Commit or discard them, "
    "then try again."
)


@dataclass(frozen=True)
class StartedEvaluation:
    """The job an evaluation runs in, and the note its started row adds."""

    job: JobRecord
    note: Optional[str] = None


class EvalActions:
    """Starts an evaluation of the run's branch against its Studio deployment."""

    def __init__(self, job_runner: JobRunner, workspace_manager: WorkspaceManager):
        self.job_runner = job_runner
        self.workspace_manager = workspace_manager

    def action_types(self) -> list[str]:
        """Return the click actions this class handles."""
        return [RUN_EVALUATIONS_ACTION]

    async def handle(
        self, action: dict[str, Any], deps: CopilotRunContext
    ) -> ActionResult:
        """Start an evaluation job while holding the agent's workspace.

        A click on the offer that follows an evaluation sends ``rerun: true``,
        and its user row asks to run the evaluations again. After a run of
        selected scenarios, the click sends them back as ``scenario_paths`` and
        only those run again.

        Raises:
            ActionRefused: 400 for an unknown action, or ``scenario_paths``
                that is not a non-empty list of strings or comes without
                ``rerun``; 404 without an agent; 409 when the deployment is
                missing or a Copilot deployment older than the branch, the
                branch has uncommitted changes, the agent is empty, a job or
                chat turn holds the branch, or the selection cannot run (see
                ``select_scenarios``).
        """
        if action.get("type") != RUN_EVALUATIONS_ACTION:
            raise ActionRefused(
                "unknown_action", "Unknown action.", status=HTTPStatus.BAD_REQUEST
            )
        rerun = action.get("rerun") is True
        scenario_paths = _scenario_paths_of(action, rerun)
        workspace_key = workspace_key_of(deps)
        if deps.remote_eval is None:
            raise ActionRefused("deployment_required", NO_DEPLOYMENT_MESSAGE)
        try:
            async with self.job_runner.claim_workspace(workspace_key):
                started = await start_evaluation(
                    self.job_runner, self.workspace_manager, deps, scenario_paths
                )
        except JobRunningError as exc:
            raise ActionRefused("job_running", _BRANCH_BUSY_MESSAGE) from exc
        job = started.job
        structlogger.info(
            "eval_mode.action.evaluation_started",
            job_id=job.id,
            thread_id=deps.request.thread_id,
        )
        return ActionResult(
            user_text=_user_text(rerun, scenario_paths),
            events=[
                custom_event(
                    EVAL_JOB_STARTED_EVENT,
                    {"job_id": job.id, "kind": job.kind, "branch": job.branch},
                    agent_id=deps.agent_id,
                    text=EvalJobStarted(
                        job_id=job.id,
                        kind=job.kind,
                        branch=job.branch,
                        note=started.note,
                    ).text(),
                )
            ],
        )


def _scenario_paths_of(action: dict[str, Any], rerun: bool) -> Optional[list[str]]:
    """Return the click's ``scenario_paths``, or ``None`` to run every scenario.

    Only the offer that follows a run of selected scenarios sends them, so they
    come with ``rerun``.

    Raises:
        ActionRefused: 400 when the value is not a non-empty list of strings,
            or comes without ``rerun``.
    """
    paths = action.get("scenario_paths")
    if paths is None:
        return None
    if not (
        isinstance(paths, list)
        and paths
        and all(isinstance(path, str) for path in paths)
    ):
        raise ActionRefused(
            "invalid_action",
            "scenario_paths must be a non-empty list of scenario file paths.",
            status=HTTPStatus.BAD_REQUEST,
        )
    if not rerun:
        raise ActionRefused(
            "invalid_action",
            "scenario_paths is only sent with rerun.",
            status=HTTPStatus.BAD_REQUEST,
        )
    return paths


def _user_text(rerun: bool, scenario_paths: Optional[list[str]]) -> str:
    """Return the user row the click adds to the chat."""
    if not rerun:
        return RUN_EVALUATIONS_USER_TEXT
    if scenario_paths is None:
        return RERUN_EVALUATIONS_USER_TEXT
    return RERUN_SELECTED_USER_TEXT


async def start_evaluation(
    job_runner: JobRunner,
    workspace_manager: WorkspaceManager,
    deps: CopilotRunContext,
    scenario_paths: Optional[list[str]] = None,
    failed_last_run: bool = False,
) -> StartedEvaluation:
    """Check that the run's branch can be evaluated, then start the job there.

    The click and eval mode's chat tool both start evaluations here, so a
    typed request is refused for the same reasons as a click. The branch is
    the one the run is on now, `main` when Studio named none. With
    *scenario_paths*, or *failed_last_run* for the scenarios that failed in
    the last finished evaluation, the job runs only those scenarios.

    Raises:
        ActionRefused: 404 without an agent; 409 without a deployment, for an
            empty agent, for uncommitted changes on the branch, for a
            Copilot deployment of any commit but the branch's HEAD, for a
            selection that cannot run (see ``select_scenarios``), or for a
            full run that would have no scenario to run (once every scenario
            was deleted, or with only built-in skills and no scenario).
        JobRunningError: If the branch already has a running job.
    """
    workspace_key = workspace_key_of(deps)
    if deps.remote_eval is None:
        raise ActionRefused("deployment_required", NO_DEPLOYMENT_MESSAGE)
    workspace = workspace_manager.get_or_create(*workspace_key)
    if await asyncio.to_thread(is_agent_empty, workspace, workspace.branch):
        raise ActionRefused("agent_empty", "The agent has nothing to evaluate.")
    project_path = Path(workspace.project_generator.project_folder)
    # None means git could not tell: refuse rather than risk the changes.
    if await has_uncommitted_changes(project_path) is not False:
        raise ActionRefused("uncommitted_changes", UNCOMMITTED_CHANGES_MESSAGE)
    undeployed = await undeployed_commit_count(
        project_path, deps.remote_eval.deployment_id
    )
    if undeployed:
        raise ActionRefused("deployment_outdated", OUTDATED_DEPLOYMENT_MESSAGE)
    await _check_deployment_is_branch_head(project_path, deps.remote_eval.deployment_id)
    selection = await asyncio.to_thread(
        select_scenarios, project_path, scenario_paths, failed_last_run
    )
    if selection is None:
        await _check_scenarios_are_left(workspace.project_generator)
    job = await _start_job(job_runner, workspace_key, deps.remote_eval, deps, selection)
    return StartedEvaluation(job=job, note=selection.note if selection else None)


async def _check_scenarios_are_left(project_generator: ProjectGenerator) -> None:
    """Refuse a full run that would have no scenario to run.

    The evaluation writes back no deleted scenario and none for built-in
    skills.

    Raises:
        ActionRefused: 409 with `scenarios_deleted` when every scenario was
            deleted and no skill but a built-in one was added since, or with
            `no_scenarios` when there is no scenario and every skill is built-in.
    """
    if await every_scenario_was_deleted(project_generator):
        raise ActionRefused("scenarios_deleted", SCENARIOS_DELETED_MESSAGE)
    if await has_only_built_in_skills_and_no_scenarios(project_generator):
        raise ActionRefused("no_scenarios", NO_SCENARIOS_MESSAGE)


async def _check_deployment_is_branch_head(
    project_path: Path, deployment_id: str
) -> None:
    """Refuse a Copilot deployment of a commit that the branch's HEAD lacks.

    Run after the check for commits the deployment lacks, so together they
    leave only a deployment of HEAD. A deployment that names no workspace
    commit is trusted.

    Raises:
        ActionRefused: 409 when the deployed commit is not HEAD, or when git
            cannot tell, for example because the workspace lacks the commit.
    """
    commit = deployed_commit(deployment_id)
    if commit is None:
        return
    if await commits_missing_from_head(project_path, commit) != 0:
        raise ActionRefused("deployment_outdated", OTHER_VERSION_DEPLOYMENT_MESSAGE)


def workspace_key_of(deps: CopilotRunContext) -> WorkspaceKey:
    """Return the agent and the branch the run is on now, `main` if none is named.

    Raises:
        ActionRefused: 404 when the run has no agent.
    """
    if deps.agent_id is None:
        raise ActionRefused(
            "agent_not_found", "No agent to evaluate.", status=HTTPStatus.NOT_FOUND
        )
    branch = DEFAULT_BRANCH if deps.workspace is None else deps.workspace.branch
    return deps.agent_id, branch


async def _start_job(
    job_runner: JobRunner,
    workspace_key: WorkspaceKey,
    target: RemoteEvalTarget,
    deps: CopilotRunContext,
    selection: Optional[ScenarioSelection],
) -> JobRecord:
    session_key = sessions.hold(target)
    payload: dict[str, Any] = {
        "session_key": session_key,
        "user_id": deps.user_id,
        **author_payload(deps.commit_author),
        **ModelChoice.from_request(deps.request).to_payload(),
    }
    if selection is not None:
        payload["scenario_paths"] = selection.paths
    try:
        return await job_runner.start(
            EVAL_JOB_KIND, workspace_key, deps.request.thread_id, payload
        )
    except Exception:
        # Not on cancellation: `start` is shielded, so a cancelled click
        # still starts the job, and the job needs the session.
        sessions.release(session_key)
        raise
