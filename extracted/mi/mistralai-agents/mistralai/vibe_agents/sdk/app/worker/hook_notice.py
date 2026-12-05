"""The notices a Hook running in a Workflow activity posts, published as Session v1 events."""

import time

from mistralai.vibe.harness.app_server.session import NoticeLevel
from mistralai.vibe.harness.runtime.hosts.workflows import session_events
from mistralai.vibe.harness.runtime.hosts.workflows.content_encryption import activity_payloads_sealed
from mistralai.vibe.harness.runtime.hosts.workflows.session_v1_events import (
    EncryptedSessionV1HarnessEventPublisher,
    SessionV1HarnessEventPublisher,
)
from mistralai.vibe_agents.sdk.app.worker.complete_notice import publish_complete_notice
from mistralai.vibe_agents.sdk.authoring.contracts import CallbackSession


async def post_hook_notice(*, session: CallbackSession, key: str, level: NoticeLevel, message: str) -> None:
    """Publish one complete notice entry of the Hook's Turn. Its id comes from ``key``, which the Hook call derives,
    so a retried activity posts the same entry. Best effort: a failed post is logged; a cancellation propagates."""
    # Sealed payloads mean an encrypted Session, whose events go out sealed, as a Hook's progress cards do.
    publisher_class = SessionV1HarnessEventPublisher
    if activity_payloads_sealed():
        publisher_class = EncryptedSessionV1HarnessEventPublisher
    await publish_complete_notice(
        publisher_class(session_id=session.id, lifecycle_emitter=session_events.emit_workflow_task_lifecycle),
        entry_id=f"notice:hook:{key}",
        level=level,
        message=message,
        # A Hook called outside a Turn has an empty Turn id.
        turn_id=session.turn_id or None,
        now=time.time_ns() // 1_000_000,
    )
