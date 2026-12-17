"""Shared child relationship behavior and narrow Session control-plane procedures."""

from typing import TYPE_CHECKING

from .._lazy_exports import lazy_exports as _lazy_exports

if TYPE_CHECKING:
    from .control_plane import SessionControlPlane
    from .policy import SubagentPolicy

_EXPORTS: dict[str, tuple[str, ...]] = {
    ".control_plane": ("SessionControlPlane",),
    ".policy": ("SubagentPolicy",),
}

__all__ = [
    "SessionControlPlane",
    "SubagentPolicy",
]

# A module `__getattr__` makes type checkers accept any imported name, so they do not see it.
if not TYPE_CHECKING:
    __getattr__, __dir__ = _lazy_exports(__name__, _EXPORTS, globals())
    del TYPE_CHECKING, _lazy_exports
