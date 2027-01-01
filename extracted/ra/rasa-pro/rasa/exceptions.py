from dataclasses import dataclass
from typing import Any, Dict, Optional, Text

from packaging import version

from rasa.constants import MINIMUM_COMPATIBLE_VERSION
from rasa.shared.exceptions import RasaException


@dataclass
class UnsupportedModelVersionError(RasaException):
    """Raised when a model is too old to be loaded.

    Args:
        model_version: the used model version that is not supported and triggered
            this exception
    """

    model_version: Text

    def __str__(self) -> Text:
        minimum_version = version.parse(MINIMUM_COMPATIBLE_VERSION)
        return (
            f"The model version is trained using Rasa Pro {self.model_version} "
            f"and is not compatible with your current installation "
            f"which supports models build with Rasa Pro {minimum_version} "
            f"or higher. "
            f"This means that you either need to retrain your model "
            f"or revert back to the Rasa version that trained the model "
            f"to ensure that the versions match up again."
        )


class ModelNotFound(RasaException):
    """Raised when a model is not found in the path provided by the user."""


class NoEventsToMigrateError(RasaException):
    """Raised when no events to be migrated are found."""


class NoConversationsInTrackerStoreError(RasaException):
    """Raised when a tracker store does not contain any conversations."""


class NoEventsInTimeRangeError(RasaException):
    """Raised when a tracker store does not contain events within a given time range."""


class MissingDependencyException(RasaException):
    """Raised if a python package dependency is needed, but not installed."""


class DetailedRasaException(RasaException):
    """Base class for exceptions that carry an error code and extra context."""

    def __init__(self, *, code: str, event_info: str, **ctx: Any) -> None:
        super().__init__(event_info)
        self.code: str = code
        self.info: str = event_info
        self.ctx: Dict[str, Any] = ctx

    def __str__(self) -> str:
        return self.info


class HealthCheckError(DetailedRasaException):
    """Raised when an error occurs during health checks."""


class EnterpriseSearchPolicyError(DetailedRasaException):
    """Raised when an error occurs in EnterpriseSearchPolicy."""


class ValidationError(DetailedRasaException):
    """Raised when an error occurs during validation."""


@dataclass
class PublishingError(RasaException):
    """Raised when publishing of an event fails.

    Attributes:
        timestamp -- Unix timestamp of the event during which publishing fails.
    """

    timestamp: float

    def __str__(self) -> Text:
        """Returns string representation of exception."""
        return str(self.timestamp)


@dataclass
class ExportReadError(RasaException):
    """Raised when an export cannot read a conversation from the tracker store.

    The export stops at the first conversation it cannot read. Conversations
    are not read in order of their events, so there is no timestamp to
    continue from: the same export has to run again.

    Attributes:
        conversation_id -- Conversation that could not be read. ``None`` if
            listing the conversations failed.
        error_type -- Name of the type of the tracker store error, which is
            the ``__cause__``.
        published_events -- Number of events handed to the event broker
            before the export stopped.
        undelivered_events -- Number of those events the broker reported as
            not delivered.
    """

    conversation_id: Optional[Text]
    error_type: Text
    published_events: int = 0
    undelivered_events: int = 0

    def __str__(self) -> Text:
        """Returns string representation of exception."""
        if self.conversation_id is None:
            failure = "Could not list the conversations in the tracker store"
        else:
            failure = (
                f"Could not read conversation '{self.conversation_id}' from the "
                f"tracker store"
            )
        again = "Check the tracker store and run the same export again."
        if not self.published_events:
            progress = "No events were published."
        else:
            progress = (
                f"The export stopped after it published {self.published_events} "
                f"events and is incomplete."
            )
            if self.undelivered_events:
                progress += (
                    f" The event broker did not deliver {self.undelivered_events} "
                    f"of them."
                )
            again += " Events that were already delivered will be published again."
        return f"{failure} ({self.error_type}). {progress} {again}"


@dataclass
class UndeliveredEventsError(RasaException):
    """Raised when the event broker did not deliver every exported event.

    Attributes:
        undelivered_events -- Number of events the broker accepted but did not
            deliver.
        published_events -- Number of events handed to the broker.
        stopped_early -- Whether the export stopped before reading every event
            because the broker stopped making progress.
    """

    undelivered_events: int
    published_events: int
    stopped_early: bool = False

    def __str__(self) -> Text:
        """Returns string representation of exception."""
        stopped = (
            " The export stopped reading events because the event broker "
            "stopped making progress, so later events were not exported."
            if self.stopped_early
            else ""
        )
        return (
            f"The event broker did not deliver {self.undelivered_events} of the "
            f"{self.published_events} exported events.{stopped} Check the event "
            f"broker and run the same export again. Events that were already "
            f"delivered will be published again."
        )


class ActionLimitReached(RasaException):
    """Raised when predicted action limit is reached."""


class TrackerStoreUnavailable(RasaException):
    """Raised when a tracker store call fails.

    The original store error is the ``__cause__``. ``Agent.handle_message``
    answers it with the internal error message, so a channel does not see
    this error. A server route that raises it is answered with status 503 and
    ``{"error": "tracker_store_unavailable"}``.
    """

    error_code = "tracker_store_unavailable"

    def __init__(self, operation: Text) -> None:
        """Create the error for the store ``operation`` that failed."""
        super().__init__(f"The tracker store is unavailable ({operation} failed).")
        self.operation = operation
