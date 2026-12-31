"""How a run's metrics POST goes out: it asks for the fast answer, and a big body goes as gzip to a server that
takes it. Every metrics POST of the SDK crosses `Transport.request`, so both are decided here (../DESIGN.md)."""

from __future__ import annotations

import gzip
import time
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any

from probe.generated.api_paths import SERVER_FEATURES
from probe.generated.units import BYTES_PER_KIB

from .... import errors
from ...ops.ingest_queue import ASYNC_ACK_HEADER
from ..deadlines import deadline_remaining, deadline_scope, without_patience

#: The server feature that says its metrics route opens a gzip body.
GZIP_FEATURE = "metrics_gzip"
#: A body under this goes plain: opening it costs the server a thread hop for a few saved packets.
MIN_GZIP_BYTES = 16 * BYTES_PER_KIB
#: Level 1: 6 makes a body 15% smaller for 3x the CPU, on the training machine.
_GZIP_LEVEL = 1
#: How long a server's answer about the feature holds, and an unanswered question reads as "no".
FEATURE_TTL_SECONDS = 600.0
UNANSWERED_TTL_SECONDS = 60.0
#: The feature question's own limit, so a dead server costs the write behind it no more.
_ASK_SECONDS = 5.0
#: What a server (or a proxy before it) answers to a body it cannot open or finds too big. The same body plain
#: says which it was.
GZIP_REFUSED = frozenset({400, 413, 415})

_should_wait_until_stored: ContextVar[bool] = ContextVar("probe_wait_until_stored", default=False)


@contextmanager
def wait_until_stored(should_wait: bool) -> Iterator[None]:
    """A metrics POST in this block is answered only once its points are stored, when ``should_wait``
    (`SendPolicy.is_stored_answer_read` decides). Everywhere else the fast answer is the default."""
    token = _should_wait_until_stored.set(should_wait)
    try:
        yield
    finally:
        _should_wait_until_stored.reset(token)


def add_async_ack(headers: Mapping[str, str] | None) -> Mapping[str, str] | None:
    """``headers`` with the fast answer asked for. A server without the ingest queue ignores it."""
    if _should_wait_until_stored.get():
        return headers
    return {ASYNC_ACK_HEADER: "1", **(headers or {})}


class MetricsPosts:
    """One transport's metrics POSTs: whether its server takes gzip, and whether any was answered before its points
    were stored (`has_late_answers`: the close then checks what became of them)."""

    def __init__(self) -> None:
        self.has_late_answers = False
        self._can_gzip = False
        self._known_until = 0.0

    def pack(self, transport: Any, body: bytes) -> bytes | None:
        """``body`` as one gzip member, or None when it goes plain."""
        if len(body) < MIN_GZIP_BYTES or not self._is_gzip_taken(transport):
            return None
        packed = gzip.compress(body, _GZIP_LEVEL, mtime=0)
        return packed if len(packed) < len(body) else None

    def note_gzip_refused(self) -> None:
        """The server took plain what it refused as gzip (an older pod, a proxy): plain until the next question."""
        self._can_gzip, self._known_until = False, time.monotonic() + FEATURE_TTL_SECONDS

    def _is_gzip_taken(self, transport: Any) -> bool:
        if time.monotonic() >= self._known_until:
            self._can_gzip, ttl = _ask_gzip(transport)
            self._known_until = time.monotonic() + ttl
        return self._can_gzip


def _ask_gzip(transport: Any) -> tuple[bool, float]:
    """(does the server declare the feature, how long that holds). Never raises, and leaves half of a caller's
    deadline to the write itself."""
    seconds = min(_ASK_SECONDS, deadline_remaining(2 * _ASK_SECONDS) / 2)
    try:
        with without_patience(), deadline_scope(time.monotonic() + seconds):
            listed = transport.get(SERVER_FEATURES)
    except errors.NotFoundError:
        return False, FEATURE_TTL_SECONDS  # a server from before the list
    except Exception:  # noqa: BLE001 -- unknown goes plain, which every server takes
        return False, UNANSWERED_TTL_SECONDS
    names = listed.get("features") if isinstance(listed, dict) else None
    return isinstance(names, list) and GZIP_FEATURE in names, FEATURE_TTL_SECONDS
