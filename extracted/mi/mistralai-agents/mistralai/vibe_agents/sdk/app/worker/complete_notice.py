"""One notice published complete in a single event, from Workflow code or an activity."""

import temporalio.exceptions
import temporalio.workflow

from mistralai.vibe.harness.app_server import session as harness_session
from mistralai.vibe.harness.app_server.session import NoticeLevel
from mistralai.vibe.harness.runtime.hosts.workflows.session import workflow_is_replaying
from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe.harness.runtime.session.events.publisher import SessionEventPublisher
from mistralai.vibe.harness.runtime.session.events.state import SessionEventBatch

logger = get_logger(__name__)


async def publish_complete_notice(
    publisher: SessionEventPublisher,
    *,
    entry_id: str,
    level: NoticeLevel,
    message: str,
    turn_id: str | None,
    now: int,
) -> None:
    """Publish the notice ``entry_id`` names, complete. The same id publishes the same entry, so a retry shows it once.
    Best effort: a failed post is logged; a cancellation, and a nondeterminism error, propagate."""

    entry = harness_session.NoticeHistoryEntry(
        id=entry_id,
        # The projector allocates the public index.
        index=0,
        turn_id=turn_id,
        generation_status="complete",
        created_at=now,
        updated_at=now,
        level=level,
        message=message,
    )
    batch = SessionEventBatch(
        batch_id=f"{entry.id}:0", emitted_at=now, events=[harness_session.HistoryEntryAddedEvent(entry=entry)]
    )
    try:
        await publisher.publish(batch)
    except Exception as error:
        if temporalio.exceptions.is_cancelled_exception(error) or isinstance(
            error, temporalio.workflow.NondeterminismError
        ):
            raise
        if not workflow_is_replaying():
            logger.warning("Notice publication failed", entry_id=entry.id, exc_info=True)


__all__ = ["publish_complete_notice"]
