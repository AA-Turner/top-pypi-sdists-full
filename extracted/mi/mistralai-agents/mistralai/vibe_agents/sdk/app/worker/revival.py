"""What a revived run of a root Session opens with: its stored conversation and what continues the earlier run.

The Agents API starts a root Session's Workflow again under the same Session id when a message reaches a
Session whose run is gone. The new run has no Runtime state to restore, so it reads the Session's history
through the ``read_session_history`` procedure once, before it opens. Without an answer it opens with no
history, and tells the user so, as a resurrected Nuage Session does.

Only the conversation comes back. What else the earlier Runtime held, such as a configuration written with
``config/write`` or instructions changed with ``upsert_instructions`` or ``delete_instructions``, is not in
the stored history, so the revived run opens with the Agent's authored configuration and start instructions.
"""

from collections.abc import Callable
from dataclasses import dataclass, field

import temporalio.exceptions
import temporalio.workflow

from mistralai.vibe.harness.core import protocol as core_protocol
from mistralai.vibe.harness.runtime.hosts.workflows.session import workflow_is_replaying
from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe.harness.runtime.session.continuation import SessionContinuation
from mistralai.vibe.harness.runtime.session.events.publisher import SessionEventPublisher
from mistralai.vibe_agents import session_workflow as wire
from mistralai.vibe_agents.sdk.app.worker import complete_notice
from mistralai.vibe_agents.sdk.app.worker.control_plane import ActivitySessionControlPlane

logger = get_logger(__name__)

HISTORY_NOT_RESTORED = (
    "Couldn't restore the earlier conversation. Continuing with your new message, but you may need to repeat "
    "some context."
)


@dataclass(frozen=True, slots=True)
class RevivedRun:
    continuation: SessionContinuation
    messages: list[core_protocol.Message] = field(default_factory=list)
    history_restored: bool = True


async def revived_run(
    params: wire.SessionWorkflowStartInput, control_plane: ActivitySessionControlPlane | None, chain_id: str
) -> RevivedRun:
    """The history and continuation of a revived run's first execution; `chain_id` names its chain."""

    read = None
    if control_plane is not None:
        try:
            read = await control_plane.read_session_history(
                wire.ReadSessionHistoryRequest(session_id=params.session_id)
            )
        except Exception as error:
            if temporalio.exceptions.is_cancelled_exception(error) or isinstance(
                error, temporalio.workflow.NondeterminismError
            ):
                raise
            if not workflow_is_replaying():
                logger.warning("Could not read the revived Session's history", error_type=type(error).__name__)
    history = read.history if read is not None else None
    if history is None:
        if read is not None and not workflow_is_replaying():
            logger.warning("The Agents API refused the revived Session's history", status_code=read.status_code)
        return RevivedRun(
            continuation=SessionContinuation.from_history([], execution_id=chain_id), history_restored=False
        )
    if not workflow_is_replaying():
        logger.info(
            "Revived Session opens with its history",
            message_count=len(history.messages),
            dropped_entry_count=history.dropped_entry_count,
        )
    return RevivedRun(
        continuation=SessionContinuation.from_history(history.continuation_entries, execution_id=chain_id),
        messages=history.messages,
    )


async def publish_history_not_restored(
    publisher: SessionEventPublisher, *, session_id: str, chain_id: str, now_unix_ms: Callable[[], int]
) -> None:
    """Tell the user the revived Session lost its earlier conversation; best effort."""

    await complete_notice.publish_complete_notice(
        publisher,
        entry_id=f"history:{session_id}:history-not-restored:{chain_id}",
        level="warning",
        message=HISTORY_NOT_RESTORED,
        turn_id=None,
        now=now_unix_ms(),
    )


__all__ = ["HISTORY_NOT_RESTORED", "RevivedRun", "publish_history_not_restored", "revived_run"]
