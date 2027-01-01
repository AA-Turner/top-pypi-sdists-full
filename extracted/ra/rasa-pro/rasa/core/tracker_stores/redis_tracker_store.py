from __future__ import annotations

from typing import Any, Dict, Iterable, Optional, Text

from rasa.api.tracker.v1.base import BaseTrackerStore as V1BaseTrackerStore
from rasa.api.tracker.v1.redis import (
    DEFAULT_REDIS_TRACKER_STORE_KEY_PREFIX as DEFAULT_REDIS_TRACKER_STORE_KEY_PREFIX,
)
from rasa.api.tracker.v1.redis import RedisTrackerStore as V1RedisTrackerStore
from rasa.core.brokers.broker import EventBroker
from rasa.core.tracker_stores.tracker_store import TrackerStore
from rasa.shared.core.domain import Domain
from rasa.shared.core.trackers import DialogueStateTracker

__all__ = ["DEFAULT_REDIS_TRACKER_STORE_KEY_PREFIX", "RedisTrackerStore"]


class RedisTrackerStore(V1RedisTrackerStore, TrackerStore):
    """Compatibility import for the v1 Redis tracker store."""

    def __init__(
        self,
        domain: Domain,
        host: Text = "localhost",
        port: int = 6379,
        db: int = 0,
        username: Optional[Text] = None,
        password: Optional[Text] = None,
        event_broker: Optional[EventBroker] = None,
        record_exp: Optional[float] = None,
        key_prefix: Optional[Text] = None,
        use_ssl: bool = False,
        ssl_keyfile: Optional[Text] = None,
        ssl_certfile: Optional[Text] = None,
        ssl_ca_certs: Optional[Text] = None,
        deployment_mode: Text = "standard",
        endpoints: Optional[list] = None,
        sentinel_service: Optional[Text] = None,
        **kwargs: Dict[Text, Any],
    ) -> None:
        """Initializes the tracker store."""
        self._configure(
            host=host,
            port=port,
            db=db,
            username=username,
            password=password,
            record_exp=record_exp,
            key_prefix=key_prefix,
            use_ssl=use_ssl,
            ssl_keyfile=ssl_keyfile,
            ssl_certfile=ssl_certfile,
            ssl_ca_certs=ssl_ca_certs,
            deployment_mode=deployment_mode,
            endpoints=endpoints,
            sentinel_service=sentinel_service,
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
        """Return Redis keys from the v1 backend."""
        return await self.tracker_keys()
