# <!-- @scry.entry
# id: code.wake-id~a58688c9
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "topic:wake-id"
#   - "wake-id"
#   - "scope:runtime"
#   - "runtime"
#   - "topic:dashboard"
#   - "dashboard"
# summary: >
#   The one module that builds and parses wake ids. New ids are
#   <UTC second>_<track>_n<NNN> (e.g. 2026-12-15T20-16-28Z_worker-001_n000),
#   globally unique across tracks and instances. Legacy ids (<ts> and
#   <ts>-n<N>) still parse. Parsing reads by position (20-char date
#   prefix, 5-char _nNNN suffix), never by splitting on '_', because
#   track names are not validated. Exposes build, parse, is_wake_id,
#   wake_key, started_at. Also: wake_id.py, wake id format, globally
#   unique wake id, parse wake id, legacy wake id, wake_key join key,
#   n000 instance suffix, underscore wake id, WakeId dataclass.
# rationale: >
#   Wake ids collided across tracks that started in the same second
#   (scry-worker and worker-001, 2026-12-15) and a watcher joined on
#   wake_id alone. The originator approved the self-describing format
#   2026-12-16; every reader goes through this module so old and new
#   ids are handled in one place.
# applies: >
#   building a wake id, parsing a wake id, validating a wake id in a
#   route, joining wakes across tracks, getting the start time or
#   instance from a wake id
# seeded_questions:
#   - "How do I parse a wake id?"
#   - "What is the wake id format?"
#   - "wake id track instance parse by position"
#   - "How do I get the instance number from a wake id?"
#   - "legacy wake id -nN handling"
# depends_on: ["design.report-back~4b66cf36"]
# @scry.entry.end -->
"""Wake id grammar (design.report-back~4b66cf36, "Wake identity").

New:    2026-12-15T20-16-28Z_reflect-worker_n003
Legacy: 2026-12-15T20-16-28Z  and  2026-12-15T20-16-28Z-n3

Read by position, never split on '_': a track name may contain '_'.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone

TS_FORMAT = "%Y-%m-%dT%H-%M-%SZ"
TS_LEN = 20
MAX_INSTANCE = 999

_TS = r"\d{4}-\d\d-\d\dT\d\d-\d\d-\d\dZ"
_NEW_RE = re.compile(rf"^(?P<ts>{_TS})_(?P<track>.+)_n(?P<n>\d{{3}})$")
_LEGACY_RE = re.compile(rf"^(?P<ts>{_TS})(?:-n(?P<n>\d+))?$")


@dataclass(frozen=True)
class WakeId:
    raw: str
    started: datetime  # UTC
    track: str | None  # None for legacy ids
    instance: int | None  # None for legacy ids without -nN
    legacy: bool


def build(track: str, instance: int, started: datetime) -> str:
    """Return ``<ts>_<track>_n<NNN>`` for a wake that started at *started*."""
    if not track:
        raise ValueError("wake id needs a track name")
    if not 0 <= int(instance) <= MAX_INSTANCE:
        raise ValueError(f"instance {instance} outside 0..{MAX_INSTANCE}")
    if started.tzinfo is None:
        started = started.replace(tzinfo=timezone.utc)
    ts = started.astimezone(timezone.utc).strftime(TS_FORMAT)
    return f"{ts}_{track}_n{int(instance):03d}"


def _ts(s: str) -> datetime | None:
    try:
        return datetime.strptime(s, TS_FORMAT).replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def parse(wake_id: str) -> WakeId | None:
    """Parse a new or legacy wake id. ``None`` means it is not a wake id."""
    if not isinstance(wake_id, str) or len(wake_id) < TS_LEN:
        return None
    if len(wake_id) > TS_LEN and wake_id[TS_LEN] == "_":
        # New form: fixed 20-char date, '_', track, fixed 5-char '_nNNN'.
        if len(wake_id) < TS_LEN + 1 + 1 + 5 or not _NEW_RE.match(wake_id):
            return None
        started = _ts(wake_id[:TS_LEN])
        if started is None:
            return None
        return WakeId(
            raw=wake_id,
            started=started,
            track=wake_id[TS_LEN + 1:-5],
            instance=int(wake_id[-3:]),
            legacy=False,
        )
    m = _LEGACY_RE.match(wake_id)
    if not m:
        return None
    started = _ts(m.group("ts"))
    if started is None:
        return None
    n = m.group("n")
    return WakeId(
        raw=wake_id,
        started=started,
        track=None,
        instance=int(n) if n is not None else None,
        legacy=True,
    )


def is_wake_id(s: str) -> bool:
    return parse(s) is not None


def started_at(wake_id: str) -> datetime | None:
    p = parse(wake_id)
    return p.started if p else None


def instance_of(wake_id: str) -> int:
    """Instance number; legacy ids without ``-nN`` are instance 0."""
    p = parse(wake_id)
    return (p.instance or 0) if p else 0


def wake_key(track: str, wake_id: str) -> str:
    """Join key that is unique for every wake, old or new.

    New ids are already unique and are returned as is. Legacy ids are
    unique only within a track, so they are prefixed with it.
    """
    p = parse(wake_id)
    if p is not None and not p.legacy:
        return wake_id
    return f"{track}/{wake_id}"
