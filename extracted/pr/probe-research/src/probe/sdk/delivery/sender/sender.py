"""Sender: send one prepared write now and give back the server's answer; on a failure its policy
does not raise, the write falls back to the outbox. The sink of a sync client, and every queueing
sink's way of sending a strict or sync write now."""

from __future__ import annotations

import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager, nullcontext
from contextvars import ContextVar
from typing import Any

from ... import errors
from ...artifact.kept_coordinates import note_kept_coordinates
from ..ops.ignored_points import warn_ignored_points
from ..ops.ops import SentWrite
from ..sink import HeldClient, SinkKind
from ..transport.metrics_post import wait_until_stored
from ..transport.transport import use_idempotency_key
from .call_writes import CallWrites, WriteOutcome, count_call_write, get_call_writes, track_call_writes
from .policy import SendPolicy
from .resend_rule import is_resend_safe, mint_sent_write, to_fallback


#: `CallWrites` under the name `queue_only()` gave it (one release).
QueuedWrites = CallWrites


@contextmanager
def queue_only() -> Iterator[CallWrites]:
    """Writes in this block are journal appends only, never a network call: for a caller that
    holds a lock a close waits on (the run-open snapshot's gate). A write the outbox refuses is
    dropped and counted, as any refused write is. Yields what landed and what was dropped."""
    with track_call_writes() as call:
        call.is_queue_only = True
        yield call


def is_queue_only() -> bool:
    """Whether this thread is inside `queue_only()`."""
    call = get_call_writes()
    return call is not None and call.is_queue_only


#: True inside `as_command_writes()`: this thread's queued writes are a CLI command's own.
_is_command_write: ContextVar[bool] = ContextVar("probe_command_write", default=False)


@contextmanager
def as_command_writes() -> Iterator[None]:
    """Writes queued in this block are tagged a CLI command's (`COMMAND_WRITE_TAG`): a 403 when one is sent is
    about that write, a dead letter naming why, never a parked login (`_send_http_request`, review of #6873 F2)."""
    token = _is_command_write.set(True)
    try:
        yield
    finally:
        _is_command_write.reset(token)


def is_command_write() -> bool:
    """Whether this thread is inside `as_command_writes()`."""
    return _is_command_write.get()


def warn_about_answer(method: str, path: str, body: Any, answer: object) -> None:
    """Say what a sent write's answer kept off it, once each: points whose steps were already written, a file kept
    under its first coordinate. Every send in this process calls it (`Sender.land`, the send around the queue, review
    I3 of #7054). Never raises."""
    warn_ignored_points(method, path, answer)
    note_kept_coordinates(None, body, answer, path=path)


class Sender:
    """Sends through the client's transport. Holds no state: the client keeps its counters."""

    kind = SinkKind.DIRECT
    _client = HeldClient()

    def __init__(self, client: Any) -> None:
        self._client = client

    def queues(self, *, strict: bool, sync: bool) -> bool:
        return False

    def land(
        self, method: str, path: str, body: dict | None, *, policy: SendPolicy, blocking: bool, admitted: bool,
    ) -> Any:
        """Send now: the parsed answer (None for an empty or non-JSON 2xx). A failure of our API
        the policy does not raise is queued and reported (`write`'s fail-open path), as the same op
        and key the send used (T9.1, D1): `resend_rule.py` says when that is safe."""
        client = self._client
        if is_queue_only():
            # Under a lock a close waits on (the run-open snapshot gate): queued, never sent.
            client._enqueue(method, path, body, blocking=blocking, prepared=True, admitted=admitted)
            return None
        waits = get_wait_reason(client, path, body, method=method)
        if waits is not None:
            if policy.strict:
                raise waits
            return self._queue_unsent(method, path, body, waits, is_blocking=blocking, is_admitted=admitted)
        sent = mint_sent_write(method, path)
        try:
            from ..ops.op_handler import gate_write_body

            with use_idempotency_key(sent.key) if sent is not None else nullcontext(), wait_until_stored(
                    policy.is_stored_answer_read):
                resp = client.transport.request(method, path, json_body=gate_write_body(client, method, path, body))
            count_call_write(WriteOutcome.SENT)
            # A 2xx with a non-JSON body raises ValueError, not RosError (`Transport.delete`
            # defends the same: "an ingress/CDN HTML interstitial in front of the API").
            # On the door every write uses, it took down the training loop instead of spooling.
            if not resp.content:
                return None
            try:
                answer = resp.json()
            except ValueError:
                return None
            warn_about_answer(method, path, body, answer)
            return answer
        except errors.RosError as exc:
            if isinstance(exc, errors.TeamWriteSlowedError):
                from ..ops.slowed_mark import save_client_slowed_mark

                save_client_slowed_mark(client)
            if policy.should_raise(exc):
                raise
            if not is_resend_safe(client, method, path, exc):
                # It may have landed and nothing keeps a resend single (D1 rule 5): never resent by itself,
                # kept with its body for a person (`probe outbox retry`), and counted as lost meanwhile.
                if policy.raise_permanent:
                    raise
                fallback = to_fallback(sent, exc) or SentWrite(
                    op_id=uuid.uuid4().hex, key="", is_possibly_landed=True, sent_at=time.time(),
                    error=f"{type(exc).__name__}")
                kept = client._set_aside(method, path, body, sent=fallback, exc=exc)
                client._note_undelivered(method, path, exc, queued=False, set_aside_op=kept)
                return None
            if policy.raise_permanent:
                # A command's write naming a slug whose create Probe refused: said and refused, never queued (E2).
                refuse_refused_slugs(client, path, body)
            fallback = to_fallback(sent, exc)
            landed = client._enqueue(method, path, body, blocking=blocking, prepared=True, admitted=admitted,
                                     sent=fallback)
            client._note_undelivered(method, path, exc, queued=landed,
                                     op_id=fallback.op_id if landed and fallback is not None else None)
            return None

    def _queue_unsent(self, method: str, path: str, body: dict | None, waits: errors.RosError, *,
                      is_blocking: bool, is_admitted: bool) -> None:
        """Queue a write that is not sent now (`get_wait_reason`), said as any queued write is."""
        client = self._client
        sent = mint_sent_write(method, path)
        landed = client._enqueue(method, path, body, blocking=is_blocking, prepared=True, admitted=is_admitted,
                                 sent=sent)
        client._note_undelivered(method, path, waits, queued=landed,
                                 op_id=sent.op_id if landed and sent is not None else None)


def refuse_refused_slugs(client: Any, path: str, body: Any) -> None:
    """Raise `errors.CreateRefused` when a write Probe did not answer names a slug whose create from this outbox
    Probe refused (`awaited.refuse_refused_slugs`, review of #6849 E2). No file is read for a write that names no
    slug."""
    from ..ops.awaited import can_name_scope

    journal = getattr(client, "journal", None)
    if journal is not None and can_name_scope(path):
        from ..ops.awaited import refuse_refused_slugs as refuse

        refuse(journal, {"path": path, "body": body})


def refuse_waiting_name(client: Any, path: str, body: Any = None, *, method: str = "POST") -> None:
    """`WaitsInOutbox` for a write that may not be queued (`can_wait`) while what it names is still to be created from
    here: whoever holds that name now is another."""
    if (waits := get_wait_reason(client, path, body, method=method)) is not None:
        raise errors.WaitsInOutbox("the project this names waits in the outbox to be created. Nothing was sent: by its "
                                   "name this would reach whoever holds it now. Send it again once the create lands "
                                   "(`probe outbox status`)") from waits


def get_wait_reason(client: Any, path: str, body: Any, *, method: str = "POST") -> errors.RosError | None:
    """Why a write is queued with no send (outbox T9.13), or None: it names a slug whose create waits in this
    outbox (sent live, the route would find whoever holds the slug now), or its experiment or pin's scope is
    unplaced (`~`, which only the drain places), or it registers or reads as of its time a dataset with a registration queued
    here (sent live, it would land before that version, or name the one before it; review of #6884 R4-1). No file
    is read for a write that names no slug; a registration or a use reads the dataset index once."""
    from ...routes import get_unplaced_pin_scope, unplaced_experiment

    journal = getattr(client, "journal", None)
    from ..ops.awaited import can_name_scope, find_awaited_registrations

    if journal is not None:
        awaited = find_awaited_registrations(journal, {"method": method, "path": path, "body": body})
        if awaited:
            return errors.WaitsInOutbox(f"a dataset this write names has a version queued (registration op "
                                        f"{awaited[0]}): this write is sent after it lands")

    if journal is not None and can_name_scope(path):
        from ..ops.awaited import get_held_create_line, get_named_scopes
        from ..ops.handed_creates import get_handed_create_line

        # A command in a daemon's jailed child waits for the daemon's creates too (`handed_creates`, review of #6869).
        should_read_handed = bool(getattr(client, "should_refuse_held_slugs", False))
        for slug, kinds in get_named_scopes(path, body):
            held = get_held_create_line(journal, slug, kinds)
            if held is None and should_read_handed:
                held = get_handed_create_line(slug, kinds)
            if held is not None:  # still to be sent, or failed and retried automatically (review of #6849 R3-4)
                return errors.WaitsInOutbox(f"{slug} {held[1]}: this write is sent once it is created")
    unplaced = unplaced_experiment(path)
    if unplaced is not None:
        return errors.WaitsInOutbox(f"experiment {unplaced[0]} is found once Probe answers")
    pin_scope = get_unplaced_pin_scope(path)
    if pin_scope is not None:
        return errors.WaitsInOutbox(f"the pin on {pin_scope} is placed once Probe answers")
    return None
