"""End-of-run hooks for Copilot v2.

Hosts the ``EndOfRunHook`` contract plus its concrete implementations. A hook is
invoked at the end of a run, just before RUN_FINISHED; it receives the run
context and yields any final AG-UI events to emit (zero, one, or many). The
agent relays whatever a hook yields and stays agnostic about their meaning.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator, Awaitable, Callable, Sequence
from typing import TYPE_CHECKING, Any

import structlog
from pydantic_ai import RunContext

from rasa.builder import config as builder_config
from rasa.builder.agent_id import restore_committed_agent_id
from rasa.builder.commit_authors import commit_info_for
from rasa.builder.copilot.deployment import CopilotDeployer, CopilotDeployError
from rasa.builder.copilot.pydantic_ai import ag_ui_events
from rasa.builder.copilot.pydantic_ai.custom_events import (
    output_custom_event,
    output_tool_names,
    persisted_custom_event_row,
)
from rasa.builder.copilot.pydantic_ai.persisted_messages import (
    rows_from_run_messages,
    run_stopped_row,
    stop_decision_pending_row,
    trailing_user_text,
    user_row,
)
from rasa.builder.copilot.pydantic_ai.plan import persisted_plan_row
from rasa.builder.copilot.pydantic_ai.run_context import CopilotRunContext
from rasa.builder.git_service import SecretInCommitError

if TYPE_CHECKING:
    from pydantic_ai.messages import ModelMessage
    from pydantic_ai.run import AgentRunResult

    from rasa.builder.copilot.pydantic_ai.thread_store import ThreadStore
    from rasa.builder.copilot.pydantic_ai.workspace import CopilotWorkspace

structlogger = structlog.get_logger()

# An async *generator* rather than a bare iterator: the agent closes the hook
# in-frame on teardown, which requires ``aclose``.
EndOfRunHook = Callable[[CopilotRunContext], AsyncGenerator[dict[str, object], None]]

# Signature of PydanticAI's native ``after_run`` hook: it receives the run
# context plus the run result and must return a (possibly replaced) result.
AfterRunHook = Callable[..., "Awaitable[AgentRunResult[Any]]"]

# The agent drains the whole hook under COPILOT_V2_STREAM_EVENT_TIMEOUT, and a
# timeout there drops `commit_info` too. The deploy gets what is left, minus this.
_DEPLOY_MARGIN_S = 5.0


def build_commit_hook(
    workspace: "CopilotWorkspace",
    deployer: CopilotDeployer | None = None,
    lease_holder: str | None = None,
) -> EndOfRunHook:
    """Build the end-of-run commit hook for one Copilot v2 request.

    When the run changed project files, or kept files a stopped turn left
    changed with ``keep_changes``, the hook commits the changed files and yields
    a CUSTOM ``commit_info`` AG-UI event. A run that only discarded those files,
    or left them for the user to decide on, has nothing to commit. When a file
    holds a secret, nothing is committed and it yields ``commit_blocked``
    instead. When no commit was made but the model
    called ``train_agent``, it yields ``train_requested`` for HEAD instead;
    otherwise it yields nothing. The target is read from ``workspace`` when the
    hook runs, not when it is built, so a run that switched branches commits on
    the new one.

    With a ``deployer``, that commit is also deployed, leased by ``lease_holder``,
    and a ``deployment_requested`` or ``deployment_failed`` event follows. The
    deploy only gets the part of the hook's time budget the commit left.
    """

    async def commit_changed_files(
        run_context: CopilotRunContext,
    ) -> AsyncGenerator[dict[str, object], None]:
        deadline = (
            asyncio.get_running_loop().time()
            + builder_config.COPILOT_V2_STREAM_EVENT_TIMEOUT
            - _DEPLOY_MARGIN_S
        )
        if not _has_changes_to_commit(run_context):
            if run_context.train_requested:
                async for event in _train_head(
                    workspace, deployer, lease_holder, deadline
                ):
                    yield event
            return

        project_generator = workspace.project_generator
        git_service = project_generator.git_service
        # The commit must hold the git operation lock: unsafe_commit_changes runs
        # `git add`/`git commit`, which git_service rejects unless the lock is
        # held (and then silently swallows, returning the old HEAD).
        blocked_by: SecretInCommitError | None = None
        async with git_service.git_operation():
            previous_sha = await git_service.get_current_commit_sha()
            await restore_committed_agent_id(
                git_service, project_generator.project_folder
            )
            try:
                commit_sha = await project_generator.unsafe_commit_changes(
                    commit_info_for(run_context.commit_author, None)
                )
            except SecretInCommitError as exc:
                blocked_by = exc

        # No train_requested: HEAD does not hold the run's changes, so training
        # it would not show the user what they asked for.
        if blocked_by is not None:
            yield _commit_blocked(workspace, blocked_by)
            return

        # unsafe_commit_changes returns the unchanged HEAD when nothing was
        # staged or the commit failed. Don't claim a commit that never happened.
        if commit_sha == previous_sha:
            structlogger.warning(
                "copilot_v2.commit_hook.no_commit_created",
                commit_sha=commit_sha,
            )
            if run_context.train_requested:
                async for event in _train_head(
                    workspace, deployer, lease_holder, deadline
                ):
                    yield event
            return

        commit = await git_service.get_commit_info(commit_sha)

        structlogger.info(
            "copilot_v2.commit_hook.done",
            commit_sha=commit_sha,
        )
        yield ag_ui_events.commit_info(
            {
                "commitSha": commit_sha,
                "commit": commit,
                "branch": workspace.branch,
            }
        )
        if deployer is not None:
            yield await _deploy(workspace, deployer, commit_sha, lease_holder, deadline)

    return commit_changed_files


def _has_changes_to_commit(run_context: CopilotRunContext) -> bool:
    """Tell whether the run leaves project files to commit.

    The run's own writes count, and so do the files a stopped turn left changed
    once the run kept them with ``keep_changes``. ``discard_changes`` removes
    the files it puts back from ``leftover_changes``, so a run that only
    discarded has nothing to commit, and neither has a run that left them for
    the user to decide on.
    """
    leftover_changes = run_context.leftover_changes
    kept_leftover_files = (
        run_context.leftover_changes_kept
        and leftover_changes is not None
        and bool(leftover_changes.files)
    )
    return run_context.made_changes or kept_leftover_files


def _leaves_stop_decision_pending(run_context: CopilotRunContext) -> bool:
    """Tell whether the run leaves a stopped turn's files for the user to decide on.

    That is the case when files a stopped turn left changed are still listed
    and the run neither kept them nor changed files itself, so nothing will
    commit them.
    """
    leftover_changes = run_context.leftover_changes
    return (
        leftover_changes is not None
        and bool(leftover_changes.files)
        and not _has_changes_to_commit(run_context)
    )


def _commit_blocked(
    workspace: "CopilotWorkspace", error: SecretInCommitError
) -> dict[str, Any]:
    """Build the event telling Studio the run's changes were not committed."""
    structlogger.info(
        "copilot_v2.commit_hook.blocked_by_secret",
        finding_count=len(error.findings),
    )
    return ag_ui_events.commit_blocked(
        {
            "branch": workspace.branch,
            "findings": [
                {
                    "filePath": finding.file_path,
                    "keyPath": finding.key_path,
                    "secretName": finding.secret_name,
                    "message": finding.message(),
                }
                for finding in error.findings
            ],
        }
    )


async def _train_head(
    workspace: "CopilotWorkspace",
    deployer: CopilotDeployer | None,
    lease_holder: str | None,
    deadline: float,
) -> AsyncGenerator[dict[str, Any], None]:
    """Ask Studio to train HEAD of the workspace's branch, and deploy it."""
    git_service = workspace.project_generator.git_service
    commit_sha = await git_service.get_current_commit_sha()
    yield ag_ui_events.train_requested(
        {"commitSha": commit_sha, "branch": workspace.branch}
    )
    if deployer is not None:
        yield await _deploy(workspace, deployer, commit_sha, lease_holder, deadline)


async def _deploy(
    workspace: "CopilotWorkspace",
    deployer: CopilotDeployer,
    commit_sha: str,
    lease_holder: str | None,
    deadline: float,
) -> dict[str, Any]:
    """Deploy ``commit_sha`` by ``deadline`` and build the event for the outcome."""
    try:
        deployment = await deployer.deploy_commit(
            workspace.project_generator, commit_sha, lease_holder, deadline=deadline
        )
    except CopilotDeployError as exc:
        structlogger.warning(
            "copilot_v2.commit_hook.deployment_failed",
            commit_sha=commit_sha,
            error=str(exc),
        )
        return ag_ui_events.deployment_failed(
            {"commitSha": commit_sha, "branch": workspace.branch, "message": str(exc)}
        )
    return ag_ui_events.deployment_requested(deployment.payload(workspace.branch))


def build_persist_after_run_hook(
    thread_store: "ThreadStore", timeout: float
) -> AfterRunHook:
    """Build a PydanticAI ``after_run`` hook that persists the completed turn.

    ``after_run`` fires once the agent run finishes (side-effect only): it maps
    the run's own messages and output to AG-UI rows with
    :func:`build_turn_messages` and appends them to ``thread_store``. The store
    write is bounded by ``timeout``. Persistence is best-effort — a storage
    failure is logged and
    swallowed so it never aborts a run the user already saw stream
    successfully. The hook returns the result unchanged.

    A turn the user can stop decides here whether it ends as stopped: a stop
    already requested skips the save, since a stopped turn saves itself, and
    otherwise the turn's ``RunStop`` is closed before the write, so a
    later stop is refused and the turn finishes normally.
    """

    async def persist_completed_turn(
        ctx: RunContext[CopilotRunContext],
        *,
        result: "AgentRunResult[Any]",
    ) -> "AgentRunResult[Any]":
        run_context = ctx.deps
        run_stop = run_context.run_stop
        if run_stop is not None:
            if run_stop.requested.is_set():
                return result
            run_stop.close()
        await persist_turn(
            thread_store,
            run_context,
            result.new_messages(),
            timeout,
            output=result.output,
        )
        return result

    return persist_completed_turn


async def persist_turn(
    thread_store: "ThreadStore",
    run_context: CopilotRunContext,
    new_messages: "Sequence[ModelMessage]",
    timeout: float,
    *,
    output: object = None,
    stopped: bool = False,
) -> None:
    """Save one agent turn to ``thread_store`` in one write bounded by ``timeout``.

    A stopped turn ends with a :func:`run_stopped_row`. A turn that leaves a
    stopped turn's files for the user to keep or discard ends with a
    :func:`stop_decision_pending_row`, so the next turn is told about them
    again. Failures are logged and swallowed, so they never abort a turn the
    user already saw stream.
    """
    thread_id = run_context.request.thread_id
    try:
        messages = build_turn_messages(run_context, new_messages, output)
        run_id = run_context.request.run_id
        agent_id = run_context.agent_id or ""
        if stopped:
            messages.append(run_stopped_row(run_id, agent_id))
        elif _leaves_stop_decision_pending(run_context):
            messages.append(stop_decision_pending_row(run_id, agent_id))
        if messages:
            # Nothing else bounds the teardown path, so a wedged store
            # would hold the connection open with nothing left to stream.
            async with asyncio.timeout(timeout):
                await thread_store.append_messages(thread_id, messages)
            structlogger.info(
                "copilot_v2.persist.done",
                thread_id=thread_id,
                message_count=len(messages),
                stopped=stopped,
            )
    except Exception as exc:
        structlogger.warning(
            "copilot_v2.persist.failed",
            thread_id=thread_id,
            error=str(exc),
        )


def build_turn_messages(
    run_context: CopilotRunContext,
    new_messages: "Sequence[ModelMessage]",
    output: object = None,
) -> list[dict[str, Any]]:
    """Assemble the AG-UI messages for the just-completed turn, in stream order.

    The assistant rows come straight from pydantic-ai's own ordered record of
    the run (``new_messages``): reasoning, assistant text, and tool-call rows
    appear exactly in the order the model produced them — interleaved rather
    than grouped by role — so a rehydrated thread reads exactly as it streamed
    (reasoning -> tool -> text -> tool -> text -> ...). Each assistant text row
    and each tool-call row is its own message; text and tool calls are never
    merged into one row.

    The latest user message is prepended from the request (not read from
    ``new_messages``, whose prompt part carries the concatenated history). Only
    that one user message is persisted, since the client resends full history
    each turn and persisting all of it would duplicate earlier turns. It keeps
    the request's ``plan_answers``, so a reload shows a questions card as
    answered.

    When the run produced a plan, one synthetic ``role="plan"`` row is appended
    carrying the same ``tasks`` payload the live ``plan_update`` event streamed,
    so rehydration does not have to reconstruct the checklist from tool rows.

    When the run ended through a custom event's output tool, the output tool's
    parts are skipped and one row for ``output``, whose role is the event's name,
    comes last, as the custom event comes last in the stream.
    """
    messages: list[dict[str, Any]] = []

    user_text = trailing_user_text(run_context.request.messages)
    if user_text is not None:
        messages.append(user_row(user_text, run_context.request.plan_answers))

    messages.extend(
        rows_from_run_messages(
            new_messages,
            run_context.skills,
            output_tool_names=output_tool_names(run_context.custom_event_outputs),
        )
    )
    if not run_context.plan.is_empty():
        messages.append(persisted_plan_row(run_context.plan.snapshot()))
    event = output_custom_event(output, run_context.agent_id or "")
    if event is not None:
        messages.append(
            persisted_custom_event_row(
                event, f"{event['name']}-{run_context.request.run_id}"
            )
        )
    return messages
