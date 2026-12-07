"""Tell a parent Session's Runtime that one of its local child Sessions ended."""

import asyncio
from collections.abc import Awaitable, Callable, Collection, Mapping
from uuid import UUID

from ...agent_messages import AgentMessageRecipient, AgentMessageSource
from ...runtime.agents.commands import (
    SessionEndStatus,
    build_session_ended_request,
    parent_may_admit_session_end_later,
)
from ...runtime.agents.control_plane import SESSION_RELOAD_FAILED, SessionControlPlaneError
from ...runtime.errors import RuntimeCommitError
from ...runtime.logging import get_logger, session_log_ids
from ...runtime.session.commands import SessionCommand, SessionCommandRejected, SessionCommandResult
from .local_execution import LocalSessionClosedError
from .local_record import LocalSessionRecord

logger = get_logger(__name__)

# A parent refuses a child's end for now while its command intake is full or it cannot
# reload; the end is sent again after these growing delays.
_FIRST_RETRY_SECONDS = 0.05
_MAX_RETRY_SECONDS = 5.0

type SendToSession = Callable[[str, str, SessionCommand], Awaitable[SessionCommandResult]]


class ChildSessionEnds:
    """Tell each parent, once, that its child Session ended, retrying while it refuses for now.

    A crashed or disposed child sends no result for the Turn it was running, so the parent
    would wait on it until its own wait times out. The parent gets the input the controller
    sends for a Workflow child that ends, through the same Runtime admission. Neither an idle
    unload nor a failed reload ends a Session: the record stays, and the next command reloads
    it.
    """

    def __init__(
        self,
        records: Mapping[str, LocalSessionRecord],
        send: SendToSession,
        closing: Callable[[], bool],
    ) -> None:
        self._records = records
        self._send = send
        self._closing = closing
        self.told: set[str] = set()
        self.tasks: set[asyncio.Task[None]] = set()
        # The parent each task tells, so its tree stays in memory until the parent is told.
        self._parents: dict[asyncio.Task[None], str] = {}

    def tell(
        self, record: LocalSessionRecord, status: SessionEndStatus, reason: str | None = None
    ) -> None:
        if record.parent_session_id is None:
            return
        self.tell_parent(
            AgentMessageSource(session_id=UUID(record.session_id), agent_path=record.agent_path),
            record.parent_session_id,
            status,
            reason,
        )

    def tell_parent(
        self,
        child: AgentMessageSource,
        parent_session_id: str,
        status: SessionEndStatus,
        reason: str | None = None,
    ) -> None:
        """Tell ``parent_session_id`` that ``child`` ended, also when no record of it is held."""
        session_id = str(child.session_id)
        if self._closing() or session_id in self.told:
            return
        self.told.add(session_id)
        # A parent's Action can dispose the child, so its ids must not reach the task.
        with session_log_ids(session_id):
            task = asyncio.create_task(
                self._send_ended(child, parent_session_id, status, reason),
                name=f"local-session-ended:{session_id}",
            )
        self.tasks.add(task)
        self._parents[task] = parent_session_id
        task.add_done_callback(self._done)

    def _done(self, task: asyncio.Task[None]) -> None:
        self.tasks.discard(task)
        self._parents.pop(task, None)

    def telling(self, session_ids: Collection[str]) -> bool:
        """Whether one of ``session_ids`` is still being told that a child ended."""
        return any(parent in session_ids for parent in self._parents.values())

    def forget(self, session_id: str) -> None:
        """Let a Session that left this manager be told again once it is back."""
        self.told.discard(session_id)

    async def cancel(self) -> None:
        """Stop telling: the whole tree ends with the manager, so no parent needs it any more."""
        for task in tuple(self.tasks):
            task.cancel()
        await asyncio.gather(*self.tasks, return_exceptions=True)

    async def _send_ended(
        self,
        child: AgentMessageSource,
        parent_session_id: str,
        status: SessionEndStatus,
        reason: str | None,
    ) -> None:
        parent = self._records.get(parent_session_id)
        if parent is None:
            # The parent's tree left this manager, as after a failed reopen: the next reopen
            # tells it again.
            self.told.discard(str(child.session_id))
            return
        request = build_session_ended_request(
            child=child,
            parent=AgentMessageRecipient(
                session_id=UUID(parent.session_id), agent_path=parent.agent_path
            ),
            status=status,
            reason=reason,
        )
        log = logger.bind(session_id=str(child.session_id), parent_session_id=parent.session_id)
        delay = _FIRST_RETRY_SECONDS
        while not self._closing():
            try:
                result = await self._send(
                    parent.session_id, str(request.command_id), request.command
                )
            except LocalSessionClosedError:
                return
            except SessionControlPlaneError as error:
                if error.session_loss is not None:
                    # The parent ended too, and its own end settles its child operations.
                    return
                if error.code != SESSION_RELOAD_FAILED:
                    log.warning(
                        "local_session_end_refused",
                        code=error.code,
                        error_type=type(error).__name__,
                    )
                    return
            except RuntimeCommitError as error:
                # The parent's journal did not save the input and its state is unchanged.
                log.warning(
                    "local_session_end_not_saved",
                    error=str(error),
                    error_type=type(error.__cause__ or error).__name__,
                )
            except Exception as error:
                log.exception("local_session_end_failed", error_type=type(error).__name__)
                return
            else:
                if not isinstance(result, SessionCommandRejected):
                    return
                if not parent_may_admit_session_end_later(result):
                    log.warning(
                        "local_session_end_rejected",
                        rejection=result.rejection.model_dump(mode="json"),
                        error_type=type(result.rejection).__name__,
                    )
                    return
            await asyncio.sleep(delay)
            delay = min(delay * 2, _MAX_RETRY_SECONDS)


__all__ = ["ChildSessionEnds"]
