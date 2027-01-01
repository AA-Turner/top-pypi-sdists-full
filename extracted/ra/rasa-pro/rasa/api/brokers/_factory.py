"""Create Mantle event brokers from a type key or import path.

The leading underscore marks this module as private. Customers subclass
``EventBroker`` from the published brokers API package. Rasa loads brokers
through this module.

Short names resolve to the builtins of the current published version. A custom
class may subclass the current or previous version; ``prepare_instance`` wraps
a previous version so callers receive the current interface.
"""

from __future__ import annotations

from typing import Any

import structlog

from rasa.api._class_resolution import (
    import_version_base,
    import_version_module,
    reject_compatibility_bases,
    require_implemented,
    require_published_version,
    resolve_integration_class,
)
from rasa.api.versioning import current_version, prepare_instance
from rasa.shared.exceptions import ConnectionException, RasaException

structlogger = structlog.get_logger()

_BUILTIN_SPECS = {
    "pika": ("pika", "PikaEventBroker"),
    "sql": ("sql", "SQLEventBroker"),
    "file": ("file", "FileEventBroker"),
    # Mantle defaults to the non-blocking broker; both names select it.
    "kafka": ("kafka", "ConcurrentKafkaEventBroker"),
    "concurrent_kafka": ("kafka", "ConcurrentKafkaEventBroker"),
    "http": ("http", "HttpEventBroker"),
}


def _version_base(version: str | None = None) -> Any:
    return import_version_base("brokers", version=version)


def _version_submodule(version: str, name: str) -> Any:
    return import_version_module("brokers", name, version=version)


def builtin_types(version: str | None = None) -> dict[str, type]:
    """Map builtin short names to event broker classes for ``version``."""
    resolved = version or current_version("brokers")
    return {
        name: getattr(_version_submodule(resolved, module_name), class_name)
        for name, (module_name, class_name) in _BUILTIN_SPECS.items()
    }


_BUILTIN_TYPES: dict[str, type] | None = None


def _builtin_types_cached() -> dict[str, type]:
    """Load builtin broker classes once, on first use of a short name."""
    global _BUILTIN_TYPES
    if _BUILTIN_TYPES is None:
        _BUILTIN_TYPES = builtin_types()
    return _BUILTIN_TYPES


async def create_event_broker(
    config_type: str | None,
    settings: Any,
) -> Any:
    """Instantiate a Mantle event broker and normalize it to the current API.

    ``config_type`` is a builtin short name (``pika``, ``sql``, ``file``,
    ``kafka``, ``concurrent_kafka``, ``http``), a ``module.path.ClassName``
    import path, or omitted for the Pika default when a broker section is
    present. ``kafka`` and ``concurrent_kafka`` both select the non-blocking
    ``ConcurrentKafkaEventBroker``; the original ``KafkaEventBroker`` is
    deprecated and only used through its import path.

    ``connect`` is awaited after preparation so this never returns an
    unconfigured builtin.

    Omitting the ``event_broker`` section entirely is handled by the Mantle
    loader and yields ``None`` — this factory always builds a broker.
    """
    resolved_type = config_type or "pika"
    structlogger.debug(
        "rasa.api.brokers.create_event_broker", config_type=resolved_type
    )
    base = _version_base()
    broker_cls = resolve_event_broker_class(resolved_type)
    _validate_event_broker_class(broker_cls, resolved_type)
    try:
        broker = broker_cls()
    except TypeError as error:
        raise RasaException(
            f"{resolved_type} must be constructible without arguments."
        ) from error
    prepared = prepare_instance(broker, "brokers")
    if not isinstance(prepared, base.EventBroker):
        raise RasaException(
            f"Prepared event broker must implement EventBroker, got {type(prepared)!r}."
        )
    try:
        await prepared.connect(settings)
    except _connection_errors() as error:
        raise ConnectionException("Cannot connect to event broker.") from error
    return prepared


def resolve_event_broker_class(config_type: str) -> type:
    """Resolve a builtin name or import path to an event broker class."""
    return resolve_integration_class(
        config_type,
        kind="event broker",
        load_builtins=_builtin_types_cached,
        validate=_validate_event_broker_class,
    )


def _validate_event_broker_class(broker_cls: type, config_type: str) -> None:
    """Validate a broker contract before running customer construction code."""
    resolved = require_published_version(
        broker_cls,
        "brokers",
        message=f"{config_type} must be a subclass of EventBroker.",
    )
    broker_base = _version_base(resolved.version).EventBroker
    if not issubclass(broker_cls, broker_base):
        raise RasaException(f"{config_type} must be a subclass of EventBroker.")

    reject_compatibility_bases(
        broker_cls, resolved, config_type=config_type, contract="EventBroker"
    )
    require_implemented(
        broker_cls, broker_base, ("connect", "publish"), config_type=config_type
    )


def _connection_errors() -> tuple[type[BaseException], ...]:
    """Return backend connection failures normalized by both runtime paths."""
    import aio_pika.exceptions
    import aiormq.exceptions
    import sqlalchemy.exc

    return (
        sqlalchemy.exc.OperationalError,
        aio_pika.exceptions.AMQPConnectionError,
        aiormq.exceptions.ChannelNotFoundEntity,
        *aio_pika.exceptions.CONNECTION_EXCEPTIONS,
    )
