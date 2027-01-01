# @scry.bind impl~d784ad01 spec.deliverable~5af0b171#FR7
# @scry.bind impl~d784ad02 spec.deliverable~5af0b171#DR2
"""Module D — ambient bucket manager.

Implements:

  FR7 — Ambient bucket auto-rotation (Monday 00:00 UTC weekly).
  DR2 — Per-track ambient bucket; at most one active per track;
        no cross-track pooling.

Surface:

    get_or_create_ambient(track, now_utc, *, mint_id, closer) -> str

The D->G edge (the auto-close on rotation) is uni-directional, as
required by the decomposition. We model G as an `AmbientCloser`
Protocol so D doesn't import G's concrete code, and we don't take a
back-edge from G to D either: G is given the `deliverable_id` and
the `closed_at` timestamp, and from there closes the bucket on its
own.

Boundary:

- D does NOT decide what gets attributed to the bucket — that's E.
- D does NOT compute drift or write closed_at — that's G.
- D does NOT aggregate actuals — that's F.
- D scans the on-disk marker tree (agent/deliverables/) to find the
  current ambient bucket for a track. The disk is the source of
  truth (DR1).

INV-5 (minted IDs) is preserved by requiring the caller to inject
an `IdMinter` callable that has already produced a minted hash. D
does not mint inline.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Callable, Optional, Protocol

from .a_marker import (
    AMBIENT_ID_RE,
    DELIVERABLES_DIR,
    DeliverableMarker,
    MarkerValidationError,
    load_marker,
    save_marker,
)


# ------------------------------------------------------------------
# ISO-week helpers (FR7: "Monday 00:00 UTC per ISO 8601")
# ------------------------------------------------------------------


def iso_week_label(dt: datetime) -> str:
    """Return the ISO week label `YYYYWWW` for *dt* (e.g. `2026W21`).

    Uses ISO 8601 week numbering — Monday is day 1, weeks with at
    least 4 days in the new year belong to the new ISO year. This is
    Python's stdlib `isocalendar()` behaviour.
    """
    _require_utc(dt)
    iso_year, iso_week, _ = dt.isocalendar()
    return f"{iso_year:04d}W{iso_week:02d}"


def iso_week_start(dt: datetime) -> datetime:
    """Return the start instant (Monday 00:00 UTC) of *dt*'s ISO week."""
    _require_utc(dt)
    # Monday is weekday 0 in Python; isoweekday is 1.
    days_since_monday = dt.isoweekday() - 1
    monday_date = dt.date() - timedelta(days=days_since_monday)
    return datetime(
        monday_date.year,
        monday_date.month,
        monday_date.day,
        0, 0, 0,
        tzinfo=timezone.utc,
    )


def _require_utc(dt: datetime) -> None:
    if dt.tzinfo is None or dt.utcoffset() != timedelta(0):
        raise ValueError(
            "FR7: ambient ISO-week boundaries are defined in UTC; "
            f"received non-UTC or naive datetime {dt!r}"
        )


# ------------------------------------------------------------------
# Errors + Protocols
# ------------------------------------------------------------------


class AmbientBucketError(MarkerValidationError):
    """A failure in the ambient-bucket manager surface."""


class AmbientCloser(Protocol):
    """The G-side surface D needs.

    G implements this to close an ambient bucket when D detects
    rotation. The D->G edge is uni-directional per the decomposition.
    """

    def close_ambient(
        self,
        deliverable_id: str,
        closed_at: datetime,
    ) -> None:
        ...


# An `IdMinter` is a function that, given a slug-prefix (the
# pre-hash portion of an ambient deliverable ID), returns a freshly
# minted 8-hex-digit hash. INV-5 lives at the boundary — D refuses
# to write a marker whose ID didn't come through this callable.
IdMinter = Callable[[str], str]


# ------------------------------------------------------------------
# Ambient marker scan
# ------------------------------------------------------------------


@dataclass(frozen=True)
class _ParsedAmbientId:
    track: str
    iso_week: str
    hash_: str


def _parse_ambient_id(deliverable_id: str) -> Optional[_ParsedAmbientId]:
    """Return the `(track, iso_week, hash)` parts of *deliverable_id*.

    Returns None if the id does not match the ambient regex.
    """
    if not AMBIENT_ID_RE.match(deliverable_id):
        return None
    # Strip prefix "deliverable.ambient."
    body, _, hash_ = deliverable_id.partition("~")
    rest = body[len("deliverable.ambient."):]
    # rest = "<track>.<isoweek>"; track may contain dots? no — the
    # AMBIENT_ID_RE constrains track to [a-z0-9-]+, so the last
    # dot-separated segment is the iso-week.
    track, _, iso_week = rest.rpartition(".")
    return _ParsedAmbientId(track=track, iso_week=iso_week, hash_=hash_)


def find_active_ambient(
    track: str,
    *,
    deliverables_dir: Optional[Path] = None,
) -> Optional[DeliverableMarker]:
    """Return the *active* ambient bucket marker for *track*, or None.

    DR2: there MUST be at most one active ambient bucket per track.
    If we find more than one, that's a substrate-state corruption —
    surface it as `AmbientBucketError` rather than silently picking.

    *deliverables_dir* defaults to module-level `DELIVERABLES_DIR`.
    Resolved at call time so a test/patch can swap the directory.
    """
    # Re-read module attr at call time so monkey-patching works.
    from agent.runtime.deliverable import a_marker as _am
    if deliverables_dir is None:
        deliverables_dir = _am.DELIVERABLES_DIR
    if not deliverables_dir.exists():
        return None

    matches: list[DeliverableMarker] = []
    prefix = f"deliverable.ambient.{track}."
    for path in deliverables_dir.glob("deliverable.ambient.*.md"):
        # Cheap filename gate before parsing.
        if not path.name.startswith(prefix):
            continue
        try:
            marker = load_marker(path.stem)
        except (FileNotFoundError, MarkerValidationError):
            continue
        if marker.extras.get("shape") != "ambient":
            continue
        if marker.extras.get("track") != track:
            continue
        if marker.extras.get("lifecycle") == "active":
            matches.append(marker)

    if len(matches) > 1:
        ids = ", ".join(m.id for m in matches)
        raise AmbientBucketError(
            f"DR2: found {len(matches)} active ambient buckets for "
            f"track={track!r} ({ids}); substrate state is corrupt"
        )
    return matches[0] if matches else None


# ------------------------------------------------------------------
# Bucket creation
# ------------------------------------------------------------------


def _new_ambient_marker(
    *,
    track: str,
    iso_week: str,
    hash_: str,
    opened_at: datetime,
) -> DeliverableMarker:
    """Build the in-memory `DeliverableMarker` for a fresh ambient bucket.

    Does NOT touch disk. Caller (this module) calls save_marker.
    """
    _require_utc(opened_at)
    deliverable_id = f"deliverable.ambient.{track}.{iso_week}~{hash_}"

    summary = (
        f"Ambient bucket for track={track} ISO-week {iso_week}. "
        f"Catches wake actuals for {track} that lack M1/M2/M3 "
        f"attribution. Auto-closes at next Monday 00:00 UTC."
    )
    rationale = (
        f"FR7 / DR2: the substrate guarantees at most one active "
        f"ambient bucket per track. This is {track}'s bucket for "
        f"{iso_week}."
    )
    return DeliverableMarker(
        id=deliverable_id,
        summary=summary,
        status="active",
        weight=0.5,
        tags=[
            "kind:deliverable",
            "deliverable",
            "shape:ambient",
            "ambient",
            f"track:{track}",
            track,
            f"iso-week:{iso_week}",
            iso_week,
        ],
        rationale=rationale,
        applies=(
            "aggregating un-attributed wake actuals on a per-track "
            "weekly basis, finding the active ambient bucket for a "
            "track, citing the bucket as the ambient fallback in C "
            "(attribution resolver)"
        ),
        seeded_questions=[
            f"What is the ambient bucket for {track} this week?",
            f"ambient bucket {track} {iso_week}",
            "How do ambient buckets rotate?",
        ],
        extras={
            "shape": "ambient",
            "track": track,
            "lifecycle": "active",
            "opened_at": opened_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        },
    )


def create_ambient(
    *,
    track: str,
    iso_week: str,
    mint_id: IdMinter,
    opened_at: datetime,
) -> DeliverableMarker:
    """Create + persist a fresh active ambient bucket for *(track, iso_week)*.

    *mint_id* receives the slug-prefix (everything up to but not
    including the `~`) and returns a freshly minted 8-hex hash. This
    is the INV-5 boundary — D refuses to construct the marker
    otherwise.
    """
    slug_prefix = f"deliverable.ambient.{track}.{iso_week}"
    hash_ = mint_id(slug_prefix)
    _validate_mint_hash(hash_)
    deliverable_id = f"{slug_prefix}~{hash_}"
    if not AMBIENT_ID_RE.match(deliverable_id):
        raise AmbientBucketError(
            f"FR2: minted ambient id {deliverable_id!r} does not "
            f"match the ambient-id regex"
        )

    marker = _new_ambient_marker(
        track=track,
        iso_week=iso_week,
        hash_=hash_,
        opened_at=opened_at,
    )
    save_marker(marker, minted=True)
    return marker


def _validate_mint_hash(hash_: str) -> None:
    if not isinstance(hash_, str) or len(hash_) != 8:
        raise AmbientBucketError(
            f"INV-5: minted hash must be exactly 8 hex chars; got {hash_!r}"
        )
    try:
        int(hash_, 16)
    except ValueError as exc:
        raise AmbientBucketError(
            f"INV-5: minted hash must be hex; got {hash_!r}"
        ) from exc


# ------------------------------------------------------------------
# The FR7 entry point
# ------------------------------------------------------------------


def get_or_create_ambient(
    track: str,
    now_utc: datetime,
    *,
    mint_id: IdMinter,
    closer: AmbientCloser,
) -> str:
    """Return the deliverable-id of the active ambient bucket for *track*.

    FR7 cases:

    - No active bucket: create one for ``now_utc``'s ISO week, return.
    - Active bucket whose ISO-week matches ``now_utc``: return its id.
    - Active bucket whose ISO-week is in the past: ask *closer* to
      close it (FR6 auto-close path, no drift_reason), then create a
      new bucket for ``now_utc``'s ISO week and return that.

    *closer* is invoked exactly once per rotation. It is up to G's
    implementation to make the close idempotent on retry; D treats
    the call as authoritative.
    """
    _require_utc(now_utc)
    current_week = iso_week_label(now_utc)

    existing = find_active_ambient(track)
    if existing is None:
        new = create_ambient(
            track=track,
            iso_week=current_week,
            mint_id=mint_id,
            opened_at=now_utc,
        )
        return new.id

    parsed = _parse_ambient_id(existing.id)
    if parsed is None:
        # The marker exists but its id is malformed; refuse to
        # silently overwrite — surface the corruption.
        raise AmbientBucketError(
            f"DR2: active ambient bucket {existing.id!r} for track "
            f"{track!r} has a malformed ambient id"
        )

    if parsed.iso_week == current_week:
        return existing.id

    # Rotation path. The closing edge to G.
    closer.close_ambient(existing.id, now_utc)

    # After G closes it, the bucket's lifecycle should be 'closed'.
    # We don't re-check here — D's contract is "call the closer";
    # G's contract is "lifecycle becomes closed". If G fails to do
    # so, find_active_ambient on the next call will surface DR2
    # corruption (two active buckets), which is the right place to
    # notice.
    new = create_ambient(
        track=track,
        iso_week=current_week,
        mint_id=mint_id,
        opened_at=now_utc,
    )
    return new.id
