"""CALM compatibility wrapper for the v1 session timer store."""

from __future__ import annotations

from typing import Iterable, Optional, Union

import structlog

import rasa.shared.utils.common
from rasa.api.timers.v1._helpers import (
    filter_expired,
    normalize_cutoff_time,
    should_skip_delete,
)
from rasa.api.timers.v1.base import SessionTimerStore as V1SessionTimerStore
from rasa.api.timers.v1.types import SessionTimer as SessionTimer
from rasa.api.timers.v1.types import TimerCallback as TimerCallback
from rasa.api.timers.v1.types import TimerStoreSettings
from rasa.shared.exceptions import ConnectionException
from rasa.utils.endpoints import EndpointConfig

structlogger = structlog.getLogger(__name__)


class SessionTimerStore(V1SessionTimerStore):
    """Compatibility base for existing ``rasa.core`` timer stores."""

    @staticmethod
    def create(
        obj: Union[SessionTimerStore, EndpointConfig, None],
    ) -> SessionTimerStore:
        """Factory to create a timer store from an existing store or endpoint config."""
        if isinstance(obj, SessionTimerStore):
            return obj

        try:
            return _create_store_from_endpoint_config(obj)
        except ConnectionError as error:
            raise ConnectionException("Cannot connect to timer store.") from error

    def connect(self, settings: TimerStoreSettings) -> None:
        """CALM stores continue to configure themselves in their constructors."""

    @staticmethod
    def _check_time_for_expired(cutoff_time: Optional[float]) -> float:
        """Normalize cutoff_time for get_expired_timers."""
        return normalize_cutoff_time(cutoff_time)

    @staticmethod
    def _filter_expired(
        timers: Iterable[SessionTimer], check_time: float
    ) -> list[SessionTimer]:
        """Filter timers to only those that have expired."""
        return filter_expired(timers, check_time)

    @staticmethod
    def _should_skip_delete(
        timer: Optional[SessionTimer],
        only_if_scheduled_time: Optional[float],
    ) -> bool:
        """Return whether a delete should be skipped for atomic claim semantics."""
        return should_skip_delete(timer, only_if_scheduled_time)


def _create_store_from_endpoint_config(
    endpoint_config: Optional[EndpointConfig] = None,
) -> SessionTimerStore:
    """Given an endpoint configuration, create a proper `SessionTimerStore` object."""
    from rasa.core.timer_stores.in_memory_timer_store import InMemorySessionTimerStore
    from rasa.core.timer_stores.redis_timer_store import (
        RedisSessionTimerStore,
        RedisSessionTimerStoreConfig,
    )

    if (
        endpoint_config is None
        or endpoint_config.type is None
        or endpoint_config.type == "in_memory"
    ):
        timer_store: SessionTimerStore = InMemorySessionTimerStore()
    elif endpoint_config.type == "redis":
        config = RedisSessionTimerStoreConfig.model_validate(endpoint_config.to_dict())
        timer_store = RedisSessionTimerStore(config)
    else:
        timer_store = _load_from_module_name_in_endpoint_config(endpoint_config)

    structlogger.debug(
        "timer_store._create_from_endpoint_config.timer_store_connected",
        event_info=f"Connected to timer store '{timer_store.__class__.__name__}'.",
    )

    return timer_store


def _load_from_module_name_in_endpoint_config(
    endpoint_config: EndpointConfig,
) -> SessionTimerStore:
    """Retrieve a `SessionTimerStore` based on its class name."""
    try:
        timer_store_class = rasa.shared.utils.common.class_from_module_path(
            endpoint_config.type
        )
        return timer_store_class(endpoint_config=endpoint_config)
    except (AttributeError, ImportError) as e:
        raise Exception(
            f"Could not find a class based on the module path "
            f"'{endpoint_config.type}'. Failed to create a `SessionTimerStore` "
            f"instance. Error: {e}"
        ) from e
