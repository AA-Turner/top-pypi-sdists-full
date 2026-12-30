"""Delivery: the write pipeline Client and Run write through (normalize, drop what the server
cannot store, NUL check, redact), into the sink the client's mode picks."""

from __future__ import annotations

import contextlib
import errno
import os
import warnings
from typing import Any

from .. import errors
from ...foundation.durable import removal
from ...foundation.idempotency import add_body_key, can_wait
from ...foundation.safe_warn import safe_warn as _diagnostics
from . import sink as _sink
from .. import routes
from ..settings.read_only_seat import SeatMemory, find_seat_memory
from ..settings.settings import INGEST_TOKEN_ENV
from .sink import HeldClient, Sink
from .sender import Sender, resolve_policy
from .notices import READ_ONLY_SEAT_TEXT, DropCause
from .sinks.fanout import FanOutSink
from .sinks.rows import RowSink
from .sinks.queued import QueuedSink, _usable_journal  # noqa: F401 -- Client picks its journal here

#: Kinds of unstorable metric point this process has warned about.
_UNSTORABLE_WARNED: set[str] = set()


def _warn_unstorable(reasons: list[str]) -> None:
    """One warning per kind per process for points dropped as unstorable."""
    from ..values.unstorable import MAX_METRIC_KEY_BYTES

    for reason in sorted(set(reasons)):
        if reason in _UNSTORABLE_WARNED:
            continue
        _UNSTORABLE_WARNED.add(reason)
        what = (
            "a step outside a 64-bit signed integer"
            if reason == "step"
            else f"a key over {MAX_METRIC_KEY_BYTES} bytes"
        )
        _diagnostics.warn(
            f"probe: dropped metric point(s) with {what}: the server cannot store them. "
            "Later ones are dropped without a warning."
        )


#: What a run says once when Probe was uninstalled under it.
UNINSTALLED_WARNING = (
    "probe: Probe was uninstalled from this computer while this run went on; it keeps running, "
    "and nothing more of it is recorded."
)


_HAS_WARNED_UNINSTALL = False


def _warn_uninstalled(client: Any, path: str) -> None:
    """Count the dropped write; say why once per process."""
    global _HAS_WARNED_UNINSTALL
    with contextlib.suppress(Exception):
        client.dropped_writes += 1
        client._count_drop_cause(DropCause.UNINSTALLED, routes.run_ref_of(path))
    if not _HAS_WARNED_UNINSTALL:
        _HAS_WARNED_UNINSTALL = True
        _diagnostics.warn(UNINSTALLED_WARNING)


def _get_watched_folders() -> list:
    """What an uninstall removes and nothing else does (`removal.get_watched_folder`)."""
    folder = removal.get_watched_folder()
    return [folder] if folder is not None else []


#: The `PROBE_ASYNC` spellings: the only parser (the CLI delegates here).
_ASYNC_TRUE = {"1", "true", "yes", "on"}
_ASYNC_FALSE = {"0", "false", "no", "off"}


def _env_async_writes() -> bool | None:
    """`PROBE_ASYNC` as a tri-state: on, off, or unset (None -> use the default).

    Unset and unrecognised both return None: a typo warns and defers to the default
    rather than pinning a write mode.
    """
    raw = (os.environ.get("PROBE_ASYNC") or "").strip().lower()
    if not raw:
        return None
    if raw in _ASYNC_TRUE:
        return True
    if raw in _ASYNC_FALSE:
        return False
    warnings.warn(
        f"ignoring unrecognised PROBE_ASYNC={raw!r}; expected one of "
        f"{sorted(_ASYNC_TRUE | _ASYNC_FALSE)}",
        stacklevel=3,
    )
    return None


def is_offline_client(client: Any) -> bool:
    """Whether ``client`` writes an offline run's queue (an `OfflineClient`)."""
    # Imported here: OfflineClient is a Client subclass, so its module loads with the client.
    from .offline.client import OfflineClient

    return isinstance(client, OfflineClient)


class Delivery:
    """One client's write pipeline and its sinks, built once. `sink` follows the client's mode
    (async or sync) as it is now. An offline run is an async client: its writes land in
    `QueuedSink` like any other's, in its own queue."""

    _client = HeldClient()

    def __init__(self, client: Any) -> None:
        self._client = client
        self.sender = Sender(client)
        self.queued = QueuedSink(client)
        self.fanout = FanOutSink(client)
        self.rows = RowSink(client)
        #: Seen now, as the client starts (vespper U-D5): a run whose first write comes after an
        #: uninstall still knows Probe was there.
        self._watched = _get_watched_folders()
        for folder in self._watched:
            removal.is_removed(folder)
        #: The seat of the key this client sends (`refuse_read_only_seat`), read now: no `log()` reads the file.
        self._seat_key: str = getattr(client, "_seat_key", "")
        self._seat_memory: SeatMemory | None = find_seat_memory(self._seat_key)
        if self._seat_memory is not None:
            with contextlib.suppress(Exception):  # a config that cannot be read: no mark
                self._seat_memory.load()

    def _is_uninstalled(self) -> bool:
        """Was Probe removed under this process (`foundation.durable.removal`): the service
        folder, seen here before, gone or replaced now?"""
        if removal.was_removed():
            return True
        if not self._watched:
            return False
        # Off this thread, within its bound: a home that stopped answering is "cannot tell", never a removal (S6).
        is_removed = _sink.run_on_home(lambda: any(removal.is_removed(folder) for folder in self._watched), False,
                                       self._watched[0].parent.parent)  # service/<machine> in the state folder
        return is_removed or removal.was_removed()  # another writer's look may have seen it while this one waited

    def refuse_read_only_seat(self, path: str | None) -> None:
        """The journal's look before each new op (`Journal.refuse_new_op`): a read-only person's writes are not queued,
        as Probe would refuse every one (team-seats D23). An OSError, as after an uninstall: callers drop and count
        it. What was queued before the mark stays, and goes once their seat may write again. From memory: a job's
        `log()` waits here, and a home that stopped answering must not hold it (`SeatMemory.get_seat`)."""
        key = self._seat_key
        with contextlib.suppress(ReferenceError):  # a queue kept after its client: the key it last sent with
            key = self._client._seat_key
        if key != self._seat_key:  # a sign-in while the job runs (`refresh_credentials`)
            self._seat_key, self._seat_memory = key, find_seat_memory(key)
        seat = self._seat_memory.get_seat() if self._seat_memory is not None else None
        if seat is None or (routes.is_ingest(path) and os.environ.get(INGEST_TOKEN_ENV)):  # that door's own key
            return
        raise OSError(errno.EPERM, f"{READ_ONLY_SEAT_TEXT}: {seat.message}")

    @property
    def sink(self) -> Sink:
        return self.queued if self._client.async_writes else self.sender

    def write(
        self,
        method: str,
        path: str,
        body: dict | None = None,
        *,
        strict: bool | None = None,
        durable: bool = True,
        sync: bool = False,
        blocking: bool = True,
        raise_permanent: bool | None = None,
        admitted: bool = False,
    ):
        """`Client.write`'s pipeline; its docstring says what every flag means."""
        client = self._client
        path = routes.get_plain_path(path)
        if self._is_uninstalled():
            # Probe was uninstalled under this run (vespper U-D5): it keeps training, and nothing
            # of Probe's is made again here, sent or queued. A strict write raises: its caller
            # keeps its own copy.
            if resolve_policy(client, strict=strict, sync=sync, durable=durable, raise_permanent=raise_permanent).strict:
                raise errors.ProbeUninstalled(UNINSTALLED_WARNING)
            _warn_uninstalled(client, path)
            return None
        # Renew a DETACHED run's auto-update lease off its own traffic: every SDK write
        # passes here. A detached run (heartbeat=False) holds no flock, so its 30-minute
        # lease would expire under a longer job and an upgrade land mid-run. Process-bound
        # runs have no lease file; the write is skipped until the lease is half spent.
        _sink._touch_run_lease(path, base_url=client.settings.base_url, spool_dir=str(client.journal.dir))
        from ..values import unstorable

        # Structural errors cannot be journaled; policy errors can (keep a permanent
        # refusal before scrubbing removes the offending identity).
        if client._redact is not None:
            body = unstorable.to_plain_points(body)
        body = unstorable.normalize_json(body)
        # Points the server cannot store (step past int64, key past its index row size)
        # are 500s the outbox would retry for a day, blocking the run's later writes:
        # dropped here, at every metric writer's door (review of #2053).
        body, unstorable_reasons = unstorable.drop_unstorable_points(method, path, body)
        if unstorable_reasons:
            _warn_unstorable(unstorable_reasons)
            if not body.get("points"):
                return None
        if not can_wait(method, path, body):  # sent now or refused, never queued for whoever holds its name later
            durable = False
            from .sender.sender import refuse_waiting_name

            refuse_waiting_name(client, path, body, method=method)
        policy = resolve_policy(client, strict=strict, sync=sync, durable=durable, raise_permanent=raise_permanent)
        slots = getattr(client, "_uploader_slots", None)
        if slots is not None and method.upper() != "GET":
            slots.note_write(routes.run_ref_of(path))  # before it is queued (D19b); a send opens it in the transport
        validation_error = None
        try:
            unstorable.validate_nuls(body, path=path, method=method)
        except errors.ValidationError as exc:
            if policy.should_raise_on_invalid_body():
                raise
            validation_error = str(exc)
        if client._redact is not None and body is not None:
            body = client._redact(body)
        body = add_body_key(method, path, body)  # last: a redactor may keep only the fields it knows
        # The runs this process writes: the delivery notices name only
        # trouble of these (plan 1.7).
        run_ref = routes.run_ref_of(path)
        runs = client.__dict__.get("_my_runs")
        if run_ref is not None and runs is not None:
            runs.add(run_ref)
        if "_attempted_writes" in client.__dict__:
            client._attempted_writes += 1  # the report's denominator (plan 1.12)
        # `scrub_body`: `default_scrub`, minus the ISO timestamps `Run.log`
        # stamps on every point (plan 1.4), which cannot hold a credential.
        # scanning disabled: from ..stamp_scrub import scrub_body

        # scanning disabled: body = scrub_body(body)
        if validation_error is not None:
            if client._enqueue(
                method,
                path,
                body,
                blocking=blocking,
                validation_error=validation_error,
                prepared=True,
            ):
                client._after_enqueue()
            return None
        if not policy.durable:
            resp = client.transport.request(method, path, json_body=body)
            return resp.json() if resp.content else None
        # `strict` is resolved BEFORE the async branch (`resolve_policy`). Read after, async mode
        # downgraded a strict write to a queued replay: a data-loss bug once async became the
        # default (Miles passes strict=True, then `queue.acknowledge()` DELETES its durable record
        # on seeing no exception, so a queued write erased the only copy).
        return self.sink.land(method, path, body, policy=policy, blocking=blocking, admitted=admitted)

    def note_undelivered(self, method: str, path: str, exc: BaseException, *, queued: bool,
                         set_aside_op: str | None = None, op_id: str | None = None) -> None:
        """Hand a write that fell back to the outbox (`queued`) or was lost with it to
        `on_undelivered`, and keep it; nothing without a hook. Never raises (fail-open path).
        ``set_aside_op``: not queued, yet kept as that set-aside dead letter (it may already be in Probe).
        ``op_id``: the op it was queued as, which a queued create prints for its id (outbox T9.13)."""
        client = self._client
        report = getattr(client, "on_undelivered", None)
        if report is None:
            return
        try:
            text = str(exc).strip()
            # httpx timeouts stringify EMPTY: the type is then all there is to say.
            error = f"{type(exc).__name__}: {text}" if text else type(exc).__name__
            from .sender.resend_rule import is_resend_single
            from .transport.failures import is_possibly_landed

            entry = {"method": method, "path": path, "error": error[:300], "queued": bool(queued),
                     "is_possibly_landed": is_possibly_landed(exc),
                     "is_resend_single": is_resend_single(client, method, path)}
            if set_aside_op is not None:
                entry.update(set_aside=True, op_id=set_aside_op)
            elif op_id is not None:
                entry["op_id"] = op_id
            client.undelivered_writes.append(entry)
            client.undelivered_count += 1
            report(entry)
        except Exception:  # noqa: BLE001 -- a report about a write never breaks the write
            pass
