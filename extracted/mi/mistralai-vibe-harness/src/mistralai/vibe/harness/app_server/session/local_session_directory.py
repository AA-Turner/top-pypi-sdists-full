"""The ``SessionDirectory`` of one local Session, over the ``LocalSessionManager`` that holds it.

``LocalSessionDirectory`` lists and reads the Sessions of one manager for the session tools.
A local manager serves one user's Sessions and runs no agents, so its scopes are:

- ``roots``: every root Session the manager lists, the held ones and, with
  ``SavedSessionsPolicy``, the ones saved by earlier processes (``list_saved_catalog``). No agent
  or owner filter applies.
- ``tree``: the caller's root Session and its listed descendants (``list_catalog`` with a
  ``TreeScope``), unloaded subagents included.

A read accepts only an id that one of these listings can return to the caller, archived or not,
and checks it before anything else: any other id is ``session_not_found``. A read never loads,
reopens or wakes a Session: it reads a held Session from memory and any other one from its saved
files (``LocalSessionManager.read_without_loading``). No local Session takes messages from a
shared channel, so no Session tree is refused the tools.
"""

import base64
import binascii
from typing import TYPE_CHECKING

from pydantic import ValidationError

from ...runtime.agents.control_plane import (
    SESSION_NOT_FOUND,
    SESSION_UNREADABLE,
    STORE_REQUIRES_NEWER_READER,
    SessionControlPlaneError,
)
from ...runtime.model import RuntimeModel
from ...runtime.session_directory import (
    SessionDirectory,
    SessionDirectoryError,
    SessionDirectoryListRequest,
    SessionDirectoryListResult,
    SessionDirectoryReadRequest,
    SessionDirectoryReadResult,
)
from .local_record import (
    LocalSessionClosedError,
    LocalSessionPageCursorError,
    LocalSessionProcedureError,
)
from .models.history import HistoryEntry
from .models.state import Page, Session
from .procedures.session import CatalogListParams, RootsScope, SessionReadParams, TreeScope

if TYPE_CHECKING:
    from .local_manager import LocalSessionManager


class LocalSessionDirectory(SessionDirectory):
    """The Sessions that one local Session may list and read, from its manager."""

    def __init__(
        self, manager: "LocalSessionManager", *, session_id: str, root_session_id: str
    ) -> None:
        self._manager = manager
        self._session_id = session_id
        self._root_session_id = root_session_id

    async def list_sessions(
        self, request: SessionDirectoryListRequest
    ) -> SessionDirectoryListResult:
        params = CatalogListParams(
            scope=(
                RootsScope()
                if request.scope == "roots"
                else TreeScope(root_session_id=self._root_session_id)
            ),
            include_archived=request.include_archived,
            page=request.page,
        )
        try:
            listed = await self._manager.list_saved_catalog(params)
        except (LocalSessionProcedureError, SessionControlPlaneError) as error:
            raise _list_refusal(error, cursor=request.page.cursor) from error
        return SessionDirectoryListResult(
            page=Page[Session](items=listed.items, next_cursor=listed.next_cursor)
        )

    async def read_session(
        self, request: SessionDirectoryReadRequest
    ) -> SessionDirectoryReadResult:
        session_id = request.session_id
        try:
            listed = await self._manager.listed_session(session_id)
        except LocalSessionClosedError as error:
            raise _unavailable(error) from error
        if listed is None or not self._in_scope(listed):
            raise SessionDirectoryError(
                "session_not_found", "The Session is in no scope of the caller"
            )
        if listed.content_encrypted:
            raise SessionDirectoryError("content_encrypted", "The Session is encrypted")
        page = request.history.model_copy(
            update={"cursor": _read_cursor(request.history.cursor, session_id)}
        )
        try:
            read = await self._manager.read_without_loading(
                SessionReadParams(session_id=session_id, history=page)
            )
        except (LocalSessionProcedureError, SessionControlPlaneError) as error:
            raise _read_refusal(error) from error
        session = read.state.session
        if session.content_encrypted:
            raise SessionDirectoryError("content_encrypted", "The Session is encrypted")
        history = read.state.history or Page[HistoryEntry]()
        return SessionDirectoryReadResult(
            session=session,
            # A backward page holds its entries newest first; the port gives them oldest first.
            history=Page[HistoryEntry](
                items=list(reversed(history.items)),
                next_cursor=(
                    _bind_read_cursor(history.next_cursor, session_id)
                    if history.next_cursor is not None
                    else None
                ),
            ),
        )

    def _in_scope(self, session: Session) -> bool:
        # `roots` lists every root of the manager, and `tree` the caller's tree.
        return session.parent_session_id is None or session.root_session_id == self._root_session_id


class _ReadCursor(RuntimeModel):
    """A ``sessions.read`` cursor: the manager's history cursor, bound to its Session.

    The manager's history cursors name a position in any Session's history, so a cursor of
    another Session would read from that position. Bound, it is refused as ``cursor_invalid``.
    """

    session_id: str
    cursor: str


def _bind_read_cursor(cursor: str, session_id: str) -> str:
    raw = _ReadCursor(session_id=session_id, cursor=cursor).model_dump_json().encode()
    return base64.urlsafe_b64encode(raw).decode()


def _read_cursor(cursor: str | None, session_id: str) -> str | None:
    if cursor is None:
        return None
    try:
        bound = _ReadCursor.model_validate_json(base64.urlsafe_b64decode(cursor.encode()))
    except (ValueError, binascii.Error, ValidationError) as error:
        raise SessionDirectoryError(
            "cursor_invalid", "The read cursor cannot be decoded"
        ) from error
    if bound.session_id != session_id:
        raise SessionDirectoryError("cursor_invalid", "The read cursor belongs to another Session")
    return bound.cursor


def _list_refusal(
    error: LocalSessionProcedureError | SessionControlPlaneError, *, cursor: str | None
) -> SessionDirectoryError:
    if isinstance(error, LocalSessionClosedError):
        return _unavailable(error)
    # A listing refuses a cursor of another listing or manager process, and one whose last
    # Session was deleted since.
    cursor_refused = isinstance(error, LocalSessionProcedureError) or (
        error.code == SESSION_NOT_FOUND
    )
    if cursor is not None and cursor_refused:
        return SessionDirectoryError(
            "cursor_invalid", f"The listing refused the cursor: {type(error).__name__}"
        )
    return _unavailable(error)


def _read_refusal(
    error: LocalSessionProcedureError | SessionControlPlaneError,
) -> SessionDirectoryError:
    # The messages leave out what the model wrote, such as the cursor: the handler logs the
    # Session id itself, cut to a fixed length.
    if isinstance(error, LocalSessionPageCursorError):
        return SessionDirectoryError("cursor_invalid", "The history cursor is malformed")
    if isinstance(error, SessionControlPlaneError):
        if error.code == SESSION_NOT_FOUND:
            return SessionDirectoryError("session_not_found", "The Session was deleted")
        if error.code in {SESSION_UNREADABLE, STORE_REQUIRES_NEWER_READER}:
            return SessionDirectoryError(
                "session_unreadable", f"The saved files cannot be read: {error.code}"
            )
    return _unavailable(error)


def _unavailable(error: Exception) -> SessionDirectoryError:
    return SessionDirectoryError("sessions_unavailable", f"{type(error).__name__}: {error}")


__all__ = ["LocalSessionDirectory"]
