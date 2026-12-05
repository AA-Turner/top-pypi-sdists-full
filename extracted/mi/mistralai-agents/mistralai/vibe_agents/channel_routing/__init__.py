"""Where an inbound event goes: which of an agent's inbounds it reaches, and which Session it reaches there.

It is written for two callers: the control plane's router in production, and ``agents.testing.channels``
in-process, so that a test cannot pass on a rule the control plane would route differently. It reads only the
wire types of a declaration (``agents_client.api_models``) and the event, never authoring code:

- **Which inbounds:** Triggers keeps one trigger per inbound, whose filters are the inbound's ``match``, and
  sends one delivery per trigger that fires. An event that matches several inbounds of an agent reaches each of
  them. ``inbound_fires`` answers what Triggers answers for one trigger, so the
  in-process path, which has no Triggers, delivers the same events.
- **Which Session:** ``routing_key`` evaluates a ``per`` rule's key on the event, and ``decide`` turns the rule
  and the state of the key's route into a decision: open a Session, continue it, replace an ended one, or drop
  the event. An event whose key has no usable value (null, empty, not a string or a number, too long, or an
  expression that fails on it) gives ``InvalidRoutingKey`` and reaches no Session: it is never folded into
  another event's.

Every function takes the event as Triggers evaluates filters on it: its webhook's provider, Triggers' event type,
and the provider body, which ``decode_body`` decodes from the bytes Triggers delivers as Triggers does: from JSON,
except Slack's slash commands, view submissions and block actions, which Slack posts as a form. Expressions read
that body with ``event_type`` at its top level when the body has no such field, as Triggers'
``build_filterable_event_data`` builds it.

Each function is pure: the controller and the in-process hub keep their own routing table, and only tell
``route`` the state of a key. The tables of cases both must agree on are the SDK's test data, in
``tests/fixtures/channel_routing_cases.json``.
"""

import json
import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING, Any, Final
from urllib.parse import parse_qsl
from uuid import UUID

from jmespath.exceptions import JMESPathError

from mistralai.vibe_agents.session_workflow.inbound import (
    INBOUND_ROUTING_KEY_MAX_LENGTH,
    check_expression,
    compiled_jmespath,
)

if TYPE_CHECKING:
    from mistralai.vibe_agents.agents_client.api_models import (
        InboundInput,
        NewSessionRuleInput,
        PerSessionRuleInput,
    )

# Event kinds that reach only a trigger whose filters name them, per webhook provider: Triggers'
# ``_OPT_IN_EVENT_TYPES``, from ``webhook_provider_contracts.slack.SlackEventKind``. Triggers checks that the kind
# appears anywhere in the filters' text, and so does ``_is_opted_in``. Other providers, such as a custom webhook
# whose event type comes from its body, opt nothing in.
_OPT_IN_EVENT_TYPES: Final[Mapping[str, frozenset[str]]] = {"slack": frozenset({"slash_command", "view_submission"})}

# Event kinds a provider posts as a form, not JSON, per webhook provider: Triggers' ``_FORM_EVENT_TYPES``. Every
# opt-in kind is one of them.
_FORM_EVENT_TYPES: Final[Mapping[str, frozenset[str]]] = {
    "slack": frozenset({"slash_command", "view_submission", "block_actions"})
}


def decode_body(raw: bytes, *, provider: str, event_type: str | None) -> dict[str, Any] | None:
    """The object a ``match`` and a key read from an event's raw bytes, as Triggers' ``build_filterable_event_data``
    builds it before it evaluates filters: the decoded body, with ``event_type`` at its top level unless it has one.
    None when they decode to no object (a form that is not UTF-8, or JSON that does not parse or is not an object), so
    no trigger fires on it.

    Triggers form-decodes the kinds Slack posts as a form (its slash commands, view submissions and block actions):
    a slash command is its flat fields, and an interaction the JSON object in its ``payload`` field. Every other body
    is decoded from JSON, whatever its content type.
    """
    decoded = _decode_form(raw) if _is_form_kind(provider=provider, event_type=event_type) else _decode_json(raw)
    if decoded is None:
        return None
    return filterable_body(decoded, event_type)


def _is_opt_in_kind(*, provider: str, event_type: str | None) -> bool:
    """Whether events of this kind reach only a trigger that opts in to them."""
    return event_type in _OPT_IN_EVENT_TYPES.get(provider, frozenset())


def _is_form_kind(*, provider: str, event_type: str | None) -> bool:
    """Whether the provider posts events of this kind as a form, which Triggers form-decodes."""
    return event_type in _FORM_EVENT_TYPES.get(provider, frozenset())


def _decode_form(raw: bytes) -> dict[str, Any] | None:
    try:
        # A repeated field keeps its last value, as in Triggers.
        fields = dict(parse_qsl(raw.decode(), keep_blank_values=True))
    except UnicodeDecodeError:
        return None
    if "payload" in fields:
        return _decode_json(fields["payload"])
    return fields


def _decode_json(raw: str | bytes) -> dict[str, Any] | None:
    # Bytes go to ``json.loads`` as they are, as in Triggers: it reads UTF-16 and UTF-32 JSON too, and raises
    # ``RecursionError`` on JSON nested too deep, on which Triggers fails first, so no trigger fires on it.
    try:
        decoded = json.loads(raw)
    except ValueError:
        return None
    return decoded if isinstance(decoded, dict) else None


def filterable_body(body: Mapping[str, Any], event_type: str | None) -> dict[str, Any]:
    """The object a ``match`` and a key read: the body, with ``event_type`` at its top level unless it has one
    already, as Triggers' ``build_filterable_event_data`` builds it. The caller's body is left unchanged."""
    data = dict(body)
    if event_type is not None:
        data.setdefault("event_type", event_type)
    return data


def _is_opted_in(match: str, *, provider: str, event_type: str | None) -> bool:
    """Whether a trigger filtered by ``match`` may receive an event of this kind at all: Slack's slash commands and
    view submissions reach only a trigger whose filters name them, as text."""
    if event_type is None or not _is_opt_in_kind(provider=provider, event_type=event_type):
        return True
    return event_type in match


def _matches_filter(match: str, data: Mapping[str, Any]) -> bool:
    """Triggers' ``matches_filter``: the expression's result as a Python truth value, so ``0`` does not match. An
    expression that fails on this event with a jmespath error does not match either. Any other error propagates,
    as it does in Triggers, which then retries the event."""
    try:
        return bool(compiled_jmespath(match).search(data))
    except JMESPathError:
        return False


def inbound_fires(match: str, *, provider: str, event_type: str | None, body: object) -> bool:
    """Whether the trigger of an inbound with this ``match`` fires on an event, as Triggers decides it.

    ``provider`` is the webhook's provider, as Triggers names it (``"slack"``, ``"github"``, ``"custom"``, ...).
    ``body`` is the decoded provider body. One that is not a JSON object fires no trigger, since every inbound's
    trigger has filters.
    """
    if not isinstance(body, Mapping):
        return False
    return _is_opted_in(match, provider=provider, event_type=event_type) and _matches_filter(
        match, filterable_body(body, event_type)
    )


def matching_inbounds(
    inbounds: Sequence["InboundInput"], *, webhook_id: UUID, provider: str, event_type: str | None, body: object
) -> list["InboundInput"]:
    """The inbounds an event from ``webhook_id`` reaches, in declaration order: each one whose trigger fires gets
    its own delivery. Empty when it matches none."""
    return [
        inbound
        for inbound in inbounds
        if inbound.webhook_id == webhook_id
        and inbound_fires(inbound.match, provider=provider, event_type=event_type, body=body)
    ]


# What evaluating an expression that parses can raise on a body: jmespath's type errors, and the Python errors some
# of its functions let through on values of an unexpected type (an ordering comparison or ``max_by`` between a string
# and a number, ``contains`` searching a string for a number, ``ceil`` of NaN).
_EVALUATION_ERRORS: Final = (JMESPathError, TypeError, ValueError, OverflowError)


@dataclass(frozen=True, slots=True)
class InvalidRoutingKey:
    """The event gives the rule's key no value a Session can be named by, so it reaches no Session."""

    detail: str


def routing_key(expression: str, *, event_type: str | None, body: object) -> str | InvalidRoutingKey:
    """The value of a ``per`` rule's key for one event: a string, or a number in its JSON form.

    A null, empty, boolean, non-finite or structured value, one longer than a routing key may be, one with a NUL
    character, an expression that fails on this event, or a body that is not a JSON object gives
    ``InvalidRoutingKey``.
    """
    if not isinstance(body, Mapping):
        return InvalidRoutingKey(detail=f"the routing key {expression!r} has no JSON object to read on this event")
    try:
        value = compiled_jmespath(expression).search(filterable_body(body, event_type))
    except _EVALUATION_ERRORS as error:
        return InvalidRoutingKey(detail=f"the routing key {expression!r} does not evaluate on this event: {error}")
    # A bool is an int in Python, but true and false name no Session.
    if isinstance(value, bool) or not isinstance(value, str | int | float):
        return InvalidRoutingKey(detail=f"the routing key {expression!r} gives no string or number for this event")
    # NaN and the infinities have no JSON form: json.dumps would fold distinct values into one key.
    if isinstance(value, float) and not math.isfinite(value):
        return InvalidRoutingKey(detail=f"the routing key {expression!r} gives no finite number for this event")
    key = value if isinstance(value, str) else json.dumps(value)
    if not key:
        return InvalidRoutingKey(detail=f"the routing key {expression!r} is empty for this event")
    if len(key) > INBOUND_ROUTING_KEY_MAX_LENGTH:
        return InvalidRoutingKey(
            detail=(
                f"the routing key {expression!r} is longer than {INBOUND_ROUTING_KEY_MAX_LENGTH} characters "
                "for this event"
            )
        )
    # The router stores the key in a Postgres text column, which cannot hold NUL.
    if "\x00" in key:
        return InvalidRoutingKey(detail=f"the routing key {expression!r} contains a NUL character for this event")
    return key


class RouteState(StrEnum):
    """What the routing table holds for an event's key."""

    ABSENT = "absent"
    """No Session holds the key."""
    HELD = "held"
    """A Session holds the key and has not ended, or its start is in flight."""
    ENDED = "ended"
    """The key's Session has ended: completed, failed or terminated."""


class RouteDecision(StrEnum):
    """What the router does with one event, for one inbound."""

    OPEN = "open"
    """Start a Session for the event and, for a ``per`` rule, record it as the key's."""
    CONTINUE = "continue"
    """Deliver the event to the Session that holds its key."""
    REPLACE = "replace"
    """The key's Session has ended: start the key's next Session for the event."""
    DROP = "drop"
    """The rule creates no Session and no live Session holds the key: the event reaches none."""


def decide(rule: "PerSessionRuleInput", state: RouteState) -> RouteDecision:
    """Open, continue, replace or drop, for a ``per`` rule and the state of the event's key."""
    match state:
        case RouteState.ABSENT:
            return RouteDecision.OPEN if rule.create else RouteDecision.DROP
        case RouteState.HELD:
            # Held includes a start in flight, so a reply that beats its mention's start still reaches it.
            return RouteDecision.CONTINUE
        case RouteState.ENDED:
            return RouteDecision.REPLACE if rule.create else RouteDecision.DROP


@dataclass(frozen=True, slots=True)
class Route:
    """Where one event goes, for one inbound."""

    decision: RouteDecision
    key: str | None
    """The event's routing key; None for a ``new_session`` rule."""


def route(
    rule: "PerSessionRuleInput | NewSessionRuleInput",
    *,
    event_type: str | None,
    body: object,
    state_of: Callable[[str], RouteState],
) -> Route | InvalidRoutingKey:
    """The decision for one event that reached an inbound with this rule: a ``new_session`` rule always opens, a
    ``per`` rule goes by ``routing_key`` and ``decide``.

    ``state_of`` reads the routing table for a key; it is not called for a ``new_session`` rule, or for an event
    with no valid key.
    """
    if rule.rule == "new_session":
        return Route(decision=RouteDecision.OPEN, key=None)
    key = routing_key(rule.key, event_type=event_type, body=body)
    if isinstance(key, InvalidRoutingKey):
        return key
    return Route(decision=decide(rule, state_of(key)), key=key)


__all__ = [
    "InvalidRoutingKey",
    "Route",
    "RouteDecision",
    "RouteState",
    "check_expression",
    "decide",
    "decode_body",
    "filterable_body",
    "inbound_fires",
    "matching_inbounds",
    "route",
    "routing_key",
]
