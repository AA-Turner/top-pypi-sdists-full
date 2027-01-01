"""Create Mantle timer stores from a type key or import path.

The leading underscore marks this module as private. Customers subclass
``SessionTimerStore`` from the published timers API package. Rasa loads stores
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
    require_published_version,
    require_version_base,
    resolve_integration_class,
)
from rasa.api.versioning import current_version, prepare_instance
from rasa.shared.exceptions import RasaException

structlogger = structlog.get_logger()


def _version_base(version: str | None = None) -> Any:
    return import_version_base("timers", version=version)


def _version_submodule(version: str, name: str) -> Any:
    return import_version_module("timers", name, version=version)


def builtin_types(version: str | None = None) -> dict[str, type]:
    """Map builtin short names to timer store classes for ``version``."""
    resolved = version or current_version("timers")
    return {
        "in_memory": _version_submodule(
            resolved, "in_memory"
        ).InMemorySessionTimerStore,
        "redis": _version_submodule(resolved, "redis").RedisSessionTimerStore,
    }


BUILTIN_TYPES = builtin_types()


def create_timer_store(
    config_type: str | None,
    settings: Any = None,
) -> Any:
    """Instantiate a Mantle timer store and normalize it to the current API.

    ``config_type`` is a builtin short name (``in_memory``, ``redis``), a
    ``module.path.ClassName`` import path, or omitted for the in-memory
    default.

    When ``settings`` is provided, ``connect`` is called after preparation so a
    YAML ``timer_store`` entry can load and run in one step.
    """
    resolved_type = config_type or "in_memory"
    structlogger.debug("rasa.api.timers.create_timer_store", config_type=resolved_type)
    base = _version_base()
    store_cls = resolve_timer_store_class(resolved_type)
    prepared = prepare_instance(store_cls(), "timers")
    if not isinstance(prepared, base.SessionTimerStore):
        raise RasaException(
            f"Prepared timer store must implement SessionTimerStore, "
            f"got {type(prepared)!r}."
        )
    if settings is not None:
        prepared.connect(settings)
    return prepared


def resolve_timer_store_class(config_type: str) -> type:
    """Resolve a builtin name or import path to a timer store class."""
    return resolve_integration_class(
        config_type,
        kind="timer store",
        load_builtins=lambda: BUILTIN_TYPES,
        validate=_validate_timer_store_class,
    )


def _validate_timer_store_class(store_cls: type, config_type: str) -> None:
    """Validate the published contract before customer construction."""
    resolved = require_published_version(
        store_cls,
        "timers",
        message=f"{config_type} must be a subclass of SessionTimerStore.",
    )
    require_version_base(
        store_cls, resolved, "SessionTimerStore", config_type=config_type
    )
