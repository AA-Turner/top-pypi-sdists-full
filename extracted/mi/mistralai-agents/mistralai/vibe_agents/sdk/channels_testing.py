"""Deliver mock events to an in-process agent's inbounds: ``channels.testing.hub(agent)``.

An in-process agent has no Triggers and no controller, so it never receives a real event. The hub stands in for
both. For each event, it picks the inbounds whose ``match`` selects it, and the session each one reaches, with the
shared routing module (``channel_routing``) that the controller's router imports. It keeps its own routing table and
dedup. Then it runs the inbound's real handler and sends the prompt to an in-process session, which starts a turn
or joins the running one, with the local delivery module (``channels_local``) that runs them as the worker does.

The hub's sessions can hold inbounds of their own (``ctx.session.channels.inbounds``,
``hub.agent.start_session(channels=...)``), which the local runtime keeps per session (``local_session_inbounds``).
An event one of them matches goes to the session that holds it, with no routing, after the agent's declared inbounds
got it. The hub's copy of the agent tells the hub of each session its ``start_session`` starts
(``_AgentBundle.on_local_session_started``): the hub then knows it, and marks its set ``routed``, so that the
runtime keeps it past the session's end, until the hub's block ends.

What it mirrors from a served agent:

- every inbound whose ``match`` selects an event gets it, each in the session of its own rule, one inbound after
  another, as the channels consumer delivers them;
- the routing table is the agent's, keyed by the session key alone, across its inbounds; a key whose session ended,
  such as one a test cancelled, is free again;
- a second delivery of an event to an inbound, the same ``(inbound_id, dedup_key)``, in the session that handled it,
  is a duplicate: each session keeps its own record of its last 1,000 events, as the worker does; when the inbound's
  handler failed on it, the second delivery fails too, as the worker fails it again with ``inbound_handler_failed``;
- a session started for an event whose handler dropped it ends at once, before the event's next inbound is routed,
  so that inbound and the key's next event find the key ended;
- the prompts an event's inbounds send to one session join one turn, since each is admitted before the turn ends;
- the handlers of a session share its ``ctx.state``, and ``ctx.starts_session`` is true for its first event only;
- a handler that raises, ``asyncio.CancelledError`` included, runs again, up to 3 attempts of 20 seconds each, with
  no wait between them; so does one whose prompt or state cannot be encoded as JSON (a lone surrogate);
- a refused event is not retried: a body not of the inbound's body type, two prompts, or a state value that is not a
  JSON type;
- a handler that leaves a ``ctx.state`` over the 64 KiB a session saves one value in, or sends a prompt over the 1 MiB
  a session takes in one message, drops its event. The hub does not check the 256 KiB a session saves in all, its
  hooks' values included: a served agent drops an event whose ``ctx.state`` would take the session over that limit,
  and the hub runs it;
- a session's own inbound gets an event in that session only, never starting one, and each session that holds an
  inbound of the same id gets it; once the session removed the inbound, or ended, the event reaches it no more;
- a session that removed its origin, the declared inbound that started it, no longer holds its key: the key's next
  event is routed as for a key no session holds.

A handler that raises, or an event whose body is not of the inbound's body type, counts as handled as on a served
agent: a session the event would have opened holds no key, the inbound's other events go on in the session it
reached, and the event's other inbounds still get it. Then ``deliver`` raises the handler's error, where a served
agent fails the delivery with ``inbound_handler_failed`` and logs it.
"""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any, Literal, Self
from uuid import UUID

from pydantic import JsonValue

from mistralai.vibe.harness.runtime.completion.models import CompletionRequest, CompletionStreamItem
from mistralai.vibe_agents import channel_routing
from mistralai.vibe_agents.agents_client.api_models import InboundInput
from mistralai.vibe_agents.channel_routing import InvalidRoutingKey
from mistralai.vibe_agents.sdk import channels_local
from mistralai.vibe_agents.sdk.app.worker.inbound_handlers import INBOUND_HANDLER_TIMEOUT
from mistralai.vibe_agents.sdk.app.worker.inbound_ledger import DropEvent, InboundLedger, after_handler
from mistralai.vibe_agents.sdk.authoring.channels.fixtures import WebhookEvent
from mistralai.vibe_agents.sdk.authoring.channels.handling import InboundOutcome
from mistralai.vibe_agents.sdk.authoring.channels.inbound import Inbound, rebuild
from mistralai.vibe_agents.sdk.authoring.errors import SdkError, SessionTerminatedError
from mistralai.vibe_agents.sdk.channels_local import LocalSession
from mistralai.vibe_agents.sdk.client.handles import Session, Turn, _LocalHost, _read_session
from mistralai.vibe_agents.sdk.client.records import TurnState
from mistralai.vibe_agents.sdk.transport.local_session_inbounds import LocalSessionInbounds
from mistralai.vibe_agents.session_workflow.inbound import InboundEventDelivery, inbound_event_key
from mistralai.vibe_agents.session_workflow.session_inbounds import StoredSessionInbound

if TYPE_CHECKING:
    from mistralai.vibe.harness.runtime.completion import CompletionProvider
    from mistralai.vibe_agents.sdk.authoring.agent import Agent

type DeliveryOutcome = Literal[
    "started", "continued", "dropped_no_session", "dropped_by_handler", "no_match", "duplicate", "inbound_removed"
]
"""What became of one event, for one inbound:

- ``started``: the handler sent a prompt, in a new session;
- ``continued``: the handler sent a prompt, in the session that holds the event's key, or that holds the inbound as
  its own;
- ``dropped_no_session``: the rule creates no session (``per(..., create=False)``) and no session holds the key;
- ``dropped_by_handler``: the handler returned without sending a prompt, or left a ``ctx.state`` too large to save,
  or sent a prompt too large for a session;
- ``no_match``: no inbound's webhook and ``match`` select the event, or its session key has no usable value;
- ``duplicate``: the session that holds the event's key, or holds the inbound as its own, already handled this
  inbound's event with this ``dedup_key``, within the session's last 1,000 events, as a served session;
- ``inbound_removed``: the event matches an inbound of a session's own that the session removed, or held when it
  ended: it reaches no session.
"""


@dataclass(frozen=True, slots=True, kw_only=True)
class Delivery:
    """What became of one event, for one inbound it reached. ``hub.deliver`` returns one per inbound."""

    outcome: DeliveryOutcome
    """``started``, ``continued``, ``dropped_no_session``, ``dropped_by_handler``, ``no_match``, ``duplicate`` or
    ``inbound_removed``."""
    inbound_id: str | None
    """The id of the inbound the event reached, or None when it matched no inbound."""
    session_id: str | None = None
    """The session the event reached. None when it reached none, and when the handler dropped the first event of a
    session: the session the router started for it ends at once, as a served agent's does. For
    ``inbound_removed``, the session that removed the inbound, or that ended while it held it."""
    key: str | None = None
    """The event's session key, for a ``per`` rule. None for a session's own inbound."""
    prompt: str | None = None
    """The prompt the handler sent, or None when it sent none."""
    context: str | None = None
    """The context the handler sent with the prompt, as the model reads it, or None."""
    merged: bool = False
    """Whether the prompt joined a running turn instead of starting one."""
    turn: Turn | None = None
    """The turn the prompt started or joined, or None when the handler sent no prompt. A turn that
    ``deliver(..., wait=False)`` holds ends only once the hub releases it: await its result after a later waiting
    delivery to its session, or after the ``async with`` block."""
    result: TurnState[Any] | None = None
    """The turn's record once it ended, with its tool calls. None with ``deliver(..., wait=False)``, and when the
    handler sent no prompt."""
    detail: str | None = None
    """Why the event reached no session, for ``no_match``, ``dropped_no_session`` and ``inbound_removed``; why the hub
    dropped it, for a ``dropped_by_handler`` whose handler left a ``ctx.state`` too large to save or sent a prompt too
    large for a session."""


class _HeldTurns:
    """Holds a turn before its next model call until the hub releases it, so that a later event joins it."""

    def __init__(self) -> None:
        self._gates: dict[str, asyncio.Event] = {}
        self._held: set[str] = set()
        self._capturing = False

    async def before_model_call(self, turn_id: str | None) -> None:
        if turn_id is None:
            return
        gate = self._gates.get(turn_id)
        if gate is None:
            if not self._capturing:
                return
            # A turn that a held send started: hold it before the hub knows its id.
            gate = self._gates[turn_id] = asyncio.Event()
        await gate.wait()

    def capture(self) -> None:
        """Hold the turns that start from now on, until ``hold`` names the one to keep."""
        self._capturing = True

    def hold(self, turn_id: str) -> None:
        """Keep ``turn_id`` held, and release every other turn that started while capturing."""
        self._capturing = False
        self._held.add(turn_id)
        self._gates.setdefault(turn_id, asyncio.Event())
        self._release_unheld()

    def abort(self) -> None:
        """Stop capturing, and release the turns that started while capturing: the held send failed."""
        self._capturing = False
        self._release_unheld()

    def release(self, turn_id: str) -> None:
        self._held.discard(turn_id)
        gate = self._gates.pop(turn_id, None)
        if gate is not None:
            gate.set()

    def release_all(self) -> None:
        self._capturing = False
        self._held.clear()
        for gate in self._gates.values():
            gate.set()
        self._gates.clear()

    def _release_unheld(self) -> None:
        # A released turn needs no gate: only the held ones keep theirs.
        for other in [other for other in self._gates if other not in self._held]:
            self._gates.pop(other).set()


class _HeldModel:
    """The agent's model, behind the hub's turn gate."""

    def __init__(self, inner: CompletionProvider, held: _HeldTurns) -> None:
        self._inner = inner
        self._held = held

    def __deepcopy__(self, memo: dict[int, object]) -> Self:
        # Every copy of the hub's agent shares the script and the gate.
        memo[id(self)] = self
        return self

    async def complete(self, request: CompletionRequest) -> AsyncIterator[CompletionStreamItem]:
        await self._held.before_model_call(request.turn_id)
        async for item in self._inner.complete(request):
            yield item


@dataclass(slots=True)
class _HubSession:
    local: LocalSession
    """The session, and the ``ctx.state`` its handlers share."""
    held_turn: Turn | None = None
    """The turn the session's last prompt started or joined, until deliver() waits for it: held before its next
    model call with a scripted model, running with any other."""
    ledger: InboundLedger = field(default_factory=InboundLedger)
    """The events the session's handlers got, kept by the worker's rules: per session, within a session workflow's
    window."""
    failures: dict[str, str] = field(default_factory=dict)
    """What the handler raised on each event the ledger counts as failed: a later delivery of one fails as the first
    did, and says so."""
    ended: bool = False

    @property
    def handle(self) -> Session:
        return self.local.handle

    @property
    def state(self) -> dict[str, JsonValue]:
        return self.local.state


class Hub:
    """Delivers mock events to an agent's inbounds, in-process. Get one with ``channels.testing.hub(agent)``,
    which starts and ends the hub's sessions."""

    def __init__(self) -> None:
        """Not for direct use: ``async with channels.testing.hub(agent) as hub`` gives a hub.

        Raises:
            TypeError: Always.
        """
        raise TypeError("Get a hub from channels.testing.hub(agent): async with channels.testing.hub(agent) as hub")

    @classmethod
    def _create(cls, agent: Agent, inbounds: Sequence[Inbound[Any]], held: _HeldTurns | None) -> Self:
        hub = object.__new__(cls)
        hub._setup(agent, inbounds, held)
        return hub

    def _setup(self, agent: Agent, inbounds: Sequence[Inbound[Any]], held: _HeldTurns | None) -> None:
        self._agent = agent
        self._inbounds = [(inbound, inbound._to_input()) for inbound in inbounds]
        # The gate of the agent's model, when the hub holds turns.
        self._held = held
        # The routing table: the session that holds each key, or None once that session ended.
        self._routes: dict[str, str | None] = {}
        self._sessions: dict[str, _HubSession] = {}
        self._lock = asyncio.Lock()
        self._closed = False
        # The sessions the event being delivered reached so far, and the turns a failed delivery released.
        self._reached: list[_HubSession] = []
        self._released: list[Turn] = []

    @property
    def agent(self) -> Agent:
        """The agent the hub's sessions run: a copy of the one given, with the same model. A session its
        ``start_session`` starts in the block is the hub's: it gets the events of its own inbounds."""
        return self._agent

    def session(self, session_id: str) -> Session:
        """The handle of a session the hub started.

        Args:
            session_id: A ``Delivery.session_id``.

        Raises:
            KeyError: The hub started no session with this id.
        """
        return self._hub_session(session_id).handle

    def _started(self, agent: Agent, handle: Session) -> bool:
        """Know a session that the hub's agent started, and deliver its events: ``on_local_session_started``.

        Only the hub's own agent's, not a copy's, such as ``hub.agent.override(...)``, whose model the hub does not
        hold, and none once the block ended: the runtime then keeps its inbounds no longer than it keeps a session's
        outside the hub. A start with the idempotency key of an earlier one keeps what the hub knows of the session.
        """
        if agent is not self._agent or self._closed:
            return False
        # Set before the session runs a turn: a tool that adds an inbound warns nothing, and the runtime keeps the
        # set past the session's end, until the block's end forgets it.
        _session_inbounds(handle).routed = True
        self._sessions.setdefault(handle.id, _HubSession(local=LocalSession(handle)))
        return True

    def inbounds(self, session_id: str) -> list[str]:
        """The ids of a hub session's inbounds, as its ``ctx.session.channels.inbounds.list()`` gives them: its origin
        first, if any (the agent's inbound that started the session), then its own, in the order they were added.

        Args:
            session_id: A ``Delivery.session_id``, or the id of a session from ``hub.agent.start_session``.

        Raises:
            SdkError: A call after the ``async with`` block ended.
            KeyError: The hub started no session with this id.
        """
        if self._closed:
            raise SdkError("hub.inbounds() runs inside the async with channels.testing.hub(agent) block")
        return _session_inbounds(self._hub_session(session_id).handle).ids()

    def _hub_session(self, session_id: str) -> _HubSession:
        hub_session = self._sessions.get(session_id)
        if hub_session is None:
            raise KeyError(f"The hub started no session {session_id!r}")
        return hub_session

    async def deliver(self, event: WebhookEvent, *, wait: bool = True) -> list[Delivery]:
        """Deliver one event to every inbound whose webhook and ``match`` select it, as a deployed agent does.

        The agent's inbounds get it first, one after another, in declaration order, as the channels consumer delivers
        them: each one is routed once the one before it was handled. On a served agent this order is best effort: an
        event delivered again can reach its inbound after later ones. Then each hub session's own inbounds get it, in
        the order the session added them. Returns one ``Delivery`` per inbound the event reached, in that order. An
        inbound that a session removed, or held when it ended, gets an ``inbound_removed`` delivery. An event that
        matches no inbound gets a single ``no_match`` delivery. A test of one inbound unpacks it:
        ``[opened] = await hub.deliver(event)``.

        Args:
            event: The event, from ``channels.fixtures`` or a provider's fixtures.
            wait: Wait for the turns the event's prompts started or joined to end, and set ``Delivery.result``. With a
                scripted model, the prompts that reach one session join one turn, as on a served agent, where each
                prompt is admitted before its turn ends. With ``wait=False``, the turn is held before its first model
                call, and the next event delivered to its session joins it, as an event that arrives while a turn
                runs does. The hub releases a held turn when a later delivery to its session waits, or when the
                ``async with`` block ends. It needs an agent with a scripted model, from ``agent.override(model=...)``.

        Raises:
            TypeError: ``event`` is not a ``channels.fixtures.WebhookEvent``.
            SdkError: ``wait=False`` with an agent whose model is not scripted, or a delivery after the
                ``async with`` block ended.
            pydantic.ValidationError: The event's body is not of an inbound's body type.
            ValueError: A handler sent an empty prompt, two prompts, or a context over the limit, or left a
                ctx.state value that is not a JSON type (not retried); a handler's prompt or state could not be
                encoded as JSON (a lone surrogate) on its last attempt; or the event names no webhook and matches
                inbounds on more than one.
            TimeoutError: A handler outlasted each of its attempts.
            RuntimeError: A handler raised ``asyncio.CancelledError`` itself on its last attempt.
            Exception: What a handler raised on its last attempt, or what sending its prompt raised, once every
                inbound the event reached got it; a note names the inbound, and the error of each later one. As on
                a served agent, which fails the delivery with ``inbound_handler_failed``, the event counts as
                handled for an inbound whose handler raised: delivering it again raises ``SdkError`` in a session the
                inbound already held, as a served agent fails it again, and is routed as for an ended key where the
                event would have opened one. An
                inbound whose prompt was not sent keeps nothing of the event. A turn the other inbounds started
                stays held until a later delivery to its session waits, or the block ends.
        """
        if not isinstance(event, WebhookEvent):
            raise TypeError(
                f"hub.deliver() takes a channels.fixtures.WebhookEvent, not {type(event).__name__}: "
                "build one with channels.fixtures.webhook(...) or a provider's fixtures"
            )
        if self._closed:
            raise SdkError("hub.deliver() runs inside the async with channels.testing.hub(agent) block")
        if not wait and self._held is None:
            raise SdkError(
                "hub.deliver(..., wait=False) holds the turn before its first model call, which needs a scripted "
                "model: channels.testing.hub(agent.override(model=agents.testing.ScriptedModel([...])))"
            )
        async with self._lock:
            reached, own = await self._matching(event)
            if not reached and not own:
                return [
                    Delivery(
                        outcome="no_match", inbound_id=None, detail="no inbound's webhook and match select the event"
                    )
                ]
            self._reached = []
            deliveries: list[Delivery] = []
            try:
                # Each inbound gets the event on its own, as the consumer delivers one message per inbound: what
                # fails for one leaves the others to get it.
                failures: list[_InboundFailed] = []
                for inbound, wire in reached:
                    try:
                        deliveries.append(await self._deliver_to(inbound, wire, event))
                    except _InboundFailed as failure:
                        failures.append(failure)
                    except Exception as error:
                        failures.append(_InboundFailed(wire.id, error, handled=False))
                for hub_session, stored, gone in own:
                    if gone is None and not _holds(hub_session, stored):
                        # A turn this event started earlier, with a model the hub does not hold, removed it since.
                        gone = "the session removed the inbound"
                    if gone is not None:
                        deliveries.append(
                            Delivery(
                                outcome="inbound_removed",
                                inbound_id=stored.entry.id,
                                session_id=hub_session.handle.id,
                                detail=gone,
                            )
                        )
                        continue
                    try:
                        deliveries.append(await self._deliver_own(hub_session, stored, event))
                    except _InboundFailed as failure:
                        failures.append(failure)
                    except Exception as error:
                        failures.append(_InboundFailed(stored.entry.id, error, handled=False))
                if failures:
                    raise _first_error(failures)
            except BaseException:
                if wait:
                    # The caller may catch the error and wait for an earlier turn: let the turns run, and the
                    # block's end waits for them.
                    self._release(self._reached)
                raise
            if wait:
                deliveries = await self._release_reached(deliveries)
            return deliveries

    def _release(self, hub_sessions: list[_HubSession]) -> None:
        for hub_session in hub_sessions:
            if hub_session.held_turn is None:
                continue
            turn, hub_session.held_turn = hub_session.held_turn, None
            if self._held is not None:
                self._held.release(turn.id)
            self._released.append(turn)

    async def _release_reached(self, deliveries: list[Delivery]) -> list[Delivery]:
        """Release the held turn of each session the event reached, wait for them, and set each delivery's result."""
        # Release them all before waiting: a turn whose wait raises leaves no other one held.
        turns: list[Turn] = []
        # An inbound_removed delivery reached no session: a turn an earlier event started stays held.
        reached = (delivery.session_id for delivery in deliveries if delivery.outcome != "inbound_removed")
        for session_id in dict.fromkeys(reached):
            hub_session = self._sessions.get(session_id) if session_id is not None else None
            if hub_session is None or hub_session.held_turn is None:
                continue
            turn, hub_session.held_turn = hub_session.held_turn, None
            if self._held is not None:
                self._held.release(turn.id)
            turns.append(turn)
        for index, turn in enumerate(turns):
            try:
                await turn.result()
            except asyncio.CancelledError:
                # The caller cancelled the wait, not the turn: the block's end waits for it too, and for the later ones.
                self._released.extend(turns[index:])
                raise
            except BaseException:
                # The block's end waits for the turns this one kept us from waiting for.
                self._released.extend(turns[index + 1 :])
                raise
        return [
            replace(delivery, result=await delivery.turn.result()) if delivery.turn is not None else delivery
            for delivery in deliveries
        ]

    async def _matching(
        self, event: WebhookEvent
    ) -> tuple[list[tuple[Inbound[Any], InboundInput]], list[tuple[_HubSession, StoredSessionInbound, str | None]]]:
        """The agent's inbounds the event reaches, and the inbounds of the hub's sessions' own it matches, each with
        why it no longer reaches its session, or None when it does."""
        reached = [(inbound, wire) for inbound, wire in self._inbounds if _fires(event, wire.webhook_id, wire.match)]
        matched: list[tuple[_HubSession, list[StoredSessionInbound], list[StoredSessionInbound]]] = []
        # A snapshot: a tool may add or remove an inbound, or the test start a session, while the event is delivered.
        for hub_session in list(self._sessions.values()):
            inbounds = _session_inbounds(hub_session.handle)
            live = [stored for stored in inbounds.own() if _fires(event, stored.entry.webhook_id, stored.entry.match)]
            removed = [
                stored for stored in inbounds.removed() if _fires(event, stored.entry.webhook_id, stored.entry.match)
            ]
            if live or removed:
                matched.append((hub_session, live, removed))
        if event.webhook_id is None:
            webhooks = sorted(
                {str(wire.webhook_id) for _, wire in reached}
                | {str(stored.entry.webhook_id) for _, live, removed in matched for stored in [*live, *removed]}
            )
            if len(webhooks) > 1:
                # A real event arrives on one webhook: which inbounds it reaches depends on that webhook.
                raise ValueError(
                    f"The event names no webhook, and it matches inbounds on {len(webhooks)} webhooks "
                    f"({', '.join(webhooks)}): give the fixture the webhook it arrives on, with webhook=..."
                )
        own: list[tuple[_HubSession, StoredSessionInbound, str | None]] = []
        for hub_session, live, removed in matched:
            if live and await self._ended(hub_session):
                # The control plane drops an ended session's inbounds.
                own.extend((hub_session, stored, "the session that held the inbound ended") for stored in live)
            else:
                own.extend((hub_session, stored, None) for stored in live)
            own.extend((hub_session, stored, "the session removed the inbound") for stored in removed)
        return reached, own

    def _state_of(self, key: str) -> channel_routing.RouteState:
        if key not in self._routes:
            return channel_routing.RouteState.ABSENT
        return channel_routing.RouteState.ENDED if self._routes[key] is None else channel_routing.RouteState.HELD

    async def _ended(self, hub_session: _HubSession) -> bool:
        """Whether the session ended, such as one a test cancelled: its key then starts a new session."""
        if not hub_session.ended:
            async with hub_session.handle._connect() as raw:
                read = await _read_session(raw, hub_session.handle.id)
            hub_session.ended = read.state.session.status == "terminated"
        return hub_session.ended

    async def _route(self, wire: InboundInput, event: WebhookEvent) -> channel_routing.Route | InvalidRoutingKey:
        while True:
            routed = channel_routing.route(
                wire.session, event_type=event.event_type, body=event.body, state_of=self._state_of
            )
            if isinstance(routed, InvalidRoutingKey) or routed.key is None:
                return routed
            held_by = self._routes.get(routed.key)
            if held_by is None:
                return routed
            if _session_inbounds(self._sessions[held_by].handle).origin_released:
                # The session removed its origin: as the controller drops its route, the key is held by none.
                del self._routes[routed.key]
                continue
            if not await self._ended(self._sessions[held_by]):
                return routed
            # The router finds the key's session ended, and routes the event as for an ended key.
            self._routes[routed.key] = None

    async def _deliver_to(self, inbound: Inbound[Any], wire: InboundInput, event: WebhookEvent) -> Delivery:
        routed = await self._route(wire, event)
        if isinstance(routed, InvalidRoutingKey):
            return Delivery(outcome="no_match", inbound_id=wire.id, detail=routed.detail)
        if routed.decision is channel_routing.RouteDecision.DROP:
            return Delivery(
                outcome="dropped_no_session",
                inbound_id=wire.id,
                key=routed.key,
                detail=f"no session holds the key {routed.key!r}, and the inbound's rule starts none",
            )
        delivery = InboundEventDelivery(
            inbound_id=wire.id,
            event_type=event.event_type,
            dedup_key=event.dedup_key,
            # The fixture's body already has event_type at its top level, as Triggers adds it.
            body=event.body,
        )
        held_by = self._routes.get(routed.key) if routed.key is not None else None
        if routed.decision is channel_routing.RouteDecision.CONTINUE and routed.key is not None and held_by is not None:
            return await self._continue(self._sessions[held_by], inbound, delivery, routed.key)
        return await self._start(inbound, delivery, routed.key)

    async def _start(self, inbound: Inbound[Any], delivery: InboundEventDelivery, key: str | None) -> Delivery:
        try:
            outcome = await _run_handler(inbound, delivery, state=None, starts_session=True)
        except Exception as error:
            # As for a dropped first event: the worker counts it as handled, and the session ends.
            if key is not None:
                self._routes[key] = None
            raise _InboundFailed(delivery.inbound_id, error, handled=True) from error
        too_large = channels_local.too_large(outcome)
        step = after_handler(prompt=outcome.prompt, too_large=too_large is not None)
        if isinstance(step, DropEvent):
            # As the worker drops it: counted as handled, and the session the router started for it ends before the
            # event's next inbound is routed, so that inbound finds the key ended. Nothing ran in it, so the hub
            # starts none.
            if key is not None:
                self._routes[key] = None
            return Delivery(outcome="dropped_by_handler", inbound_id=delivery.inbound_id, key=key, detail=too_large)
        # The hub's agent tells the hub of the session (``_started``), which then knows it.
        handle, _turn_id = await self._agent._start_session()
        # The session's origin, which it lists first and may remove.
        _session_inbounds(handle).origin = delivery.inbound_id
        hub_session = self._sessions[handle.id]
        hub_session.local = LocalSession(handle, outcome.state or {})
        self._reached.append(hub_session)
        routed_before = key is not None and key in self._routes
        held_before = self._routes.get(key) if key is not None else None
        if key is not None:
            self._routes[key] = handle.id
        try:
            sent = await self._send(hub_session, delivery, outcome, "started", key, step.prompt)
        except BaseException:
            # The session took no prompt: as served, no session holds the key, and a retry starts again.
            self._reached.remove(hub_session)
            if key is not None:
                if routed_before:
                    self._routes[key] = held_before
                else:
                    del self._routes[key]
            cancelled = False
            with contextlib.suppress(Exception):  # The send's error is the one to raise.
                await handle.cancel()
                cancelled = True
            if cancelled:
                # Otherwise kept, so that the block's end cancels it again, reports that failure, and forgets it.
                del self._sessions[handle.id]
                _forget_session_inbounds(handle)
            raise
        return sent

    async def _deliver_own(
        self, hub_session: _HubSession, stored: StoredSessionInbound, event: WebhookEvent
    ) -> Delivery:
        """Deliver the event to one of the session's own inbounds, in that session, with no routing."""
        delivery = InboundEventDelivery(
            inbound_id=stored.entry.id, event_type=event.event_type, dedup_key=event.dedup_key, body=event.body
        )
        # Built again from its fields for each event, as the worker builds it.
        return await self._continue(hub_session, rebuild(stored.inbound, agent_name=self._agent.name), delivery, None)

    async def _continue(
        self, hub_session: _HubSession, inbound: Inbound[Any], delivery: InboundEventDelivery, key: str | None
    ) -> Delivery:
        self._reached.append(hub_session)
        event_key = _event_key(delivery)
        known = hub_session.ledger.known(event_key)
        if known != "new":
            if known == "failed":
                failed = hub_session.failures[event_key]
                # As the worker answers it: inbound_handler_failed again, not delivered.
                raise _InboundFailed(
                    delivery.inbound_id,
                    SdkError(
                        f"The handler of the inbound {delivery.inbound_id!r} failed on the event "
                        f"{delivery.dedup_key!r} in session {hub_session.handle.id} when it was first delivered, "
                        f"raising {failed}: a served agent fails this delivery with inbound_handler_failed again"
                    ),
                    handled=True,
                    again=True,
                )
            return Delivery(
                outcome="duplicate", inbound_id=delivery.inbound_id, session_id=hub_session.handle.id, key=key
            )
        # The session is already started, by a first event or by hub.agent.start_session: no later event starts it.
        try:
            outcome = await _run_handler(inbound, delivery, state=hub_session.state, starts_session=False)
        except Exception as error:
            # The worker counts the event as handled, and fails its later deliveries; the session goes on, with
            # the state it had.
            hub_session.ledger.fail(event_key, opener=False)
            hub_session.failures[event_key] = repr(error)
            raise _InboundFailed(delivery.inbound_id, error, handled=True) from error
        capturing = self._capture(hub_session)
        try:
            applied = await channels_local.apply(hub_session.local, delivery, outcome)
        except BaseException:
            # As the worker gives it back: apply put back the state it had, which a retry runs the handler from.
            self._abort(capturing)
            raise
        if applied.turn is None:
            # Nothing was sent, so no turn was captured.
            self._abort(capturing)
            # As the worker drops it: counted as handled. The session keeps the state it had when it could not take
            # the handler's state or prompt, and the state the handler left when it sent no prompt.
            hub_session.ledger.drop(event_key, opener=False)
            return Delivery(
                outcome="dropped_by_handler",
                inbound_id=delivery.inbound_id,
                session_id=hub_session.handle.id,
                key=key,
                detail=applied.detail,
            )
        return self._admitted(hub_session, delivery, outcome, "continued", key, outcome.prompt, applied.turn)

    async def _send(
        self,
        hub_session: _HubSession,
        delivery: InboundEventDelivery,
        outcome: InboundOutcome,
        verdict: DeliveryOutcome,
        key: str | None,
        prompt: str,
    ) -> Delivery:
        capturing = self._capture(hub_session)
        try:
            turn = await channels_local.admit(hub_session.handle, delivery, prompt, context=outcome.context)
        except BaseException:
            self._abort(capturing)
            raise
        return self._admitted(hub_session, delivery, outcome, verdict, key, prompt, turn)

    def _capture(self, hub_session: _HubSession) -> bool:
        """Hold the turn a send to the session starts, unless the session already has a held turn its send joins."""
        held = self._held
        capturing = held is not None and hub_session.held_turn is None
        if capturing and held is not None:
            held.capture()
        return capturing

    def _abort(self, capturing: bool) -> None:
        """Stop capturing: the send failed, or nothing was sent."""
        if capturing and self._held is not None:
            self._held.abort()

    def _admitted(
        self,
        hub_session: _HubSession,
        delivery: InboundEventDelivery,
        outcome: InboundOutcome,
        verdict: DeliveryOutcome,
        key: str | None,
        prompt: str | None,
        turn: Turn,
    ) -> Delivery:
        # Handled once the session took the prompt, as the worker records it: before the turn ends.
        hub_session.ledger.record(_event_key(delivery))
        if self._held is not None:
            # Held until deliver() waits for it, or until a later delivery to the session waits.
            self._held.hold(turn.id)
        # With any model, deliver() waits for the turn once every inbound got the event, as a served agent routes
        # the next inbound once the session took the prompt, before the turn ends.
        hub_session.held_turn = turn
        return Delivery(
            outcome=verdict,
            inbound_id=delivery.inbound_id,
            session_id=hub_session.handle.id,
            key=key,
            prompt=prompt,
            context=outcome.context,
            merged=turn.started is False,
            turn=turn,
        )

    async def _close(self, *, wait: bool) -> None:
        """Release the held turns, wait for them to end unless the block raised, then end the hub's sessions."""
        self._closed = True
        held = self._held
        turns = [
            *self._released,
            *(hub_session.held_turn for hub_session in self._sessions.values() if hub_session.held_turn is not None),
        ]
        for hub_session in self._sessions.values():
            hub_session.held_turn = None
        if held is not None:
            held.release_all()
        error: BaseException | None = None
        try:
            if wait:
                # Wait for every turn before ending the sessions, even when one of them fails.
                results = await asyncio.gather(*(turn.result() for turn in turns), return_exceptions=True)
                errors = [result for result in results if isinstance(result, BaseException)]
                if errors:
                    for later in errors[1:]:
                        errors[0].add_note(f"Another turn the hub held also failed: {later!r}")
                    raise errors[0]
        except BaseException as turn_error:
            error = turn_error
            raise
        finally:
            ends = await asyncio.gather(
                *(hub_session.handle.cancel() for hub_session in self._sessions.values()), return_exceptions=True
            )
            # No event reaches them once the block ends: the runtime keeps them no longer.
            for hub_session in self._sessions.values():
                _forget_session_inbounds(hub_session.handle)
            failed = [
                end for end in ends if isinstance(end, BaseException) and not isinstance(end, SessionTerminatedError)
            ]
            if error is not None:
                # A turn's error wins over a session that failed to end.
                for end in failed:
                    error.add_note(f"Ending a hub session also failed: {end!r}")
            elif failed:
                raise failed[0]


async def _run_handler(
    inbound: Inbound[Any],
    delivery: InboundEventDelivery,
    *,
    state: dict[str, JsonValue] | None,
    starts_session: bool,
) -> InboundOutcome:
    """Run the handler as the worker's activity does (``channels_local.run_handler``), each attempt within the hub's
    ``INBOUND_HANDLER_TIMEOUT``, read at each call."""
    return await channels_local.run_handler(
        inbound, delivery, state=state, starts_session=starts_session, timeout=INBOUND_HANDLER_TIMEOUT
    )


class _InboundFailed(Exception):  # noqa: N818 - carries an inbound's error to deliver(), which raises that error
    def __init__(self, inbound_id: str, error: Exception, *, handled: bool, again: bool = False) -> None:
        super().__init__(inbound_id, error)
        self.inbound_id = inbound_id
        self.error = error
        self.handled = handled
        """Whether the event counts as handled for the inbound: its handler failed, rather than its delivery."""
        self.again = again
        """Whether it is a later delivery of an event the inbound's handler failed on, which its error explains."""


def _first_error(failures: list[_InboundFailed]) -> Exception:
    """The first inbound's error, with notes on where it came from and on the later ones."""
    first, *later = failures
    error = first.error
    if first.handled and not first.again:
        error.add_note(
            f"Raised by the handler of the inbound {first.inbound_id!r}. The event counts as handled, as a served "
            "agent counts it when it fails the delivery with inbound_handler_failed."
        )
    elif not first.handled:
        error.add_note(
            f"Raised delivering the event to the inbound {first.inbound_id!r}, which kept nothing of it: delivering "
            "it again reaches that inbound again, as a served agent's router delivers it again later."
        )
    for other in later:
        error.add_note(f"Delivering the event to the inbound {other.inbound_id!r} raised too: {other.error!r}")
    return error


def _event_key(delivery: InboundEventDelivery) -> str:
    return inbound_event_key(delivery.inbound_id, delivery.dedup_key)


def _fires(event: WebhookEvent, webhook_id: UUID, match: str) -> bool:
    # A fixture with no webhook stands for an event on any webhook: each inbound's own.
    return event.webhook_id in (None, webhook_id) and channel_routing.inbound_fires(
        match, provider=event.provider, event_type=event.event_type, body=event.body
    )


def _holds(hub_session: _HubSession, stored: StoredSessionInbound) -> bool:
    """Whether the session still holds the inbound as its own."""
    return any(held.entry.id == stored.entry.id for held in _session_inbounds(hub_session.handle).own())


def _forget_session_inbounds(handle: Session) -> None:
    host = handle._host
    if isinstance(host, _LocalHost):
        host._resolved(handle.id).forget_session_inbounds(handle.id)


def _session_inbounds(handle: Session) -> LocalSessionInbounds:
    """The inbounds the in-process session of ``handle`` holds of its own, from its local runtime."""
    host = handle._host
    if not isinstance(host, _LocalHost):
        raise TypeError(f"Session {handle.id} is not an in-process session")
    return host._resolved(handle.id).session_inbounds(handle.id)


@asynccontextmanager
async def hub(agent: Agent) -> AsyncIterator[Hub]:
    """Deliver mock events to an in-process agent's inbounds, as a served agent receives real ones.

    Experimental, as all of ``agents.experimental.channels``: a minor release may change it.

    An in-process agent receives no real event. In a test, the hub stands in for the platform:
    ``hub.deliver(event)`` routes the event as a deployed agent does, runs the handler of each inbound it
    reaches, and sends the prompt to an in-process session. It returns one ``Delivery`` per inbound the event
    reached. When the block ends, the hub releases the turns it holds and waits for them to end, then ends its
    sessions.

    The hub's sessions can hold inbounds of their own: those their tools add with
    ``ctx.session.channels.inbounds.add``, and those of ``hub.agent.start_session(channels=...)``. An event one of
    them matches reaches the session that holds it, until the session removes it or ends. The hub's sessions are
    those it starts for an event and those ``hub.agent.start_session`` starts in the block: any other session, of
    the agent given, of a copy of ``hub.agent`` or of ``hub.agent.run``, gets no event.

    ```python
    from mistralai import agents
    from mistralai.agents.experimental import channels

    model = agents.testing.ScriptedModel([agents.testing.reply("On it.")])
    async with channels.testing.hub(agent.override(model=model)) as hub:
        event = channels.fixtures.webhook(webhook=webhook, event_type="posted", body={"post": {"message": "hi"}})
        [opened] = await hub.deliver(event)
    assert opened.outcome == "started" and opened.prompt == "hi"
    model.assert_consumed()
    ```

    Args:
        agent: The agent, with the inbounds it declares in ``channels=``, if any. Usually
            ``agent.override(model=...)``.

    Raises:
        TypeError: ``agent`` is not an ``agents.Agent``, or is a deployed agent from ``Agent.load_from``.
    """
    from mistralai.vibe_agents.sdk.authoring.agent import Agent as _Agent

    if not isinstance(agent, _Agent):
        raise TypeError(f"channels.testing.hub() takes an agents.Agent, not {type(agent).__name__}")
    if agent._bundle.remote_deployment is not None:
        raise TypeError(
            f"channels.testing.hub() runs in-process agents only, not the deployed agent {agent.name!r} from "
            "Agent.load_from: a deployed agent receives real events from its Triggers"
        )
    declared = agent._channels()
    hub_agent = agent.model_copy()
    provider = agent._bundle.completion_provider
    held: _HeldTurns | None = None
    if provider is not None:
        held = _HeldTurns()
        hub_agent._bundle.completion_provider = _HeldModel(provider, held)
    created = Hub._create(hub_agent, declared.inbounds if declared is not None else (), held)

    def started(started_by: Agent, handle: Session) -> bool:
        # A function, not the bound method: a deep copy of the agent shares it rather than copying the hub.
        return created._started(started_by, handle)

    # hub.agent.start_session(...) starts a session of the hub's.
    hub_agent._bundle.on_local_session_started = started
    try:
        yield created
    except BaseException as error:
        try:
            await created._close(wait=False)
        except Exception as cleanup_error:  # noqa: BLE001 - the block's own error is the one to raise
            error.add_note(f"Ending the hub's sessions also failed: {cleanup_error!r}")
        raise
    await created._close(wait=True)


__all__ = ["Delivery", "DeliveryOutcome", "Hub", "hub"]
