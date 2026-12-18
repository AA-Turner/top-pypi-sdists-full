"""The self-limit a request puts on its machine key (`X-Probe-Key-Limit: daemon|read`), forwarded by the hosted MCP.
Twin of the API's parser, `app/accounts/auth/principals/key_limits.py`, which validates the value."""

from __future__ import annotations

import contextvars
import re
from collections.abc import Iterable, Iterator
from contextlib import contextmanager

from probe.foundation.compat.compat import StrEnum

LIMIT_HEADER = "X-Probe-Key-Limit"
#: The variable a process's own limit comes from (the daemon's jailed CLI runs with `daemon`).
LIMIT_ENV = "PROBE_KEY_LIMIT"


class KeyLimit(StrEnum):
    """What a machine key may do on one request (the API's `KeyLimit`)."""

    #: The Probe daemon: the old companion key's rules (a delete only moves to the trash).
    DAEMON = "daemon"
    #: The MCP server: the old mcp key's rules (read only).
    READ = "read"


def make_limit_headers(limit: str | None) -> dict[str, str]:
    """The header a request sends for `limit` (none for no limit)."""
    return {LIMIT_HEADER: str(limit)} if limit else {}

#: Forwarded in place of a value this process cannot pass on as it came; the API refuses it (400), so a
#: garbled limit never turns into no limit (a full key).
UNREADABLE_FORWARD = "unreadable"
_FORWARD_RE = re.compile(r"^[A-Za-z0-9._:-]{1,64}$")

#: The CALLER's limit headers for this hosted MCP request. None = not serving a caller; `{}` = they sent none.
_forwarded: contextvars.ContextVar[dict[str, str] | None] = contextvars.ContextVar(
    "probe_key_limit_forwarded", default=None
)


def _decode_text(raw: object) -> str | None:
    if isinstance(raw, bytes):
        try:
            return raw.decode("ascii")
        except UnicodeDecodeError:
            return None
    return raw if isinstance(raw, str) else None


def forward_from(headers: Iterable[tuple[object, object]]) -> dict[str, str]:
    """The key limit of an incoming request (ASGI header pairs, bytes or str), to forward as it came.
    A value that is not header-safe, or two values that differ, forward as `UNREADABLE_FORWARD`: never dropped."""
    values: set[str | None] = set()
    for raw_key, raw_value in headers:
        key = _decode_text(raw_key)
        if key is None or key.lower() != LIMIT_HEADER.lower():
            continue
        value = _decode_text(raw_value)
        # HTTP's own whitespace only (RFC 9110 OWS): any other control character makes the value unreadable.
        values.add(value.strip(" \t") if value is not None else None)
    if not values:
        return {}
    value = values.pop() if len(values) == 1 else None
    if value is None or not _FORWARD_RE.fullmatch(value):
        value = UNREADABLE_FORWARD
    return {LIMIT_HEADER: value}


def get_forwarded() -> dict[str, str] | None:
    """The bound caller's limit headers (a copy), or None outside a hosted request."""
    found = _forwarded.get()
    return None if found is None else dict(found)


@contextmanager
def bind_forwarded(headers: dict[str, str] | None) -> Iterator[None]:
    """Bind the caller's limit headers for the block: every API call made in it carries them."""
    token = _forwarded.set(None if headers is None else dict(headers))
    try:
        yield
    finally:
        _forwarded.reset(token)
