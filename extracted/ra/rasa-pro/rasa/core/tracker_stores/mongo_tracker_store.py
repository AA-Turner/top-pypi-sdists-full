from __future__ import annotations

from typing import Any, Dict, Iterable, Optional, Text

from rasa.api.tracker.v1.base import BaseTrackerStore as V1BaseTrackerStore
from rasa.api.tracker.v1.mongo import MongoTrackerStore as V1MongoTrackerStore
from rasa.core.brokers.broker import EventBroker
from rasa.core.tracker_stores.tracker_store import TrackerStore
from rasa.shared.core.domain import Domain
from rasa.shared.core.trackers import DialogueStateTracker


class MongoTrackerStore(V1MongoTrackerStore, TrackerStore):
    """Compatibility import for the v1 Mongo tracker store."""

    def __init__(
        self,
        domain: Domain,
        host: Optional[Text] = "mongodb://localhost:27017",
        db: Optional[Text] = "rasa",
        username: Optional[Text] = None,
        password: Optional[Text] = None,
        auth_source: Optional[Text] = "admin",
        collection: Text = "conversations",
        event_broker: Optional[EventBroker] = None,
        **kwargs: Dict[Text, Any],
    ) -> None:
        """Initializes the tracker store."""
        self._configure(
            host=host,
            db=db,
            username=username,
            password=password,
            auth_source=auth_source,
            collection=collection,
            **kwargs,
        )
        TrackerStore.__init__(self, domain, event_broker)

    async def save(
        self, tracker: DialogueStateTracker, *, timeout: Optional[float] = None
    ) -> None:
        """Stream new events, then persist the tracker."""
        await V1BaseTrackerStore.save(self, tracker, timeout=timeout)

    async def retrieve(self, sender_id: Text) -> Optional[DialogueStateTracker]:
        """Retrieve the latest session using the CALM domain policy."""
        return await self._retrieve_latest_session(sender_id)

    async def keys(self) -> Iterable[Text]:
        """Return conversation IDs from the v1 backend."""
        return await self.tracker_keys()
