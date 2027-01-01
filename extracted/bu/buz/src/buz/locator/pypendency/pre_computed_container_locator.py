from logging import Logger, getLogger
from threading import Lock
from typing import Generic, Optional, Type, TypeVar, cast

from pypendency.container import AbstractContainer
from pypendency.exceptions import ServiceNotFoundInContainer

from buz import Handler
from buz import Message
from buz.locator import HandlerFqnNotFoundException, Locator, MessageFqnNotFoundException
from buz.locator.pypendency.container_locator import ContainerLocator
from buz.locator.pypendency.container_locator_resolution_configuration import ContainerLocatorResolutionConfiguration
from buz.locator.pypendency.handler_index import HandlerIndex, HandlerIndexEntry
from buz.locator.pypendency.handler_not_found_exception import HandlerNotFoundException
from buz.locator.pypendency.locator_log_event import LocatorLogEvent

K = TypeVar("K", bound=Message)
V = TypeVar("V", bound=Handler)
MessageFqn = str


class PreComputedContainerLocator(Locator, Generic[K, V]):
    """`ContainerLocator` that uses a precomputed `HandlerIndex` to instantiate only the handlers serving a lookup.

    It takes the same arguments as `ContainerLocator` plus the index, so both can be swapped behind a flag. Every
    registration is mirrored into a plain `ContainerLocator`, which serves every lookup once the index is found to be
    stale (see `__enable_fallback`). A lookup for a fqn that no registered handler has is not a stale index: it costs
    one full resolution to confirm, and the index stays in use.
    """

    def __init__(
        self,
        container: AbstractContainer,
        check_mode: str = ContainerLocator.CHECK_MODE_REGISTER_TIME,
        container_locator_resolution_configuration: Optional[ContainerLocatorResolutionConfiguration] = None,
        *,
        handler_index: HandlerIndex,
        resolve_all_on_index_miss: bool = False,
    ) -> None:
        self.__container = container
        self.__check_mode = check_mode
        self.__allow_partial_resolve = None
        self.__logger: Optional[Logger] = None
        if container_locator_resolution_configuration is not None:
            self.__allow_partial_resolve = container_locator_resolution_configuration.allow_partial_resolve
            self.__logger = container_locator_resolution_configuration.logger
        self.__handler_index = handler_index
        self.__resolve_all_on_index_miss = resolve_all_on_index_miss
        self.__fallback_locator: ContainerLocator[K, V] = ContainerLocator(
            container, check_mode, container_locator_resolution_configuration
        )
        self.__fallback_enabled = False
        self.__mapping: dict[MessageFqn, list[V]] = {}
        self.__handler_ids: set[str] = set()
        self.__lock = Lock()
        self.__index_built = False
        self.__entries: dict[str, HandlerIndexEntry] = {}
        self.__ids_by_message_fqn: dict[MessageFqn, list[str]] = {}
        self.__id_by_handler_fqn: dict[str, str] = {}

    def register(self, handler_id: str) -> None:
        with self.__lock:
            self.__fallback_locator.register(handler_id)
            if handler_id in self.__handler_ids:
                return
            self.__handler_ids.add(handler_id)
            self.__evict_resolved_group(handler_id)

    def unregister(self, handler_id: str) -> None:
        with self.__lock:
            self.__fallback_locator.unregister(handler_id)
            self.__handler_ids.remove(handler_id)
            self.__evict_resolved_group(handler_id)

    def __evict_resolved_group(self, handler_id: str) -> None:
        self.__index_built = False
        entry = self.__handler_index.get(handler_id)
        if entry is None:
            self.__mapping = {}
            return
        self.__mapping.pop(entry.message_fqn, None)

    def get(self, message: K) -> list[V]:
        return self.get_by_fqn(message.fqn())

    def get_by_fqn(self, message_fqn: str) -> list[V]:
        if self.__fallback_enabled is True:
            return self.__fallback_locator.get_by_fqn(message_fqn)
        handlers = self.__mapping.get(message_fqn)
        if handlers is not None:
            return handlers
        with self.__lock:
            return self.__locked_get_by_fqn(message_fqn)

    def get_handler_by_fqn(self, handler_fqn: str) -> V:
        if self.__fallback_enabled is True:
            return self.__fallback_locator.get_handler_by_fqn(handler_fqn)
        with self.__lock:
            return self.__locked_get_handler_by_fqn(handler_fqn)

    def get_registered_handler_ids(self) -> set[str]:
        with self.__lock:
            return set(self.__handler_ids)

    def get_message_klass_by_fqn(self, message_fqn: str) -> Type[K]:
        handlers = self.get_by_fqn(message_fqn)
        try:
            handler = handlers[0]
            return cast(Type[K], handler.handles())
        except (IndexError, TypeError, HandlerFqnNotFoundException):
            raise MessageFqnNotFoundException(message_fqn)

    def __locked_get_by_fqn(self, message_fqn: str) -> list[V]:
        if self.__fallback_enabled is True:
            return self.__fallback_locator.get_by_fqn(message_fqn)
        handlers = self.__mapping.get(message_fqn)
        if handlers is not None:
            return handlers

        self.__ensure_index_built()
        handler_ids = self.__ids_by_message_fqn.get(message_fqn)
        if handler_ids is None:
            if self.__resolve_all_on_index_miss is True:
                return self.__get_by_fqn_resolving_all(message_fqn)
            return []

        handlers = []
        for handler_id in handler_ids:
            handler = self.__resolve_handler(handler_id)
            if handler is None:
                continue
            entry = self.__entries[handler_id]
            if handler.handles().fqn() != message_fqn or handler.fqn() != entry.handler_fqn:
                self.__enable_fallback(
                    f"handler index entry for {handler_id} does not match the handler class "
                    f"(index: {entry}, class: handler_fqn={handler.fqn()}, message_fqn={handler.handles().fqn()})"
                )
                return self.__fallback_locator.get_by_fqn(message_fqn)
            handlers.append(handler)
        self.__mapping[message_fqn] = handlers
        return handlers

    def __locked_get_handler_by_fqn(self, handler_fqn: str) -> V:
        if self.__fallback_enabled is True:
            return self.__fallback_locator.get_handler_by_fqn(handler_fqn)

        self.__ensure_index_built()
        handler_id = self.__id_by_handler_fqn.get(handler_fqn)
        if handler_id is None:
            return self.__get_handler_by_fqn_resolving_all(handler_fqn)

        handlers = self.__locked_get_by_fqn(self.__entries[handler_id].message_fqn)
        if self.__fallback_enabled is True:
            return self.__fallback_locator.get_handler_by_fqn(handler_fqn)
        for handler in handlers:
            if handler_fqn == handler.fqn():
                return handler
        raise HandlerFqnNotFoundException(handler_fqn)

    def __get_by_fqn_resolving_all(self, message_fqn: str) -> list[V]:
        handlers = self.__fallback_locator.get_by_fqn(message_fqn)
        if len(handlers) == 0:
            self.__get_logger().warning(
                f"No registered handler serves message fqn {message_fqn}: every registered handler was resolved to "
                "confirm it, the handler index stays in use",
                extra=LocatorLogEvent.NO_HANDLER_FOUND.as_log_extra(),
            )
            return handlers
        self.__enable_fallback(f"no handler indexed for message fqn {message_fqn}, but a registered handler serves it")
        return handlers

    def __get_handler_by_fqn_resolving_all(self, handler_fqn: str) -> V:
        try:
            handler = self.__fallback_locator.get_handler_by_fqn(handler_fqn)
        except HandlerFqnNotFoundException:
            self.__get_logger().warning(
                f"No registered handler has handler fqn {handler_fqn}: every registered handler was resolved to "
                "confirm it, the handler index stays in use",
                extra=LocatorLogEvent.NO_HANDLER_FOUND.as_log_extra(),
            )
            raise
        self.__enable_fallback(
            f"handler fqn {handler_fqn} is missing from the handler index, but a registered handler has it"
        )
        return handler

    def __ensure_index_built(self) -> None:
        if self.__index_built is True:
            return
        entries: dict[str, HandlerIndexEntry] = {}
        unindexed_handler_ids: list[str] = []
        for handler_id in self.__handler_ids:
            entry = self.__handler_index.get(handler_id)
            if entry is None:
                unindexed_handler_ids.append(handler_id)
                continue
            entries[handler_id] = entry

        if len(unindexed_handler_ids) > 0:
            unindexed_handler_ids.sort()
            self.__get_logger().warning(
                f"Resolving {len(unindexed_handler_ids)} registered handlers missing from the handler index: "
                f"{unindexed_handler_ids}",
                extra=LocatorLogEvent.HANDLER_INDEX_INCOMPLETE.as_log_extra(),
            )
            for handler_id in unindexed_handler_ids:
                handler = self.__resolve_handler(handler_id)
                if handler is None:
                    continue
                entries[handler_id] = HandlerIndexEntry(handler_fqn=handler.fqn(), message_fqn=handler.handles().fqn())

        self.__entries = entries
        self.__ids_by_message_fqn = {}
        self.__id_by_handler_fqn = {}
        for handler_id, entry in entries.items():
            self.__ids_by_message_fqn.setdefault(entry.message_fqn, []).append(handler_id)
            self.__id_by_handler_fqn[entry.handler_fqn] = handler_id
        self.__index_built = True

    def __resolve_handler(self, handler_id: str) -> Optional[V]:
        if self.__check_mode == ContainerLocator.CHECK_MODE_GET_TIME and not self.__container.has(handler_id):
            raise HandlerNotFoundException(handler_id)
        try:
            return cast(V, self.__container.get(handler_id))
        except ServiceNotFoundInContainer as e:
            if self.__allow_partial_resolve is False:
                raise e
            if self.__logger is not None:
                self.__logger.error(
                    f"Error while resolving handler {handler_id}: {e}",
                    extra=LocatorLogEvent.HANDLER_RESOLUTION_FAILED.as_log_extra(),
                )
            return None

    def __enable_fallback(self, reason: str) -> None:
        self.__get_logger().error(
            f"Disabling the handler index for this locator, falling back to full resolution: {reason}",
            extra=LocatorLogEvent.HANDLER_INDEX_FALLBACK.as_log_extra(),
        )
        self.__fallback_enabled = True
        self.__mapping = {}
        self.__entries = {}
        self.__ids_by_message_fqn = {}
        self.__id_by_handler_fqn = {}

    def __get_logger(self) -> Logger:
        if self.__logger is not None:
            return self.__logger
        return getLogger(__name__)
