"""What a host gives one Hook call to show the user: its progress cards and its notices.

The host opens the call's scope (``hook_call_outputs``), so a Hook holds no transport. ``experimental.progress`` and
``experimental.notice`` read it.
"""

import contextlib
import contextvars
from collections.abc import AsyncIterator
from typing import Literal, Protocol

from mistralai.vibe.harness.app_server.session import NoticeLevel
from mistralai.vibe_agents.sdk.authoring.contracts import CallbackSession

type ProgressOutcome = Literal["success", "failure", "cancelled"]


class ProgressCard(Protocol):
    """One progress card a host shows for a hook: opened once, changed at each step, completed once."""

    async def open(self, content: str, *, code: str | None = None) -> None: ...

    async def step(self, content: str, *, code: str | None = None) -> None: ...

    async def complete(self, status: ProgressOutcome) -> None: ...


class ProgressCards(Protocol):
    """Make the card ``key`` names for a Session: the same key gives the same card, so a retried hook call
    shows the card it showed before."""

    def __call__(self, *, session: CallbackSession, key: str, title: str) -> ProgressCard: ...


class NoticePoster(Protocol):
    """Post the notice ``key`` names to a Session: the same key gives the same notice, so a retried hook call posts
    the notice it posted before."""

    async def __call__(self, *, session: CallbackSession, key: str, level: NoticeLevel, message: str) -> None: ...


class _HookCallScope:
    """The outputs of one Hook call. A task the Hook starts copies the scope, so ending the call closes it: the cards
    still open complete as cancelled, and that task shows nothing more. No work outlives the call that made it."""

    def __init__(self, cards: ProgressCards, notices: NoticePoster) -> None:
        self.cards = cards
        self.notices = notices
        self.unfinished: list[ProgressCard] = []
        self.open = True


# Set by the host around a Hook call, as the context sender is.
_hook_call_scope: contextvars.ContextVar[_HookCallScope | None] = contextvars.ContextVar(
    "_hook_call_scope", default=None
)


def running_hook_call() -> _HookCallScope | None:
    """The scope of the Hook call running now, while that call runs; None outside one, or once it ended."""
    scope = _hook_call_scope.get()
    return scope if scope is not None and scope.open else None


@contextlib.asynccontextmanager
async def hook_call_outputs(*, cards: ProgressCards, notices: NoticePoster) -> AsyncIterator[None]:
    """Let the Hooks called in this block show progress cards made by ``cards`` and notices posted by ``notices``,
    until the block ends."""

    scope = _HookCallScope(cards, notices)
    token = _hook_call_scope.set(scope)
    try:
        yield
    finally:
        scope.open = False
        _hook_call_scope.reset(token)
        # A card a task opened and did not complete during the call would stay open for good.
        # A copy: a card whose completion was in flight leaves the list while this loop awaits.
        for card in list(scope.unfinished):
            await card.complete("cancelled")


__all__ = [
    "NoticePoster",
    "ProgressCard",
    "ProgressCards",
    "ProgressOutcome",
    "hook_call_outputs",
    "running_hook_call",
]
