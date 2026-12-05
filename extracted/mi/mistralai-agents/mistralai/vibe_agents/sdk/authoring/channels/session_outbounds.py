"""``ctx.session.channels.outbounds``: the outbounds a session adds, lists, removes and replaces from its tools and
hooks.

As ``ctx.session.channels.inbounds``, the calls go through a sender the host sets around each tool or hook call
(``session_outbound_sender``): the worker sends them to its own session workflow. Outside such a call there is no
sender, and each call raises ``ChannelError`` with ``not_in_session``. No host sets one yet, so every call raises it for
now. Inbounds and outbounds have a sender each: no call changes both.
"""

from __future__ import annotations

import builtins
import contextlib
from collections.abc import Iterable, Iterator
from typing import Protocol

from pydantic import BaseModel, ConfigDict, PrivateAttr

from mistralai.vibe.harness.session_values import EXPERIMENTAL
from mistralai.vibe_agents.session_workflow.session_outbounds import ClassOutbound

from .errors import ChannelErrorCode, OutboundError
from .outbound import Outbound, check_outbound_list, outbound_worker_form
from .sender_scope import SenderScope


class SessionOutboundSender(Protocol):
    """Send the outbound calls of the session the tool or hook runs in to that session, on its host."""

    async def add_outbound(self, *, outbound: ClassOutbound) -> str:
        """Add ``outbound`` to the session and return its id, or raise ``ChannelError``."""
        ...

    async def list_outbounds(self) -> list[str]:
        """The ids of the session's outbounds, the agent's included."""
        ...

    async def remove_outbound(self, *, outbound_id: str) -> bool:
        """Remove one of the session's outbounds; False when it has none with that id. Raises ``ChannelError``."""
        ...

    async def set_outbounds(self, *, outbounds: list[ClassOutbound]) -> list[str]:
        """Replace the session's outbounds, the agent's included, and return their ids. Raises ``ChannelError``."""
        ...


_sender_scope: SenderScope[SessionOutboundSender] = SenderScope("_session_outbound_sender_scope")


@contextlib.contextmanager
def session_outbound_sender(sender: SessionOutboundSender, *, session_id: str) -> Iterator[None]:
    """Let the tool or hook called in this block change the outbounds of its session, ``session_id``, with ``sender``,
    until it ends. Any other session's ``channels.outbounds`` raises ``not_in_session`` in the block."""
    with _sender_scope.bind(sender, session_id):
        yield


def _sender(session_id: str) -> SessionOutboundSender:
    # Only the session the call runs in, as for inbounds.
    sender = _sender_scope.get(session_id)
    if sender is None:
        raise OutboundError(ChannelErrorCode.NOT_IN_SESSION)
    return sender


def _form(outbound: Outbound, call: str) -> ClassOutbound:
    if not isinstance(outbound, Outbound):
        raise TypeError(f"outbounds.{call}() takes a channels.Outbound, not {type(outbound).__name__}")
    return outbound_worker_form(outbound)


class SessionOutbounds(BaseModel):
    """The session's outbounds, the agent's included: ``ctx.session.channels.outbounds``. Experimental.

    Each gets every batch of the session's events until the session removes it or ends. A session holds at most 10.
    Works in a tool or a hook of a root session, while the call runs; elsewhere each call raises ``ChannelError`` with
    ``not_in_session``.

    The session keeps each outbound by its class's module and name, and its fields, as it keeps its own inbounds: a
    later release that moves or renames the class leaves the sessions that hold it unable to rebuild it. Give an
    outbound an ``id`` to keep its id across releases.
    """

    model_config = ConfigDict(frozen=True, json_schema_extra=EXPERIMENTAL)

    _session_id: str = PrivateAttr()

    async def add(self, outbound: Outbound) -> str:
        """Add ``outbound`` to the session, and return its id.

        Its class must be defined at module level in a module the agent's code imports. Adding an id the session has
        again, with the same class and fields, does nothing and returns the id, so a retried tool call is harmless.

        Args:
            outbound: The outbound.

        Returns:
            The outbound's id: ``id``, or its default, ``type``, ``#`` and a hash of its fields.

        Raises:
            ChannelError: ``too_many_outbounds`` when the session holds 10, ``id_conflict`` when it holds another
                outbound with this id, or another ``code`` with a message that says what to do.
        """
        sender = _sender(self._session_id)
        return await sender.add_outbound(outbound=_form(outbound, "add"))

    async def list(self) -> builtins.list[str]:
        """The ids of the session's outbounds, the agent's included, in the order the session holds them."""
        return await _sender(self._session_id).list_outbounds()

    async def remove(self, outbound_id: str) -> bool:
        """Remove one of the session's outbounds, one the agent declares included: it gets no more events. Its cards
        that are still open stay answerable until their callbacks close.

        Args:
            outbound_id: The outbound's id, as ``add`` or ``list`` gave it.

        Returns:
            False when the session has no outbound with that id.

        Raises:
            ChannelError: when the session cannot remove it.
        """
        return await _sender(self._session_id).remove_outbound(outbound_id=outbound_id)

    async def set(self, outbounds: Iterable[Outbound]) -> builtins.list[str]:
        """Replace the session's outbounds, the agent's included, with ``outbounds``: empty for none.

        To move a conversation, add or remove the inbound first, then set the outbounds: no call changes both.

        Args:
            outbounds: At most 10 outbounds, with distinct ids.

        Returns:
            Their ids, in order.

        Raises:
            ChannelError: ``too_many_outbounds`` beyond 10, ``id_conflict`` for two with one id, or another ``code``
                with a message that says what to do. The session's outbounds are then left as they were.
        """
        sender = _sender(self._session_id)
        given = tuple(outbounds)
        forms = [_form(outbound, "set") for outbound in given]
        check_outbound_list(given)
        return await sender.set_outbounds(outbounds=forms)


def session_outbounds(session_id: str) -> SessionOutbounds:
    """``ctx.session.channels.outbounds`` of the session ``session_id``."""
    outbounds = SessionOutbounds()
    outbounds._session_id = session_id
    return outbounds


__all__ = [
    "SessionOutboundSender",
    "SessionOutbounds",
    "session_outbound_sender",
    "session_outbounds",
]
