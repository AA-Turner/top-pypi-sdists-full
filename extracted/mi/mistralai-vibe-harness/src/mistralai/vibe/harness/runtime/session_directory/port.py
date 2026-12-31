"""The port through which the session tools read other Sessions.

``SessionDirectory`` lists and reads the Sessions that the calling Session may see. The adapter
knows the caller, so no request names it. A local adapter reads the Sessions of one
``LocalSessionManager``; a Workflow adapter calls the Session control plane in Activities.

The requests and results reuse the Session API models: ``Session``, ``HistoryEntry`` and the
page models. The requests add the limits of the ``sessions.list`` and ``sessions.read`` tools.
"""

from typing import Final, Literal, Protocol

from pydantic import field_validator

from ...app_server.session.models import (
    HistoryEntry,
    ListPageRequest,
    Page,
    PageRequest,
    Session,
    SessionId,
    SessionModel,
)
from ..model import RuntimeModel

MAX_SESSION_DIRECTORY_PAGE_SIZE: Final = 50
"""The most Sessions or history entries one page holds: the ``limit`` maximum of the
``sessions.list`` and ``sessions.read`` tool schemas in Harness Core."""

type SessionListScope = Literal["roots", "tree"]
"""``roots``: the root Sessions in the caller's scope, the caller's own root included.
``tree``: the caller's root Session and its admitted descendants."""


class SessionDirectoryListRequest(RuntimeModel):
    """One page of the Sessions in ``scope``, newest first."""

    scope: SessionListScope = "roots"
    include_archived: bool = False
    page: ListPageRequest
    """``cursor`` is the ``next_cursor`` of the previous page of the same scope."""

    @field_validator("page", mode="before")
    @classmethod
    def refuse_unknown_page_fields(cls, page: object) -> object:
        return _read_page_strictly(ListPageRequest, page)

    @field_validator("page")
    @classmethod
    def limit_page_size(cls, page: ListPageRequest) -> ListPageRequest:
        _check_page_size(page.limit)
        return page


class SessionDirectoryListResult(RuntimeModel):
    page: Page[Session]


class SessionDirectoryReadRequest(RuntimeModel):
    """One Session and one page of its history, newest page first."""

    session_id: SessionId
    history: PageRequest
    """``direction`` is ``backward``. ``cursor`` is the ``next_cursor`` of the previous read of
    the same Session."""

    @field_validator("history", mode="before")
    @classmethod
    def refuse_unknown_history_fields(cls, history: object) -> object:
        return _read_page_strictly(PageRequest, history)

    @field_validator("history")
    @classmethod
    def read_backward(cls, history: PageRequest) -> PageRequest:
        _check_page_size(history.limit)
        if history.direction != "backward":
            raise ValueError(f"history direction must be 'backward', not {history.direction!r}")
        return history


class SessionDirectoryReadResult(RuntimeModel):
    session: Session
    history: Page[HistoryEntry]
    """Oldest first within the page."""


type SessionDirectoryErrorCode = Literal[
    "session_not_found",
    "content_encrypted",
    "session_unreadable",
    "cursor_invalid",
    "sessions_unavailable",
    "caller_not_verified",
    "caller_not_allowed",
]
"""Why a ``SessionDirectory`` call failed: the failure codes of the session tools.

- ``session_not_found``: the id is unknown, or the Session is outside the caller's scope. Both
  cases give the same code, so the answer never shows that a Session outside the scope exists.
- ``content_encrypted``: the Session's content is encrypted; it cannot be read.
- ``session_unreadable``: the Session's saved files are damaged (local adapter only).
- ``cursor_invalid``: the cursor is from another scope or Session, or it expired.
- ``sessions_unavailable``: the adapter could not reach the Sessions, such as a failed Activity
  or a control plane that answered 503. The only retryable code.
- ``caller_not_verified``: the control plane refused the caller check (Workflow adapter only).
- ``caller_not_allowed``: the control plane verified the caller, but its policy refuses the
  session tools to it, such as for a Session tree that takes input from a channel (Workflow
  adapter only). The refusal stays while the policy holds, so it is not retryable.
"""


class SessionDirectoryError(RuntimeError):
    """Expected refusal of a ``SessionDirectory`` call. Its code is a session tool failure code."""

    def __init__(self, code: SessionDirectoryErrorCode, message: str) -> None:
        super().__init__(message)
        self.code: SessionDirectoryErrorCode = code

    @property
    def retryable(self) -> bool:
        return self.code == "sessions_unavailable"


class SessionDirectory(Protocol):
    """Read the Sessions that the calling Session may see. The adapter knows the caller.

    Both calls return at once: they never wait for a running Session and never wake or start
    one. A failure raises ``SessionDirectoryError``.
    """

    async def list_sessions(
        self, request: SessionDirectoryListRequest
    ) -> SessionDirectoryListResult:
        """One page of the Sessions in the request's scope, newest first. Archived Sessions are
        left out unless ``include_archived`` is set."""
        ...

    async def read_session(
        self, request: SessionDirectoryReadRequest
    ) -> SessionDirectoryReadResult:
        """The Session and one page of its history.

        An unknown id and a Session outside the caller's scope are both refused with
        ``session_not_found``.
        """
        ...


def _read_page_strictly(page_type: type[SessionModel], page: object) -> object:
    # The Session API page models ignore unknown fields, so a misspelled cursor would read the
    # first page again. A page given as data must name only their fields.
    if isinstance(page, dict):
        return page_type.model_validate(page, extra="forbid")
    return page


def _check_page_size(limit: int) -> None:
    if limit > MAX_SESSION_DIRECTORY_PAGE_SIZE:
        raise ValueError(f"limit must be at most {MAX_SESSION_DIRECTORY_PAGE_SIZE}, not {limit}")


__all__ = [
    "MAX_SESSION_DIRECTORY_PAGE_SIZE",
    "SessionDirectory",
    "SessionDirectoryError",
    "SessionDirectoryErrorCode",
    "SessionDirectoryListRequest",
    "SessionDirectoryListResult",
    "SessionDirectoryReadRequest",
    "SessionDirectoryReadResult",
    "SessionListScope",
]
