"""Read access to other Sessions for the session tools.

- ``SessionDirectory``: the port that lists and reads the Sessions the calling Session may see.
- ``SessionDirectoryListRequest`` / ``SessionDirectoryListResult``: one page of Sessions.
- ``SessionDirectoryReadRequest`` / ``SessionDirectoryReadResult``: one Session and a page of its
  history.
- ``SessionDirectoryError``: an expected refusal, with a ``SessionDirectoryErrorCode``.
- ``SessionToolsHandler``: the ``sessions.list`` and ``sessions.read`` built-ins over a
  ``SessionDirectory``, with the text limits of ``SessionToolsPolicy``.
"""

from .port import (
    MAX_SESSION_DIRECTORY_PAGE_SIZE,
    SessionDirectory,
    SessionDirectoryError,
    SessionDirectoryErrorCode,
    SessionDirectoryListRequest,
    SessionDirectoryListResult,
    SessionDirectoryReadRequest,
    SessionDirectoryReadResult,
    SessionListScope,
)
from .tools import (
    DEFAULT_SESSION_TOOLS_POLICY,
    SessionToolsHandler,
    SessionToolsPolicy,
)

__all__ = [
    "DEFAULT_SESSION_TOOLS_POLICY",
    "MAX_SESSION_DIRECTORY_PAGE_SIZE",
    "SessionDirectory",
    "SessionDirectoryError",
    "SessionDirectoryErrorCode",
    "SessionDirectoryListRequest",
    "SessionDirectoryListResult",
    "SessionDirectoryReadRequest",
    "SessionDirectoryReadResult",
    "SessionListScope",
    "SessionToolsHandler",
    "SessionToolsPolicy",
]
