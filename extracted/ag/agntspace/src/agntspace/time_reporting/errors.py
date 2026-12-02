"""Errors for the timesheet. ``code`` is the stable identifier the UI translates."""

from __future__ import annotations


class TimeError(ValueError):
    """A refused timesheet operation.

    ``code`` is stable (``time_week_locked``). ``message`` says what was wrong
    in enough detail that a caller cannot paper over it with a generic failure.
    """

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)
