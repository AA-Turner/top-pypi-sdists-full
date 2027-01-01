"""Generated models, re-exported lazily per submodule.

The eager ``from .x import *`` re-exports made every module that needs one
generated model (``healthcloud.clients.ams`` imports one) pay for all fifteen
submodules, including the OpenAPI-derived patient models. Names still resolve
through this package exactly as before; star-importing this package is no longer
supported -- import the submodule instead.
"""

from __future__ import annotations

from importlib import import_module
from typing import Any

_SUBMODULES = (
    "appointments",
    "ams",
    "analytics",
    "assistant",
    "auth",
    "common",
    "communications",
    "diagnostics",
    "fieldagent",
    "graph",
    "mcp",
    "patient",
    "person",
    "provider",
    "telehealth",
    "vitals",
)


def __getattr__(name: str) -> Any:
    """Resolve a generated model from the submodule that defines it."""
    for submodule in _SUBMODULES:
        module = import_module(f".{submodule}", __name__)
        if hasattr(module, name):
            value = getattr(module, name)
            globals()[name] = value
            return value
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
