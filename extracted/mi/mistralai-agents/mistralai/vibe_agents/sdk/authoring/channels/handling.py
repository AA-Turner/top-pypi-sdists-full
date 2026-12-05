"""Run one inbound's handler on one event: the prompt it sends, or a drop, and the session state it leaves.

``run_inbound_handler`` does no I/O of its own and needs no Temporal: a served or deployed session runs it in
one local activity per event (``sdk.app.worker.inbound_handlers``), and an in-process session can call it as
is, then send the prompt to the session.
"""

from __future__ import annotations

import copy
import json
import re
from collections.abc import Iterator, MutableMapping
from typing import Any

from pydantic import BaseModel, ConfigDict, JsonValue, TypeAdapter, ValidationError

from mistralai.vibe_agents.session_workflow.commands import MESSAGE_CONTEXT_MAX_LENGTH
from mistralai.vibe_agents.session_workflow.inbound import InboundEventDelivery

from .inbound import Inbound, InboundEvent, InboundSession, InboundState, inbound_event


class InboundHandlerError(ValueError):
    """A handler broke the handler contract, such as sending two prompts for one event. Retrying cannot help."""


class InboundOutcome(BaseModel):
    """What a handler did with one event."""

    model_config = ConfigDict(frozen=True)

    prompt: str | None = None
    """The prompt the handler sent, which becomes a Turn, or None when it dropped the event."""
    context: str | None = None
    """Text the model reads just before the prompt, not as the user's message, such as what a webhook's
    sender wrote. None when the handler sent none."""
    state: dict[str, JsonValue] | None = None
    """The session's handler state after the handler returned, or None when the handler left it unchanged."""


class _CapturedSession(InboundSession):
    """The session as a handler sees it: ``send_message`` records the prompt; the host sends it after."""

    def __init__(self) -> None:
        self.prompt: str | None = None
        self.context: str | None = None

    async def send_message(self, content: str, *, context: str | None = None) -> None:
        if not isinstance(content, str):
            raise InboundHandlerError(
                f"ctx.session.send_message() takes the prompt as a str, not {type(content).__name__}"
            )
        if not content.strip():
            raise InboundHandlerError(
                "ctx.session.send_message() needs a prompt with text; return without sending to drop"
            )
        if self.prompt is not None:
            raise InboundHandlerError("a handler sends at most one prompt per event: send_message was called twice")
        if context is not None:
            if not isinstance(context, str):
                raise InboundHandlerError(
                    f"ctx.session.send_message(context=...) takes a str, not {type(context).__name__}"
                )
            if len(context) > MESSAGE_CONTEXT_MAX_LENGTH:
                raise InboundHandlerError(
                    f"ctx.session.send_message(context=...) takes at most {MESSAGE_CONTEXT_MAX_LENGTH} characters, "
                    f"got {len(context)}: shorten it before sending"
                )
            # After the check: the limit is on what the handler wrote, which escaping lengthens by a character a tag.
            context = _escape_context(context)
        self.prompt = content
        # A context with no text is none: the Harness refuses a blank context block, which would drop the prompt.
        self.context = context if context is not None and context.strip() else None


# The tag the Harness closes a context block with. Text that writes it would end the block early, and what follows
# would read as the user's own words.
_CONTEXT_CLOSE = re.compile(r"</(?=context)", re.IGNORECASE)


def _escape_context(context: str) -> str:
    r"""Escape every ``</Context``, in any case, as ``<\/Context``: a context cannot close its own block."""

    return _CONTEXT_CLOSE.sub(r"<\/", context)


_JSON_VALUE: TypeAdapter[JsonValue] = TypeAdapter(JsonValue)
_JSON_KINDS = "str, int, finite float, bool, None, and lists and dicts of them"


def _json_problem(value: object) -> str | None:
    """Why ``value`` is not JSON a session can keep as it is, or None when it is."""
    try:
        # Strict, so a value pydantic would convert (a tuple to a list) is refused, not kept as it is.
        _JSON_VALUE.validate_python(value, strict=True)
    except ValidationError as error:
        first = error.errors()[0]
        return f"{first['msg']} at {list(first['loc'])}" if first["loc"] else first["msg"]
    try:
        # A NaN or an infinite float passes as a float, but JSON has neither: it would come back as null.
        json.dumps(value, allow_nan=False)
    except ValueError:
        return "a NaN or infinite float"
    return None


class _State(MutableMapping[str, JsonValue]):
    """The ``InboundState`` a handler gets: the session's values, by key."""

    __slots__ = ("_values",)
    _values: dict[str, JsonValue]

    def __init__(self, values: dict[str, JsonValue]) -> None:
        self._values = values

    def __getitem__(self, key: str) -> JsonValue:
        return self._values[key]

    def __setitem__(self, key: str, value: JsonValue) -> None:
        # Checked here, so a value that is not JSON fails on the line that sets it, not after the handler returned.
        problem = _json_problem(value)
        if problem is not None:
            raise InboundHandlerError(
                f"ctx.state[{key!r}] takes JSON: {_JSON_KINDS}; got {type(value).__name__} ({problem})"
            )
        self._values[key] = value

    def __delitem__(self, key: str) -> None:
        del self._values[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self._values)

    def __len__(self) -> int:
        return len(self._values)

    def __repr__(self) -> str:
        return f"InboundState({self._values!r})"


class _Context:
    """The ``InboundContext`` a handler gets with each event."""

    def __init__(self, session: _CapturedSession, state: dict[str, JsonValue], *, starts_session: bool) -> None:
        self._session = session
        self._state = state
        self._starts_session = starts_session

    @property
    def session(self) -> InboundSession:
        return self._session

    @property
    def starts_session(self) -> bool:
        return self._starts_session

    @property
    def state(self) -> InboundState:
        return _State(self._state)


async def run_inbound_handler(
    inbound: Inbound[Any],
    delivery: InboundEventDelivery,
    *,
    state: dict[str, JsonValue] | None = None,
    starts_session: bool = False,
) -> InboundOutcome:
    """Run ``inbound``'s handler on the event ``delivery`` carries.

    Args:
        inbound: The inbound the event is for, as the agent declares it.
        delivery: The event, as the control plane delivers it.
        state: The session's handler state, as the last handler that returned left it. Not changed.
        starts_session: Whether this event starts the session for its handlers (``ctx.starts_session``).

    Returns:
        The prompt the handler sent, or a drop, with the new handler state when the handler changed it.

    Raises:
        pydantic.ValidationError: The event's body is not of the inbound's body type.
        InboundHandlerError: The handler sent an empty prompt, a prompt or context that is not a str, a context
            over the limit, or two prompts, or left a value in its state that is not JSON.
        Exception: Whatever the handler raised. The state it changed is not kept.
    """
    event = inbound_event(type(inbound), delivery)
    return await run_inbound_handler_on_event(inbound, event, state=state, starts_session=starts_session)


async def run_inbound_handler_on_event(
    inbound: Inbound[Any],
    event: InboundEvent[Any],
    *,
    state: dict[str, JsonValue] | None = None,
    starts_session: bool = False,
) -> InboundOutcome:
    """``run_inbound_handler`` on an event already parsed with ``inbound_event``."""
    before: dict[str, JsonValue] = state if state is not None else {}
    # The handler works on a copy, so a handler that raises leaves the session's state as it was.
    working = copy.deepcopy(before)
    session = _CapturedSession()
    await inbound.receive(_Context(session, working, starts_session=starts_session), event)
    # ``ctx.state`` checks what is set in it, but not what is added to a list or a dict it holds.
    problem = _json_problem(working)
    if problem is not None:
        raise InboundHandlerError(f"ctx.state holds a value that is not JSON ({problem}): it takes {_JSON_KINDS}")
    # Compared as JSON: Python finds 1, 1.0 and True equal, which JSON tells apart.
    changed = json.dumps(working, sort_keys=True) != json.dumps(before, sort_keys=True)
    return InboundOutcome(prompt=session.prompt, context=session.context, state=working if changed else None)


__all__ = ["InboundHandlerError", "InboundOutcome", "run_inbound_handler", "run_inbound_handler_on_event"]
