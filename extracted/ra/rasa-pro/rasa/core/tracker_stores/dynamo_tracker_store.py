from __future__ import annotations

from typing import Any, Dict, Iterable, Optional, Text

from rasa.api.tracker.v1.base import BaseTrackerStore as V1BaseTrackerStore
from rasa.api.tracker.v1.dynamo import DynamoTrackerStore as V1DynamoTrackerStore
from rasa.api.tracker.v1.dynamo import _deduplicate_events as _deduplicate_events
from rasa.core.brokers.broker import EventBroker
from rasa.core.tracker_stores.tracker_store import TrackerStore
from rasa.shared.core.domain import Domain
from rasa.shared.core.trackers import DialogueStateTracker

__all__ = ["DynamoTrackerStore", "_deduplicate_events"]


class DynamoTrackerStore(V1DynamoTrackerStore, TrackerStore):
    """Compatibility import for the v1 DynamoDB tracker store."""

    def __init__(
        self,
        domain: Domain,
        table_name: Text = "states",
        region: Text = "us-east-1",
        event_broker: Optional[EventBroker] = None,
        **kwargs: Dict[Text, Any],
    ) -> None:
        """Initialize the tracker store."""
        self._configure(table_name=table_name, region=region, **kwargs)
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
