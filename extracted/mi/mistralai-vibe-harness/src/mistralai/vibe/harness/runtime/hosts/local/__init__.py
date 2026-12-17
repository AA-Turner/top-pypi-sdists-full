"""Direct-process Action execution, persistence, tools, events, and determinism."""

from typing import TYPE_CHECKING

from ..._lazy_exports import lazy_exports as _lazy_exports

if TYPE_CHECKING:
    from .action_executor import DirectActionExecutor
    from .active_turn import InMemoryActiveTurnCommandSource
    from .callbacks import InMemoryCapabilityCallbackPort
    from .determinism import LocalDeterminismSource
    from .events import InMemorySessionEventPublisher
    from .journal import InMemorySessionJournal, JsonFileSessionJournal
    from .processes import (
        DEFAULT_LOCAL_PROCESS_SERVER_POLICY,
        LOCAL_PROCESS_WAIT_SLICE_MS,
        LocalBackgroundProcessTransport,
        LocalProcessServerPolicy,
    )
    from .session import LocalSessionHost
    from .tools import LocalWorkspaceTools

_EXPORTS: dict[str, tuple[str, ...]] = {
    ".action_executor": ("DirectActionExecutor",),
    ".active_turn": ("InMemoryActiveTurnCommandSource",),
    ".callbacks": ("InMemoryCapabilityCallbackPort",),
    ".determinism": ("LocalDeterminismSource",),
    ".events": ("InMemorySessionEventPublisher",),
    ".journal": ("InMemorySessionJournal", "JsonFileSessionJournal"),
    ".processes": (
        "DEFAULT_LOCAL_PROCESS_SERVER_POLICY",
        "LOCAL_PROCESS_WAIT_SLICE_MS",
        "LocalBackgroundProcessTransport",
        "LocalProcessServerPolicy",
    ),
    ".session": ("LocalSessionHost",),
    ".tools": ("LocalWorkspaceTools",),
}

__all__ = [
    "DirectActionExecutor",
    "InMemoryCapabilityCallbackPort",
    "InMemoryActiveTurnCommandSource",
    "InMemorySessionEventPublisher",
    "InMemorySessionJournal",
    "JsonFileSessionJournal",
    "LocalDeterminismSource",
    "DEFAULT_LOCAL_PROCESS_SERVER_POLICY",
    "LOCAL_PROCESS_WAIT_SLICE_MS",
    "LocalBackgroundProcessTransport",
    "LocalProcessServerPolicy",
    "LocalSessionHost",
    "LocalWorkspaceTools",
]

# A module `__getattr__` makes type checkers accept any imported name, so they do not see it.
if not TYPE_CHECKING:
    __getattr__, __dir__ = _lazy_exports(__name__, _EXPORTS, globals())
    del TYPE_CHECKING, _lazy_exports
