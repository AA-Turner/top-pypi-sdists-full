"""Session rules: which session each event of an inbound reaches.

The control plane applies the rule before any agent code runs. A rule compiles to the generic
``session`` entry of the registration (``agents_client.api_models.InboundSessionRuleInput``), the
shape the controller's router and the shared routing module read.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from mistralai.vibe_agents.agents_client.api_models import NewSessionRuleInput, PerSessionRuleInput
from mistralai.vibe_agents.session_workflow.inbound import JmespathExpression
from mistralai.vibe_agents.session_workflow.session_inbounds import SessionScopedRuleInput


class Key(BaseModel):
    """A value of the event that names a session: a jmespath expression on the event.

    The control plane evaluates it on the provider's body, with ``event_type`` at its top level. Compose
    a key with jmespath functions, such as ``join(':', [event.channel, event.user])``. An event whose key
    is null reaches no session.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    expression: JmespathExpression
    """The jmespath expression."""


def key(expression: str) -> Key:
    """The session key that ``expression``, a jmespath expression on the event, evaluates to.

    ``channels.per(channels.key("repository.full_name"))`` gives one session per repository.

    Args:
        expression: A jmespath expression on the provider's body, with ``event_type`` at its top level.
    """
    return Key(expression=expression)


class PerSession(BaseModel):
    """One session per value of ``key``. Build it with ``channels.per(...)``."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    rule: Literal["per"] = "per"
    key: Key
    """The value that names the session."""
    create: bool = True
    """Whether an event whose value no session holds starts one, or is dropped."""

    def _to_input(self) -> PerSessionRuleInput:
        # The rule as the registration sends it.
        return PerSessionRuleInput(rule="per", key=self.key.expression, create=self.create)


class NewSession(BaseModel):
    """A new session for every event. Build it with ``channels.new_session()``."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    rule: Literal["new_session"] = "new_session"

    def _to_input(self) -> NewSessionRuleInput:
        # The rule as the registration sends it.
        return NewSessionRuleInput(rule="new_session")


class ThisSession(BaseModel):
    """The session that added the inbound. Build it with ``channels.this_session()``."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    # No default: a default id hashes only the fields not at their default, and the tag must stay in it.
    rule: Literal["session"]

    def _to_input(self) -> SessionScopedRuleInput:
        # The rule as the session sends it with the inbound.
        return SessionScopedRuleInput(rule="session")


SessionRule = Annotated[PerSession | NewSession | ThisSession, Field(discriminator="rule")]
"""Which session an inbound's events reach: ``channels.per(...)``, ``channels.new_session()`` or
``channels.this_session()``."""


def per(key: Key, *, create: bool = True) -> SessionRule:
    """One session per value of ``key``.

    The first event with a new value starts a session, and later events with the same value reach it.
    An event for a session that has ended starts a new one. With ``create=False``, an event reaches the
    session that already holds its value, and is dropped when none does.

    Args:
        key: The value that names the session, from ``channels.key(...)``.
        create: Whether an event whose value no session holds starts one.
    """
    if not isinstance(key, Key):
        raise TypeError(
            f"channels.per() takes a channels.key(...), not {type(key).__name__}: "
            f"write channels.per(channels.key({key!r}))"
        )
    return PerSession(key=key, create=create)


def new_session() -> SessionRule:
    """A new session for every event."""
    return NewSession()


def this_session() -> SessionRule:
    """The session that added the inbound: every event reaches it, and none starts a session.

    The rule of an inbound a session adds with ``ctx.session.channels.inbounds.add(...)``. ``Agent(channels=...)``
    refuses it: an agent's own inbounds start or continue sessions with ``channels.per(...)`` or
    ``channels.new_session()``.
    """
    return ThisSession(rule="session")


__all__ = ["Key", "SessionRule", "ThisSession", "key", "new_session", "per", "this_session"]
