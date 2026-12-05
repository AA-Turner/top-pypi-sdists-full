"""The ``Inbound`` base class: one source of events for an agent, and how its handler turns each into a prompt.

An inbound says three things:

- **where its events come from**: ``subscription()``, a Triggers webhook and a jmespath ``match`` on the event;
- **which session each event reaches**: ``session``, a session rule (``rules.py``);
- **what the session does with it**: ``receive(ctx, event)``, the handler, which sends a prompt with
  ``ctx.session.send_message(...)`` or returns without sending one, which drops the event.

The first two compile to the generic registration entry (``agents_client.api_models.InboundInput``); the
control plane knows no inbound type. The handler runs in the session, on the agent's worker.
"""

from __future__ import annotations

import abc
import json
import re
import types
import typing
from collections.abc import Callable, MutableMapping
from typing import Annotated, Any, ClassVar, Generic, Protocol, Self, TypeVar, cast
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from mistralai.vibe_agents.agents_client.api_models import InboundInput
from mistralai.vibe_agents.session_workflow.commands import JsonObject, JsonValue
from mistralai.vibe_agents.session_workflow.inbound import (
    INBOUND_ID_MAX_LENGTH,
    INBOUND_ID_PATTERN,
    SESSION_INBOUND_ID_PATTERN,
    InboundEventDelivery,
    JmespathExpression,
)
from mistralai.vibe_agents.session_workflow.session_inbounds import (
    SESSION_INBOUND_FORM_MAX_BYTES,
    SESSION_INBOUND_FORM_MAX_KIB,
    ClassInbound,
    SessionInboundInput,
)

from ..errors import SdkError
from ._class_registry import ClassRegistry, check_round_trip, fields_json, freeze_all, hashed_fields, hashed_id
from .errors import ChannelErrorCode, InboundError
from .rules import SessionRule, ThisSession

BodyT = TypeVar("BodyT")

# An inbound type names a kind of event source, such as "slack.mentions" or "mattermost.posts". It is
# the default inbound id, which the control plane sends back with every event, so it stays short and plain.
_TYPE_PATTERN = re.compile(INBOUND_ID_PATTERN)


class Webhook(BaseModel):
    """A Triggers webhook: the URL your Slack app, GitHub repository or service sends its events to.

    It must be a workspace-owned webhook of the agent's workspace: a user-owned one is refused at registration.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: UUID
    """The webhook's ID in Triggers."""


class Subscription(BaseModel):
    """The events an inbound receives: those of ``webhook`` that ``match`` selects."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    webhook: Webhook
    """The webhook the events come from."""
    match: JmespathExpression
    """A jmespath condition on the provider's body, with Triggers' event type at its top level as ``event_type``
    (such as ``app_mentioned`` for a Slack ``app_mention``, or GitHub's ``pull_request``). Triggers evaluates it,
    so an event that matches no inbound never reaches the agent."""


class InboundEvent(BaseModel, Generic[BodyT]):
    """One event, as an inbound's handler receives it.

    ``body`` is the provider's payload, validated as the inbound's body type: ``Inbound[MyBody]`` gives
    ``MyBody``, and a plain ``Inbound`` a ``dict``.
    """

    model_config = ConfigDict(frozen=True)

    event_type: str | None = None
    """Triggers' event type, as ``match`` reads it: a Slack event kind such as ``app_mentioned`` or
    ``message_posted``, or GitHub's ``X-GitHub-Event`` header such as ``pull_request``. None when the webhook
    names none."""
    dedup_key: str
    """The same for every delivery of one provider event."""
    body: BodyT
    """The provider's payload, with the event's type added at its top level as ``event_type`` when it has none."""


class InboundSession(Protocol):
    """The session an event reached, as a handler sees it."""

    async def send_message(self, content: str, *, context: str | None = None) -> None:
        """Send ``content`` to the session as the prompt of a turn. A handler calls it at most once per event.

        Args:
            content: The prompt.
            context: Text the model reads just before the prompt, without it being the user's message, such
                as text an outside user wrote. At most 8,000 characters: a longer one raises ``ValueError``.
        """
        ...


InboundState = MutableMapping[str, JsonValue]
"""Values the handlers of a session keep between its events: JSON values, by name.

One store per session, shared by all its inbounds. Read and write it as a mapping: ``state["creator"]``,
``state.get("creator")``, ``"creator" in state``. A value must be JSON: a str, an int, a finite float, a bool,
None, or a list or dict of them. Setting another value raises ``ValueError``, and one added inside a list or dict
of the store fails when the handler returns: either way the event is dropped without a retry.

The store is saved with the session when a handler returns, and survives a restart of the worker. A handler
that raises leaves it as it was before the event, so its next attempt starts from there.

The store holds at most 64 KiB of JSON, and everything the session saves, the store and its Hooks' fields
together, at most 256 KiB. A handler that leaves the store over either limit has its event dropped with no
prompt: the store stays as it was before that event, and the worker logs ``inbound_handler_state_too_large``.
"""


class InboundContext(Protocol):
    """What a handler gets with each event."""

    @property
    def session(self) -> InboundSession:
        """The session the event reached."""
        ...

    @property
    def starts_session(self) -> bool:
        """Whether this event starts the session for its handlers: the event the session was started for, or a later
        one when every earlier event was dropped or failed and the session ran no turn."""
        ...

    @property
    def state(self) -> InboundState:
        """The values the session's handlers keep between its events."""
        ...


class Inbound(BaseModel, Generic[BodyT], abc.ABC):
    """One source of events for an agent: where they come from, which session each reaches, and its handler.

    Subclass it for each event source. Set ``type``, implement ``subscription()``
    and ``receive()``, and give ``session`` a default, then declare an instance in
    ``Agent(channels=channels.Channels(inbounds=[...]))``:

    ```python
    class MattermostPosts(channels.Inbound[MattermostPost]):
        type = "mattermost.posts"
        session: channels.SessionRule = channels.per(channels.key("post.root_id || post.id"))
        webhook: channels.Webhook

        def subscription(self) -> channels.Subscription:
            return channels.Subscription(webhook=self.webhook, match="event_type == 'posted'")

        async def receive(self, ctx: channels.InboundContext, event: channels.InboundEvent[MattermostPost]) -> None:
            await ctx.session.send_message(event.body.post.message)
    ```

    A subclass that only overrides a handler keeps its parent's ``type``.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    type: ClassVar[str]
    """The kind of event source, such as ``"mattermost.posts"``, and the default id."""

    session: SessionRule
    """Which session each event reaches: ``channels.per(...)`` or ``channels.new_session()`` for an inbound the
    agent declares, ``channels.this_session()`` for one a session adds or starts with."""
    id: str | None = Field(default=None, max_length=INBOUND_ID_MAX_LENGTH, pattern=SESSION_INBOUND_ID_PATTERN)
    """The inbound's id, with the characters ``type`` allows, and ``#`` too for a session's own: unique within the
    agent for an inbound the agent declares, and within the session for a session's own. Defaults to ``type`` for an
    inbound the agent declares, and for a session's own to ``type``, ``#`` and a short hash of its other fields, such
    as ``acme.watch_channel#1f2e3d4c``: the same fields give the same id, and passing that id back as ``id`` keeps it
    when the fields change. Keep it stable: the control plane keys the inbound's trigger by it, and a session only
    takes events of the ids its agent declares or it added."""

    @model_validator(mode="after")
    def _check_agent_id(self) -> Self:
        # `#` marks a session's own default id: an inbound the agent declares keeps to the characters `type` allows.
        if self.id is not None and not isinstance(self.session, ThisSession) and not _TYPE_PATTERN.fullmatch(self.id):
            raise ValueError(
                f"An inbound the agent declares takes an id of letters, digits and '_.:-', not {self.id!r}: '#' is "
                "only for a session's own inbound, with channels.this_session()"
            )
        return self

    @classmethod
    def __pydantic_init_subclass__(cls, **kwargs: Any) -> None:  # noqa: ANN401 - forwarded as is
        super().__pydantic_init_subclass__(**kwargs)
        # A parametrized ``Inbound[Body]``, or a subclass that only overrides handlers, defines no type.
        if "type" in cls.__dict__:
            _check_type(cls)
        _register(cls)

    @property
    def inbound_id(self) -> str:
        """The inbound's id: ``id``, or its default (``type`` for an inbound the agent declares, and ``type``
        with a hash of its fields for a session's own)."""
        if isinstance(self.session, ThisSession):
            return session_inbound_id(self)
        if self.id is not None:
            return self.id
        return _inbound_type(self)

    @abc.abstractmethod
    def subscription(self) -> Subscription:
        """The events this inbound receives: a webhook and a ``match`` condition."""

    @abc.abstractmethod
    async def receive(self, ctx: InboundContext, event: InboundEvent[BodyT]) -> None:
        """Handle one event, in the session it reached.

        Send the prompt with ``await ctx.session.send_message(...)``, at most once: the session runs a turn
        with it. Return without sending one to drop the event: the session runs no turn. The model only
        sees what the handler sends, never the raw event. The handler runs on the agent's worker, before
        the turn, and the session takes no other event until it returns: keep it to a few seconds, and do
        slow work in the turn.

        The handler runs at least once per event, not exactly once: again when it raises or runs over 20
        seconds (3 attempts in all), when the worker restarts while it runs, or when the event is delivered
        again. Key anything it writes outside the session on ``event.dedup_key``, so a second run does not write
        it twice. After its last failed attempt, the event is dropped with no prompt and its delivery fails.

        Args:
            ctx: The session the event reached.
            event: The event, with its body validated as the inbound's body type.
        """

    def _for_agent(self, agent_name: str) -> Self:
        # This inbound as the agent named ``agent_name`` declares it: a built-in that marks what the agent writes
        # returns a copy that knows the name. Private: ``Agent`` calls it for every inbound it declares.
        del agent_name
        return self

    def _instructions(self) -> dict[str, str]:
        # Standing instructions, by key, that every session of an agent that declares this inbound starts with,
        # such as how to mark what the agent writes. Private: ``Agent`` adds them to its own keyed instructions.
        return {}

    def _subscription(self) -> Subscription:
        # subscription(), checked: an author's override may return anything.
        subscription = self.subscription()
        if not isinstance(subscription, Subscription):
            raise TypeError(
                f"{type(self).__qualname__}.subscription() must return a channels.Subscription, "
                f"not {type(subscription).__name__}"
            )
        return subscription

    def _to_input(self) -> InboundInput:
        # This inbound as the registration sends it. Private: a subclass must not change what is registered.
        if isinstance(self.session, ThisSession):
            raise SdkError(
                f"Agent channels= takes inbounds that start or continue sessions, with channels.per(...) or "
                f"channels.new_session(), but {type(self).__qualname__} has channels.this_session(): a session "
                "adds such an inbound with ctx.session.channels.inbounds.add(...)"
            )
        subscription = self._subscription()
        return InboundInput(
            id=self.inbound_id,
            webhook_id=subscription.webhook.id,
            match=subscription.match,
            session=self.session._to_input(),
        )

    def _to_session_input(self, inbound_id: str) -> SessionInboundInput:
        # This inbound as a session sends it to the control plane, under ``inbound_id``. Private, as _to_input.
        if not isinstance(self.session, ThisSession):
            raise InboundError(ChannelErrorCode.RULE_NOT_SESSION, inbound_id=inbound_id)
        subscription = self._subscription()
        return SessionInboundInput(
            id=inbound_id,
            webhook_id=subscription.webhook.id,
            match=subscription.match,
            session=self.session._to_input(),
        )


def inbound_body_type(inbound_type: type[Inbound[Any]]) -> Any:  # noqa: ANN401 - a type, or Any
    """The body type of an inbound class's events: ``Body`` for ``Inbound[Body]``, or ``Any``.

    For the worker: it is not part of the authoring API.
    """
    body = _body_type(inbound_type, {})
    return Any if body is None or isinstance(body, TypeVar) else body


def _body_type(klass: type, bound: dict[TypeVar, Any]) -> Any:  # noqa: ANN401 - a type, a type variable or None
    # Walk up from klass to Inbound. ``bound`` holds the type variables of klass's own parameters; each
    # parametrized base (Base[list[U]]) binds its origin's parameters afresh, with ``bound`` substituted in its
    # arguments, so Mid(Base[list[U]], Generic[U]) then Mid[Body] resolves Base's parameter to list[Body].
    metadata = getattr(klass, "__pydantic_generic_metadata__", None) or {}
    origin = metadata.get("origin")
    if origin is not None:
        parameters = origin.__pydantic_generic_metadata__.get("parameters") or ()
        bound = {
            parameter: _substitute(arg, bound)
            for parameter, arg in zip(parameters, metadata.get("args") or (), strict=False)
        }
        klass = origin
    if klass is Inbound:
        # Unparametrized: a generic base that reuses Inbound's own type variable leaves it so in the MRO.
        return bound.get(BodyT)
    for base in klass.__bases__:
        if issubclass(base, Inbound):
            return _body_type(base, bound)
    return None


def _substitute(arg: Any, bound: dict[TypeVar, Any]) -> Any:  # noqa: ANN401 - a type, or a type variable
    """``arg`` with the type variables of ``bound`` replaced, inside generic arguments, unions and Annotated."""
    if isinstance(arg, TypeVar):
        return bound.get(arg, arg)
    if not bound:
        return arg
    metadata = getattr(arg, "__pydantic_generic_metadata__", None)
    if metadata and metadata.get("parameters"):
        # A generic pydantic model left open, such as Page[T]: parametrize it.
        return arg[tuple(_substitute(parameter, bound) for parameter in metadata["parameters"])]
    origin = typing.get_origin(arg)
    args = typing.get_args(arg)
    if origin is None or not args:
        return arg
    if origin is Annotated:
        return Annotated[_substitute(args[0], bound), *args[1:]]
    substituted = tuple(_substitute(item, bound) for item in args)
    if origin is typing.Union or origin is types.UnionType:
        return typing.Union[substituted]  # noqa: UP007 - built from a tuple of types
    if isinstance(arg, types.GenericAlias):
        return types.GenericAlias(origin, substituted)
    # A typing alias, such as typing.List[T] or a Callable: it takes its arguments back by subscription.
    return arg.copy_with(substituted) if hasattr(arg, "copy_with") else arg


def inbound_event(inbound_type: type[Inbound[Any]], delivery: InboundEventDelivery) -> InboundEvent[Any]:
    """The event a delivery carries, with its body validated as the inbound class's body type.

    For the worker: it is not part of the authoring API.

    Args:
        inbound_type: The class of the inbound the delivery is for.
        delivery: What the control plane sent the session for the event.
    """
    # Pydantic caches each parametrization, so this builds the model once per body type.
    event_model = cast("type[InboundEvent[Any]]", InboundEvent.__class_getitem__(inbound_body_type(inbound_type)))
    return event_model.model_validate(
        {"event_type": delivery.event_type, "dedup_key": delivery.dedup_key, "body": delivery.body}
    )


def literal(value: str) -> str:
    """``value`` as a jmespath literal, to compare an event's field with in a ``match``.

    ```python
    match = f"event_type == 'message_posted' && event.channel == {channels.literal(self.channel)}"
    ```

    Never quote a value yourself: a value with a quote in it, written into a hand-made ``'{channel}'``, can rewrite
    the condition so that it matches every event of the webhook. The literal is the value as a JSON string between
    backticks, which matches the exact string whatever characters it has.

    Args:
        value: The string to compare with.
    """
    if not isinstance(value, str):
        raise TypeError(f"channels.literal() takes a str, not {type(value).__name__}")
    # A JSON string has no raw backtick once written as \u0060, so the literal ends where it should.
    return "`" + json.dumps(value, ensure_ascii=False).replace("`", "\\u0060") + "`"


# The registry: every concrete Inbound class a worker can rebuild a session's inbound from, by "module:QualName".
# A class is only ever found here, never imported from a path a request names.
_INBOUNDS: ClassRegistry[Inbound[Any]] = ClassRegistry("inbound")
_register = _INBOUNDS.register


InboundT = TypeVar("InboundT", bound="type[Inbound[Any]]")


def _public_path(path: str) -> Callable[[InboundT], InboundT]:
    """Key a built-in by its public path instead of where it is defined.

    A session stores its inbounds by class path for as long as it lives: a built-in keeps one path whatever module
    defines it.
    """
    return _INBOUNDS.public_path(path)


def freeze_registry() -> None:
    """Take the copies of the registries that ``rebuild`` and ``rebuild_outbound`` read: every inbound and outbound
    class imported so far.

    For the worker, once it has imported the agent's code, and the local runtime, at ``start_session``. A class
    imported later, such as inside a tool, is not in the copy: ``rebuild`` refuses it.
    """
    freeze_all()


def class_path(inbound: Inbound[Any]) -> str:
    """The registry key of ``inbound``'s class: ``module:QualName``, or a built-in's public path.

    Raises:
        ChannelError: ``unknown_class``, when the class has no key: defined in a function, without a type, or
            replaced by another class of the same path; or, once the registry is frozen, when it is not the class
            the frozen copy has, so that ``rebuild`` would not build it.
    """
    path, problem = _INBOUNDS.path_problem(type(inbound))
    if path is None:
        raise InboundError(ChannelErrorCode.UNKNOWN_CLASS, problem, inbound_id=_reported_id(inbound))
    return path


def _reported_id(inbound: Inbound[Any]) -> str | None:
    # The id an error names: the default one too, unless the inbound has none (no type, or a set in its fields).
    try:
        return inbound.inbound_id
    except (TypeError, ValueError):
        return inbound.id


def _fields(inbound: Inbound[Any]) -> JsonObject:
    return fields_json(inbound, "inbound")


def worker_form(inbound: Inbound[Any]) -> ClassInbound:
    """What a session stores of ``inbound``, and the worker rebuilds it from: its class path and fields.

    Raises:
        ChannelError: ``rule_not_session`` when its rule is not ``channels.this_session()``, ``unknown_class`` when
            its class is not in the registry, ``too_large`` when the form is over 8 KiB of JSON.
        ValueError: when the fields do not build the same inbound again, or hold a set.
    """
    if not isinstance(inbound.session, ThisSession):
        raise InboundError(ChannelErrorCode.RULE_NOT_SESSION, inbound_id=_reported_id(inbound))
    form = ClassInbound(class_path=class_path(inbound), fields=_fields(inbound))
    dumped = form.model_dump_json()
    if len(dumped.encode()) > SESSION_INBOUND_FORM_MAX_BYTES:
        raise InboundError(
            ChannelErrorCode.TOO_LARGE,
            f"The inbound is over {SESSION_INBOUND_FORM_MAX_KIB} KiB of JSON: give it shorter fields.",
            inbound_id=_reported_id(inbound),
        )
    check_round_trip(inbound, ClassInbound.model_validate_json(dumped).fields, "inbound")
    return form


def rebuild(form: ClassInbound, *, agent_name: str) -> Inbound[Any]:
    """The inbound ``form`` describes, built from the frozen registry only, as the agent named ``agent_name`` holds it.

    A session's own inbound is stored as its class and fields, which leave out what the agent binds, such as the name
    a GitHub built-in marks with (``Inbound._for_agent``): each place that builds it again binds it here.

    Raises:
        ChannelError: ``unknown_class`` when the class path is not in the registry's copy, or no copy was taken.
        pydantic.ValidationError: when the fields do not validate.
    """
    cls = _INBOUNDS.lookup(form.class_path)
    if cls is None:
        raise InboundError(
            ChannelErrorCode.UNKNOWN_CLASS,
            f"No inbound class {form.class_path!r} on this worker: define it at module level, in a module the "
            "agent's code imports.",
        )
    return cls.model_validate(form.fields)._for_agent(agent_name)


def session_inbound_id(inbound: Inbound[Any]) -> str:
    """The id of a session's own inbound: ``id``, or ``type``, ``#`` and 8 hex characters of a hash of the other
    fields.

    The class path is not hashed, so moving the class to another module keeps the id (but a live session rebuilds
    its inbound by class path, see ``SessionInbounds.add``). Nor are the top-level fields left at their default, so
    adding a top-level field with a default keeps the id too. Changing a default keeps the id of an inbound that
    leaves the field at its default, and changes the id of one that sets the field to the old or the new default.
    Adding a field to a nested model such as ``Webhook`` changes it.

    Raises:
        ValueError: when the fields hold a set, whose order would change the id from one process to the next.
    """
    if inbound.id is not None:
        return inbound.id
    return hashed_id(_inbound_type(inbound), hashed_fields(inbound, "inbound"), INBOUND_ID_MAX_LENGTH)


def _inbound_type(inbound: Inbound[Any]) -> str:
    inbound_type = getattr(type(inbound), "type", None)
    if inbound_type is None:
        raise TypeError(f"{type(inbound).__qualname__} sets no type: give it a class attribute type = '...'")
    return inbound_type


def _check_type(cls: type[Inbound[Any]]) -> None:
    inbound_type = cls.__dict__["type"]
    if (
        not isinstance(inbound_type, str)
        or len(inbound_type) > INBOUND_ID_MAX_LENGTH
        or not _TYPE_PATTERN.fullmatch(inbound_type)
    ):
        raise TypeError(
            f"{cls.__qualname__}.type must be a string of letters, digits and '_.:-', starting with a letter or "
            f"a digit, at most {INBOUND_ID_MAX_LENGTH} characters, such as 'mattermost.posts'; got {inbound_type!r}"
        )


class MatchInbound(Inbound[dict[str, Any]]):
    """An inbound that takes the events of one webhook that a fixed condition selects: the base of the built-ins.

    A built-in sets ``match`` and handles ``receive``. Not exported: authors subclass a built-in, or ``Inbound``.
    """

    webhook: Webhook
    """The Triggers webhook the built-in's events arrive on."""

    match: ClassVar[str]
    """The jmespath condition on the webhook's events that this built-in takes. Set it in a subclass to take other
    events, such as ``match = f"({slack.Reactions.match}) || event_type == 'reaction_removed'"``. A condition of
    your own may overlap another built-in's, and then an event reaches both."""

    def subscription(self) -> Subscription:
        """The events of ``webhook`` this built-in takes: those ``match`` selects."""
        return Subscription(webhook=self.webhook, match=self.match)


__all__ = [
    "Inbound",
    "InboundContext",
    "InboundEvent",
    "InboundSession",
    "InboundState",
    "MatchInbound",
    "Subscription",
    "Webhook",
    "class_path",
    "freeze_registry",
    "inbound_body_type",
    "inbound_event",
    "literal",
    "rebuild",
    "worker_form",
]
