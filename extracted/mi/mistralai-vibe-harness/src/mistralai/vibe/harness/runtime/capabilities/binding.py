"""Runtime-owned binding of live capability registrations.

`RuntimeCapabilityBinder` is the Host-agnostic seam between serializable
capability routes and live handlers:

- Hosts provide a `CapabilityRegistrationRegistry`.
- Hosts provide a callable adapter factory and, when needed, a callback port.
- Runtime owns the semantic branch from registration variant to handler.
"""

from collections.abc import Mapping
from datetime import timedelta
from functools import partial
from typing import Protocol

from ..errors import UnboundCapabilityRouteError
from .callables import (
    CallableBoundCapabilityHandler,
    CapabilityCallableAdapter,
)
from .callbacks import (
    CallbackBoundCapabilityHandler,
    CallbackToolDescriber,
    CapabilityCallbackPort,
    describe_callback_tool,
)
from .handlers import BoundCapabilityHandler, LiveCapabilityBindings
from .models import SessionMaterialization
from .registrations import (
    CallableRegistration,
    CallbackRegistration,
    CapabilityRegistrationRegistry,
)
from .unavailable import UnavailableCapabilityHandler

# How long an approval or a callback-bound tool call waits for its result
# before it fails, unless the Host sets another limit.
DEFAULT_CALLBACK_TIMEOUT = timedelta(minutes=5)


class CapabilityCallableAdapterFactory(Protocol):
    """Build the Host-specific callable adapter for one live registration."""

    def __call__(
        self,
        registration: CallableRegistration,
    ) -> CapabilityCallableAdapter: ...


class RuntimeCapabilityBinder:
    """Build revision-local live bindings from Host registrations and adapters."""

    @classmethod
    def empty(cls) -> "RuntimeCapabilityBinder":
        """Build an explicit binder for Sessions with no live Host registrations."""

        return cls(
            registry=CapabilityRegistrationRegistry(),
            callable_adapter_factory=_raise_unregistered_callable,
        )

    def __init__(
        self,
        *,
        registry: CapabilityRegistrationRegistry,
        callable_adapter_factory: CapabilityCallableAdapterFactory,
        callback_port: CapabilityCallbackPort | None = None,
        callback_timeout: timedelta = DEFAULT_CALLBACK_TIMEOUT,
    ) -> None:
        self._registry = registry
        self._callable_adapter_factory = callable_adapter_factory
        self._callback_port = callback_port
        self._callback_timeout = callback_timeout

    @property
    def callback_port(self) -> CapabilityCallbackPort | None:
        """The Host's callback port, for Runtime built-ins that wait on a callback."""

        return self._callback_port

    @property
    def callback_timeout(self) -> timedelta:
        return self._callback_timeout

    def build_live_bindings(
        self,
        materialization: SessionMaterialization,
        *,
        prepared_callable_adapters: Mapping[str, CapabilityCallableAdapter] | None = None,
        tolerate_unbound: bool = False,
        pending_action_ids: frozenset[str] = frozenset(),
    ) -> LiveCapabilityBindings:
        """Bind every materialized route to a live handler for this Host.

        A route with no registration raises `UnboundCapabilityRouteError`. With
        `tolerate_unbound`, it is bound to an `UnavailableCapabilityHandler` instead, and
        listed in the bindings' `unavailable`. `pending_action_ids`: the Actions the Session
        left pending when it was saved, which such a handler refuses at a pre-tool-call Hook.
        """

        describe_tool = partial(describe_callback_tool, [materialization])
        handlers: dict[str, BoundCapabilityHandler] = {
            binding_id: CallableBoundCapabilityHandler(adapter)
            for binding_id, adapter in (prepared_callable_adapters or {}).items()
        }
        unavailable: set[str] = set()
        resolved = self._registry.resolve_all(
            route.binding
            for route in materialization.routes.values()
            if route.binding.id not in handlers
        )
        for route in materialization.routes.values():
            binding_id = route.binding.id
            if binding_id in handlers:
                continue
            registration = resolved.get(binding_id)
            if registration is None:
                if not tolerate_unbound:
                    raise UnboundCapabilityRouteError(binding_id)
                handlers[binding_id] = UnavailableCapabilityHandler(
                    pending_action_ids=pending_action_ids
                )
                unavailable.add(binding_id)
                continue
            handlers[binding_id] = self._build_handler(registration, describe_tool=describe_tool)
        return LiveCapabilityBindings(handlers, unavailable=frozenset(unavailable))

    def retain_callback_turns(self, turn_ids: frozenset[str]) -> None:
        if self._callback_port is not None:
            self._callback_port.retain_turns(turn_ids)

    def _build_handler(
        self,
        registration: CallableRegistration | CallbackRegistration,
        *,
        describe_tool: CallbackToolDescriber,
    ) -> BoundCapabilityHandler:
        if isinstance(registration, CallableRegistration):
            return CallableBoundCapabilityHandler(self._callable_adapter_factory(registration))
        return self._build_callback_handler(registration.reference.id, describe_tool=describe_tool)

    def _build_callback_handler(
        self,
        binding_id: str,
        *,
        describe_tool: CallbackToolDescriber,
    ) -> CallbackBoundCapabilityHandler:
        callback_port = self._callback_port
        if callback_port is None:
            raise ValueError(f"callback capability {binding_id!r} requires a callback port")
        return CallbackBoundCapabilityHandler(
            callback_port,
            timeout=self._callback_timeout,
            describe_tool=describe_tool,
        )


__all__ = [
    "CapabilityCallableAdapterFactory",
    "RuntimeCapabilityBinder",
]


def _raise_unregistered_callable(
    registration: CallableRegistration,
) -> CapabilityCallableAdapter:
    raise ValueError(f"capability binding {registration.reference.id!r} has no live handler")
