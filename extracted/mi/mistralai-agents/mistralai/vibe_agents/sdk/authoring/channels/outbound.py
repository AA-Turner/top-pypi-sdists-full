"""The ``Outbound`` base class: one place a session's events go, such as a Slack thread, and how they are shown there.

An outbound says two things:

- **what it shows**: its methods, which the session calls with its messages, its progress and its approvals;
- **how a click on a card answers it**: ``interactive``, the jmespath that finds the card a click is on, and
  ``on_answer``, which turns the click into an answer.

The session workflow owns its outbounds: the agent declares some in ``Channels(outbounds=...)``, and a session adds,
removes or replaces its own with ``ctx.session.channels.outbounds``. The methods run on the agent's worker, in
activities: never in workflow code.
"""

from __future__ import annotations

import math
import re
from collections.abc import MutableMapping, Sequence
from typing import TYPE_CHECKING, Any, ClassVar, Protocol, TypeAlias

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, field_validator

from mistralai.vibe.harness.app_server.session.models import AllowApproval, DenyApproval
from mistralai.vibe_agents.session_workflow.commands import JsonObject, JsonValue
from mistralai.vibe_agents.session_workflow.inbound import INBOUND_ID_PATTERN, JmespathExpression
from mistralai.vibe_agents.session_workflow.session_outbounds import (
    CALLBACK_CARD_STATE_MAX_BYTES,
    CALLBACK_ROUTE_KEY_MAX_LENGTH,
    OUTBOUND_ID_MAX_LENGTH,
    OUTBOUND_ID_PATTERN,
    SESSION_OUTBOUND_FORM_MAX_BYTES,
    SESSION_OUTBOUNDS_MAX,
    ClassOutbound,
)

from ._class_registry import ClassRegistry, check_round_trip, fields_json, hashed_fields, hashed_id
from .errors import ChannelErrorCode, OutboundError
from .inbound import Webhook

if TYPE_CHECKING:
    # Only named in the methods' annotations: the client modules import the authoring contracts, which import this one.
    from ...client.entries import MessageEntry
    from ...client.events import Event
    from ...client.records import OpenCallback

# An outbound type names a kind of destination, such as "slack.thread": the start of its default id.
_TYPE_PATTERN = re.compile(INBOUND_ID_PATTERN)
_STATE_JSON: TypeAdapter[JsonObject] = TypeAdapter(JsonObject)

CallbackAnswer: TypeAlias = AllowApproval | DenyApproval
"""What ``on_answer`` turns a click into: ``agents.AllowApproval()`` (``scope="once"`` or ``"session"``) or
``agents.DenyApproval()``, for an approval. ``scope="session"`` from a click approves the tool's later calls in the
session too: until only the session's user can answer a card, check who clicked in ``event.body`` before returning
it."""


class Interactive(BaseModel):
    """How clicks on an outbound's cards reach the session that posted them: which events of its webhook are clicks
    on its cards, and which card each one is on.

    A click finds its session in two steps, made at different times:

    1. **Per class: this ``Interactive``.** ``match`` picks the clicks on the outbound's cards among the events of
       its webhook, and ``key`` reads from a click the key of the card it is on. The platform makes one interactive
       trigger per agent and webhook from them, with the first card posted, and keeps it for every later card of
       every session.
    2. **Per card: a callback route.** When ``on_callback_opened`` posts a card and returns a ``CallbackCard`` with
       its key, the session records that the card with this key is its own, for this callback. The route closes
       when the callback ends. You never declare it.

    ```text
    click ─▶ webhook ─▶ interactive trigger (match) ─▶ router (key) ─▶ callback route ─▶ session ─▶ on_answer
    ```

    The router reads a click before it knows the session: ``key`` is how it finds out, so it is set per class and
    not per session. A trigger per session or per card would be created and deleted with every approval. It could
    miss a click that arrives before the trigger exists, and would be left behind when a session dies.

    Set it only on a class whose cards take clicks: without it, a card only shows the approval, and no click reaches
    ``on_answer``. A class that sets it declares the webhook its clicks come from, as a ``webhook: channels.Webhook``
    field.

    ```python
    class ApprovalCards(channels.Outbound):
        type = "acme.approval_cards"
        interactive = channels.Interactive(
            match="type == 'block_actions'",  # a click on a Slack button
            key="join(':', [container.channel_id, container.message_ts])",  # the message the button is on
        )
        webhook: channels.Webhook  # the Slack app's interactivity webhook
        connector: str
        channel: str

        async def on_callback_opened(self, ctx, callback):
            posted = ...  # chat.postMessage with Allow and Deny buttons
            return channels.CallbackCard(
                key=f"{posted['channel']}:{posted['ts']}",  # the channel ID, as key reads it from a click
                state={"channel": posted["channel"], "ts": posted["ts"]},  # to update the card once it is answered
            )

        async def on_callback_resolved(self, ctx, callback_id, outcome, card):
            if card is not None:
                ...  # chat.update card.state["ts"] in card.state["channel"]: the approval was {outcome}

        async def on_answer(self, ctx, callback, event):
            if event.body["user"]["id"] not in APPROVERS:
                return None  # ignored: the card stays open
            allowed = event.body["actions"][0]["value"] == "allow"
            return agents.AllowApproval() if allowed else agents.DenyApproval()
    ```
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    match: JmespathExpression
    """A jmespath condition on the provider's interactive payload, such as a Slack ``block_actions``: the clicks the
    outbound's cards take."""
    key: JmespathExpression
    """A jmespath expression on the same payload that gives the card's key: the key the outbound records for the card
    when it posts it, such as Slack's channel and message timestamp."""


class CallbackEvent(BaseModel):
    """A click on one of the outbound's cards, as ``on_answer`` receives it."""

    model_config = ConfigDict(frozen=True)

    event_type: str | None = None
    """The provider's event type for the click, or None when the webhook names none."""
    dedup_key: str
    """The same for every delivery of one click."""
    body: JsonObject
    """The provider's interactive payload, with the event's type added at its top level as ``event_type``. Who
    clicked is only here, as the provider sends it."""


class CallbackCard(BaseModel):
    """The card an outbound posted for a callback, with buttons: what ``on_callback_opened`` returns, and what
    ``on_callback_resolved`` gets back.

    The session keeps it until the callback ends, also after it removes the outbound: unlike ``ctx.state``,
    ``state`` is still there when the card must be shown as answered. A session that a new message started again
    after its run ended no longer has it.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    key: str = Field(min_length=1, max_length=CALLBACK_ROUTE_KEY_MAX_LENGTH, pattern=r"^[^\x00]+$")
    """The value the class's ``interactive.key`` reads from a click on the card, so that the click reaches this
    session, such as Slack's channel ID and message timestamp."""
    state: JsonObject = Field(default_factory=dict)
    """What the outbound needs to update the card later, such as where it posted it: at most 4 KiB of JSON. Kept in
    the session's run, in clear: never a credential."""

    @field_validator("state")
    @classmethod
    def _check_state_size(cls, state: JsonObject) -> JsonObject:
        size = len(_STATE_JSON.dump_json(state))
        if size > CALLBACK_CARD_STATE_MAX_BYTES:
            raise ValueError(
                f"A card's state takes at most {CALLBACK_CARD_STATE_MAX_BYTES // 1024} KiB of JSON, not {size} bytes"
            )
        return state


OutboundState = MutableMapping[str, JsonValue]
"""Values one outbound keeps between its calls in a session, such as the id of the message it posts to: JSON values,
by name. Saved with the session, and dropped when the session removes the outbound."""


class OutboundContext(Protocol):
    """What an outbound's methods get with each call."""

    @property
    def session_id(self) -> str:
        """The ID of the session whose events these are."""
        ...

    @property
    def state(self) -> OutboundState:
        """The values this outbound keeps between its calls in the session."""
        ...

    def notice(self, text: str) -> None:
        """Tell the session's user something about this outbound, such as a post that failed: it reaches the session
        as a notice, not as a prompt.

        Args:
            text: What to tell the user, in plain words.
        """
        ...


class Outbound(BaseModel):
    """One place a session's events go, and how they are shown there.

    Subclass it for each destination. Set ``type``, implement the methods it shows, and declare an instance in
    ``Agent(channels=channels.Channels(outbounds=[...]))``, or add one from a tool with
    ``ctx.session.channels.outbounds.add(...)``:

    ```python
    class MattermostThread(channels.Outbound):
        type = "mattermost.thread"
        connector: str
        channel: str

        async def on_message(self, ctx: channels.OutboundContext, message: agents.MessageEntry) -> None:
            ...  # post message.text to the thread
    ```

    Every method does nothing by default. They run on the agent's worker, at least once per call: key what they post on
    the entry or callback they get, so that a retry does not post it twice. A subclass that only overrides methods keeps
    its parent's ``type``.

    Its fields are stored with the session, in clear: name a connector or a secret, never put a credential in one.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    type: ClassVar[str]
    """The kind of destination, such as ``"slack.thread"``, and the start of the default id."""
    local_activity: ClassVar[bool] = False
    """Post with less delay: the methods run on the worker that runs the session's turn, rather than as separate
    tasks any of the agent's workers picks up. Only for a destination that answers within a few seconds: while a
    method runs, the session waits for it."""
    stream_interval: ClassVar[float] = 1.0
    """Seconds between two ``on_delta`` calls of one message, when ``streams_live()`` is True."""
    interactive: ClassVar[Interactive | None] = None
    """Set on a class whose cards take clicks: how a click finds its card, as ``Interactive`` explains. Set it only if
    its cards have buttons; without it, a card only shows the approval. The class then declares a
    ``webhook: channels.Webhook`` field, the webhook the clicks come from, or a class definition refuses it.

    For now anyone who can see a card can answer it: check who clicked in ``on_answer``. So an agent that acts as the
    session's user cannot have an interactive outbound, which ``Agent()`` refuses: a click would approve a tool that
    runs with that user's credentials."""

    id: str | None = Field(default=None, max_length=OUTBOUND_ID_MAX_LENGTH, pattern=OUTBOUND_ID_PATTERN)
    """The outbound's id, unique within the session, the agent's outbounds included. Defaults to ``type``, ``#`` and a
    short hash of its other fields, such as ``slack.thread#1f2e3d4c``: the same fields give the same id. Give one to
    keep it when the fields change: a session recognises the agent's outbounds by their ids, also after a new
    release. Without one, a release that changes a field gives the outbound a new id: a session that holds the
    agent's outbounds as declared holds it under the new id, without the old one's state; a session that changed its
    outbounds drops it, and the new one does not join. The cards it already posted still name the old id."""

    @classmethod
    def __pydantic_init_subclass__(cls, **kwargs: Any) -> None:  # noqa: ANN401 - forwarded as is
        super().__pydantic_init_subclass__(**kwargs)
        _check_class_attributes(cls)
        _register(cls)

    @property
    def outbound_id(self) -> str:
        """The outbound's id: ``id``, or ``type``, ``#`` and a hash of its fields."""
        return session_outbound_id(self)

    def streams_live(self) -> bool:
        """Whether ``on_delta`` gets the model's text while it is written. False by default."""
        return False

    async def on_message(self, ctx: OutboundContext, message: MessageEntry) -> None:
        """A message of the model, once it is complete: the turn's answer, or a message between its tool calls.

        Args:
            ctx: The session and this outbound's state.
            message: The message, whose ``id`` is the same on every call for it.
        """

    async def on_delta(self, ctx: OutboundContext, entry_id: str, text: str) -> None:
        """More text of a message the model is writing, when ``streams_live()`` is True: everything written since the
        last call, at most one call every ``stream_interval`` seconds. ``on_message`` follows with the whole message.

        Args:
            ctx: The session and this outbound's state.
            entry_id: The message's id, as ``on_message`` gets it.
            text: The text written since the last call.
        """

    async def on_stream_abandoned(self, ctx: OutboundContext, entry_id: str) -> None:
        """A message ``on_delta`` started will never complete: the turn ended without it. Clean up what was posted.

        Args:
            ctx: The session and this outbound's state.
            entry_id: The message's id, as ``on_delta`` got it.
        """

    async def on_progress(self, ctx: OutboundContext, event: Event) -> None:
        """A step of the turn: a tool call, a tool's result, or the model's reasoning.

        Args:
            ctx: The session and this outbound's state.
            event: The event, an ``agents.EntryAdded`` or ``agents.EntryCompleted``.
        """

    async def on_callback_opened(self, ctx: OutboundContext, callback: OpenCallback) -> CallbackCard | None:
        """The turn waits on an approval: post its card, with buttons when the class sets ``interactive``, and return
        it, so that a click on it reaches this session.

        Args:
            ctx: The session and this outbound's state.
            callback: The approval, an ``agents.OpenApproval``.

        Returns:
            The card, with the key ``interactive.key`` reads from a click on it; None for no card, or one without
            buttons, which keeps what it needs in ``ctx.state``.
        """
        return None

    async def on_callback_resolved(
        self, ctx: OutboundContext, callback_id: str, outcome: str, card: CallbackCard | None
    ) -> None:
        """A callback ``on_callback_opened`` got ended: update its card.

        Called for every callback, from whichever outbound or client answered it. ``"expired"`` also comes, with no
        card, for a card the session can no longer answer because a new message started it again after its run ended.

        Args:
            ctx: The session and this outbound's state.
            callback_id: The callback's id, as ``on_callback_opened`` got it.
            outcome: How it ended: ``"answered"``, ``"cancelled"`` or ``"failed"`` as the session closed it,
                ``"expired"`` for a card the session can no longer answer after a new message started it again, or
                another value a newer worker sends.
            card: The card ``on_callback_opened`` returned for this callback, also after the session removed this
                outbound; None when it returned none, and for ``"expired"``.
        """

    async def on_event(self, ctx: OutboundContext, event: Event) -> None:
        """Every event of the session, also those a more specific method got, after it.

        Args:
            ctx: The session and this outbound's state.
            event: The event.
        """

    async def on_answer(
        self, ctx: OutboundContext, callback: OpenCallback, event: CallbackEvent
    ) -> CallbackAnswer | None:
        """Turn a click on one of this outbound's cards into the callback's answer, or None to ignore the click.

        An answer that does not fit the callback is refused, and the card stays open. The first answer wins, from any
        outbound or client.

        Args:
            ctx: The session and this outbound's state.
            callback: The callback the card shows.
            event: The click.
        """
        return None


def _check_class_attributes(cls: type[Outbound]) -> None:
    if "type" in cls.__dict__:
        outbound_type = cls.__dict__["type"]
        if (
            not isinstance(outbound_type, str)
            or len(outbound_type) > OUTBOUND_ID_MAX_LENGTH
            or not _TYPE_PATTERN.fullmatch(outbound_type)
        ):
            raise TypeError(
                f"{cls.__qualname__}.type must be a string of letters, digits and '_.:-', starting with a letter or "
                f"a digit, at most {OUTBOUND_ID_MAX_LENGTH} characters, such as 'slack.thread'; got {outbound_type!r}"
            )
    if not isinstance(cls.interactive, Interactive | None):
        raise TypeError(
            f"{cls.__qualname__}.interactive must be a channels.Interactive or None, "
            f"not {type(cls.interactive).__name__}"
        )
    if cls.interactive is not None:
        webhook = cls.model_fields.get("webhook")
        if webhook is None or webhook.annotation is not Webhook:
            raise TypeError(
                f"{cls.__qualname__} sets interactive, so it must declare the webhook its clicks come from as a "
                "field `webhook: channels.Webhook`"
            )
    if not isinstance(cls.local_activity, bool):
        raise TypeError(f"{cls.__qualname__}.local_activity must be a bool, not {type(cls.local_activity).__name__}")
    interval = cls.stream_interval
    if (
        isinstance(interval, bool)
        or not isinstance(interval, int | float)
        or not math.isfinite(interval)
        or interval <= 0
    ):
        raise TypeError(f"{cls.__qualname__}.stream_interval must be a positive number of seconds, not {interval!r}")


# The registry: every concrete Outbound class a worker can rebuild an outbound from, by "module:QualName".
_OUTBOUNDS: ClassRegistry[Outbound] = ClassRegistry("outbound")
_register = _OUTBOUNDS.register


def outbound_class_path(outbound: Outbound, *, frozen: bool = True) -> str:
    """The registry key of ``outbound``'s class: ``module:QualName``, or a built-in's public path.

    Args:
        outbound: The outbound.
        frozen: Whether the class must also be the one in the registry's frozen copy. ``False`` for a check made
            before the next copy is taken, such as ``Agent(channels=...)``'s.

    Raises:
        ChannelError: ``unknown_class``, as ``inbound.class_path``.
    """
    path, problem = _OUTBOUNDS.path_problem(type(outbound), frozen=frozen)
    if path is None:
        raise OutboundError(ChannelErrorCode.UNKNOWN_CLASS, problem, outbound_id=_reported_id(outbound))
    return path


def _reported_id(outbound: Outbound) -> str | None:
    # No default id for a class without a type, or fields with a set: the error then names none.
    try:
        return outbound.outbound_id
    except (TypeError, ValueError):
        return None


def outbound_worker_form(outbound: Outbound, *, frozen: bool = True) -> ClassOutbound:
    """What a session stores of ``outbound``, and the worker rebuilds it from: its class path and fields.

    Args:
        outbound: The outbound.
        frozen: As ``outbound_class_path``'s.

    Raises:
        ChannelError: ``unknown_class`` when its class is not in the registry, ``too_large`` when the form is over
            8 KiB of JSON.
        ValueError: when the fields do not build the same outbound again, or hold a set.
    """
    form = ClassOutbound(
        class_path=outbound_class_path(outbound, frozen=frozen), fields=fields_json(outbound, "outbound")
    )
    dumped = form.model_dump_json()
    if len(dumped.encode()) > SESSION_OUTBOUND_FORM_MAX_BYTES:
        raise OutboundError(
            ChannelErrorCode.TOO_LARGE,
            f"The outbound is over {SESSION_OUTBOUND_FORM_MAX_BYTES // 1024} KiB of JSON: give it shorter fields.",
            outbound_id=_reported_id(outbound),
        )
    check_round_trip(outbound, ClassOutbound.model_validate_json(dumped).fields, "outbound")
    return form


def check_outbound_list(outbounds: Sequence[Outbound]) -> None:
    """Refuse outbounds that one session cannot hold together: more than ``SESSION_OUTBOUNDS_MAX``, or two with one id.

    Raises:
        ChannelError: ``too_many_outbounds`` or ``id_conflict``.
    """
    if len(outbounds) > SESSION_OUTBOUNDS_MAX:
        raise OutboundError(
            ChannelErrorCode.TOO_MANY_OUTBOUNDS,
            f"A session holds at most {SESSION_OUTBOUNDS_MAX} outbounds, not {len(outbounds)}.",
        )
    seen: set[str] = set()
    for outbound in outbounds:
        outbound_id = outbound.outbound_id
        if outbound_id in seen:
            raise OutboundError(
                ChannelErrorCode.ID_CONFLICT,
                f"Two of the outbounds have the id {outbound_id!r}: give each its own id=.",
                outbound_id=outbound_id,
            )
        seen.add(outbound_id)


def rebuild_outbound(form: ClassOutbound) -> Outbound:
    """The outbound ``form`` describes, built from the frozen registry only.

    Raises:
        ChannelError: ``unknown_class`` when the class path is not in the registry's copy, or no copy was taken.
        pydantic.ValidationError: when the fields do not validate.
    """
    cls = _OUTBOUNDS.lookup(form.class_path)
    if cls is None:
        raise OutboundError(
            ChannelErrorCode.UNKNOWN_CLASS,
            f"No outbound class {form.class_path!r} on this worker: define it at module level, in a module the "
            "agent's code imports.",
        )
    return cls.model_validate(form.fields)


def session_outbound_id(outbound: Outbound) -> str:
    """The id of an outbound: ``id``, or ``type``, ``#`` and 8 hex characters of a hash of the other fields.

    As ``inbound.session_inbound_id``: the class path is not hashed, nor are the top-level fields left at their
    default, so moving the class or adding a top-level field with a default keeps the id.

    Raises:
        TypeError: when the class sets no type.
        ValueError: when the fields hold a set, whose order would change the id from one process to the next.
    """
    if outbound.id is not None:
        return outbound.id
    outbound_type = getattr(type(outbound), "type", None)
    if outbound_type is None:
        raise TypeError(f"{type(outbound).__qualname__} sets no type: give it a class attribute type = '...'")
    return hashed_id(outbound_type, hashed_fields(outbound, "outbound"), OUTBOUND_ID_MAX_LENGTH)


__all__ = [
    "CallbackAnswer",
    "CallbackCard",
    "CallbackEvent",
    "Interactive",
    "Outbound",
    "OutboundContext",
    "OutboundState",
    "check_outbound_list",
    "outbound_class_path",
    "outbound_worker_form",
    "rebuild_outbound",
    "session_outbound_id",
]
