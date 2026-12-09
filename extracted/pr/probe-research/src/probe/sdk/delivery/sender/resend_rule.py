"""The one rule for a write whose live send failed (outbox plan T9.1, D1): its op id and key exist
before the send, and a failure queues that same op only when a resend cannot write twice."""

from __future__ import annotations

import secrets
import time
import uuid
from typing import Any, Callable

from ... import errors
from ....foundation.idempotency import idempotency as idempotency_routes
from ..ops.ops import SentWrite
from ..transport.failures import is_possibly_landed
from ..transport.transport import get_idempotency_override, make_idempotency_key, use_idempotency_key

#: The methods a key protects (the transport keys the same ones, `_idempotency_key`).
_WRITE_METHODS = frozenset({"POST", "PATCH", "PUT", "DELETE"})


def mint_sent_write(method: str, path: str) -> SentWrite | None:
    """The op id and key a write is sent under, before it is sent (rule 1, E3): `<op id>-1`, or the daemon
    command's next numbered key in a daemon child. None for a request the server never keys (a read,
    an `/ingest` path): its fallback op takes a fresh id."""
    if method.upper() not in _WRITE_METHODS or not path.startswith("/v1/"):
        return None
    op_id = uuid.uuid4().hex
    # A caller that minted the write's key itself (`probe notes`, `probe decision add`) sends under it.
    key = get_idempotency_override() or make_idempotency_key(op_id)
    return SentWrite(op_id=op_id, key=key, sent_at=time.time())


def post_keyed(client: Any, path: str, send: Callable[[bool], Any]) -> Any:
    """POST a create under its own `Idempotency-Key`, minted before the send (L6-2): a resend of one whose answer was
    lost replays the row the server made, never a second; the transport resends it when this client knows the
    server keys ``path`` (`is_resend_single`). One key per call: a different body under one key is refused (422).
    ``send(idempotent)`` posts the body: a literal call site, so the route-parity scan (tests/test_parity.py) sees it."""
    key = get_idempotency_override() or make_idempotency_key(secrets.token_hex(16))
    with use_idempotency_key(key):
        return send(is_resend_single(client, "POST", path))


def is_queueable(exc: BaseException) -> bool:
    """Whether a command's failed write is one the outbox may keep (D1): the network failed, or Probe
    answered with a status worth waiting out (5xx, 408, 429, a key still in progress). Not its refusals,
    and not an error raised here before anything was sent (a ref that is not a slug)."""
    from ..ops.classify import classify

    if isinstance(exc, (errors.TransportError, errors.WaitsInOutbox)):
        return True
    return isinstance(getattr(exc, "status", None), int) and classify(exc) == "transient"


def is_resend_safe(client: Any, method: str, path: str, exc: BaseException) -> bool:
    """Whether a failed live send may be queued and sent again (rules 3-5). Always when it never
    reached the server; when it may have landed, only on a replay-safe route, or a keyed one whose
    sent body is within the server's key cap (E12), on a server not known to lack that route (E13)."""
    if not is_possibly_landed(exc):
        return True
    if idempotency_routes.is_replay_safe(method, path):
        return True
    route = idempotency_routes.find_keyed_route(method, path)
    if route is None:
        return False
    sent_bytes = getattr(exc, "sent_body_bytes", None)
    if isinstance(sent_bytes, int) and sent_bytes > idempotency_routes.MAX_KEYED_BODY_BYTES:
        return False  # the server passed it through unkeyed
    return is_list_version_known(client, route.since) is not False


def is_resend_single(client: Any, method: str, path: str) -> bool:
    """Whether this client already knows a resend of the write cannot write it twice: a replay-safe route,
    or a keyed one on a server it read declaring that route's list version. Unknown is False."""
    if idempotency_routes.is_replay_safe(method, path):
        return True
    route = idempotency_routes.find_keyed_route(method, path)
    return route is not None and is_list_version_known(client, route.since) is True


def is_key_kept(client: Any, method: str, path: str) -> bool:
    """Whether the server declares it keys this write's route (`idempotency_routes_v<n>`; it may ask the server).
    Only then is a refusal "key reused" proof that a request under the key landed: that list version ships with
    the server's 409 while a request under the key still runs (E6)."""
    route = idempotency_routes.find_keyed_route(method, path)
    return route is not None and client.supports_feature(idempotency_routes.get_feature_name(route.since))


def is_list_version_known(client: Any, version: int) -> bool | None:
    """Whether the server declared it keys this list version, from what this client already read: no
    request on a failure's path. None when it never asked; the drain asks before a resend (`_send_http`)."""
    features = getattr(client, "_server_features_cache", None)
    if features is None:
        return None
    return idempotency_routes.get_feature_name(version) in features


def to_fallback(sent: SentWrite | None, exc: BaseException) -> SentWrite | None:
    """The live send as its queued op records it: same op id and key; when it may have landed, its
    failure and send time (E18), so the drain counts it as the op's first attempt."""
    if sent is None:
        return None
    if not is_possibly_landed(exc):
        return sent
    from ..ops.classify import _redact

    error = _redact(f"{type(exc).__name__}: {exc}")
    return SentWrite(op_id=sent.op_id, key=sent.key, is_possibly_landed=True, sent_at=sent.sent_at, error=error)
