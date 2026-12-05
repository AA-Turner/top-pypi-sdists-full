"""``ctx.session.channels.inbounds``: the inbounds a session adds, lists and removes from its tools and hooks.

The calls go through a sender the host sets around each tool or hook call (``session_inbound_sender``): the worker
sends them to its own session workflow, and the local runtime to the session's set in this process
(``transport.local_session_inbounds``). Outside such a call there is no sender, and each call raises ``ChannelError``
with ``not_in_session``.
"""

from __future__ import annotations

import builtins
import contextlib
from collections.abc import Iterator
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict, PrivateAttr

from mistralai.vibe.harness.session_values import EXPERIMENTAL
from mistralai.vibe_agents.session_workflow.session_inbounds import ClassInbound

from .errors import ChannelErrorCode, InboundError
from .inbound import Inbound, worker_form
from .sender_scope import SenderScope
from .session_outbounds import SessionOutbounds, session_outbounds


class SessionInboundSender(Protocol):
    """Send the inbound calls of the session the tool or hook runs in to that session, on its host."""

    async def add_inbound(self, *, inbound: ClassInbound) -> str:
        """Add ``inbound`` to the session and return its id, or raise ``ChannelError``."""
        ...

    async def list_inbounds(self) -> list[str]:
        """The ids of the session's inbounds, its origin first."""
        ...

    async def remove_inbound(self, *, inbound_id: str) -> bool:
        """Remove one of the session's inbounds; False when it has none with that id. Raises ``ChannelError``."""
        ...


_sender_scope: SenderScope[SessionInboundSender] = SenderScope("_session_inbound_sender_scope")


@contextlib.contextmanager
def session_inbound_sender(sender: SessionInboundSender, *, session_id: str) -> Iterator[None]:
    """Let the tool or hook called in this block change the inbounds of its session, ``session_id``, with ``sender``,
    until it ends. Any other session's ``channels.inbounds`` raises ``not_in_session`` in the block."""
    with _sender_scope.bind(sender, session_id):
        yield


def _sender(session_id: str) -> SessionInboundSender:
    # Only the session the call runs in: a tool cannot reach another session's inbounds by building its CallbackSession.
    sender = _sender_scope.get(session_id)
    if sender is None:
        raise InboundError(ChannelErrorCode.NOT_IN_SESSION)
    return sender


class SessionInbounds(BaseModel):
    """The session's own inbounds: ``ctx.session.channels.inbounds``. Experimental.

    Each takes the events of one inbound for this session, until the session removes it or ends. Works in a tool
    or a hook of a root session, while the call runs. The session keeps its inbounds when it continues as a new run,
    but not when its run fails: a failed session ends, and its inbounds with it.

    An agent run in-process holds them in its process, and refuses an inbound with the code a served one does for
    the checks the SDK makes; the control plane's checks, such as ``rate_limited``, apply only to a served one. No
    event reaches them: only the sessions of ``channels.testing.hub`` get their events, from ``hub.deliver``. The
    first ``add`` in a session the hub did not start warns ``ExperimentalWarning``. A session reopened from its journal
    (``agents.local_runtime(journal_factory=...)``) has none: they are not saved.

    Outside a tool or hook call, ``add``, ``list`` and ``remove`` raise ``ChannelError`` with ``not_in_session``.
    """

    model_config = ConfigDict(frozen=True, json_schema_extra=EXPERIMENTAL)

    _session_id: str = PrivateAttr()

    async def add(self, inbound: Inbound[Any]) -> str:
        """Add ``inbound`` to the session, and return its id once its events are routed to the session.

        The inbound's rule must be ``channels.this_session()``, and its class defined at module level in a module
        the agent's code imports. Adding an id the session has again, with the same class and fields, does
        nothing and returns the id, so a retried tool call is harmless. When the control plane cannot set up the
        inbound, ``add`` retries for a bounded time, up to about a minute, then raises ``ChannelError`` with
        ``unavailable``. When the session itself did not answer in time, the inbound may still be added after that:
        ``list`` says whether it was.

        The session keeps the inbound by its class's module and name, and its fields: a later release that moves or
        renames the class stops the inbound's events from reaching the sessions that added it. A default id hashes
        the fields that differ from their default, so a later release that changes a default, or adds a field to a
        nested model such as ``Webhook``, can change the inbound's id or its fields: adding it again then adds a
        second one, or raises ``ChannelError`` with ``id_conflict``. Give the inbound an ``id`` to keep its id
        across releases.

        Args:
            inbound: The inbound, with ``session=channels.this_session()``.

        Returns:
            The inbound's id: ``id``, or its default, ``type``, ``#`` and a hash of its fields.

        Raises:
            ChannelError: when the session cannot add it, with a ``code`` and a message that says what to do.
        """
        sender = _sender(self._session_id)
        if not isinstance(inbound, Inbound):
            raise TypeError(f"inbounds.add() takes a channels.Inbound, not {type(inbound).__name__}")
        form = worker_form(inbound)
        return await sender.add_inbound(inbound=form)

    async def list(self) -> builtins.list[str]:
        """The ids of the session's inbounds: its origin first, if any (the agent's inbound that started the
        session), then its own, in the order they were added."""
        return await _sender(self._session_id).list_inbounds()

    async def remove(self, inbound_id: str) -> bool:
        """Remove one of the session's inbounds, its origin included: its events no longer reach the session.

        Removing the origin lets the agent's own rule apply again: the next event for it starts a new session.

        Args:
            inbound_id: The inbound's id, as ``add`` or ``list`` gave it.

        Returns:
            False when the session has no inbound with that id.

        Raises:
            ChannelError: when the session cannot remove it.
        """
        return await _sender(self._session_id).remove_inbound(inbound_id=inbound_id)


class SessionChannels(BaseModel):
    """The session's channels: ``ctx.session.channels``. Experimental."""

    model_config = ConfigDict(frozen=True, json_schema_extra=EXPERIMENTAL)

    inbounds: SessionInbounds
    """The session's own inbounds."""
    outbounds: SessionOutbounds
    """The session's outbounds, the agent's included."""


def session_channels(session_id: str) -> SessionChannels:
    """``ctx.session.channels`` of the session ``session_id``."""
    inbounds = SessionInbounds()
    inbounds._session_id = session_id
    return SessionChannels(inbounds=inbounds, outbounds=session_outbounds(session_id))


__all__ = [
    "SessionChannels",
    "SessionInboundSender",
    "SessionInbounds",
    "session_channels",
    "session_inbound_sender",
]
