"""CALM compatibility wrapper for the v1 Pika event broker."""

from __future__ import annotations

from asyncio import AbstractEventLoop
from typing import Any, List, Optional, Text, Tuple, Union

from rasa.api.brokers.v1 import pika as v1_pika
from rasa.api.brokers.v1.pika import PikaEventBroker as V1PikaEventBroker
from rasa.api.brokers.v1.types import EventBrokerSettings
from rasa.core.brokers.broker import EventBroker
from rasa.utils.endpoints import EndpointConfig

RABBITMQ_EXCHANGE = v1_pika.RABBITMQ_EXCHANGE
DEFAULT_QUEUE_NAME = v1_pika.DEFAULT_QUEUE_NAME
_create_rabbitmq_ssl_options = v1_pika._create_rabbitmq_ssl_options


class PikaEventBroker(V1PikaEventBroker, EventBroker):
    """Compatibility import for the v1 Pika event broker."""

    def __init__(
        self,
        host: Text,
        username: Text,
        password: Text,
        port: Union[int, Text] = 5672,
        queues: Union[List[Text], Tuple[Text, ...], Text, None] = None,
        should_keep_unpublished_messages: bool = True,
        raise_on_failure: bool = False,
        event_loop: Optional[AbstractEventLoop] = None,
        connection_attempts: int = 20,
        retry_delay_in_seconds: float = 5,
        exchange_name: Text = RABBITMQ_EXCHANGE,
        **kwargs: Any,
    ) -> None:
        """Initialise RabbitMQ event broker from CALM constructor args."""
        super().__init__()
        self._configure(
            host=host,
            username=username,
            password=password,
            port=port,
            queues=queues,
            should_keep_unpublished_messages=should_keep_unpublished_messages,
            raise_on_failure=raise_on_failure,
            event_loop=event_loop,
            connection_attempts=connection_attempts,
            retry_delay_in_seconds=retry_delay_in_seconds,
            exchange_name=exchange_name,
            **kwargs,
        )

    @classmethod
    async def from_endpoint_config(
        cls,
        broker_config: Optional[EndpointConfig],
        event_loop: Optional[AbstractEventLoop] = None,
    ) -> Optional["PikaEventBroker"]:
        """Creates broker. See the parent class for more information."""
        if broker_config is None:
            return None

        broker = cls(broker_config.url, **broker_config.kwargs, event_loop=event_loop)
        await broker.connect()
        return broker

    async def connect(self, settings: EventBrokerSettings | None = None) -> None:
        """Connect to RabbitMQ, optionally applying Mantle settings first."""
        if settings is not None:
            await V1PikaEventBroker.connect(self, settings)
            return
        await self._establish_connection()
