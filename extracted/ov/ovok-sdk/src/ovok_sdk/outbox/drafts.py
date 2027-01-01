"""The items that save a reading or delete one, before the outbox adds their owner, state and times."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from ovok_sdk.outbox.models import BundleEntry, OutboxDeleteTarget, OutboxItem, OutboxKind, Resource
from ovok_sdk.resources.measurement_builder import is_reading_group
from ovok_sdk.resources.measurement_entries import (
    encode_search_value,
    entry_for_observation,
    link_observation_members,
    stable_value_id,
)
from ovok_sdk.resources.measurement_series import SERIES_IDENTIFIER_SYSTEM
from ovok_sdk.resources.measurement_services import SEGMENT_IDENTIFIER_SYSTEM, parse_date

SEGMENT_SEQ = re.compile(r"[0-9]*")


@dataclass(frozen=True, kw_only=True)
class OutboxDraft:
    """What the outbox needs to store an item.

    Attributes:
        id: The item's ID.
        kind: What the item holds.
        entries: The Bundle entries to send.
        recorded_at: When the reading was taken, in epoch milliseconds.
        group: The recording the item belongs to.
        seq: The position in the recording.
    """

    id: str
    kind: OutboxKind
    entries: list[BundleEntry]
    recorded_at: int
    group: str | None = None
    seq: int | None = None


@dataclass(frozen=True)
class _Position:
    recording: str
    seq: int


def drafts_for(observations: list[Resource], options: Resource, owner_key: str, now: int) -> list[OutboxDraft]:
    """Return one draft for a reading or a series; for a long recording, one per segment, then its group.

    Args:
        observations: The reading's Observations, main one first.
        options: As for `entry_for_observation`.
        owner_key: The account the items belong to.
        now: The current time, in epoch milliseconds, for readings without a time.

    Returns:
        The drafts, the one that closes the reading last.
    """
    linked = link_observation_members(observations)
    segments = [
        (observation, position)
        for observation in linked
        if (position := _position_of(observation)) is not None
    ]
    is_long_recording = len(segments) > 1 and any(map(is_reading_group, linked))
    if is_long_recording:
        return _recording_drafts(linked, segments, options, owner_key, now)
    return [_whole_draft(linked, options, owner_key, now)]


def delete_draft(target: OutboxDeleteTarget, subject: str, owner_key: str, now: int) -> OutboxDraft:
    """Return the draft that deletes the Observations with an identifier, conditionally.

    Args:
        target: The identifier.
        subject: The Patient reference the Observations belong to.
        owner_key: The account the item belongs to.
        now: The current time, in epoch milliseconds.

    Returns:
        The draft.
    """
    identifier = encode_search_value(f"{target.system}|{target.value}")
    url = f"Observation?identifier={identifier}&subject={encode_search_value(subject)}"
    return OutboxDraft(
        id=_id_for(owner_key, f"delete|{target.system}|{target.value}|{subject}"),
        kind="delete",
        entries=[{"request": {"method": "DELETE", "url": url}}],
        recorded_at=now,
    )


def keeps_progress(existing: OutboxItem | None, draft: OutboxDraft) -> bool:
    """Return whether a pending reading or deletion saved again keeps its attempts.

    It does, unless the draft is a newer version of a reading written over by its identifiers.

    Args:
        existing: The item stored under the draft's ID.
        draft: The draft.

    Returns:
        True when the stored item stays as it is.
    """
    return (
        existing is not None
        and existing.state == "pending"
        and draft.kind in ("measurement", "delete")
        and not _is_newer_version(existing, draft)
    )


def item_of(draft: OutboxDraft, owner_key: str, created_at: int) -> OutboxItem:
    """Return the pending, untried item a draft stores.

    Args:
        draft: The draft.
        owner_key: The account the item belongs to.
        created_at: When the item entered the outbox, in epoch milliseconds.

    Returns:
        The item.
    """
    return OutboxItem(
        id=draft.id,
        owner_key=owner_key,
        kind=draft.kind,
        group=draft.group,
        seq=draft.seq,
        state="pending",
        attempts=0,
        next_attempt_at=0,
        created_at=created_at,
        recorded_at=draft.recorded_at,
        entries=draft.entries,
    )


def measurement_item_id(owner_key: str, entries: list[BundleEntry]) -> str:
    """Return the ID of a reading's item: by its searches when written over, else by its content.

    Args:
        owner_key: The account the item belongs to.
        entries: The reading's entries.

    Returns:
        The ID.
    """
    if _writes_over(entries):
        key = "|".join(entry.get("request", {}).get("url", "") for entry in entries)
    else:
        key = "|".join(entry.get("fullUrl", "") for entry in entries)
    return _id_for(owner_key, key)


def recorded_at_of(observation: Resource | None, fallback: int) -> int:
    """Return when an Observation was taken, in epoch milliseconds.

    Args:
        observation: The Observation.
        fallback: The time to use when it has none.

    Returns:
        Its `effectiveDateTime` or `effectivePeriod.start`, else `fallback`.
    """
    observation = observation or {}
    period = observation.get("effectivePeriod") or {}
    taken = parse_date(observation.get("effectiveDateTime") or period.get("start"))
    return fallback if taken is None else int(taken.timestamp() * 1000)


def _recording_drafts(
    observations: list[Resource],
    segments: list[tuple[Resource, _Position]],
    options: Resource,
    owner_key: str,
    now: int,
) -> list[OutboxDraft]:
    drafts = [_segment_draft(segment, position, owner_key, now) for segment, position in segments]
    closing = [observation for observation in observations if _position_of(observation) is None]
    recording = drafts[0].group or ""
    last_seq = max(draft.seq or 0 for draft in drafts)
    group = OutboxDraft(
        id=_id_for(owner_key, f"group|{recording}"),
        kind="measurement",
        entries=[_entry_for(observation, options) for observation in closing],
        recorded_at=recorded_at_of(closing[-1] if closing else None, now),
        group=recording,
        seq=last_seq + 1,
    )
    return [*drafts, group]


def _segment_draft(segment: Resource, position: _Position, owner_key: str, now: int) -> OutboxDraft:
    identifier = _identifier_value(segment, SEGMENT_IDENTIFIER_SYSTEM)
    overwrite = {"identifier_systems": [SEGMENT_IDENTIFIER_SYSTEM], "replace": True}
    return OutboxDraft(
        id=_id_for(owner_key, f"segment|{identifier}"),
        kind="segment",
        entries=[entry_for_observation(segment, overwrite)],
        recorded_at=recorded_at_of(segment, now),
        group=position.recording,
        seq=position.seq,
    )


def _whole_draft(observations: list[Resource], options: Resource, owner_key: str, now: int) -> OutboxDraft:
    entries = [_entry_for(observation, options) for observation in observations]
    recorded_at = recorded_at_of(observations[0] if observations else None, now)
    series = next(
        (
            value
            for value in (_identifier_value(item, SERIES_IDENTIFIER_SYSTEM) for item in observations)
            if value is not None
        ),
        None,
    )
    if series is None:
        return OutboxDraft(
            id=measurement_item_id(owner_key, entries),
            kind="measurement",
            entries=entries,
            recorded_at=recorded_at,
        )
    return OutboxDraft(
        id=_id_for(owner_key, f"series|{series}"),
        kind="series",
        entries=entries,
        recorded_at=recorded_at,
    )


def _entry_for(observation: Resource, options: Resource) -> BundleEntry:
    if _identifier_value(observation, SERIES_IDENTIFIER_SYSTEM) is None:
        return entry_for_observation(observation, options)
    systems = [*options.get("identifier_systems", []), SERIES_IDENTIFIER_SYSTEM]
    return entry_for_observation(observation, {**options, "identifier_systems": systems, "replace": True})


def _is_newer_version(existing: OutboxItem, draft: OutboxDraft) -> bool:
    return draft.group is None and _writes_over(draft.entries) and existing.entries != draft.entries


def _writes_over(entries: list[BundleEntry]) -> bool:
    return all(entry.get("request", {}).get("method") == "PUT" for entry in entries)


def _position_of(observation: Resource) -> _Position | None:
    value = _identifier_value(observation, SEGMENT_IDENTIFIER_SYSTEM) or ""
    recording, divider, seq = value.rpartition("/")
    if not divider or not recording or not SEGMENT_SEQ.fullmatch(seq):
        return None
    return _Position(recording, int(seq or "0"))


def _identifier_value(observation: Resource, system: str) -> str | None:
    return next(
        (
            str(identifier["value"])
            for identifier in observation.get("identifier") or []
            if isinstance(identifier, dict)
            and identifier.get("system") == system
            and identifier.get("value") is not None
        ),
        None,
    )


def _id_for(owner_key: str, key: str) -> str:
    identity: dict[str, Any] = {"ownerKey": owner_key, "key": key}
    return stable_value_id(identity)
