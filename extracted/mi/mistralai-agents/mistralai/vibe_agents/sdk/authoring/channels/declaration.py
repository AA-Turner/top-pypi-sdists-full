"""``Channels``: the inbounds and outbounds an agent declares, or a session starts with, and what each sends."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any, Self

from pydantic import BaseModel, ConfigDict, InstanceOf, TypeAdapter, model_validator

from mistralai.vibe_agents.agents_client.api_models import ChannelsInput
from mistralai.vibe_agents.session_workflow.session_inbounds import (
    SESSION_START_INBOUNDS_MAX_BYTES,
    SESSION_START_INBOUNDS_MAX_KIB,
    ClassInbound,
)
from mistralai.vibe_agents.session_workflow.session_outbounds import ClassOutbound

from .errors import ChannelErrorCode, InboundError
from .inbound import Inbound, worker_form
from .outbound import Outbound, check_outbound_list, outbound_worker_form

_FORMS = TypeAdapter(list[ClassInbound])


class Channels(BaseModel):
    """Where events come from, inbounds, and where a session's events go, outbounds.

    Pass it as ``Agent(channels=...)``, with inbounds whose rule is ``channels.per(...)`` or
    ``channels.new_session()``. ``agents serve`` and ``agents deploy`` register the inbounds, and the platform then
    starts or continues a session for each event, as the agent's service account. An agent run in-process
    (``agent.run()``, ``agent.start_session()``) receives no event.

    Every session of the agent starts with its outbounds, at most 10 with distinct ids, which a session's tool can
    remove or replace with ``ctx.session.channels.outbounds``. For now ``Agent()`` checks the outbounds, then refuses
    them as ``unsupported``: this SDK does not send a session's events to them yet.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    # Kept as given: each inbound is already validated, and of its own subclass.
    inbounds: tuple[InstanceOf[Inbound[Any]], ...] = ()
    """The agent's inbounds, with distinct ids. An event that several of them match reaches each of them, in a
    session of its own rule."""

    # Kept as given, as the inbounds.
    outbounds: tuple[InstanceOf[Outbound], ...] = ()
    """The outbounds every session starts with, at most 10, with distinct ids. Each gets every batch of the session's
    events."""

    def __init__(self, *, inbounds: Iterable[Inbound[Any]] = (), outbounds: Iterable[Outbound] = ()) -> None:
        # Accepts any iterable in the public signature; pydantic stores each as its tuple field.
        super().__init__(inbounds=inbounds, outbounds=outbounds)

    @model_validator(mode="after")
    def _check_subscriptions(self) -> Self:
        # Call each subscription now, so a broken one fails where the inbounds are written. The rules and ids are
        # checked where the inbounds are used: Agent(channels=...) and a session's own inbounds take other rules.
        for inbound in self.inbounds:
            inbound._subscription()
        return self

    @model_validator(mode="after")
    def _check_outbounds(self) -> Self:
        # Where the outbounds are written. A Channels made with model_copy(update=...) skips this: Agent() checks it
        # again when it builds the worker forms (_to_session_outbound_forms).
        check_outbound_list(self.outbounds)
        return self

    def _for_agent(self, agent_name: str) -> Channels:
        # These channels as the agent named ``agent_name`` declares them: see ``Inbound._for_agent``. Themselves when
        # no inbound depends on the agent.
        inbounds = [inbound._for_agent(agent_name) for inbound in self.inbounds]
        if all(bound is inbound for bound, inbound in zip(inbounds, self.inbounds, strict=True)):
            return self
        return Channels(inbounds=inbounds, outbounds=self.outbounds)

    def _instructions(self) -> dict[str, str]:
        # The standing instructions of every inbound, by key: see ``Inbound._instructions``.
        instructions: dict[str, str] = {}
        for inbound in self.inbounds:
            instructions.update(inbound._instructions())
        return instructions

    def _to_input(self) -> ChannelsInput | None:
        # The declaration the registration sends, or None when there is no inbound. Compiled on each call, so a
        # copy made with model_copy(update=...) sends its own inbounds.
        if not self.inbounds:
            return None
        return ChannelsInput(inbounds=[inbound._to_input() for inbound in self.inbounds])

    def _to_session_forms(self) -> list[ClassInbound]:
        # The inbounds a session starts with, as the start request carries them: each a session's own inbound, of a
        # class in the registry, with ids distinct within the list.
        forms: list[ClassInbound] = []
        seen: set[str] = set()
        for inbound in self.inbounds:
            form = worker_form(inbound)
            inbound_id = inbound.inbound_id
            if inbound_id in seen:
                raise InboundError(
                    ChannelErrorCode.ID_CONFLICT,
                    f"Two of the session's inbounds have the id {inbound_id!r}: give each its own id=.",
                    inbound_id=inbound_id,
                )
            seen.add(inbound_id)
            forms.append(form)
        if len(_FORMS.dump_json(forms)) > SESSION_START_INBOUNDS_MAX_BYTES:
            raise InboundError(
                ChannelErrorCode.TOO_LARGE,
                f"The session's inbounds are over {SESSION_START_INBOUNDS_MAX_KIB} KiB of JSON together: "
                "start it with fewer, or add the others from a tool.",
            )
        return forms

    def _to_session_outbound_forms(self, *, frozen: bool = True) -> list[ClassOutbound]:
        # The outbounds as a session stores them: at most SESSION_OUTBOUNDS_MAX with distinct ids, each of a class in
        # the registry, whose fields build it again, each within its own size limit. No limit on them together: the
        # agent's outbounds reach a session by id, and set() takes as many. `frozen` as outbound_worker_form's.
        check_outbound_list(self.outbounds)
        return [outbound_worker_form(outbound, frozen=frozen) for outbound in self.outbounds]


__all__ = ["Channels"]
