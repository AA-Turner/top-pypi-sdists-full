"""Create Mantle lock stores from a type key or import path.

The leading underscore marks this module as private. Customers subclass
``BaseLockStore`` from ``rasa.api.locks.v1``. Rasa loads stores through this
module.

Short names resolve to the builtins of the current published version. The
Redis short names ``redis``, ``concurrent_redis``, and ``atomic_redis`` all
resolve to ``AtomicRedisLockStore``; the deprecated ``RedisLockStore`` and
``ConcurrentRedisLockStore`` stay available for subclasses and import paths.
A custom class subclasses ``BaseLockStore`` of the current or previous version.
``prepare_instance`` adapts a previous version so callers receive the current
interface.
"""

from __future__ import annotations

from typing import Any, Text

import structlog

from rasa.api._class_resolution import (
    import_version_base,
    import_version_module,
    require_version_base,
    resolve_integration_class,
)
from rasa.api.versioning import current_version, prepare_instance, resolve_version
from rasa.shared.exceptions import RasaException

structlogger = structlog.get_logger()


def _version_base(version: str | None = None) -> Any:
    return import_version_base("locks", version=version)


def _version_submodule(version: str, name: str) -> Any:
    return import_version_module("locks", name, version=version)


def builtin_types(version: str | None = None) -> dict[str, type]:
    """Map builtin short names to lock store classes for ``version``."""
    resolved = version or current_version("locks")
    atomic_store = _version_submodule(resolved, "atomic_redis").AtomicRedisLockStore
    return {
        "in_memory": _version_submodule(resolved, "in_memory").InMemoryLockStore,
        "redis": atomic_store,
        "concurrent_redis": atomic_store,
        "atomic_redis": atomic_store,
    }


BUILTIN_TYPES = builtin_types()


def create_lock_store(
    config_type: Text | None,
    settings: Any = None,
) -> Any:
    """Instantiate a Mantle lock store and normalize it to the current API.

    ``config_type`` is a builtin short name (``in_memory``, ``redis``,
    ``concurrent_redis``, ``atomic_redis``), a ``module.path.ClassName`` import
    path, or omitted for the in-memory default.

    When ``settings`` is provided, ``connect`` is called after preparation so a
    YAML ``lock_store`` entry can load and run in one step.
    """
    resolved_type = config_type or "in_memory"
    structlogger.debug("rasa.api.locks.create_lock_store", config_type=resolved_type)
    base = _version_base()
    store_cls = resolve_lock_store_class(resolved_type)
    prepared = prepare_instance(store_cls(), "locks")
    if not isinstance(prepared, base.BaseLockStore):
        raise RasaException(
            f"Prepared lock store must be a BaseLockStore, got {type(prepared)!r}."
        )
    if settings is not None:
        prepared.connect(settings)
    return prepared


def resolve_lock_store_class(config_type: Text) -> type:
    """Resolve a builtin name or import path to a lock store class."""
    return resolve_integration_class(
        config_type,
        kind="lock store",
        load_builtins=lambda: BUILTIN_TYPES,
        validate=_validate_lock_store_class,
    )


def _validate_lock_store_class(store_cls: type, config_type: Text) -> None:
    """Validate the published contract before customer construction."""
    # Version errors propagate as themselves. A storage port that is not a
    # BaseLockStore still resolves to a version, so that case is checked here.
    resolved = resolve_version(store_cls, "locks")
    require_version_base(store_cls, resolved, "BaseLockStore", config_type=config_type)
