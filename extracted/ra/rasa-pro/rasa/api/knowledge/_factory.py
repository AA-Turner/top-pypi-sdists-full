"""Create Mantle knowledge stores from a type key or import path.

Short names resolve to the builtins of the current published version. A custom
class may subclass the current or previous version; ``prepare_instance`` wraps
a previous version so callers receive the current interface.
"""

from __future__ import annotations

from typing import Any

import structlog

from rasa.api._class_resolution import (
    ResolveErrors,
    import_version_base,
    import_version_module,
    require_published_version,
    resolve_integration_class,
)
from rasa.api.versioning import current_version, prepare_instance

structlogger = structlog.get_logger()

# This factory has always raised built-in exception types, not RasaException.
_RESOLVE_ERRORS = ResolveErrors(
    invalid_type=ValueError,
    import_failed=ImportError,
    not_a_class=TypeError,
)


def _version_base(version: str | None = None) -> Any:
    return import_version_base("knowledge", version=version)


def _version_submodule(version: str, name: str) -> Any:
    return import_version_module("knowledge", name, version=version)


def builtin_types(version: str | None = None) -> dict[str, type]:
    """Map builtin short names to knowledge store classes for ``version``."""
    resolved = version or current_version("knowledge")
    return {
        "faiss": _version_submodule(resolved, "faiss").FAISSStore,
        "qdrant": _version_submodule(resolved, "qdrant").QdrantStore,
        "milvus": _version_submodule(resolved, "milvus").MilvusStore,
    }


_CONNECT_PARAM_KEY_CONSTANTS = {
    "faiss": ("faiss.constants", "FAISS_CONNECT_PARAM_KEYS"),
    "milvus": ("milvus.constants", "MILVUS_CONNECT_PARAM_KEYS"),
    "qdrant": ("qdrant.constants", "QDRANT_CONNECT_PARAM_KEYS"),
}


def builtin_connect_param_keys(
    version: str | None = None,
    store_type: str | None = None,
) -> dict[str, frozenset[str]]:
    """Returns connection keys each builtin ``connect`` method reads.

    Args:
        version: Published knowledge API version. Defaults to the current one.
        store_type: Builtin short name to read. Importing a store's constants
            runs its package, which loads that store's client, so a caller that
            needs one store should not load the others. ``None`` reads all.

    Returns:
        Builtin short name to the ``KnowledgeStoreSettings.params`` keys that
        store reads. An empty set means the store accepts no connection
        settings.
    """
    resolved = version or current_version("knowledge")
    names = (
        [store_type] if store_type is not None else list(_CONNECT_PARAM_KEY_CONSTANTS)
    )
    keys: dict[str, frozenset[str]] = {}
    for name in names:
        module_name, constant_name = _CONNECT_PARAM_KEY_CONSTANTS[name]
        module = _version_submodule(resolved, module_name)
        keys[name] = frozenset(getattr(module, constant_name))
    return keys


def builtin_required_connect_param_keys(
    version: str | None = None,
) -> dict[str, frozenset[str]]:
    """Returns connection keys a builtin cannot serve without.

    Args:
        version: Published knowledge API version. Defaults to the current one.

    Returns:
        Builtin short name to the keys that must be set and non-empty. A
        subset of ``builtin_connect_param_keys``.
    """
    resolved = version or current_version("knowledge")
    faiss_keys = _version_submodule(
        resolved, "faiss.constants"
    ).FAISS_REQUIRED_CONNECT_PARAM_KEYS
    milvus_keys = _version_submodule(
        resolved, "milvus.constants"
    ).MILVUS_REQUIRED_CONNECT_PARAM_KEYS
    qdrant_keys = _version_submodule(
        resolved, "qdrant.constants"
    ).QDRANT_REQUIRED_CONNECT_PARAM_KEYS
    return {
        "faiss": frozenset(faiss_keys),
        "milvus": frozenset(milvus_keys),
        "qdrant": frozenset(qdrant_keys),
    }


BUILTIN_TYPES = builtin_types()


def create_knowledge_store(
    config_type: str,
    embeddings: Any,
    settings: Any = None,
) -> Any:
    """Instantiate a Mantle knowledge store and normalize it to the current API.

    ``config_type`` is a builtin short name (``faiss``, ``qdrant``, ``milvus``)
    or a ``module.path.ClassName`` import path for a custom subclass.

    ``embeddings`` is the runtime embedding client. Ported builtins receive
    that client unchanged. Custom stores depend on its published narrow
    ``Embeddings`` protocol.

    When ``settings`` is provided, ``connect`` is called after preparation so a
    YAML ``knowledge_stores[]`` entry can load and run in one step.
    """
    structlogger.debug(
        "rasa.api.knowledge.create_knowledge_store", config_type=config_type
    )
    base = _version_base()
    store_cls = resolve_knowledge_store_class(config_type)
    prepared = prepare_instance(
        store_cls(embeddings=embeddings),
        "knowledge",
    )
    if not isinstance(prepared, base.KnowledgeStore):
        raise TypeError(
            f"Prepared knowledge store must implement KnowledgeStore, "
            f"got {type(prepared)!r}."
        )
    if settings is not None:
        prepared.connect(settings)
    return prepared


def resolve_knowledge_store_class(config_type: str) -> type:
    """Resolve a builtin name or import path to a knowledge store class."""
    return resolve_integration_class(
        config_type,
        kind="knowledge store",
        load_builtins=lambda: BUILTIN_TYPES,
        validate=_validate_knowledge_store_class,
        errors=_RESOLVE_ERRORS,
    )


def _validate_knowledge_store_class(store_cls: type, config_type: str) -> None:
    """Validate the published contract before customer construction."""
    require_published_version(
        store_cls,
        "knowledge",
        message=f"{config_type} must be a subclass of KnowledgeStore.",
        error_type=TypeError,
    )
