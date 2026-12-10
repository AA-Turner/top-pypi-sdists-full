"""A pending create, sent before its slug is looked up live (review of #6849 R5): only a create still to be sent,
failed and waiting for its automatic retry, or failing for 7 days and waiting for a person (D8), holds its slug.
`probe.init` and training code send it first."""

from __future__ import annotations

from dataclasses import dataclass
import sys
import threading
import time
from typing import TYPE_CHECKING, Any

from ... import errors
from ..transport.deadlines import deadline_remaining, deadline_scope, without_patience
from .awaited import (EXPERIMENT, PENDING, PROJECT, CreateStanding, find_pending_create, get_entry_kind,
                      get_held_create_line, get_op_standing, skip_held_slug_checks)

if TYPE_CHECKING:
    from ..journal.journal import Journal

#: How long a held create may take to send when no `probe.init()` budget bounds it, in seconds.
SEND_SECONDS = 30.0


class HeldSlugUnsent(errors.WaitsInOutbox, errors.TransportError):
    """Training code named a slug whose create is still pending after it was sent now, and Probe has no such slug:
    the call fails as it does with Probe unreachable (review of #6849 R5-8), never with a held-slug refusal."""

    def __init__(self, message: str):
        super().__init__(message)
        setattr(self, "unreachable", True)  # `TransportError`'s own flag: met as Probe unreachable


@dataclass(frozen=True)
class SentCreate:
    """A pending create sent now: its op, where it stands after (None once it landed), whether Probe was down."""

    op_id: str
    standing: CreateStanding | None
    is_unreachable: bool

    @property
    def is_pending(self) -> bool:
        return self.standing in PENDING


def send_held_create(client: Any, journal: Journal, slug: str, kinds: tuple[str, ...]) -> SentCreate | None:
    """Send the pending create of ``slug`` now, or None when none holds it. A dead letter goes back in line first, as
    `probe outbox retry` does (R5-2), but keeping its 7 days: refused again, one past them still waits for a person. Sent through the outbox's own drain (its lock: never
    twice), this op only, no upload scan (R5-7), within what is left of init's budget, quick retries only."""
    from ..outbox.drain.drain import drain

    found = find_pending_create(journal, slug, kinds)
    if found is None:
        return None
    op_id, standing = found
    remaining = deadline_remaining(SEND_SECONDS)
    is_unreachable = False
    try:
        if standing in (CreateStanding.WAITING, CreateStanding.CAPPED):
            # Inside the `try`: a full disk never escapes `probe.init` (R6-7). A lookup is no person: its 7 days stay.
            journal.retry_failed(op_id, should_restart_clock=False)
        with skip_held_slug_checks(), without_patience(), deadline_scope(time.monotonic() + remaining):
            report = drain(journal, only_ops=frozenset({op_id}), client_factory=client._outbox_client_factory(),
                           lock_timeout=remaining, promote_timeout=0)
        is_unreachable = bool(getattr(report, "unreachable", False))
    except errors.TransportError:
        is_unreachable = True
    except Exception:  # noqa: BLE001 -- the create's standing after this decides, not one error
        pass
    return SentCreate(op_id, get_op_standing(journal, op_id), is_unreachable)


def is_slug_taken(client: Any, slug: str, kinds: tuple[str, ...]) -> bool:
    """Whether Probe has a project or experiment at ``slug`` now. Probe not answering raises, as a lookup would."""
    with skip_held_slug_checks():
        if kinds == PROJECT:
            return client.resolve_project(slug) is not None
        if kinds == EXPERIMENT:
            return client.resolve_experiment(slug) is not None
        try:
            return bool(client.get_scope_by_slug(slug))
        except errors.NotFoundError:
            return False


#: Slugs training code was told about in this process: each is said once.
_SAID: set[str] = set()
#: How long a pending create training-code lookups sent stays sent for them, in seconds: within it, a lookup uses
#: where the create stood then and sends nothing (review of #6849 R6-2).
RESEND_SECONDS = 60.0
#: Pending creates training-code lookups sent in this process: op id -> (when, monotonic; whether Probe had the slug).
_SENT_AT: dict[str, tuple[float, bool]] = {}
#: Guards `_SENT_AT`'s look-then-claim: of the lookups that start a window together, one sends (R7-3).
_SENT_AT_LOCK = threading.Lock()


def settle_held_lookup(client: Any, journal: Journal, slug: str, kinds: tuple[str, ...]) -> None:
    """Training code names ``slug`` (a pane, pin, chart, `ensure_project`): its pending create is sent first, as
    `probe.init` does, at most once per `RESEND_SECONDS` in this process (a pane saved every step is no create POST
    every step). Landed or settled: returns, and the lookup goes live. Still pending: Probe's own ``slug`` is used,
    said once; else `HeldSlugUnsent` (Probe treated as unreachable), said once."""
    found = find_pending_create(journal, slug, kinds)
    if found is None:
        return
    op_id = found[0]
    sent_at = time.monotonic()
    with _SENT_AT_LOCK:
        last = _SENT_AT.get(op_id)
        is_in_window = last is not None and sent_at - last[0] < RESEND_SECONDS
        if not is_in_window:
            # Claimed before the send (R7-3): a lookup meanwhile treats the slug as free, Probe not answering yet.
            _SENT_AT[op_id] = (sent_at, False)
    if is_in_window:
        is_taken = last[1]  # sent moments ago and still pending: where it stood then, nothing sent
    else:
        try:
            sent = send_held_create(client, journal, slug, kinds)
        except BaseException:
            _SENT_AT.pop(op_id, None)
            raise
        if sent is None or not sent.is_pending:
            _SENT_AT.pop(op_id, None)
            return
        is_taken = not sent.is_unreachable and is_slug_taken(client, slug, kinds)
        _SENT_AT[sent.op_id] = (sent_at, is_taken)
        op_id = sent.op_id
    kind = get_entry_kind(journal, op_id) or kinds[0]
    line = (get_held_create_line(journal, slug, kinds) or (op_id, "waits in the outbox to be created"))[1]
    if is_taken:
        _say_once(slug, f"probe: your create of {kind} {slug} {line}; Probe already has {slug}, so this call used "
                        "the existing one")
        return
    _say_once(slug, f"probe: your create of {kind} {slug} {line}; this call is skipped as if Probe were unreachable "
                    f"until it lands (`probe outbox status`)")
    raise HeldSlugUnsent(f"{kind} {slug} {line}: this call was not sent")


def _say_once(slug: str, line: str) -> None:
    """One line on stderr per slug; never raises (a closed stderr is no reason to fail the call)."""
    if slug in _SAID:
        return
    _SAID.add(slug)
    try:
        print(line, file=sys.stderr, flush=True)
    except (OSError, ValueError):
        pass
