from __future__ import annotations

from typing import Optional, Union

import structlog

import rasa.shared.utils.common
from rasa.api.locks._deprecation import (
    ATOMIC_DEFAULT_VERSION,
    DEPRECATED_SINCE_VERSION,
    mark_deprecation_reported,
)
from rasa.api.locks._ticket_lock import LOCK_LIFETIME as LOCK_LIFETIME
from rasa.api.locks._ticket_lock import LOCK_WAIT_TIME as LOCK_WAIT_TIME
from rasa.api.locks._ticket_lock import get_lock_lifetime as get_lock_lifetime
from rasa.api.locks.v1.atomic_redis import (
    AtomicRedisLockStore as V1AtomicRedisLockStore,
)
from rasa.api.locks.v1.atomic_redis import AtomicRedisLockStoreConfig
from rasa.api.locks.v1.base import BaseLockStore as V1BaseLockStore
from rasa.api.locks.v1.exceptions import LockError as LockError
from rasa.api.locks.v1.in_memory import InMemoryLockStore as V1InMemoryLockStore
from rasa.api.locks.v1.redis import (
    DEFAULT_REDIS_LOCK_STORE_KEY_PREFIX as DEFAULT_REDIS_LOCK_STORE_KEY_PREFIX,
)
from rasa.api.locks.v1.redis import (
    DEFAULT_SOCKET_TIMEOUT_IN_SECONDS as DEFAULT_SOCKET_TIMEOUT_IN_SECONDS,
)
from rasa.api.locks.v1.redis import RedisLockStore as V1RedisLockStore
from rasa.api.locks.v1.redis import RedisLockStoreConfig
from rasa.api.locks.v1.types import LockStoreSettings
from rasa.shared.exceptions import ConnectionException
from rasa.utils.endpoints import EndpointConfig

structlogger = structlog.getLogger(__name__)


class LockStore(V1BaseLockStore):
    """Compatibility base for existing ``rasa.core`` lock stores.

    Ticket ordering comes from the v1 ``BaseLockStore``, so this class keeps
    ``lock`` and ``issue_ticket`` for current CALM callers.
    """

    @staticmethod
    def create(obj: Union[LockStore, EndpointConfig, None]) -> LockStore:
        """Factory to create a lock store."""
        if isinstance(obj, LockStore):
            return obj

        try:
            return _create_from_endpoint_config(obj)
        except ConnectionError as error:
            raise ConnectionException("Cannot connect to lock store.") from error

    def connect(self, settings: LockStoreSettings) -> None:
        """CALM stores continue to configure themselves in their constructors."""


class RedisLockStore(V1RedisLockStore, LockStore):
    """Compatibility import for the v1 Redis lock store.

    Deprecated: :class:`AtomicRedisLockStore` replaces it.
    """

    def __init__(
        self,
        config: RedisLockStoreConfig = RedisLockStoreConfig(),
        endpoint_config: Optional[EndpointConfig] = None,
    ) -> None:
        """Create a Redis lock store from CALM Redis config.

        ``endpoint_config`` is what a ``type`` set to this class's import path
        passes. It replaces ``config`` when given.
        """
        super().__init__()
        if endpoint_config is not None:
            config = RedisLockStoreConfig.model_validate(endpoint_config.to_dict())
        self._configure(config)


class AtomicRedisLockStore(V1AtomicRedisLockStore, LockStore):
    """CALM constructor for the v1 atomic Redis lock store."""

    def __init__(
        self,
        config: RedisLockStoreConfig = AtomicRedisLockStoreConfig(),
        endpoint_config: Optional[EndpointConfig] = None,
    ) -> None:
        """Create an atomic Redis lock store from CALM Redis config.

        ``endpoint_config`` is what a ``type`` set to this class's import path
        passes. It replaces ``config`` when given.
        """
        super().__init__()
        if endpoint_config is not None:
            config = AtomicRedisLockStoreConfig.model_validate(
                endpoint_config.to_dict()
            )
        self._configure(config)


class InMemoryLockStore(V1InMemoryLockStore, LockStore):
    """Compatibility import for the v1 in-memory lock store."""


def _create_from_endpoint_config(
    endpoint_config: Optional[EndpointConfig] = None,
) -> LockStore:
    """Given an endpoint configuration, create a proper `LockStore` object."""
    if (
        endpoint_config is None
        or endpoint_config.type is None
        or endpoint_config.type == "in_memory"
    ):
        # this is the default type if no lock store type is set

        lock_store: LockStore = InMemoryLockStore()
    elif endpoint_config.type == "redis":
        config = RedisLockStoreConfig.model_validate(endpoint_config.to_dict())
        _warn_type_switches_to_atomic(
            "redis", RedisLockStore, "rasa.core.lock_store.RedisLockStore"
        )

        lock_store = RedisLockStore(config)
    elif endpoint_config.type == "atomic_redis":
        lock_store = AtomicRedisLockStore(
            AtomicRedisLockStoreConfig.model_validate(endpoint_config.to_dict())
        )
    elif endpoint_config.type == "concurrent_redis":
        from rasa.core.concurrent_lock_store import ConcurrentRedisLockStore

        _warn_type_switches_to_atomic(
            "concurrent_redis",
            ConcurrentRedisLockStore,
            "rasa.core.concurrent_lock_store.ConcurrentRedisLockStore",
        )
        lock_store = ConcurrentRedisLockStore(endpoint_config=endpoint_config)
    else:
        lock_store = _load_from_module_name_in_endpoint_config(endpoint_config)

    structlogger.debug(
        "lock_store._create_from_endpoint_config.lock_store_connected",
        event_info=f"Connected to lock store '{lock_store.__class__.__name__}'.",
    )

    return lock_store


def _load_from_module_name_in_endpoint_config(
    endpoint_config: EndpointConfig,
) -> LockStore:
    """Retrieve a `LockStore` based on its class name."""
    try:
        lock_store_class = rasa.shared.utils.common.class_from_module_path(
            endpoint_config.type
        )
        return lock_store_class(endpoint_config=endpoint_config)
    except (AttributeError, ImportError) as e:
        raise Exception(
            f"Could not find a class based on the module path "
            f"'{endpoint_config.type}'. Failed to create a `LockStore` "
            f"instance. Error: {e}"
        )


def _warn_type_switches_to_atomic(
    store_type: str, store_cls: type, store_path: str
) -> None:
    """Warn that ``type: <store_type>`` selects the atomic store from 3.24.0.

    This one message also reports the deprecation of ``store_cls``, so
    creating it does not warn a second time. It is logged once per process.
    """
    if not mark_deprecation_reported(store_cls):
        return
    store_name = store_path.rsplit(".", 1)[-1]
    structlogger.warning(
        "lock_store.type_switches_to_atomic_redis",
        event_info=(
            f"Lock store type '{store_type}' uses '{store_name}', which is "
            f"deprecated since Rasa {DEPRECATED_SINCE_VERSION}. From Rasa "
            f"{ATOMIC_DEFAULT_VERSION}, types 'redis' and 'concurrent_redis' use "
            f"'AtomicRedisLockStore'. That switch needs all instances of an agent "
            f"updated at once, because the stores use different Redis keys, and "
            f"Redis ACL users need its commands, including ASKING in cluster "
            f"mode. Set type 'atomic_redis' to switch now, or type "
            f"'{store_path}' to keep this store."
        ),
    )
