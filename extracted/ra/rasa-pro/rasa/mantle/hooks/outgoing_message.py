"""Runtime helper for outgoing-text hooks."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping, Optional, cast

from rasa.mantle.content.responses import ResponseButton
from rasa.mantle.hooks.constants import POINT_OUTGOING_MESSAGE
from rasa.mantle.hooks.exceptions import HookRejection
from rasa.mantle.hooks.payloads import ChannelInfo, OutgoingMessagePayload
from rasa.mantle.hooks.registry import HookRegistry
from rasa.mantle.hooks.runner import run_modify_hook, run_observers


@dataclass(frozen=True)
class OutgoingMessageDecision:
    """Result of applying outgoing-text hooks to one text: a message or a sentence."""

    text: str
    rejected: bool = False
    response_message: Optional[str] = None


@dataclass(frozen=True)
class OutgoingRejectionFallback:
    """User-visible text after ``HookRejection`` at the outgoing-text point."""

    text: str
    buttons: tuple[ResponseButton, ...] = ()
    variant_metadata: Mapping[str, Any] | None = None
    custom: Mapping[str, Any] | None = None
    response_name: Optional[str] = None


def has_outgoing_message_hooks(registry: HookRegistry) -> bool:
    """Return whether an outgoing-text observer or modifier applies.

    The shipped default modifier counts when no builder hook is registered,
    unless that shipped hook was disabled.
    """
    return bool(
        registry.observers(POINT_OUTGOING_MESSAGE)
        or registry.effective_modifier(POINT_OUTGOING_MESSAGE) is not None
    )


class OutgoingDelivery(Enum):
    """How a model reply reaches the user, given the outgoing hooks."""

    BY_TOKEN = "by_token"
    """Tokens go straight to the channel, so nothing can rewrite or reject them.

    No project modifier applies. Observers still run once on the finished reply,
    after its tokens were sent.
    """

    BY_REPLY = "by_reply"
    """Tokens are held until the reply is complete, then the hooks run on it once."""

    BY_SENTENCE = "by_sentence"
    """Tokens are grouped into sentences, and the hooks run on each sentence."""


def outgoing_delivery(registry: HookRegistry) -> OutgoingDelivery:
    """Return how a model reply is delivered with the registry's hooks.

    Only a project hook changes the delivery. The shipped default is a
    pass-through, so it never holds tokens: holding them would delay the first
    words of every reply for a hook that changes nothing. A project hook holds
    the reply and sees it once, or sentence by sentence when it opted in with
    ``stream_by_sentence=True``.

    Args:
        registry: The hooks of the agent.
    """
    modifier = registry.modifier(POINT_OUTGOING_MESSAGE)
    if modifier is None:
        return OutgoingDelivery.BY_TOKEN
    if modifier.stream_by_sentence:
        return OutgoingDelivery.BY_SENTENCE
    return OutgoingDelivery.BY_REPLY


def _outgoing_payload(
    text: str, *, sender_id: str, channel: ChannelInfo, is_voice: bool
) -> OutgoingMessagePayload:
    return OutgoingMessagePayload(
        sender_id=sender_id,
        channel=channel,
        text=text,
        is_voice=is_voice,
    )


def observe_outgoing_message(
    registry: HookRegistry,
    text: str,
    *,
    sender_id: str,
    channel: ChannelInfo,
    is_voice: bool,
) -> None:
    """Fire the ``on_outgoing_message`` observers for a text that is being delivered.

    Call this when the text is about to be sent, so an observer never sees a text
    that the turn drops.
    """
    if registry.observers(POINT_OUTGOING_MESSAGE):
        run_observers(
            registry,
            POINT_OUTGOING_MESSAGE,
            _outgoing_payload(
                text, sender_id=sender_id, channel=channel, is_voice=is_voice
            ),
        )


async def apply_outgoing_message_hooks(
    registry: HookRegistry,
    text: str,
    *,
    sender_id: str,
    channel: ChannelInfo,
    is_voice: bool,
    observe: bool = True,
) -> OutgoingMessageDecision:
    """Run outgoing hooks once on one text: a whole message or one sentence.

    Rejection is explicit. Unexpected modifier failures, timeouts, and invalid
    return values fail open and preserve the original text. Observers run here
    unless *observe* is ``False``; the caller then fires them with
    :func:`observe_outgoing_message` when the text is delivered.
    """
    modifier = registry.effective_modifier(POINT_OUTGOING_MESSAGE)
    if not registry.observers(POINT_OUTGOING_MESSAGE) and modifier is None:
        return OutgoingMessageDecision(text=text)

    payload = _outgoing_payload(
        text, sender_id=sender_id, channel=channel, is_voice=is_voice
    )
    if observe:
        run_observers(registry, POINT_OUTGOING_MESSAGE, payload)
    result = await run_modify_hook(modifier, POINT_OUTGOING_MESSAGE, payload)

    if isinstance(result.control_flow, HookRejection):
        return OutgoingMessageDecision(
            text=text,
            rejected=True,
            response_message=result.control_flow.response_message,
        )

    modified = cast(OutgoingMessagePayload, result.payload)
    return OutgoingMessageDecision(text=modified.text)
