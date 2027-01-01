from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, Optional, Type, TypeVar

from agent_server.harnesses.base import BaseHarness
from agent_server.types import harness as HarnessType

_Harness = TypeVar("_Harness", bound=BaseHarness)


@dataclass(frozen=True)
class HarnessRegister:
    """Static Harness declaration used as a class decorator."""

    harness_id: str
    implemented: bool = False
    version: Optional[str] = None
    install_command: Optional[str] = None

    def __post_init__(self) -> None:
        if not self.harness_id.strip():
            raise ValueError("harness_id must not be empty")

    def __call__(self, harness_type: Type[_Harness]) -> Type[_Harness]:
        if not issubclass(harness_type, BaseHarness):
            raise TypeError("Harness type must extend BaseHarness")
        if "harness_registration" in harness_type.__dict__:
            raise ValueError("Harness type is already declared")
        if harness_type.__dict__.get("_registered_id") is not None:
            raise ValueError("Harness type already has a registered ID")
        setattr(harness_type, "_registered_id", self.harness_id)
        setattr(harness_type, "harness_registration", self)
        return harness_type


@dataclass(frozen=True)
class RegisteredHarness:
    declaration: HarnessRegister
    harness_type: Type[BaseHarness]


class HarnessManager:
    """AgentServer-owned registry and factory for declared Harness types."""

    def __init__(self, harness_types: Iterable[Type[BaseHarness]]) -> None:
        self._entries: Dict[str, RegisteredHarness] = {}
        for harness_type in harness_types:
            declaration = harness_type.__dict__.get("harness_registration")
            if not isinstance(declaration, HarnessRegister):
                raise ValueError("Harness type has no HarnessRegister declaration")
            if declaration.harness_id in self._entries:
                raise ValueError("duplicate harness_id: %s" % declaration.harness_id)
            self._entries[declaration.harness_id] = RegisteredHarness(
                declaration=declaration,
                harness_type=harness_type,
            )

    def contains(self, harness_id: str) -> bool:
        return harness_id in self._entries

    def get(self, harness_id: str) -> RegisteredHarness:
        try:
            return self._entries[harness_id]
        except KeyError as exc:
            raise KeyError("unknown harness_id: %s" % harness_id) from exc

    def ids(self) -> list[str]:
        return sorted(self._entries)

    def is_implemented(self, harness_id: str) -> bool:
        entry = self._entries.get(harness_id)
        return entry is not None and entry.declaration.implemented

    def implemented_ids(self) -> list[str]:
        return [harness_id for harness_id in self.ids() if self.is_implemented(harness_id)]

    def create(
        self,
        harness_id: str,
        config: HarnessType.HarnessConfig,
        context: HarnessType.HarnessContext,
    ) -> BaseHarness:
        return self.get(harness_id).harness_type(config, context)
