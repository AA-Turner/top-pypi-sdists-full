"""CALM compatibility wrapper for the v1 file event broker."""

from __future__ import annotations

import typing
from asyncio import AbstractEventLoop
from typing import Optional, Text

from rasa.api.brokers.v1.file import FileEventBroker as V1FileEventBroker
from rasa.core.brokers.broker import EventBroker

if typing.TYPE_CHECKING:
    from rasa.utils.endpoints import EndpointConfig


class FileEventBroker(V1FileEventBroker, EventBroker):
    """Compatibility import for the v1 file event broker."""

    def __init__(self, path: Optional[Text] = None) -> None:
        """Create a file event broker from a path."""
        super().__init__()
        self._configure(path)

    @classmethod
    async def from_endpoint_config(
        cls,
        broker_config: Optional["EndpointConfig"],
        event_loop: Optional[AbstractEventLoop] = None,
    ) -> Optional["FileEventBroker"]:
        """Creates broker. See the parent class for more information."""
        if broker_config is None:
            return None

        # noinspection PyArgumentList
        return cls(**broker_config.kwargs)
