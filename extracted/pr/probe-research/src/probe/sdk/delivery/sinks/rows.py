"""RowSink: a `log()` row of plain numbers goes to the process's row file (`journal/row_log`): one write, no op file.
`PROBE_ROW_LOG=0` turns it off. A row it does not take goes the ordinary way (`QueuedSink`)."""

from __future__ import annotations

import copy
import json
import math
import os
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Protocol

from ....foundation.request_identity.surface import Surface
from ... import routes
from ...keep_secrets.keep_secrets import get_keep_reason
from ..journal import append as _append
from ..journal.hung_mount import OutboxNotAnswering, run_bounded
from ..journal.row_log import following as _following  # noqa: F401 -- loaded with the client, never first at exit
from ..journal.row_log.landing import OWN_FIELDS, SEND_INTERVAL
from ..outbox.drain.window import send_interval
from ..sender import WriteOutcome, count_call_write, get_call_writes
from ..sender.policy import is_strict_write
from ..sender.sender import is_command_write
from ..sink import HeldClient

if TYPE_CHECKING:
    from ..journal.row_log.promoter import RowPromoter

ENV = "PROBE_ROW_LOG"
_OFF = frozenset({"0", "false", "no", "off"})
#: An envelope is built again after this long even when nothing seems changed: a harness's capture can be paired meanwhile.
_ENVELOPE_LIFE_SECONDS = 5.0
#: How many runs' envelopes one client remembers.
_ENVELOPES_REMEMBERED = 64


class PointText(Protocol):
    """A row's points (`run.metrics.encode.EncodedPoints`)."""

    count: int

    def to_bytes(self) -> bytes: ...


@dataclass(frozen=True)
class _Envelope:
    """A run's metrics op with no points, as JSON, and all it was built from: the same again gives the same op."""

    op: bytes
    run_ref: str | None
    built_from: tuple
    environment: dict | None
    built_at: float


def is_row_log_on() -> bool:
    """`PROBE_ROW_LOG`, on unless it says otherwise. Asked at every `log()` and every pass of the promoter: turned off
    in a running job it holds from the next row, and what is in the file is put in line. Never on Windows: there an open
    file cannot take its name or be deleted."""
    return os.name == "posix" and (os.environ.get(ENV) or "").strip().lower() not in _OFF


class RowSink:
    """A client's door to its row file."""

    _client = HeldClient()

    def __init__(self, client: Any) -> None:
        self._client = client
        self._is_closed = False
        if getattr(client, "async_writes", False) and client.transport.surface == Surface.SDK.value and is_row_log_on():
            # Only a process that may write rows loads it, and here rather than in its first `log()`.
            from ..journal.row_log import promoter  # noqa: F401
        self._promoter: "RowPromoter | None" = None
        self._envelopes: dict[str, _Envelope] = {}

    def is_ready(self, *, is_strict: bool | None) -> bool:
        """Whether the row in hand may go to a row file: an async SDK client's fail-open write, whose journal nothing
        watches and whose body nothing rewrites, and a file is open (`RowPromoter.is_ready`)."""
        if self._is_closed or not is_row_log_on():
            return False
        client = self._client
        journal = client.journal
        if (not client.async_writes or client._redact is not None or journal.append_watch is not None
                # A write outside a run handle holds a slot of its own (`uploader_slot`); an offline run has no lease at all.
                or (client._uploader_slots.is_enabled and not client._drains_by_hand) or client.transport.surface != Surface.SDK.value or is_command_write()
                or is_strict_write(client, is_strict)):
            return False
        promoter = self._promoter
        if promoter is None or promoter.journal is not journal:  # the first, or a sign-in gave the client another queue
            from ..journal.row_log import promoter as promoters

            if not promoters.start_lock.acquire(blocking=False):
                return False  # another first `log()` is at it: this row goes the ordinary way
            try:
                promoter = self._promoter = promoters.get_promoter(client, self._promoter)
            finally:
                promoters.start_lock.release()
        return promoter.is_ready()

    def write_row(self, path: str, body: dict, points: PointText, *, queue_instead: Callable[[], Any]) -> None:
        """Write one row: ``points``, in a POST of ``body`` to ``path``. One the file does not take goes the ordinary way,
        by ``queue_instead``, within the same bound. Whatever may touch a disk runs on the outbox's helper thread, and
        nothing else does: what runs there runs on another core, with none of its data near, at about twice the time."""
        client, promoter, call = self._client, self._promoter, get_call_writes()
        text = points.to_bytes()
        known = self._find_envelope(path, body)

        def write() -> None:
            try:
                envelope = known or self._build_envelope(path, body)  # reads the home (a harness's paired session)
                promoter.write(envelope.op, points.count, text, run_path=path)
            except Exception:  # noqa: BLE001 -- a refused op, a full disk, a file just closed: nothing of the row is in it
                queue_instead()
                return
            client._my_runs.add(envelope.run_ref)
            client._attempted_writes += 1
            count_call_write(WriteOutcome.LANDED, call)

        def settle_loss(exc: BaseException) -> None:
            client._delivery.queued._settle_lost_write(f"POST {path}", exc, call, run_ref=routes.run_ref_of(path))

        try:
            run_bounded(promoter.journal.dir, write, bound=_append.append_lock_timeout(), landing=None,
                        on_late_error=settle_loss)
        except OutboxNotAnswering as exc:
            settle_loss(exc)

    def close(self, timeout: float | None = None) -> None:
        """The client closes: its rows are put in line and its file let go. Later rows go the ordinary way."""
        self._is_closed = True
        if self._promoter is not None:
            self._promoter.close(timeout)

    def _find_envelope(self, path: str, body: dict) -> _Envelope | None:
        """The run's envelope as built before, while everything it was built from is as it was. Touches no file."""
        known = self._envelopes.get(path)
        if known is None or time.monotonic() - known.built_at >= _ENVELOPE_LIFE_SECONDS:
            return None
        is_same = (known.environment is not None and known.environment == _get_environment()
                   and known.built_from == self._read_sources(body, known.run_ref))
        return known if is_same else None

    def _read_sources(self, body: dict, run_ref: str | None) -> tuple:
        journal = self._client.journal
        return body, journal.context, journal.attribution, get_keep_reason(run_ref), _append._typed_ref.get()

    def _build_envelope(self, path: str, body: dict) -> _Envelope:
        """The op a row goes in, as `log()` would queue it now: the session, the time and origin of the work, the run
        name typed, the reason its text is kept. Raises for one the journal refuses: the ordinary way says why."""
        journal, run_ref = self._client.journal, routes.run_ref_of(path)
        sources, environment, now = self._read_sources(body, run_ref), copy.copy(_get_environment()), time.monotonic()
        op = journal._build_http_op("POST", path, {**body, "points": []})
        op = {key: value for key, value in op.items() if key not in OWN_FIELDS}
        op[SEND_INTERVAL] = min(send_interval(), math.inf if journal.window_cap is None else max(journal.window_cap, 0.0))
        text = json.dumps(op, sort_keys=True, separators=(",", ":")).encode()
        if len(self._envelopes) >= _ENVELOPES_REMEMBERED:
            self._envelopes.clear()
        envelope = self._envelopes[path] = _Envelope(text, run_ref, copy.deepcopy(sources), environment, now)
        return envelope


def _get_environment() -> dict | None:
    """The dict behind `os.environ`, compared in one C call: every variable an op records something of is in it."""
    return getattr(os.environ, "_data", None)
