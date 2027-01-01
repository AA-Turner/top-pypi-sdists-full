from __future__ import annotations

from typing import Any, Dict, Iterable, Optional, Text

from rasa.api.tracker.v1.base import BaseTrackerStore as V1BaseTrackerStore
from rasa.api.tracker.v1.sql import (
    POSTGRESQL_DEFAULT_MAX_OVERFLOW as POSTGRESQL_DEFAULT_MAX_OVERFLOW,
)
from rasa.api.tracker.v1.sql import (
    POSTGRESQL_DEFAULT_POOL_SIZE as POSTGRESQL_DEFAULT_POOL_SIZE,
)
from rasa.api.tracker.v1.sql import SQLTrackerStore as V1SQLTrackerStore
from rasa.api.tracker.v1.sql import create_engine_kwargs as create_engine_kwargs
from rasa.api.tracker.v1.sql import ensure_schema_exists as ensure_schema_exists
from rasa.api.tracker.v1.sql import get_ssl_args as get_ssl_args
from rasa.api.tracker.v1.sql import is_postgresql_url as is_postgresql_url
from rasa.core.brokers.broker import EventBroker
from rasa.core.tracker_stores.tracker_store import TrackerStore
from rasa.shared.core.domain import Domain
from rasa.shared.core.trackers import DialogueStateTracker

__all__ = [
    "POSTGRESQL_DEFAULT_MAX_OVERFLOW",
    "POSTGRESQL_DEFAULT_POOL_SIZE",
    "SQLTrackerStore",
    "create_engine_kwargs",
    "ensure_schema_exists",
    "get_ssl_args",
    "is_postgresql_url",
]


class SQLTrackerStore(V1SQLTrackerStore, TrackerStore):
    """Compatibility import for the v1 SQL tracker store."""

    def __init__(
        self,
        domain: Optional[Domain] = None,
        dialect: Text = "sqlite",
        host: Optional[Text] = None,
        port: Optional[int] = None,
        db: Text = "rasa.db",
        username: Optional[Text] = None,
        password: Optional[Text] = None,
        event_broker: Optional[EventBroker] = None,
        login_db: Optional[Text] = None,
        query: Optional[Dict] = None,
        **kwargs: Dict[Text, Any],
    ) -> None:
        """Initializes the tracker store."""
        self._configure(
            dialect=dialect,
            host=host,
            port=port,
            db=db,
            username=username,
            password=password,
            login_db=login_db,
            query=query,
            **kwargs,
        )
        TrackerStore.__init__(self, domain, event_broker)

    async def save(
        self, tracker: DialogueStateTracker, *, timeout: Optional[float] = None
    ) -> None:
        """Stream new events, then persist the tracker."""
        await V1BaseTrackerStore.save(self, tracker, timeout=timeout)

    async def retrieve(self, sender_id: str) -> Optional[DialogueStateTracker]:
        """Retrieve the latest session using the CALM domain policy."""
        return await self._retrieve_latest_session(sender_id)

    async def keys(self) -> Iterable[Text]:
        """Return conversation IDs from the v1 backend."""
        return await self.tracker_keys()
