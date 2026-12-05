"""The rules of inbound event deliveries, kept alike wherever an agent's inbound handlers run.

The controller's router delivers each Channels event to a session, and may deliver it more than once: again after a
call it cut, again after the session refused it for now, and to a session it started for that event alone. A served or
deployed session workflow (``session_binding``) answers these deliveries, and so does the in-process test hub
(``channels_testing``, with ``channels_local``). Each keeps an ``InboundLedger`` and asks it, or the steps below, so
both answer by the same rules. The session workflow applies all eight; the hub, which starts a session only for an
event whose handler sent a prompt and answers each delivery at once, applies rules 1, 2 and 5 (``known``, ``record``,
``drop``, ``fail``, ``after_handler``):

1. An event is handled at most once: a later delivery of it answers as the first did (``known``).
2. An event counts as handled once its prompt was taken, once it was dropped, or once its handler failed. Recording it
   handled forgets an older failure of it and a delivery owed to it, so a failure is recorded after the drop
   (``record``, ``drop``, ``fail``).
3. The opening event is the one the router started the session for, kept by its dedup key from its first delivery on,
   before any refusal (``take_opener``). Once it is dropped, the session may end on it (``opener_drop_pending``).
4. Once the opening event was dropped and the session has no work, the next event is handled as the first event of a
   new session (``unopened``).
5. What a handler's outcome leads to: an event whose state the session cannot save is dropped, and the session keeps the
   state it had; one with no prompt is dropped, and the session keeps the state the handler left; any other offers
   its prompt (``after_handler``).
6. What the session's answer to that prompt leads to: a taken prompt counts the event as handled (``record``); a
   refused one is delivered again only for a refusal that says nothing of the event, and dropped otherwise
   (``after_refusal``).
7. An event refused for now and not handled is owed a delivery, until it is handled or its inbound is gone (``owe``,
   ``forget_owed``).
8. A session whose opening event was dropped ends only once no other delivery is in flight and none is owed
   (``holds_session_open``), and the session has no work, which its caller knows.

A ledger is plain data with synchronous, deterministic methods, and the steps are pure functions: no I/O, no Temporal,
no await. The awaits, running the handler, storing ``ctx.state`` and offering the prompt, stay with each environment, in
the order it does them. A session workflow's ledger is what it carries across Continue-As-New, under the field names of
``continuation.WorkflowContinuationState``.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Final, Literal

from mistralai.vibe_agents.session_workflow import commands as wire
from mistralai.vibe_agents.session_workflow.inbound import InboundEventDelivery, InboundSessionStart

# How many event keys a ledger keeps, handled, failed and owed each, oldest dropped first: what a session workflow
# carries across Continue-As-New. Read at each call, so a test may lower it.
MAX_CARRIED_INBOUND_EVENT_KEYS: Final = 1000

# The refusals of a handler's prompt after which the router delivers the event again: none says anything of the event,
# and the handler then runs again, from the state it had. Any other refusal drops the event.
_INBOUND_PROMPT_REDELIVERED: Final = frozenset(
    {
        wire.SessionCommandVerdictReason.SESSION_CONTINUING,
        wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS,
        wire.SessionCommandVerdictReason.INTAKE_OVERLOADED,
        wire.SessionCommandVerdictReason.SESSION_BUSY,
        wire.SessionCommandVerdictReason.RECEIPT_UNPUBLISHED,
    }
)

KnownEvent = Literal["new", "handled", "failed"]
# Why an event was dropped, as a session reports it.
DropResult = Literal["state_too_large", "dropped", "prompt_refused"]


@dataclass(frozen=True, slots=True)
class OfferPrompt:
    """Offer the handler's prompt to the session."""

    prompt: str


@dataclass(frozen=True, slots=True)
class DropEvent:
    """Drop the event, counted as handled (``InboundLedger.drop``)."""

    result: DropResult

    @property
    def keeps_state(self) -> bool:
        """Whether the session keeps the state the handler left, rather than the state it had before the event: only
        for an event dropped for its handler sending no prompt. The served session gets the same result by other
        means: a state too large was never saved, and a refused prompt's state is given back."""
        return self.result == "dropped"


@dataclass(frozen=True, slots=True)
class Redeliver:
    """Fail the delivery with this refusal, so the router delivers the event again and its handler runs again, from
    the state it had before the event."""

    reason: wire.SessionCommandVerdictReason


@dataclass
class InboundLedger:
    """What one session knows of the inbound events delivered to it."""

    handled_inbound_events: list[str] = field(default_factory=list)
    """The keys of the events the session handled, oldest first."""
    failed_inbound_events: list[str] = field(default_factory=list)
    """Those of them whose handler failed."""
    opener_dedup_key: str | None = None
    """For a router that names the opening event by its inbound alone, the dedup key of the event taken as it."""
    opener_drop_pending: bool = False
    """Whether the opening event was dropped, and the session is to end on it once nothing else runs."""
    inbound_redeliveries_owed: list[str] = field(default_factory=list)
    """The keys of the events refused for now, which the router delivers again."""

    def known(self, key: str) -> KnownEvent:
        """Whether the event was handled, and whether its handler failed, so a later delivery answers as the first."""
        if key not in self.handled_inbound_events:
            return "new"
        return "failed" if key in self.failed_inbound_events else "handled"

    def take_opener(self, start: InboundSessionStart | None, delivery: InboundEventDelivery) -> bool:
        """Whether the event is the one the router started the session for (``inbound_start``), which it keeps.

        For a router that names no dedup key, the first event of that inbound the session takes is kept as it, by its
        dedup key: call this once the delivery is to be handled, before refusing it for now, so a delivery refused
        for now is still the opening event when the router delivers it again, and a later event of that inbound is
        not. Never from an Update validator, which must change nothing.
        """
        if start is None or delivery.inbound_id != start.inbound_id:
            return False
        if start.dedup_key is not None:
            return delivery.dedup_key == start.dedup_key
        if self.opener_dedup_key is not None:
            return delivery.dedup_key == self.opener_dedup_key
        self.opener_dedup_key = delivery.dedup_key
        return True

    def unopened(self, *, opener: bool, has_work: bool) -> bool:
        """Whether an event is to be handled as the first event of a new session: the opening event was dropped and
        nothing ran since. Its handler then gets ``starts_session`` and an empty state."""
        return not opener and self.opener_drop_pending and not has_work

    def record(self, key: str) -> None:
        """Count the event as handled. An event handled again once it left the window answers as this delivery did,
        not as an older failure of it, and is no longer owed a delivery."""
        self._remember(self.handled_inbound_events, key)
        if key in self.failed_inbound_events:
            self.failed_inbound_events.remove(key)
        if key in self.inbound_redeliveries_owed:
            self.inbound_redeliveries_owed.remove(key)

    def drop(self, key: str, *, opener: bool) -> None:
        """Count a dropped event as handled. A dropped opening event leaves the session to end on it, once nothing
        else runs (``opener_drop_pending``)."""
        self.record(key)
        if opener:
            self.opener_drop_pending = True

    def fail(self, key: str, *, opener: bool) -> None:
        """Count an event whose handler failed as dropped and failed, so a later delivery fails again."""
        self.drop(key, opener=opener)
        # After the drop, which forgets an older failure of the event: this one is kept.
        self._remember(self.failed_inbound_events, key)

    def owe(self, key: str) -> None:
        """Owe a delivery to an event refused for now, unless it was handled meanwhile."""
        if key not in self.handled_inbound_events and key not in self.inbound_redeliveries_owed:
            self._remember(self.inbound_redeliveries_owed, key)

    def forget_owed(self, key: str) -> None:
        """Owe no delivery to an event whose inbound is gone: no delivery of it will be taken."""
        if key in self.inbound_redeliveries_owed:
            self.inbound_redeliveries_owed.remove(key)

    def holds_session_open(self, in_flight: Iterable[str]) -> bool:
        """Whether a session whose opening event was dropped waits before it ends: another event is being delivered,
        or one refused for now is to be delivered again. A second delivery of an event already handled, which
        answers at once, does not count."""
        return any(key not in self.handled_inbound_events for key in in_flight) or bool(self.inbound_redeliveries_owed)

    def _remember(self, keys: list[str], key: str) -> None:
        keys.append(key)
        del keys[:-MAX_CARRIED_INBOUND_EVENT_KEYS]


def after_handler(*, prompt: str | None, too_large: bool) -> OfferPrompt | DropEvent:
    """What a handler's outcome leads to, once its handler ran.

    ``too_large`` says the session cannot save the state the handler left, or, where no intake checks the prompt's size
    when it is offered, take its prompt.
    """
    if too_large:
        return DropEvent("state_too_large")
    if prompt is None:
        return DropEvent("dropped")
    return OfferPrompt(prompt)


def after_refusal(reason: str | None) -> Redeliver | DropEvent:
    """What the session's refusal of a handler's prompt leads to: delivered again for a refusal that says nothing of the
    event, such as a busy or continuing session; dropped for any other, such as a prompt over the size limit. Either
    way, the session gives the state back."""
    if reason not in _INBOUND_PROMPT_REDELIVERED:
        return DropEvent("prompt_refused")
    return Redeliver(wire.SessionCommandVerdictReason(reason))


__all__ = [
    "MAX_CARRIED_INBOUND_EVENT_KEYS",
    "DropEvent",
    "DropResult",
    "InboundLedger",
    "KnownEvent",
    "OfferPrompt",
    "Redeliver",
    "after_handler",
    "after_refusal",
]
