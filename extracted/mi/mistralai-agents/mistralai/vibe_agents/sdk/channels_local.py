"""Deliver one Channels event to one in-process session: run the inbound's handler, then apply what it did.

The controller's router delivers an event to a served agent's session workflow, which runs the inbound's handler in
a local activity and admits its prompt to the session (``session_binding``). An in-process session has no workflow:
this module does that half of the work for it. It does no routing and keeps no dedup: its caller, such as the test
hub (``channels_testing``), knows which session the event is for, and whether the session already handled it.

The work comes in two steps:

- ``run_handler`` runs the handler as a served agent's activity (``inbound_handlers``) does, for a caller without
  Temporal: up to ``INBOUND_HANDLER_ATTEMPTS`` attempts of ``INBOUND_HANDLER_TIMEOUT`` each, with no wait between
  them. A refused event, one whose body is not of the inbound's body type or whose handler broke the handler
  contract, is not retried. A caller that runs the handler in that activity instead gets its outcome from there, and
  passes it to ``apply``. Unlike the activity, ``run_handler`` does not drop the opening event of a session for a
  rule that creates none (``per(..., create=False)``): routing such an event is the caller's job.
- ``apply`` applies the outcome to a ``LocalSession``: it drops an event whose ``ctx.state`` or prompt the session
  could not take, saves the handler's state, and admits the prompt. It returns once the session took the prompt,
  without waiting for the turn. When the session refuses the prompt, the state is put back, so the next delivery of
  the event starts from the state it had. Applying an outcome twice admits one message: the message is named after
  the event.

The limits are a served session's, except two: the 256 KiB a session saves in all, its hooks' values included, is
not checked, and the 1 MiB a session takes in one message counts only the prompt and its context. So an event a
served agent drops for them may run here, never the other way round.

The caller handles one event per session at a time, from ``run_handler`` until ``apply`` returns, as a served session
holds its inbound lock: each handler reads the state the one before it left.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import timedelta
from typing import TYPE_CHECKING, Any

from pydantic import JsonValue

from mistralai.vibe.harness.runtime.session.intake import DEFAULT_SESSION_INTAKE_LIMITS
from mistralai.vibe_agents.sdk.app.worker.inbound_handlers import INBOUND_HANDLER_ATTEMPTS, INBOUND_HANDLER_TIMEOUT
from mistralai.vibe_agents.sdk.app.worker.inbound_ledger import DropEvent, after_handler
from mistralai.vibe_agents.sdk.assembly.stateful import MAX_VALUE_BYTES, _json_size
from mistralai.vibe_agents.sdk.authoring.channels.handling import (
    InboundHandlerError,
    InboundOutcome,
    run_inbound_handler_on_event,
)
from mistralai.vibe_agents.sdk.authoring.channels.inbound import Inbound, inbound_event
from mistralai.vibe_agents.sdk.authoring.errors import SdkError
from mistralai.vibe_agents.sdk.authoring.tool_errors import call_is_cancelling
from mistralai.vibe_agents.session_workflow.inbound import InboundEventDelivery, inbound_event_key

if TYPE_CHECKING:
    from mistralai.vibe_agents.sdk.client.handles import Session, Turn


@dataclass(slots=True)
class LocalSession:
    """An in-process session that inbound events reach, with the state its handlers share (``ctx.state``)."""

    handle: Session
    state: dict[str, JsonValue] = field(default_factory=dict)


@dataclass(frozen=True, slots=True, kw_only=True)
class Applied:
    """What ``apply`` did with an outcome: the turn its prompt started or joined, or why it dropped the event."""

    turn: Turn | None = None
    """The turn the prompt started or joined, or None when the event was dropped."""
    detail: str | None = None
    """Why the event was dropped, when the session could not take the handler's ``ctx.state`` or prompt. None when
    the handler sent no prompt, and when the prompt was admitted."""


async def run_handler(
    inbound: Inbound[Any],
    delivery: InboundEventDelivery,
    *,
    state: dict[str, JsonValue] | None,
    starts_session: bool,
    timeout: timedelta = INBOUND_HANDLER_TIMEOUT,
) -> InboundOutcome:
    """Run the inbound's handler on one event, as a served agent's handler activity does.

    Args:
        inbound: The inbound the event is for.
        delivery: The event, as the router delivers it.
        state: The session's ``ctx.state``, or None for a session that has none yet. The handler works on a copy.
        starts_session: Whether the event opens the session, which the handler reads as ``ctx.starts_session``.
        timeout: How long each attempt may run.

    Raises:
        pydantic.ValidationError: The event's body is not of the inbound's body type. Not retried.
        ValueError: The handler sent an empty prompt, two prompts, or a context over the limit, or left a
            ``ctx.state`` value that is not a JSON type (not retried); or its prompt or state could not be encoded as
            JSON (a lone surrogate) on its last attempt.
        TimeoutError: The handler outlasted each of its attempts.
        RuntimeError: The handler raised ``asyncio.CancelledError`` itself on its last attempt.
        Exception: What the handler raised on its last attempt.
    """
    # Parsed apart from the handler, as the worker does: a body that is not of the body type is never retried.
    event = inbound_event(type(inbound), delivery)
    attempt = 1
    while True:
        try:
            async with asyncio.timeout(timeout.total_seconds()):
                try:
                    outcome = await run_inbound_handler_on_event(
                        inbound, event, state=state, starts_session=starts_session
                    )
                except asyncio.CancelledError as cancelled:
                    if call_is_cancelling():
                        # The caller was cancelled, or the attempt timed out: not the handler's own error.
                        raise
                    # A CancelledError the handler raised itself fails the attempt, as any other error does.
                    raise RuntimeError(f"The handler raised {cancelled!r}") from cancelled
                # A served agent's activity returns the outcome as JSON. An outcome it cannot encode, such as text with
                # a lone surrogate, fails the attempt there, so it fails it here too.
                outcome.model_dump_json()
                return outcome
        except InboundHandlerError:
            raise
        except Exception as error:
            if attempt >= INBOUND_HANDLER_ATTEMPTS:
                error.add_note(
                    f"The handler failed on each of its {INBOUND_HANDLER_ATTEMPTS} attempts, of "
                    f"{timeout.total_seconds():g} seconds each, as a served agent runs it."
                )
                raise
            attempt += 1


def too_large(outcome: InboundOutcome) -> str | None:
    """Why a session cannot save the state the handler left or take its prompt, or None when it can."""
    if outcome.state is not None:
        state_size = _json_size(outcome.state)
        if state_size > MAX_VALUE_BYTES:
            return (
                f"the handler left a ctx.state of {state_size} bytes, over the {MAX_VALUE_BYTES} bytes a session "
                "saves: a served agent drops the event"
            )
    if outcome.prompt is None:
        return None
    # An in-process session admits a message without a served worker's intake byte check, so it is checked here.
    # Only prompt and context count: this may admit a message a served agent drops by a few hundred bytes, never
    # drop one it takes.
    size = _json_size(outcome.prompt)
    if outcome.context is not None:
        size += _json_size(outcome.context)
    limit = DEFAULT_SESSION_INTAKE_LIMITS.pending_bytes
    if size <= limit:
        return None
    return (
        f"the handler sent a prompt of {size} bytes, over the {limit} bytes a session takes in one message: a "
        "served agent drops the event"
    )


async def admit(handle: Session, delivery: InboundEventDelivery, prompt: str, *, context: str | None) -> Turn:
    """Send an inbound event's prompt to the session, which starts a turn or joins the running one.

    Returns once the session took the prompt, without waiting for the turn. The message is named after the event, as
    the worker names it, so a second send of the same event's prompt returns the same turn.

    Raises:
        SdkError: The session took the prompt but named no turn for it.
        Exception: What sending the message raised, such as ``agents.SessionBusyError``.
    """
    key = inbound_event_key(delivery.inbound_id, delivery.dedup_key)
    turn = await handle._send_message(prompt, idempotency_key=f"inbound:{key}", context=context)
    if not turn.id:
        raise SdkError(f"Session {handle.id} took the prompt of an inbound event but named no turn for it")
    return turn


async def apply(session: LocalSession, delivery: InboundEventDelivery, outcome: InboundOutcome) -> Applied:
    """Apply a handler's outcome to the session: save its ``ctx.state``, and admit its prompt.

    An outcome whose state or prompt the session cannot take (``too_large``) drops the event, and the session keeps
    the state it had. A handler that sent no prompt drops the event, and the session keeps the state it left.

    The session is already started. For the event that opens a session, a caller that starts the session only for a
    prompt, as the hub does, checks ``too_large`` and the prompt first, then sends it with ``admit``.

    Raises:
        SdkError: The session took the prompt but named no turn for it.
        Exception: What sending the message raised, such as ``agents.SessionBusyError``. The session's state is then
            the one it had before. Whether the event can be delivered again is the caller's to decide from it.
    """
    detail = too_large(outcome)
    step = after_handler(prompt=outcome.prompt, too_large=detail is not None)
    before = session.state
    keeps_state = not isinstance(step, DropEvent) or step.keeps_state
    if outcome.state is not None and keeps_state:
        session.state = outcome.state
    if isinstance(step, DropEvent):
        return Applied(detail=detail)
    try:
        turn = await admit(session.handle, delivery, step.prompt, context=outcome.context)
    except BaseException:
        # As the worker gives the event back: its next delivery runs the handler from the state it had. Unless the
        # state changed meanwhile, by a caller that broke the one-event-at-a-time rule: that state wins.
        if session.state is outcome.state:
            session.state = before
        raise
    return Applied(turn=turn)


__all__ = ["Applied", "LocalSession", "admit", "apply", "run_handler", "too_large"]
