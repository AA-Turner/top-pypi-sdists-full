"""CALM compatibility wrapper for the v1 SQL event broker."""

from __future__ import annotations

from asyncio import AbstractEventLoop
from typing import Any, Optional, Text

from rasa.api.brokers.v1.sql import SQLEventBroker as V1SQLEventBroker
from rasa.core.brokers.broker import EventBroker
from rasa.utils.endpoints import EndpointConfig


class SQLEventBroker(V1SQLEventBroker, EventBroker):
    """Compatibility import for the v1 SQL event broker."""

    def __init__(
        self,
        dialect: Text = "sqlite",
        host: Optional[Text] = None,
        port: Optional[int] = None,
        db: Text = "events.db",
        username: Optional[Text] = None,
        password: Optional[Text] = None,
        **kwargs: Any,
    ) -> None:
        """Create an SQL event broker from CALM constructor args."""
        super().__init__()
        self._configure(
            dialect=dialect,
            host=host,
            port=port,
            db=db,
            username=username,
            password=password,
            **kwargs,
        )

    @classmethod
    async def from_endpoint_config(
        cls,
        broker_config: EndpointConfig,
        event_loop: Optional[AbstractEventLoop] = None,
    ) -> "SQLEventBroker":
        """Creates broker. See the parent class for more information."""
        return cls(host=broker_config.url, **broker_config.kwargs)
