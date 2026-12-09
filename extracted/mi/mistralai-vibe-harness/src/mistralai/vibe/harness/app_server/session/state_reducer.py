"""Fold Session events into a `SessionState`, as `SessionClient` and the local host do."""

from bisect import bisect_left, bisect_right
from itertools import islice
from operator import attrgetter, le
from typing import cast
from weakref import WeakValueDictionary

from jsonpatch import JsonPatch
from pydantic import JsonValue

from .models.common import EventId, TurnId
from .models.events import (
    BackgroundProcessesUpdatedEvent,
    CallbackOpenedEvent,
    CallbackResolvedEvent,
    ClientEvent,
    HistoryEntryAddedEvent,
    HistoryEntryCompletedEvent,
    HistoryEntryPatchedEvent,
    HistoryRewoundEvent,
    JsonPatchAppendOperation,
    JsonPatchOperation,
    SessionRetryUpdatedEvent,
    SessionTerminatedEvent,
    SessionUpdatedEvent,
    SessionUsageUpdatedEvent,
    ToolCallArgumentsAppendedEvent,
    TurnStartedEvent,
    TurnTerminatedEvent,
    TurnUpdatedEvent,
)
from .models.history import HistoryEntry, HistoryEntryAdapter
from .models.state import Page, RetryState, SessionState, TurnState


class SessionEventSequenceError(RuntimeError):
    """Raised when a transport violates the session-scoped event contract."""


def reduce_session_event(
    state: SessionState,
    event: ClientEvent,
    *,
    previous_event_id: EventId | None,
    cold_entry_ids: frozenset[str] = frozenset(),
) -> SessionState:
    """Fold one event into the state. ``previous_event_id`` is the id of the event before it.

    ``cold_entry_ids`` are the history entries the state does not hold, left on disk. A rewind
    keeps them all: they are older than any entry the state holds, which the caller guarantees
    by reading them back first when a rewind cuts at or before the newest of them.

    A state given to or returned by this function must never be changed in place: neither its
    history page's ``items`` list nor the page's ``items`` attribute. The reducer remembers which
    history pages it found sorted by index with each ID once, and folds an event into such a
    page without checking it again, so a page reordered in place would stay out of order.
    """
    payload = event.payload
    match payload:
        case SessionUpdatedEvent(session=session):
            return state.model_copy(update={"session": session})
        case SessionUsageUpdatedEvent(usage=usage, context_tokens=context_tokens, turn=turn):
            update: dict[str, object] = {"usage": usage, "context_tokens": context_tokens}
            if turn is not None and state.turns is not None:
                items = [
                    candidate.model_copy(update={"usage": turn.usage})
                    if candidate.id == turn.id
                    else candidate
                    for candidate in state.turns.items
                ]
                update["turns"] = state.turns.model_copy(update={"items": items})
            return state.model_copy(update=update)
        case SessionRetryUpdatedEvent(retrying=None, call_id=str() as call_id) if (
            state.retrying is not None and state.retrying.call_id != call_id
        ):
            # A late clear of an earlier call must not end a later call's retry.
            return state
        case SessionRetryUpdatedEvent(retrying=RetryState() as retrying) if (
            retrying.turn_id != state.active_turn_id
        ):
            # A late retry of an ended Turn would otherwise show until the next Turn ends.
            return state
        case SessionRetryUpdatedEvent(retrying=retrying):
            return state.model_copy(update={"retrying": retrying})
        case SessionTerminatedEvent(session=session):
            return state.model_copy(
                update={
                    "session": session,
                    "active_turn_id": None,
                    "active_callbacks": [],
                    "retrying": None,
                }
            )
        case HistoryEntryAddedEvent(entry=entry) | HistoryEntryCompletedEvent(entry=entry):
            return state.model_copy(update={"history": _upsert_history(state.history, entry)})
        case HistoryEntryPatchedEvent(entry_id=entry_id, entry_index=entry_index, patches=patches):
            if state.history is None:
                return state
            previous = (
                _entry_at(state.history.items, entry_id, entry_index)
                if _is_well_formed(state.history)
                else None
            )
            if previous is None:
                previous = next(
                    (candidate for candidate in state.history.items if candidate.id == entry_id),
                    None,
                )
            if previous is None:
                raise SessionEventSequenceError(f"History patch targets unknown entry: {entry_id}")
            if previous.index != entry_index:
                raise SessionEventSequenceError(
                    f"History patch index mismatch for {entry_id}: "
                    f"expected {previous.index}, received {entry_index}"
                )
            try:
                document = previous.model_dump(mode="json", by_alias=True)
                patched = _apply_json_patch(document, patches)
                updated = HistoryEntryAdapter.validate_python(patched)
            except Exception as error:
                raise SessionEventSequenceError(
                    f"Invalid history patch for entry {entry_id}"
                ) from error
            return state.model_copy(update={"history": _upsert_history(state.history, updated)})
        case HistoryRewoundEvent(
            from_entry_id=from_entry_id, from_index=from_index, removed_turn_ids=removed_turn_ids
        ):
            return _rewind(
                state, from_entry_id, from_index, frozenset(removed_turn_ids), cold_entry_ids
            )
        case TurnStartedEvent(turn=turn) | TurnUpdatedEvent(turn=turn):
            if isinstance(payload, TurnStartedEvent) and turn.started_after_event_id is None:
                turn = turn.model_copy(update={"started_after_event_id": previous_event_id})
            active_turn_id = turn.id if turn.status in {"running", "blocked"} else None
            status = "running" if active_turn_id is not None else "waiting"
            return with_turn(state, turn, active_turn_id, status, event.emitted_at)
        case TurnTerminatedEvent(turn=turn):
            if turn.terminated_event_id is None:
                # A repeated termination keeps the first id: the Turn ended there.
                end = _recorded_end(state, turn.id) or event.event_id
                turn = turn.model_copy(update={"terminated_event_id": end})
            updated = with_turn(state, turn, None, "waiting", event.emitted_at)
            # A retry cannot outlive its Turn, even if the runtime's clearing event is lost. One
            # Turn runs at a time, so the pending retry is this Turn's or a stale one.
            return updated.model_copy(update={"retrying": None})
        case BackgroundProcessesUpdatedEvent(processes=processes):
            return state.model_copy(update={"background_processes": processes})
        case CallbackOpenedEvent(callback=callback):
            callbacks = [
                candidate for candidate in state.active_callbacks if candidate.id != callback.id
            ]
            callbacks.append(callback)
            return state.model_copy(update={"active_callbacks": callbacks})
        case CallbackResolvedEvent(callback_id=callback_id):
            return state.model_copy(
                update={
                    "active_callbacks": [
                        callback
                        for callback in state.active_callbacks
                        if callback.id != callback_id
                    ]
                }
            )
        case ToolCallArgumentsAppendedEvent():
            # Live only: the tool call's completed entry carries its arguments.
            return state
        case _:
            return state


def holds_history_entry(page: Page[HistoryEntry], entry_id: str, index: int) -> bool:
    """Whether the page holds an entry with this ID, looked for first at this index."""
    if _entry_at(page.items, entry_id, index) is not None:
        return True
    return entry_id in map(_entry_id, page.items)


def _upsert_history(
    page: Page[HistoryEntry] | None, entry: HistoryEntry
) -> Page[HistoryEntry] | None:
    """The page with ``entry`` in place of the entry with its ID, the items sorted by index.

    Entries with equal indexes keep their arrival order, the upserted entry last. On a page
    sorted by index with each ID once, a binary search on the index finds the entry, which is
    replaced in a shallow copy of the items: a streamed delta costs no scan by ID and no sort. A
    new entry is inserted the same way once a pass over the IDs shows it is new. An entry whose
    index changed, or any other page, takes the general path: filter by ID, append and sort.
    """
    if page is None:
        return None
    items = page.items
    if _is_well_formed(page):
        start, end = _index_bounds(items, entry.index)
        position = _position_between(items, entry.id, start, end)
        if position is not None:
            updated = list(items)
            updated[position:end] = [*items[position + 1 : end], entry]
            return _remember_well_formed(page.model_copy(update={"items": updated}))
        if entry.id not in map(_entry_id, items):
            updated = list(items)
            updated.insert(end, entry)
            return _remember_well_formed(page.model_copy(update={"items": updated}))
    updated = [candidate for candidate in items if candidate.id != entry.id]
    updated.append(entry)
    updated.sort(key=_entry_index)
    return page.model_copy(update={"items": updated})


def _is_well_formed(page: Page[HistoryEntry]) -> bool:
    """Whether the page's items are sorted by index and hold each ID once.

    The check passes over every item once per page: a page this module built, or checked
    before, is remembered, so a streamed delta never repeats it.
    """
    key = (id(page), id(page.items))
    if _well_formed_pages.get(key) is page:
        return True
    items = page.items
    indexes = list(map(_entry_index, items))
    if not all(map(le, indexes, islice(indexes, 1, None))):
        return False
    if len(set(map(_entry_id, items))) != len(items):
        return False
    _well_formed_pages[key] = page
    return True


def _remember_well_formed(page: Page[HistoryEntry]) -> Page[HistoryEntry]:
    _well_formed_pages[(id(page), id(page.items))] = page
    return page


def _entry_at(items: list[HistoryEntry], entry_id: str, index: int) -> HistoryEntry | None:
    """The entry with this ID among the entries at this index, when the items are sorted."""
    start, end = _index_bounds(items, index)
    position = _position_between(items, entry_id, start, end)
    return None if position is None else items[position]


def _index_bounds(items: list[HistoryEntry], index: int) -> tuple[int, int]:
    """The slice of sorted items whose index is ``index``: empty where such an entry goes."""
    start = bisect_left(items, index, key=_entry_index)
    return start, bisect_right(items, index, lo=start, key=_entry_index)


def _position_between(items: list[HistoryEntry], entry_id: str, start: int, end: int) -> int | None:
    return next(
        (position for position in range(start, end) if items[position].id == entry_id), None
    )


_entry_id = attrgetter("id")
_entry_index = attrgetter("index")
# The pages `_is_well_formed` holds true for, keyed by the identities of the page and its items
# list. The fact lasts as long as the page only because no state is changed in place (see
# `reduce_session_event`); the entry leaves with the page.
_well_formed_pages: WeakValueDictionary[tuple[int, int], Page[HistoryEntry]] = WeakValueDictionary()


def _rewind(
    state: SessionState,
    from_entry_id: str,
    from_index: int,
    removed_turn_ids: frozenset[str],
    cold_entry_ids: frozenset[str],
) -> SessionState:
    """Drop every history entry from `from_index` on, and the removed Turns."""
    history = state.history
    removed_entry_ids: set[str] = set()
    kept_entry_ids: set[str] = set(cold_entry_ids)
    if history is not None:
        removed_entry_ids = {entry.id for entry in history.items if entry.index >= from_index}
        kept_entry_ids |= {entry.id for entry in history.items if entry.index < from_index}
        history = history.model_copy(
            update={"items": [entry for entry in history.items if entry.index < from_index]}
        )
    turns = state.turns
    if turns is not None:
        turns = turns.model_copy(
            update={
                "items": [
                    turn.model_copy(
                        update={
                            "history_entry_ids": _kept_turn_entries(
                                turn.history_entry_ids,
                                from_entry_id,
                                removed_entry_ids,
                                kept_entry_ids,
                            )
                        }
                    )
                    for turn in turns.items
                    if turn.id not in removed_turn_ids
                ]
            }
        )
    active_turn_id = None if state.active_turn_id in removed_turn_ids else state.active_turn_id
    return state.model_copy(
        update={"history": history, "turns": turns, "active_turn_id": active_turn_id}
    )


def _kept_turn_entries(
    entry_ids: list[str],
    from_entry_id: str,
    removed_entry_ids: set[str],
    kept_entry_ids: set[str],
) -> list[str]:
    """The entries a kept Turn holds after a rewind.

    An entry the reader's history shows is kept when its index comes before the rewind's, and
    so is every entry left on disk, which ``kept_entry_ids`` holds too. A Turn the rewind cut
    in its middle, at a steer, may list a kept entry after the steering message, as a reply
    whose index it took before the steer arrived. For an entry the reader's history page lacks
    and the disk does not hold, the Turn's order decides: the entries listed before the
    steering message are kept.
    """
    position = entry_ids.index(from_entry_id) if from_entry_id in entry_ids else len(entry_ids)
    return [
        entry_id
        for offset, entry_id in enumerate(entry_ids)
        if entry_id in kept_entry_ids or (offset < position and entry_id not in removed_entry_ids)
    ]


def _recorded_end(state: SessionState, turn_id: TurnId) -> EventId | None:
    """The id of the event that already ended this Turn, if the state has one."""

    if state.turns is None:
        return None
    turn = next((candidate for candidate in state.turns.items if candidate.id == turn_id), None)
    return None if turn is None else turn.terminated_event_id


def with_turn(
    state: SessionState,
    turn: TurnState,
    active_turn_id: TurnId | None,
    status: str,
    emitted_at: int,
) -> SessionState:
    turns = state.turns
    if turns is not None:
        previous = next((candidate for candidate in turns.items if candidate.id == turn.id), None)
        if previous is not None and turn.started_after_event_id is None:
            # Only the Turn's start says where it started: its updates keep that position.
            turn = turn.model_copy(
                update={"started_after_event_id": previous.started_after_event_id}
            )
        items = [candidate for candidate in turns.items if candidate.id != turn.id]
        items.append(turn)
        turns = turns.model_copy(update={"items": items})
    session = state.session.model_copy(
        update={
            "status": status,
            "updated_at": max(state.session.updated_at, emitted_at),
        }
    )
    return state.model_copy(
        update={
            "session": session,
            "active_turn_id": active_turn_id,
            "turns": turns,
        }
    )


def _apply_json_patch(
    document: dict[str, JsonValue],
    patches: list[JsonPatchOperation],
) -> dict[str, JsonValue]:
    """Apply the patches to ``document``, which an append changes in place."""
    current = document
    for patch in patches:
        if isinstance(patch, JsonPatchAppendOperation):
            _apply_append_patch(current, patch)
            continue
        operation = patch.model_dump(mode="json", by_alias=True)
        current = cast(dict[str, JsonValue], JsonPatch([operation]).apply(current))
    return current


def _apply_append_patch(document: JsonValue, patch: JsonPatchAppendOperation) -> None:
    parent, key = _resolve_json_pointer_parent(document, patch.path)
    if isinstance(parent, dict):
        value = parent.get(key)
        if not isinstance(value, str):
            raise ValueError(f"JSON Patch append target is not a string: {patch.path}")
        parent[key] = value + patch.value
        return
    if isinstance(parent, list):
        if key == "-":
            raise ValueError("JSON Patch append cannot target a new list element")
        index = _parse_json_pointer_index(key, len(parent))
        value = parent[index]
        if not isinstance(value, str):
            raise ValueError(f"JSON Patch append target is not a string: {patch.path}")
        parent[index] = value + patch.value
        return
    raise ValueError(f"JSON Patch append target parent is not a container: {patch.path}")


def _resolve_json_pointer_parent(document: JsonValue, path: str) -> tuple[JsonValue, str]:
    tokens = _json_pointer_tokens(path)
    if not tokens:
        raise ValueError("JSON Patch append cannot target the document root")
    current: JsonValue = document
    for token in tokens[:-1]:
        if isinstance(current, dict):
            if token not in current:
                raise ValueError(f"JSON Pointer path does not exist: {path}")
            current = current[token]
        elif isinstance(current, list):
            current = current[_parse_json_pointer_index(token, len(current))]
        else:
            raise ValueError(f"JSON Pointer path crosses a scalar: {path}")
    return current, tokens[-1]


def _json_pointer_tokens(path: str) -> list[str]:
    if path == "":
        return []
    if not path.startswith("/"):
        raise ValueError(f"Invalid JSON Pointer path: {path}")
    return [token.replace("~1", "/").replace("~0", "~") for token in path[1:].split("/")]


def _parse_json_pointer_index(token: str, length: int) -> int:
    if not token.isdigit():
        raise ValueError(f"JSON Pointer list token is not an index: {token}")
    index = int(token)
    if index >= length:
        raise ValueError(f"JSON Pointer list index is out of range: {token}")
    return index


__all__ = [
    "SessionEventSequenceError",
    "holds_history_entry",
    "reduce_session_event",
    "with_turn",
]
