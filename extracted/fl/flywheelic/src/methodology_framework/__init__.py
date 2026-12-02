"""methodology-framework — portable process tooling for agent-driven delivery."""

from __future__ import annotations

import importlib
from importlib.metadata import PackageNotFoundError, version
from types import ModuleType
from typing import TYPE_CHECKING

try:
    __version__ = version("FlywheelIC")
except PackageNotFoundError:
    __version__ = "0+unknown"

if TYPE_CHECKING:
    from methodology_framework import (
        bootstrap_jira,
        build_playbook,
        register_playbook_with_devin,
        sync_stories_to_jira,
    )

__all__ = [
    "__version__",
    "bootstrap_jira",
    "build_playbook",
    "register_playbook_with_devin",
    "sync_stories_to_jira",
]

# Loaded on first access so `python -m methodology_framework.<module>` imports only
# that module's own dependency chain (REQ-METH-4.13.5).
_LAZY_SUBMODULES = frozenset(__all__) - {"__version__"}


if not TYPE_CHECKING:
    # Hidden from type checkers so unknown attributes stay static errors.
    def __getattr__(name: str) -> ModuleType:
        if name in _LAZY_SUBMODULES:
            module = importlib.import_module(f"{__name__}.{name}")
            globals()[name] = module
            return module
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> list[str]:
    return sorted(set(globals()) | _LAZY_SUBMODULES)
