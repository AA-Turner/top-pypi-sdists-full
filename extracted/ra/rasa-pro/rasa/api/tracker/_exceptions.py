"""Tracker store exceptions shared by Mantle versions.

This module does not import a published tracker version package.
"""

from __future__ import annotations

from json import JSONDecodeError
from typing import Any, Dict, Tuple, Type

from rasa.shared.exceptions import RasaException


class TrackerDeserialisationException(RasaException):
    """Raised when a stored tracker cannot be deserialised."""


# Errors that say the store answered and what it holds for the conversation
# cannot be decoded. The same read fails the same way on a rebuilt store, so
# the retry wrappers re-raise them at once, and a job that reads many
# conversations skips the one that raised.
UNDECODABLE_CONVERSATION_ERRORS: Tuple[Type[Exception], ...] = (
    TrackerDeserialisationException,
    JSONDecodeError,
    UnicodeDecodeError,
)


class TrackerStoreClosedError(RasaException):
    """Raised by a call on a tracker store that is closed.

    The call did not run: nothing was read and nothing was written. A store
    raises it for calls made after ``close()`` and for calls that were still
    waiting for a worker thread when ``close()`` ran.
    """


class TrackerStoreTimeout(TimeoutError):
    """Raised when a tracker store call was ended by its timeout.

    Either the database ended the statement the call was running, at its
    statement timeout or on an administrator's cancel request; that driver
    error is the ``__cause__``. Or the
    timeout expired while no statement was running (the call waited for a
    worker thread or a connection, or was between two statements) and the
    call stopped before its next one; there is no ``__cause__`` then, except
    after a wait for a pooled connection, where it is the pool's error. An
    error with another cause keeps its own type, also when it arrives after
    the timeout.

    The store raises it only after the call has finished, so nothing of the
    call is still running, and what the call had written to the database is
    rolled back. Events reach the event broker only after a save succeeded,
    so a save that timed out published none.

    The store wrappers do not retry a call that raised it. Like any other
    failed read or save, it fails the turn: the wrappers raise
    ``TrackerStoreUnavailable`` from it, and each channel reports that in
    its own way.

    A custom store raises it, or a subclass, for any error that a reconnect
    with reloaded credentials cannot fix, such as its own timeout.
    """


class MissingMandatoryEventPropertiesError(RasaException):
    """Raised when a stored Mantle session holds events that lost their identity.

    Such a session cannot be continued: new events would be appended after
    events that no consumer can order or attribute to a session. The attributes
    carry ids and counts only, never event content.
    """

    def __init__(
        self,
        conversation_id: str,
        affected_events: int,
        missing_fields: Dict[str, int],
    ) -> None:
        """Describe the conversation and how many events lack each field."""
        self.conversation_id = conversation_id
        self.affected_events = affected_events
        self.missing_fields = missing_fields
        fields = ", ".join(
            f"{name} ({count})" for name, count in missing_fields.items()
        )
        super().__init__(
            f"Conversation '{conversation_id}' cannot be continued: "
            f"{affected_events} stored event(s) in its latest session lack {fields}."
        )

    @property
    def log_fields(self) -> Dict[str, Any]:
        """Structured log fields for this error: ids and counts, never content."""
        return {
            "sender_id": self.conversation_id,
            "affected_events": self.affected_events,
            "missing_fields": dict(self.missing_fields),
        }
