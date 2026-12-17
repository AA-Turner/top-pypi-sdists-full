"""Read access to other Sessions for the session tools.

- ``SessionDirectory``: the port that lists and reads the Sessions the calling Session may see.
- ``SessionDirectoryListRequest`` / ``SessionDirectoryListResult``: one page of Sessions.
- ``SessionDirectoryReadRequest`` / ``SessionDirectoryReadResult``: one Session and a page of its
  history.
- ``SessionDirectoryError``: an expected refusal, with a ``SessionDirectoryErrorCode``.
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
