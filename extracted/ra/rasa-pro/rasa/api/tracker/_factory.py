"""Create Mantle tracker stores from a type key or import path.

The leading underscore marks this module as private. Customers subclass
``BaseTrackerStore`` from ``rasa.api.tracker.v1``. Rasa loads stores through
this module.

Short names resolve to the builtins of the current published version. A custom
class subclasses ``BaseTrackerStore`` of the current or previous version.
``prepare_instance`` adapts a previous version so callers receive the current
interface.
"""

from __future__ import annotations

from typing import Any

import structlog

from rasa.api._class_resolution import (
    import_version_base,
    import_version_module,
    reject_compatibility_bases,
    require_implemented,
    require_version_base,
    resolve_integration_class,
)
from rasa.api.versioning import (
    current_version,
    prepare_instance,
    resolve_version,
)
from rasa.shared.exceptions import RasaException

structlogger = structlog.get_logger()

TRACKER_STORE_TYPE_IN_MEMORY = "in_memory"
TRACKER_STORE_TYPE_REDIS = "redis"
TRACKER_STORE_TYPE_MONGOD = "mongod"
TRACKER_STORE_TYPE_SQL = "sql"
TRACKER_STORE_TYPE_DYNAMO = "dynamo"


def _version_base(version: str | None = None) -> Any:
    return import_version_base("tracker", version=version)


def _version_submodule(version: str, name: str) -> Any:
    return import_version_module("tracker", name, version=version)


def builtin_types(version: str | None = None) -> dict[str, type]:
    """Map builtin short names to tracker store classes for ``version``."""
    resolved = version or current_version("tracker")
    return {
        TRACKER_STORE_TYPE_IN_MEMORY: _version_submodule(
            resolved, "in_memory"
        ).InMemoryTrackerStore,
        TRACKER_STORE_TYPE_REDIS: _version_submodule(
            resolved, "redis"
        ).RedisTrackerStore,
        TRACKER_STORE_TYPE_MONGOD: _version_submodule(
            resolved, "mongo"
        ).MongoTrackerStore,
        TRACKER_STORE_TYPE_SQL: _version_submodule(resolved, "sql").SQLTrackerStore,
        TRACKER_STORE_TYPE_DYNAMO: _version_submodule(
            resolved, "dynamo"
        ).DynamoTrackerStore,
    }


_BUILTIN_TYPES: dict[str, type] | None = None


def _builtin_types_cached() -> dict[str, type]:
    """Load builtin tracker classes once, on first use."""
    global _BUILTIN_TYPES
    if _BUILTIN_TYPES is None:
        _BUILTIN_TYPES = builtin_types()
    return _BUILTIN_TYPES


# Backwards-compatible alias: tests and callers may still read ``BUILTIN_TYPES``.
def __getattr__(name: str) -> Any:
    if name == "BUILTIN_TYPES":
        return _builtin_types_cached()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def create_tracker_store(
    config_type: str | None,
    settings: Any = None,
    *,
    event_broker: Any = None,
) -> Any:
    """Instantiate a Mantle tracker store and normalize it to the current API.

    ``config_type`` is a builtin short name (``in_memory``, ``redis``,
    ``mongod``, ``sql``, ``dynamo``), a ``module.path.ClassName`` import path,
    or omitted for the in-memory default.

    When ``settings`` is provided, ``connect`` is called after preparation so a
    YAML ``tracker_store`` entry can load and run in one step.
    """
    resolved_type = config_type or TRACKER_STORE_TYPE_IN_MEMORY
    structlogger.debug(
        "rasa.api.tracker.create_tracker_store", config_type=resolved_type
    )

    base = _version_base()
    store_cls = resolve_tracker_store_class(resolved_type)
    _validate_tracker_store_class(store_cls, resolved_type)
    try:
        store = store_cls()
    except TypeError as error:
        raise RasaException(
            f"{resolved_type} must implement the tracker storage port and "
            "be constructible without arguments."
        ) from error
    prepared = prepare_instance(store, "tracker")
    if not isinstance(prepared, base.BaseTrackerStore):
        raise RasaException(
            f"Prepared tracker store must be a BaseTrackerStore, "
            f"got {type(prepared)!r}."
        )
    if event_broker is not None:
        prepared.event_broker = event_broker
    if settings is not None:
        prepared.connect(settings)
    return prepared


def resolve_tracker_store_class(config_type: str) -> type:
    """Resolve a builtin name or import path to a tracker store class."""
    return resolve_integration_class(
        config_type,
        kind="tracker store",
        load_builtins=_builtin_types_cached,
        validate=_validate_tracker_store_class,
    )


def _validate_tracker_store_class(store_cls: type, config_type: str) -> None:
    """Validate the published storage contract before customer construction."""
    # Version errors propagate as themselves. A storage port that is not a
    # BaseTrackerStore still resolves to a version, so that case is checked
    # here, before the class is constructed. Compatibility shims under
    # ``rasa.core`` are rejected so Mantle customizers subclass the published
    # contract.
    resolved = resolve_version(store_cls, "tracker")
    reject_compatibility_bases(
        store_cls, resolved, config_type=config_type, contract="BaseTrackerStore"
    )
    require_version_base(
        store_cls, resolved, "BaseTrackerStore", config_type=config_type
    )
    require_implemented(
        store_cls,
        _version_base(resolved.version).TrackerStore,
        ("connect", "save_tracker", "retrieve_tracker", "tracker_keys"),
        config_type=config_type,
    )

    # Lifecycle methods are Rasa-owned for customer subclasses. A customer who
    # overrides ``save`` would silently drop broker streaming. Published
    # ``rasa.api.tracker.*`` builtins may still specialize ``retrieve`` (e.g.
    # SQL's progressive session query).
    if not store_cls.__module__.startswith("rasa.api.tracker."):
        for method_name in (
            "save",
            "retrieve",
            "retrieve_full_tracker",
            "stream_events",
            "create_tracker",
            "get_or_create_tracker",
            "get_or_create_full_tracker",
            "exists",
            "keys",
        ):
            if method_name in store_cls.__dict__:
                raise RasaException(
                    f"{config_type} must not override Rasa-owned lifecycle "
                    f"method {method_name}(). Implement the storage port "
                    f"(connect / save_tracker / retrieve_tracker / "
                    f"tracker_keys) instead."
                )
