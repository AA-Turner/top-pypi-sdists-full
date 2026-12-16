"""Live capability registrations supplied by complete Session hosts.

`CapabilityRegistrationRegistry` maps serializable binding references from
Agent Configuration to the live primitive that can satisfy them. It admits only
callable-backed and callback-backed capability registrations; source ports,
completion providers, journals, clients, and Workflow objects belong to their
own host interfaces.
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from .models import CapabilityBindingReference


@dataclass(frozen=True, slots=True)
class CallableRegistration:
    """A binding reference implemented by a host callable or registered activity."""

    reference: CapabilityBindingReference
    callable: Callable[..., object]


@dataclass(frozen=True, slots=True)
class CallbackRegistration:
    """A binding reference implemented by the host callback adapter."""

    reference: CapabilityBindingReference


type CapabilityRegistration = CallableRegistration | CallbackRegistration


class CapabilityRegistrationRegistry:
    """Host-neutral lookup table for live capability registrations."""

    def __init__(
        self,
        registrations: Iterable[CapabilityRegistration] | None = None,
    ) -> None:
        self._registrations: dict[str, CapabilityRegistration] = {}
        for registration in registrations or ():
            self._add(registration)

    @classmethod
    def from_registrations(
        cls,
        registrations: Iterable[CapabilityRegistration],
    ) -> "CapabilityRegistrationRegistry":
        return cls(registrations)

    def resolve(self, reference: CapabilityBindingReference) -> CapabilityRegistration | None:
        return self._registrations.get(reference.id)

    def resolve_all(
        self, references: Iterable[CapabilityBindingReference]
    ) -> dict[str, CapabilityRegistration | None]:
        """Resolve the routes of one materialization together, by binding id.

        A host whose binding ids changed between builds overrides this to bind a saved id from
        what the other saved ids claim; by default each reference resolves on its own.
        """

        return {reference.id: self.resolve(reference) for reference in references}

    def items(self) -> tuple[tuple[CapabilityBindingReference, CapabilityRegistration], ...]:
        return tuple(
            (registration.reference, registration) for registration in self._registrations.values()
        )

    def _add(self, registration: CapabilityRegistration) -> None:
        binding_id = registration.reference.id
        if binding_id in self._registrations:
            raise ValueError(f"duplicate capability registration {binding_id!r}")
        self._registrations[binding_id] = registration


__all__ = [
    "CallableRegistration",
    "CallbackRegistration",
    "CapabilityRegistration",
    "CapabilityRegistrationRegistry",
]
