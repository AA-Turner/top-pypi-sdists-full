"""One ``operation_progress`` notice: what a client shows as a progress card for one operation."""

import asyncio
import time
from collections.abc import Callable
from typing import Literal

import temporalio.exceptions
import temporalio.workflow

from mistralai.vibe.harness.app_server import session as harness_session
from mistralai.vibe.harness.runtime.hosts.workflows import session_events
from mistralai.vibe.harness.runtime.hosts.workflows.content_encryption import activity_payloads_sealed
from mistralai.vibe.harness.runtime.hosts.workflows.session import workflow_is_replaying
from mistralai.vibe.harness.runtime.hosts.workflows.session_v1_events import (
    EncryptedSessionV1HarnessEventPublisher,
    SessionV1HarnessEventPublisher,
)
from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe.harness.runtime.session.events.publisher import SessionEventPublisher
from mistralai.vibe.harness.runtime.session.events.state import SessionEventBatch
from mistralai.vibe_agents.sdk.authoring.contracts import CallbackSession

logger = get_logger(__name__)

# `started` and `progress` while it runs; it ends with one of the others. Readers keep Nuage's vocabulary.
type ProgressStatus = Literal["started", "progress", "success", "failure", "cancelled"]


class ProgressNotice:
    """A notice that is opened once, changed at each step, and completed once with its outcome.

    Every change carries the whole ``details``, so a client that missed a patch still shows the
    current step. Best effort: a failed send is logged and never fails the operation; the notice
    then sends nothing more, since clients lack the entry the changes apply to. A cancellation and
    a nondeterminism error still propagate.
    """

    def __init__(
        self,
        publisher: SessionEventPublisher,
        *,
        notice_id: str,
        phase: str,
        title: str,
        turn_id: str | None,
        now_unix_ms: Callable[[], int],
    ) -> None:
        self._publisher = publisher
        # One send at a time, in call order: a completion sent while the open is still being posted
        # would reach clients before the entry it completes.
        self._sending = asyncio.Lock()
        self._phase = phase
        self._now_unix_ms = now_unix_ms
        now = now_unix_ms()
        self._entry = harness_session.NoticeHistoryEntry(
            id=notice_id,
            # Readers order notices by arrival; no published projection carries the index.
            index=0,
            turn_id=turn_id,
            generation_status="generating",
            created_at=now,
            updated_at=now,
            level="info",
            notice_kind="operation_progress",
            message=title,
            details=None,
        )
        self._details: dict[str, str] = {}
        self._batches = 0
        self._opened = False
        self._completed = False
        self._broken = False

    @property
    def id(self) -> str:
        return self._entry.id

    @property
    def opened(self) -> bool:
        return self._opened

    @property
    def created_at(self) -> int:
        return self._entry.created_at

    async def open(self, content: str, *, code: str | None = None) -> None:
        """Show the notice, at its first step."""
        if self._opened:
            raise RuntimeError(f"Progress notice {self.id} is already open")
        self._opened = True
        self._details = self._step_details("started", content, code)
        self._entry = self._entry.model_copy(update={"details": self._details})
        await self._send(harness_session.HistoryEntryAddedEvent(entry=self._entry))

    async def step(self, content: str, *, code: str | None = None) -> None:
        """Show the operation's next step. Does nothing once the notice is completed."""
        if not self._opened or self._completed:
            return
        self._details = self._step_details("progress", content, code)
        updated_at = self._now_unix_ms()
        self._entry = self._entry.model_copy(update={"details": self._details, "updated_at": updated_at})
        await self._send(
            harness_session.HistoryEntryPatchedEvent(
                entry_id=self._entry.id,
                entry_index=self._entry.index,
                patches=[
                    harness_session.JsonPatchAddOperation(path="/details", value=self._details),
                    harness_session.JsonPatchAddOperation(path="/updatedAt", value=updated_at),
                ],
            )
        )

    async def complete(
        self,
        status: Literal["success", "failure", "cancelled"],
        *,
        content: str | None = None,
        code: str | None = None,
        failure_code: str | None = None,
    ) -> None:
        """End the notice with the operation's outcome, once.

        Without ``content``, it keeps the step it ended at: a cancelled operation shows where it stopped.
        ``failure_code`` is the code a failed Session would report for the error, so clients can say what failed.
        """
        if not self._opened or self._completed:
            return
        self._completed = True
        # Clients lack the entry after a failed send, so there is nothing to complete.
        if self._broken:
            return
        details = {**self._details, "status": status} if content is None else self._step_details(status, content, code)
        if failure_code is not None:
            details["failure_code"] = failure_code
        self._entry = self._entry.model_copy(
            update={
                "generation_status": "complete",
                "updated_at": self._now_unix_ms(),
                "level": "error" if status == "failure" else "info",
                "details": details,
            }
        )
        try:
            await self._send(harness_session.HistoryEntryCompletedEvent(entry=self._entry))
        except BaseException:
            # A cancelled send completed nothing: whoever handles the cancellation completes the notice again.
            self._completed = False
            raise

    def _step_details(self, status: ProgressStatus, content: str, code: str | None) -> dict[str, str]:
        details = {"phase": self._phase, "status": status, "content": content}
        # A client that localizes the code reads an empty one as broken, so a step without one has none.
        if code is not None:
            details["code"] = code
        return details

    async def _send(self, event: harness_session.SessionEvent) -> None:
        async with self._sending:
            if self._broken:
                return
            batch = SessionEventBatch(
                batch_id=f"{self._entry.id}:{self._batches}",
                emitted_at=self._now_unix_ms(),
                events=[event],
            )
            self._batches += 1
            try:
                await self._publisher.publish(batch)
            except Exception as error:
                # A cancel must still cancel the operation; a nondeterminism error must fail the task.
                if temporalio.exceptions.is_cancelled_exception(error) or isinstance(
                    error, temporalio.workflow.NondeterminismError
                ):
                    raise
                self._broken = True
                if not workflow_is_replaying():
                    logger.warning(
                        "Progress notice publication failed", entry_id=self._entry.id, error_type=type(error).__name__
                    )


HOOK_PROGRESS_PHASE = "hook"


def hook_progress_card(*, session: CallbackSession, key: str, title: str) -> ProgressNotice:
    """The progress card of a Hook running in a Workflow activity, which publishes it as Session v1 events.

    Its id comes from ``key``, which the Hook call derives, so a retried activity shows the same card. In an
    activity an event is one HTTP post, not a Workflow round trip.
    """
    # Sealed payloads mean an encrypted Session, whose events go out sealed.
    publisher_class = SessionV1HarnessEventPublisher
    if activity_payloads_sealed():
        publisher_class = EncryptedSessionV1HarnessEventPublisher
    return ProgressNotice(
        publisher_class(session_id=session.id, lifecycle_emitter=session_events.emit_workflow_task_lifecycle),
        notice_id=f"progress:{HOOK_PROGRESS_PHASE}:{key}",
        phase=HOOK_PROGRESS_PHASE,
        title=title,
        # A Hook called outside a Turn has an empty Turn id.
        turn_id=session.turn_id or None,
        now_unix_ms=lambda: time.time_ns() // 1_000_000,
    )


__all__ = ["HOOK_PROGRESS_PHASE", "ProgressNotice", "ProgressStatus", "hook_progress_card"]
