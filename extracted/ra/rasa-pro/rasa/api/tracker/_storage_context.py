"""Domain, session-boundary and per-call lookups shared by the tracker stores.

Mantle stores have no domain and replay with permissive slots. CALM wrappers
still carry a domain, and Mantle can mark a wrapper permissive. Which event
starts the latest session for a Mantle store is decided here, in
:func:`slices_at_session_started`.

Save-path ContextVars keep per-call data off the shared store instance so one
conversation cannot observe another conversation's pending events or Redis TTL
when an ``await`` lands between lifecycle ``save`` and ``save_tracker``. A read
that found no conversation is reported the same way, for the same reason. So is
a caller's request to run its store calls without the store's call timeout
(:func:`without_call_timeout`), and the deadline a rebuild gives a store for
its first connection (:func:`startup_retries_until`).
"""

from __future__ import annotations

from collections import Counter
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any, Iterator, List, Optional, Sequence, Tuple

import structlog

from rasa.api.tracker._exceptions import MissingMandatoryEventPropertiesError
from rasa.shared.core.events import Event, SessionStarted
from rasa.shared.core.trackers import DialogueStateTracker

structlogger = structlog.get_logger(__name__)

_pending_new_events: ContextVar[Optional[Sequence[Event]]] = ContextVar(
    "tracker_pending_new_events", default=None
)
_pending_save_timeout: ContextVar[Optional[float]] = ContextVar(
    "tracker_pending_save_timeout", default=None
)
_identity_guard_disabled: ContextVar[bool] = ContextVar(
    "tracker_identity_guard_disabled", default=False
)
_rewriting_unidentified_events: ContextVar[bool] = ContextVar(
    "tracker_rewriting_unidentified_events", default=False
)


@dataclass
class SaveAttempt:
    """What earlier attempts of one ``save`` call got through.

    ``new_events`` is ``None`` until the first attempt has computed the turn's
    new events; ``published`` turns true once they were streamed, and a retry
    of the same ``save`` then does not stream them again.
    """

    new_events: Optional[List[Event]] = None
    published: bool = False


_save_attempt: ContextVar[Optional[SaveAttempt]] = ContextVar(
    "tracker_save_attempt", default=None
)


_call_timeout_lifted: ContextVar[bool] = ContextVar(
    "tracker_call_timeout_lifted", default=False
)

_startup_retry_deadline: ContextVar[Optional[float]] = ContextVar(
    "tracker_store_startup_retry_deadline", default=None
)

# ``(conversation_id, store_token)`` of the conversation that
# ``get_or_create_tracker`` just read as absent from the store named by the
# token, until the base ``create_tracker`` claims it.
_absent_conversation: ContextVar[Optional[Tuple[str, int]]] = ContextVar(
    "tracker_absent_conversation", default=None
)


def tracker_slots(store: Any) -> Optional[list]:
    """Return slot definitions for rebuilding a stored tracker."""
    if getattr(store, "use_permissive_slots", False):
        return None
    domain = getattr(store, "domain", None)
    if domain is None:
        return None
    return domain.slots


def start_session_after_expiry(store: Any) -> bool:
    """Return the session policy used when appending or slicing events."""
    if getattr(store, "use_permissive_slots", False):
        return True
    domain = getattr(store, "domain", None)
    if domain is None:
        return True
    return bool(domain.session_config.start_session_after_expiry)


def slices_at_session_started(store: Any) -> bool:
    """Return whether the latest session starts at the last ``SessionStarted``.

    True for Mantle stores. Mantle never runs ``action_session_start``; it
    writes ``SessionStarted``, which resets slots (Mantle memory) and the
    dialogue stack on replay, so replaying from it gives the same slot values
    and stack as replaying the whole history.

    This encodes a product decision: a Mantle read may drop earlier sessions.
    Their events then leave the loaded tracker, including the utterances the
    engine reads for LLM history. Returning ``False`` here restores
    full-history reads for Mantle; no other code needs to change.
    """
    return bool(getattr(store, "use_permissive_slots", False))


def persisted_event_count(
    store: Any,
    stored: Optional[DialogueStateTracker],
    tracker: DialogueStateTracker,
) -> int:
    """Return how many leading events of ``tracker`` are already persisted.

    ``stored`` is the latest session as the store loads it now. Usually
    ``tracker`` was loaded the same way, so the count is
    ``len(stored.events)``. A Mantle tracker can also hold events before the
    stored slice: an earlier session when a turn started a new session and
    saved more than once, or the full history from ``retrieve_full_tracker``.
    The stored slice then begins at a ``SessionStarted`` that sits later in
    ``tracker``, and the count is that position plus the slice length.

    A CALM tracker can likewise hold the previous session when a turn started
    a new session and saved more than once. Its stored events carry no
    ``event_id``, so the stored slice's first event is found by its content.

    Falls back to ``len(stored.events)`` when the slice's first event is not
    in ``tracker``. For a Mantle store this logs a warning: the tracker and
    the stored session have diverged, for example because another writer
    started a newer session since the tracker was read.
    """
    if stored is None or not stored.events:
        return 0
    stored_count = len(stored.events)
    if not slices_at_session_started(store):
        start_index = _index_of_stored_classic_event(tracker, stored.events[0])
        return stored_count if start_index is None else start_index + stored_count
    session_start = stored.events[0]
    if not isinstance(session_start, SessionStarted):
        return stored_count
    start_index = index_of_persisted_event(tracker, session_start)
    if start_index is None:
        # The tracker was not loaded from this stored session, so the length
        # offset can write an event twice or skip one.
        structlogger.warning(
            "tracker_store.persisted_event_count.stored_session_start_not_in_tracker",
            sender_id=tracker.sender_id,
            stored_event_count=stored_count,
            tracker_event_count=len(tracker.events),
        )
        return stored_count
    return start_index + stored_count


def index_of_persisted_event(
    tracker: DialogueStateTracker, persisted: Event
) -> Optional[int]:
    """Return the index in ``tracker`` of the event persisted as ``persisted``.

    Mantle events keep their ``event_id`` through storage; older rows have
    none, so those match on type and timestamp, which round-trip exactly.
    """
    for index in range(len(tracker.events) - 1, -1, -1):
        candidate = tracker.events[index]
        if type(candidate) is not type(persisted):
            continue
        if candidate.event_id is not None and persisted.event_id is not None:
            if candidate.event_id == persisted.event_id:
                return index
        elif candidate.timestamp == persisted.timestamp:
            return index
    return None


def _index_of_stored_classic_event(
    tracker: DialogueStateTracker, stored_event: Event
) -> Optional[int]:
    """Return the index in ``tracker`` of the event persisted as ``stored_event``.

    Classic events are stored without ``event_id``. Matching the whole
    serialised event, not only its type and timestamp, keeps events written
    in the same instant, such as the ones ``action_session_start`` adds, apart.
    The first event is checked first: a tracker loaded from the stored slice
    starts with it, and an equal event later in that tracker must not win.
    """
    stored_dict = stored_event.as_dict()

    def _is_stored_event(candidate: Event) -> bool:
        return (
            type(candidate) is type(stored_event)
            and candidate.timestamp == stored_event.timestamp
            and candidate.as_dict() == stored_dict
        )

    if tracker.events and _is_stored_event(tracker.events[0]):
        return 0
    last_index = len(tracker.events) - 1
    for offset, candidate in enumerate(reversed(tracker.events)):
        if _is_stored_event(candidate):
            return last_index - offset
    return None


def require_stored_event_identity(store: Any, tracker: DialogueStateTracker) -> None:
    """Raise when a Mantle store loads a latest session with identity-less events.

    Classic stores are never checked.

    Mantle sessions have no ``action_session_start`` marker, so the replay-safe
    slice is the whole history; the session boundary is the last
    ``SessionStarted``. Flat rows never carry identity and are never flagged:
    only events loaded from a ProtoJSON row record gaps.

    Raises:
        MissingMandatoryEventPropertiesError: If an event of the latest session
            was loaded without ``event_id``, ``sequence`` or ``session_id``.
    """
    if _identity_guard_disabled.get() or not store.uses_proto_json():
        return
    events = list(tracker.events)
    session_start = max(
        (i for i, event in enumerate(events) if isinstance(event, SessionStarted)),
        default=0,
    )
    gap_counts: Counter[str] = Counter()
    affected_events = 0
    for event in events[session_start:]:
        if event.stored_identity_gaps:
            affected_events += 1
            gap_counts.update(event.stored_identity_gaps)
    if not affected_events:
        return

    error = MissingMandatoryEventPropertiesError(
        tracker.sender_id, affected_events, dict(gap_counts)
    )
    structlogger.warning(
        "tracker_store.retrieve.stored_event_identity_missing", **error.log_fields
    )
    raise error


@contextmanager
def without_identity_guard() -> Iterator[None]:
    """Let reads in this block load a session whose events lost their identity.

    For callers that must read a broken conversation to repair or replace it.
    Saving stays strict: the mapper still rejects events without identity.

    The guard is a ContextVar, which ``loop.run_in_executor`` does not copy into
    the worker thread. A read run there is guarded again, so keep these reads on
    the event loop.
    """
    token = _identity_guard_disabled.set(True)
    try:
        yield
    finally:
        _identity_guard_disabled.reset(token)


@contextmanager
def rewrite_unidentified_events() -> Iterator[None]:
    """Let a store write back events that already lost their identity.

    Anonymization and deletion rewrite a whole conversation, and events from
    before a restart may have no identity. They are written back without it, so
    one of them cannot block the rewrite of the events around it. Saves outside
    this block stay strict.
    """
    token = _rewriting_unidentified_events.set(True)
    try:
        yield
    finally:
        _rewriting_unidentified_events.reset(token)


def rewriting_unidentified_events() -> bool:
    return _rewriting_unidentified_events.get()


@contextmanager
def pending_save(
    new_events: Sequence[Event],
    *,
    timeout: Optional[float] = None,
) -> Iterator[None]:
    """Bind per-call save data for the duration of ``save_tracker``."""
    events_token = _pending_new_events.set(new_events)
    timeout_token = _pending_save_timeout.set(timeout)
    try:
        yield
    finally:
        _pending_new_events.reset(events_token)
        _pending_save_timeout.reset(timeout_token)


def pending_new_events() -> Optional[List[Event]]:
    """Return events bound by :func:`pending_save`, if any."""
    events = _pending_new_events.get()
    if events is None:
        return None
    return list(events)


def pending_save_timeout() -> Optional[float]:
    """Return the Redis TTL bound by :func:`pending_save`, if any."""
    return _pending_save_timeout.get()


@contextmanager
def recording_save_attempt() -> Iterator[SaveAttempt]:
    """Bind a :class:`SaveAttempt` that lifecycle ``save`` fills in or reads."""
    attempt = SaveAttempt()
    token = _save_attempt.set(attempt)
    try:
        yield attempt
    finally:
        _save_attempt.reset(token)


@contextmanager
def shared_save_attempt() -> Iterator[SaveAttempt]:
    """Yield the bound :class:`SaveAttempt`, binding one if there is none.

    A retry wrapper uses this so every attempt of one ``save`` call sees the
    same record, whether or not a wrapper above it bound one.
    """
    attempt = _save_attempt.get()
    if attempt is not None:
        yield attempt
        return
    with recording_save_attempt() as attempt:
        yield attempt


def current_save_attempt() -> Optional[SaveAttempt]:
    """Return the attempt bound by :func:`recording_save_attempt`, if any."""
    return _save_attempt.get()


@contextmanager
def without_call_timeout() -> Iterator[None]:
    """Run the store calls made inside without the store's call timeout.

    A store bounds the calls made while a message is handled, because they
    hold a conversation lock. This is for offline bulk reads that hold no
    lock and read whole conversations of any length, such as an export. Do
    not use it where a conversation lock is held.

    The request travels with the caller's context, so it passes through the
    store wrappers and does not affect calls made by other tasks. A store
    without a call timeout ignores it.
    """
    token = _call_timeout_lifted.set(True)
    try:
        yield
    finally:
        _call_timeout_lifted.reset(token)


def call_timeout_is_lifted() -> bool:
    """Return whether the caller is inside :func:`without_call_timeout`."""
    return _call_timeout_lifted.get()


@contextmanager
def startup_retries_until(deadline: float) -> Iterator[None]:
    """Limit how long a store built in this context retries its first connection.

    At start-up a store may wait for its database for as long as it takes.
    A retry wrapper that rebuilds the store cannot: the build holds the
    credentials it started with, and no other rebuild starts while it runs.

    Args:
        deadline: ``time.monotonic()`` value after which the store raises
            the connection error and does not retry.
    """
    token = _startup_retry_deadline.set(deadline)
    try:
        yield
    finally:
        _startup_retry_deadline.reset(token)


def startup_retry_deadline() -> Optional[float]:
    """Return the deadline set by :func:`startup_retries_until`, if any."""
    return _startup_retry_deadline.get()


@contextmanager
def creating_absent_conversation(
    conversation_id: str, store_token: int
) -> Iterator[None]:
    """Tell the ``create_tracker`` call made inside that the store holds no events.

    ``create_tracker`` is public and takes no argument for this, so that a
    store overriding it keeps its signature. ``store_token`` names the store
    that was read.
    """
    token = _absent_conversation.set((conversation_id, store_token))
    try:
        yield
    finally:
        _absent_conversation.reset(token)


def claim_absent_conversation(conversation_id: str, store_token: int) -> bool:
    """Return whether the caller just read ``conversation_id`` as absent.

    True once per :func:`creating_absent_conversation`, and only for the
    conversation and store it names, so a second tracker created in the same
    call, or one created for another conversation or store, reads the store
    when it is saved.
    """
    if _absent_conversation.get() != (conversation_id, store_token):
        return False
    _absent_conversation.set(None)
    return True
