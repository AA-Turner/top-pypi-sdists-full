"""Mantle tracker store contract — version 1.

Customers subclass :class:`BaseTrackerStore` (or a published builtin) and
implement the storage port. YAML names the class only; the import names the
version.

Publishing this package under ``rasa.api.tracker.v1`` is enough for the
versioning framework to discover it.

Builtin backends are imported lazily so ``import rasa.core.agent`` does not
pull boto3 / pymongo / sqlalchemy / redis until a store is actually used.
"""

from __future__ import annotations

from typing import Any

from rasa.api.tracker.v1.base import (
    BaseTrackerStore,
    TrackerStore,
)
from rasa.api.tracker.v1.exceptions import (
    TrackerDeserialisationException,
    TrackerStoreClosedError,
    TrackerStoreTimeout,
)
from rasa.api.tracker.v1.types import TrackerStoreSettings
from rasa.shared.core.trackers import DialogueStateTracker

__all__ = [
    "BaseTrackerStore",
    "DialogueStateTracker",
    "DynamoTrackerStore",
    "InMemoryTrackerStore",
    "MongoTrackerStore",
    "RedisTrackerStore",
    "SQLTrackerStore",
    "TrackerDeserialisationException",
    "TrackerStore",
    "TrackerStoreClosedError",
    "TrackerStoreSettings",
    "TrackerStoreTimeout",
]

_LAZY_BUILTINS = {
    "DynamoTrackerStore": ("rasa.api.tracker.v1.dynamo", "DynamoTrackerStore"),
    "InMemoryTrackerStore": ("rasa.api.tracker.v1.in_memory", "InMemoryTrackerStore"),
    "MongoTrackerStore": ("rasa.api.tracker.v1.mongo", "MongoTrackerStore"),
    "RedisTrackerStore": ("rasa.api.tracker.v1.redis", "RedisTrackerStore"),
    "SQLTrackerStore": ("rasa.api.tracker.v1.sql", "SQLTrackerStore"),
}


def __getattr__(name: str) -> Any:
    """Load builtin tracker store classes on first attribute access."""
    target = _LAZY_BUILTINS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, attr_name = target
    module = __import__(module_name, fromlist=[attr_name])
    value = getattr(module, attr_name)
    globals()[name] = value
    return value
