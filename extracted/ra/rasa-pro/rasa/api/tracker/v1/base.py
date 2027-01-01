"""Mantle tracker-store bases (``rasa.api.tracker.v1``)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Iterable, Optional

from rasa.api.tracker._exceptions import TrackerDeserialisationException
from rasa.api.tracker._lifecycle import TrackerLifecycleMixin
from rasa.api.tracker.v1.types import TrackerStoreSettings
from rasa.shared.core.trackers import DialogueStateTracker


class TrackerStore(ABC):
    """Storage port for a conversation tracker backend.

    Customers subclass :class:`BaseTrackerStore`. This class is the storage
    contract under that base: ``connect``, ``save_tracker``,
    ``retrieve_tracker``, and ``tracker_keys``. Rasa owns the public lifecycle
    methods (``save``, ``retrieve``, session slicing, and broker streaming).
    """

    def __init__(self) -> None:
        """Create a stateless storage port."""

    @abstractmethod
    def connect(self, settings: TrackerStoreSettings) -> None:
        """Connect or configure the store using Mantle settings.

        Rasa calls it once after construction. After a failed call it calls
        it again on the same instance, with freshly resolved credentials, to
        reconnect the store. That call runs in a worker thread, after
        ``close()`` if the store defines one as a plain method. Raise
        ``TrackerStoreTimeout`` from a storage method to fail the call
        without a reconnect.
        """

    @abstractmethod
    async def save_tracker(self, tracker: DialogueStateTracker) -> None:
        """Persist ``tracker`` using append-only event storage."""

    @abstractmethod
    async def retrieve_tracker(
        self, conversation_id: str
    ) -> Optional[DialogueStateTracker]:
        """Retrieve all persisted events for ``conversation_id``."""

    @abstractmethod
    async def tracker_keys(self) -> Iterable[str]:
        """Return the set of conversation IDs known to the store."""


class BaseTrackerStore(TrackerLifecycleMixin, TrackerStore):
    """Tracker store customers and builtins subclass.

    Import it from ``rasa.api.tracker.v1``. Implement ``connect``,
    ``save_tracker``, ``retrieve_tracker``, and ``tracker_keys``. Lifecycle
    helpers (create, stream, session slicing, and deserialisation) are included.
    Override the non-abstract lifecycle defaults when deletion, replacement,
    or user lookup is supported.

    A later version publishes its own ``BaseTrackerStore`` with that version's
    types. Lifecycle behavior stays in one place.
    """

    tracker_deserialisation_error = TrackerDeserialisationException
