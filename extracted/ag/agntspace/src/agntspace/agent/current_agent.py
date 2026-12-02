"""Which agent is acting right now — a ContextVar, read by tools that must
know their caller (bots B2, 2026-09-03).

Until B2 no tool needed to know WHICH agent invoked it: the contract, the
trust engine and the confirmation gate all key off the ACTION. The browser's
per-site agent allowlist (``_meta/browser-computer/config/sessions.yaml``)
is the first capability that keys off the AGENT — "the career coach may use
the LinkedIn session; the bookkeeper may not" — so the calling agent's key
has to reach the tool handler.

Set at the two places a specialist becomes the actor: the bound-thread
branch of ``Agent.chat_stream`` (A1 bot threads) and
``Orchestrator._dispatch_with_tools`` (delegation). Everything else runs as
the main agent, which is what the default resolves to. The var is scoped
with a token so nested dispatches restore their parent on exit.
"""

from __future__ import annotations

import contextlib
from collections.abc import Iterator
from contextvars import ContextVar

__all__ = ["MAIN_AGENT_KEY", "agent_scope", "current_agent_key"]

MAIN_AGENT_KEY = "main"

_current_agent_key: ContextVar[str] = ContextVar("agntspace_current_agent_key", default="")


def current_agent_key() -> str:
    """The acting agent's key; ``"main"`` when no specialist is in scope."""
    return _current_agent_key.get() or MAIN_AGENT_KEY


@contextlib.contextmanager
def agent_scope(agent_key: str | None) -> Iterator[None]:
    """Run the body as ``agent_key``. An empty/None key is the main agent."""
    token = _current_agent_key.set((agent_key or "").strip())
    try:
        yield
    finally:
        _current_agent_key.reset(token)
