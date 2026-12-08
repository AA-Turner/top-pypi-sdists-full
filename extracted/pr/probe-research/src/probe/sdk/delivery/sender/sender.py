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
from ..ops.ignored_points import warn_ignored_points
from ..ops.ops import SentWrite
from ..sink import HeldClient, SinkKind
from ..transport.transport import use_idempotency_key
from .policy import SendPolicy
from .resend_rule import is_resend_safe, mint_sent_write, to_fallback


#: True inside `queue_only()`: this thread's writes are queued, never sent (a sync client's included).
_queue_only: ContextVar[bool] = ContextVar("probe_queue_only", default=False)


@contextmanager
def queue_only() -> Iterator[None]:
    """Writes in this block are journal appends only, never a network call: for a caller that
    holds a lock a close waits on (the run-open snapshot's gate). A write the outbox refuses is
    dropped and counted, as any refused write is."""
    token = _queue_only.set(True)
    try:
        yield
    finally:
        _queue_only.reset(token)


def is_queue_only() -> bool:
    """Whether this thread is inside `queue_only()`."""
    return _queue_only.get()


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
        if _queue_only.get():
            # Under a lock a close waits on (the run-open snapshot gate): queued, never sent.
            client._enqueue(method, path, body, blocking=blocking, prepared=True, admitted=admitted)
            return None
        sent = mint_sent_write(method, path)
        try:
            from ..ops.op_handler import gate_write_body

            with use_idempotency_key(sent.key) if sent is not None else nullcontext():
                resp = client.transport.request(method, path, json_body=gate_write_body(client, method, path, body))
            # A 2xx with a non-JSON body raises ValueError, not RosError (`Transport.delete`
            # defends the same: "an ingress/CDN HTML interstitial in front of the API").
            # On the door every write uses, it took down the training loop instead of spooling.
            if not resp.content:
                return None
            try:
                answer = resp.json()
            except ValueError:
                return None
            warn_ignored_points(method, path, answer)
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
            landed = client._enqueue(method, path, body, blocking=blocking, prepared=True, admitted=admitted,
                                     sent=to_fallback(sent, exc))
            client._note_undelivered(method, path, exc, queued=landed)
            return None
