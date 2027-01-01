"""Mantle event broker contract — version 1.

Public surface for custom event brokers.

Publishing this package under ``rasa.api.brokers.v1`` is enough for the
versioning framework to discover it — no registration call is required.
"""

from __future__ import annotations

from rasa.api.brokers.v1.base import EventBroker
from rasa.api.brokers.v1.file import FileEventBroker
from rasa.api.brokers.v1.http import HttpEventBroker
from rasa.api.brokers.v1.kafka import ConcurrentKafkaEventBroker, KafkaEventBroker
from rasa.api.brokers.v1.pika import PikaEventBroker
from rasa.api.brokers.v1.sql import SQLEventBroker
from rasa.api.brokers.v1.types import EventBrokerSettings

__all__ = [
    "ConcurrentKafkaEventBroker",
    "EventBroker",
    "EventBrokerSettings",
    "FileEventBroker",
    "HttpEventBroker",
    "KafkaEventBroker",
    "PikaEventBroker",
    "SQLEventBroker",
]
