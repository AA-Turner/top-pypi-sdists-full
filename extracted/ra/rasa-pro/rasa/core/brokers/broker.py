"""CALM compatibility wrapper for the v1 event broker."""

from __future__ import annotations

import logging
from asyncio import AbstractEventLoop
from typing import Any, Dict, List, Optional, Text, Type, TypeVar, Union

import aiormq

import rasa.shared.utils.common
from rasa.api.brokers._conversation_key import ConversationKeyMixin
from rasa.api.brokers.v1.base import EventBroker as V1EventBroker
from rasa.api.brokers.v1.types import EventBrokerSettings
from rasa.shared.exceptions import ConnectionException
from rasa.utils.endpoints import EndpointConfig

logger = logging.getLogger(__name__)


EB = TypeVar("EB", bound="EventBroker")


class EventBroker(ConversationKeyMixin, V1EventBroker):
    """Compatibility base for existing ``rasa.core`` event brokers."""

    @staticmethod
    async def create(
        obj: Union[EventBroker, EndpointConfig, None],
        loop: Optional[AbstractEventLoop] = None,
    ) -> Optional[EventBroker]:
        """Factory to create an event broker."""
        if isinstance(obj, EventBroker):
            return obj

        import aio_pika.exceptions
        import sqlalchemy.exc

        try:
            return await _create_from_endpoint_config(obj, loop)
        except (
            sqlalchemy.exc.OperationalError,
            aio_pika.exceptions.AMQPConnectionError,
            aiormq.exceptions.ChannelNotFoundEntity,
            *aio_pika.exceptions.CONNECTION_EXCEPTIONS,
        ) as error:
            raise ConnectionException("Cannot connect to event broker.") from error

    @classmethod
    async def from_endpoint_config(
        cls: Type[EB],
        broker_config: EndpointConfig,
        event_loop: Optional[AbstractEventLoop] = None,
    ) -> Optional[EB]:
        """Creates an `EventBroker` from the endpoint configuration.

        Args:
            broker_config: The configuration for the broker.
            event_loop: The current event loop or `None`.

        Returns:
            An `EventBroker` object.
        """
        raise NotImplementedError(
            "Event broker must implement the `from_endpoint_config` method."
        )

    async def connect(self, settings: EventBrokerSettings) -> None:
        """CALM brokers continue to configure themselves in their constructors."""

    def publish(self, event: Dict[Text, Any]) -> None:
        """Publishes a json-formatted Rasa Core event into an event queue."""
        raise NotImplementedError("Event broker must implement the `publish` method.")

    def publish_batch(self, events: List[Dict[Text, Any]]) -> None:
        """Publishes the new events of one conversation, in order.

        A transport that pays a per-request cost overrides this to send them
        together. Publishing them one at a time is what the caller would do
        otherwise, so a broker that has no use for the batch inherits exactly
        the behaviour it had before.

        Args:
            events: Json-formatted Rasa Core events, in the order they were
                appended to the conversation.
        """
        for event in events:
            self.publish(event)

    def raise_if_engine_unsupported(self, engine_version: Optional[Text]) -> None:
        """Refuses a model whose events this broker cannot carry.

        Asked before a model is installed, which is the last point at which
        refusing still means something: once the model is serving, the same
        mismatch costs events instead. Brokers carry every engine unless they
        override this.

        Args:
            engine_version: Engine version of the model about to be installed,
                or `None` when the caller does not know it.

        Raises:
            InvalidConfigException: If this broker cannot carry that engine's
                events. `load_agent` lets this type through, so the refusal
                stops startup rather than being logged as a failed model load.
        """

    def is_ready(self) -> bool:
        """Determine whether the event broker is ready.

        Returns:
            `True` by default, but this may be overridden by subclasses.
        """
        return True

    async def close(self) -> None:
        """Close the connection to an event broker."""
        # default implementation does nothing
        pass


async def create_event_broker_from_integration_config(
    endpoint_config: Optional[EndpointConfig],
) -> Any:
    """Create a Mantle-published broker from integrations/runtime config.

    Accepts the internal ``EndpointConfig`` object produced from
    ``integrations.yml`` (or endpoints overlay). Lives next to
    ``EventBroker.create`` so ``rasa.api`` stays Mantle-only.
    """
    if endpoint_config is None or endpoint_config.type is None:
        return None

    from rasa.api.brokers._factory import create_event_broker
    from rasa.api.brokers.v1.types import EventBrokerSettings

    # ``to_dict`` keeps named fields (headers, auth, TLS) that live outside
    # ``kwargs``. Drop loader-only keys; builtins ignore anything they do not use.
    params = {
        key: value
        for key, value in endpoint_config.to_dict().items()
        if key not in {"actions_module"} and value is not None
    }
    return await create_event_broker(
        endpoint_config.type,
        EventBrokerSettings(params=params),
    )


async def _create_from_endpoint_config(
    endpoint_config: Optional[EndpointConfig], event_loop: Optional[AbstractEventLoop]
) -> Optional[EventBroker]:
    """Instantiate an event broker based on its configuration."""
    if endpoint_config is None:
        broker: Optional[EventBroker] = None
    elif endpoint_config.type is None or endpoint_config.type.lower() == "pika":
        from rasa.core.brokers.pika import PikaEventBroker

        # default broker if no type is set
        broker = await PikaEventBroker.from_endpoint_config(endpoint_config, event_loop)
    elif endpoint_config.type.lower() == "sql":
        from rasa.core.brokers.sql import SQLEventBroker

        broker = await SQLEventBroker.from_endpoint_config(endpoint_config)
    elif endpoint_config.type.lower() == "file":
        from rasa.core.brokers.file import FileEventBroker

        broker = await FileEventBroker.from_endpoint_config(endpoint_config)
    elif endpoint_config.type.lower() == "kafka":
        from rasa.core.brokers.kafka import KafkaEventBroker, warn_kafka_type_switch

        # CALM keeps the original broker for 'kafka' until 3.24.0.
        warn_kafka_type_switch()
        broker = await KafkaEventBroker.from_endpoint_config(endpoint_config)
    elif endpoint_config.type.lower() == "concurrent_kafka":
        from rasa.core.brokers.kafka import ConcurrentKafkaEventBroker

        broker = await ConcurrentKafkaEventBroker.from_endpoint_config(endpoint_config)
    elif endpoint_config.type.lower() == "http":
        # Studio HTTP delivery is Mantle-only (`integrations.yml` →
        # ``create_event_broker``). CALM ``endpoints.yml`` must not construct it.
        logger.warning(
            "Event broker type 'http' is only supported for Mantle assistants "
            "via integrations.yml. Not using any event broker."
        )
        broker = None
    else:
        broker = await _load_from_module_name_in_endpoint_config(endpoint_config)

    if broker:
        logger.debug(f"Instantiated event broker to '{broker.__class__.__name__}'.")
    return broker


def resolve_event_broker_class(broker_type: Optional[Text]) -> Optional[type]:
    """Return the class ``EventBroker.create`` builds for ``broker_type``.

    Mirrors ``_create_from_endpoint_config``: no type means Pika, short names
    are matched case-insensitively, ``http`` builds nothing on CALM, and any
    other value is a ``module.path.ClassName`` import path.

    Returns:
        The broker class, or ``None`` when ``broker_type`` builds no broker or
        names a class that cannot be imported.
    """
    builtin_name = (broker_type or "pika").lower()
    if builtin_name == "pika":
        from rasa.core.brokers.pika import PikaEventBroker

        return PikaEventBroker
    if builtin_name == "sql":
        from rasa.core.brokers.sql import SQLEventBroker

        return SQLEventBroker
    if builtin_name == "file":
        from rasa.core.brokers.file import FileEventBroker

        return FileEventBroker
    if builtin_name == "kafka":
        from rasa.core.brokers.kafka import KafkaEventBroker

        return KafkaEventBroker
    if builtin_name == "concurrent_kafka":
        from rasa.core.brokers.kafka import ConcurrentKafkaEventBroker

        return ConcurrentKafkaEventBroker
    if builtin_name == "http":
        return None
    try:
        return rasa.shared.utils.common.class_from_module_path(broker_type)
    except (AttributeError, ImportError):
        return None


async def _load_from_module_name_in_endpoint_config(
    broker_config: EndpointConfig,
) -> Optional[EventBroker]:
    """Instantiate an event broker based on its class name."""
    try:
        event_broker_class = rasa.shared.utils.common.class_from_module_path(
            broker_config.type
        )
        return await event_broker_class.from_endpoint_config(broker_config)
    except (AttributeError, ImportError) as e:
        logger.warning(
            f"The `EventBroker` type '{broker_config.type}' could not be found. "
            f"Not using any event broker. Error: {e}"
        )
        return None
