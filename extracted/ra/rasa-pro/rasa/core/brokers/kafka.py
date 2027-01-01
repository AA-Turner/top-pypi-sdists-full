"""CALM compatibility wrapper for the v1 Kafka event brokers."""

from __future__ import annotations

from asyncio import AbstractEventLoop
from typing import Any, List, Optional, Text, Union

from rasa.api.brokers.v1 import kafka as v1_kafka
from rasa.api.brokers.v1.kafka import (
    ConcurrentKafkaEventBroker as V1ConcurrentKafkaEventBroker,
)
from rasa.api.brokers.v1.kafka import KafkaEventBroker as V1KafkaEventBroker
from rasa.core.brokers.broker import EventBroker
from rasa.core.exceptions import KafkaProducerInitializationError
from rasa.utils.endpoints import EndpointConfig

CONCURRENT_KAFKA_BROKER_TYPE = v1_kafka.CONCURRENT_KAFKA_BROKER_TYPE
kafka_error_callback = v1_kafka.kafka_error_callback
delivery_report = v1_kafka.delivery_report

__all__ = [
    "CONCURRENT_KAFKA_BROKER_TYPE",
    "KAFKA_TYPE_SWITCH_VERSION",
    "ConcurrentKafkaEventBroker",
    "KafkaEventBroker",
    "KafkaProducerInitializationError",
    "delivery_report",
    "kafka_error_callback",
    "warn_kafka_type_switch",
]


# The release in which CALM's ``type: kafka`` switches to the concurrent broker.
KAFKA_TYPE_SWITCH_VERSION = "3.24.0"


def warn_kafka_type_switch() -> None:
    """Warn once that CALM's ``type: kafka`` will use the concurrent broker.

    Emitted under the deprecation key of the CALM ``KafkaEventBroker``, so
    that ``type: kafka`` produces this one message rather than also the class
    deprecation warning.
    """
    v1_kafka.warn_once(
        v1_kafka.deprecation_warning_key(KafkaEventBroker),
        "Event broker 'type: kafka' uses KafkaEventBroker, which is deprecated. "
        f"From Rasa {KAFKA_TYPE_SWITCH_VERSION}, 'type: kafka' uses "
        "ConcurrentKafkaEventBroker: publishing no longer blocks message "
        "handling, publish retries default to 3 instead of 60, and "
        "'close_timeout_in_seconds' and 'executor_max_workers' become "
        "available. Set 'type: concurrent_kafka' to switch now, or "
        "'type: rasa.core.brokers.kafka.KafkaEventBroker' to keep the "
        "deprecated broker.",
    )


class KafkaEventBroker(V1KafkaEventBroker, EventBroker):
    """Compatibility import for the v1 Kafka event broker."""

    def __init__(
        self,
        url: Union[Text, List[Text], None],
        topic: Text = "rasa_core_events",
        client_id: Optional[Text] = None,
        partition_by_sender: bool = False,
        sasl_username: Optional[Text] = None,
        sasl_password: Optional[Text] = None,
        sasl_mechanism: Optional[Text] = "PLAIN",
        ssl_cafile: Optional[Text] = None,
        ssl_certfile: Optional[Text] = None,
        ssl_keyfile: Optional[Text] = None,
        ssl_check_hostname: bool = False,
        security_protocol: Text = "SASL_PLAINTEXT",
        **kwargs: Any,
    ) -> None:
        """Create a Kafka event broker from CALM constructor args."""
        super().__init__()
        self._configure(
            url,
            topic=topic,
            client_id=client_id,
            partition_by_sender=partition_by_sender,
            sasl_username=sasl_username,
            sasl_password=sasl_password,
            sasl_mechanism=sasl_mechanism,
            ssl_cafile=ssl_cafile,
            ssl_certfile=ssl_certfile,
            ssl_keyfile=ssl_keyfile,
            ssl_check_hostname=ssl_check_hostname,
            security_protocol=security_protocol,
            **kwargs,
        )

    @classmethod
    async def from_endpoint_config(
        cls,
        broker_config: EndpointConfig,
        event_loop: Optional[AbstractEventLoop] = None,
    ) -> Optional["KafkaEventBroker"]:
        """Creates broker. See the parent class for more information."""
        if broker_config is None:
            return None

        return cls(broker_config.url, **broker_config.kwargs)


class ConcurrentKafkaEventBroker(V1ConcurrentKafkaEventBroker, EventBroker):
    """Compatibility import for the v1 concurrent Kafka event broker."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Create a concurrent Kafka event broker from CALM constructor args."""
        max_workers = kwargs.pop("executor_max_workers", 1)
        close_timeout_in_seconds = kwargs.pop("close_timeout_in_seconds", None)
        super().__init__()
        self._set_close_timeout(close_timeout_in_seconds)
        if args:
            self._configure(args[0], *args[1:], **kwargs)
        else:
            self._configure(kwargs.pop("url", None), **kwargs)
        self._executor_max_workers = max_workers
        self._start_executor()

    @classmethod
    async def from_endpoint_config(
        cls,
        broker_config: EndpointConfig,
        event_loop: Optional[AbstractEventLoop] = None,
    ) -> Optional["ConcurrentKafkaEventBroker"]:
        """Creates broker. See the parent class for more information."""
        if broker_config is None:
            return None

        return cls(broker_config.url, **broker_config.kwargs)
