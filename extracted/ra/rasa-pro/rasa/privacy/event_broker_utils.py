from typing import TYPE_CHECKING, List, Optional, Set, Tuple

import structlog

from rasa.api.brokers.v1 import EventBroker
from rasa.shared.exceptions import RasaException
from rasa.utils.endpoints import EndpointConfig

if TYPE_CHECKING:
    from asyncio import AbstractEventLoop

structlogger = structlog.get_logger(__name__)

_ANONYMIZATION_TOPICS_KEY = "anonymization_topics"
_ANONYMIZATION_QUEUES_KEY = "anonymization_queues"
# Broker types already warned about for an ignored anonymization setting.
_WARNED_IGNORED_SETTINGS: Set[Tuple[str, str]] = set()


async def create_event_brokers(
    event_broker_endpoint: Optional[EndpointConfig],
    event_loop: Optional["AbstractEventLoop"] = None,
    *,
    is_mantle: bool = False,
) -> List[EventBroker]:
    """Create EventBroker objects for each anonymization topic or queue.

    The configured type is resolved to a class the way the engine's own broker
    factory resolves it, so a Kafka or Pika broker is recognised whether it is
    set by short name (in any casing), by the import path of a built-in class
    or as a custom subclass. The anonymization brokers are built from the same
    configuration, so they are the same class as the main broker.
    """
    if event_broker_endpoint is None or event_broker_endpoint.type is None:
        structlogger.debug(
            "rasa.privacy_filtering.create_event_broker.no_event_broker_type",
        )
        return []

    broker_class = _resolve_broker_class(event_broker_endpoint.type, is_mantle)
    if _is_subclass(broker_class, _kafka_base_class()):
        settings_key, event_collection_type = _ANONYMIZATION_TOPICS_KEY, "topic"
    elif _is_subclass(broker_class, _pika_base_class()):
        settings_key, event_collection_type = _ANONYMIZATION_QUEUES_KEY, "queues"
    else:
        structlogger.debug(
            "rasa.privacy_filtering.create_event_broker.unsupported_event_broker_type",
            event_broker_type=event_broker_endpoint.type,
        )
        settings_key = None
    _warn_about_ignored_settings(event_broker_endpoint, settings_key)
    if settings_key is None:
        return []

    event_collection = event_broker_endpoint.kwargs.get(settings_key, [])
    if not event_collection:
        structlogger.debug(
            f"rasa.privacy_filtering.create_event_broker.no_anonymization_{event_collection_type}",
            event_collection_type=event_collection_type,
        )
        return []

    return await _create_event_brokers(
        event_broker_endpoint,
        event_collection,
        event_collection_type,
        event_loop,
        is_mantle=is_mantle,
    )


def _resolve_broker_class(broker_type: str, is_mantle: bool) -> Optional[type]:
    """Return the class the engine's broker factory builds for ``broker_type``."""
    if is_mantle:
        from rasa.api.brokers._factory import resolve_event_broker_class

        try:
            return resolve_event_broker_class(broker_type)
        except RasaException:
            return None
    from rasa.core.brokers.broker import resolve_event_broker_class as resolve_calm

    return resolve_calm(broker_type)


def _is_subclass(broker_class: Optional[type], base: type) -> bool:
    return isinstance(broker_class, type) and issubclass(broker_class, base)


def _kafka_base_class() -> type:
    from rasa.api.brokers.v1.kafka import KafkaEventBroker

    return KafkaEventBroker


def _pika_base_class() -> type:
    from rasa.api.brokers.v1.pika import PikaEventBroker

    return PikaEventBroker


def _warn_about_ignored_settings(
    event_broker_endpoint: EndpointConfig, honoured_key: Optional[str]
) -> None:
    """Warn once per broker type about an anonymization setting it ignores."""
    for settings_key in (_ANONYMIZATION_TOPICS_KEY, _ANONYMIZATION_QUEUES_KEY):
        if settings_key == honoured_key:
            continue
        if not event_broker_endpoint.kwargs.get(settings_key):
            continue
        warned_key = (str(event_broker_endpoint.type), settings_key)
        if warned_key in _WARNED_IGNORED_SETTINGS:
            continue
        _WARNED_IGNORED_SETTINGS.add(warned_key)
        structlogger.warning(
            "rasa.privacy_filtering.create_event_broker.anonymization_setting_ignored",
            event_info=f"'{settings_key}' is ignored: this event broker type does "
            "not stream anonymized events with it. Kafka brokers use "
            f"'{_ANONYMIZATION_TOPICS_KEY}', Pika brokers "
            f"'{_ANONYMIZATION_QUEUES_KEY}'.",
            event_broker_type=event_broker_endpoint.type,
        )


async def _create_event_brokers(
    event_broker_endpoint: EndpointConfig,
    event_collection: List[str],
    event_collection_type: str,
    event_loop: Optional["AbstractEventLoop"] = None,
    *,
    is_mantle: bool = False,
) -> List[EventBroker]:
    """Create event brokers."""
    event_brokers = []
    for item in event_collection:
        event_broker_endpoint.kwargs[event_collection_type] = (
            item if event_collection_type == "topic" else [item]
        )
        structlogger.debug(
            "rasa.privacy_filtering.create_event_broker",
            event_info=f"Setting anonymized event streaming to '{item}'.",
        )

        if is_mantle:
            from rasa.core.brokers.broker import (
                create_event_broker_from_integration_config,
            )

            event_broker = await create_event_broker_from_integration_config(
                event_broker_endpoint
            )
        else:
            from rasa.core.brokers.broker import EventBroker as CalmEventBroker

            event_broker = await CalmEventBroker.create(
                event_broker_endpoint, event_loop
            )
        if event_broker is None:
            structlogger.debug(
                "rasa.privacy_filtering.create_event_broker.no_event_broker_created",
                event_info=f"No event broker created for publishing to '{item}'.",
            )
            continue

        event_brokers.append(event_broker)

    return event_brokers
