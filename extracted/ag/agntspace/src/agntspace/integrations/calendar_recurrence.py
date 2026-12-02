"""Recurrence + sort-key math for the calendar store (Calendar v2, 2026-07-27).

Pure functions, no DB, no I/O — so every DST fold, month-end clamp, and
leap-year edge is testable in isolation. ``calendar_store.py`` is the only
caller; it holds the SQL and delegates every date decision here.

Two jobs:

**1. Sort keys.** Calendar v1 compared window boundaries lexicographically
against raw source strings at day granularity, and its own docstring named
the limit: *"the store is a view cache over the source calendar, not a
scheduler — day granularity is the contract."* Reminders and week/day views
need sub-day precision, so every row now also carries ``sort_start`` /
``sort_end``: a UTC instant that orders timed and all-day events on one axis.

- **Timed** events sort at their true UTC instant (from the source's offset,
  or by localizing into the event's ``tz``).
- **All-day** events are *floating* — a birthday is July 18 in every zone —
  so they are stored as bare ``YYYY-MM-DD`` and ANCHORED for sorting at the
  user's local midnight of that date, converted to UTC. That makes an all-day
  event sort at the true start of the user's day, correctly ordered against
  that day's timed events.

The anchor depends on the configured zone, so the store records which zone it
used and re-derives the all-day keys if the user changes timezone (same
self-healing shape as the search store's embed-model stamp — a frozen
derived key that silently disagrees with its input is the failure mode).

**2. Occurrence expansion.** Local recurring events store an RFC-5545 ``rrule``
and are expanded ON READ inside the requested window — no materialized
occurrence rows to invalidate (personal-calendar scale makes expansion cheap,
and every edit to a series would otherwise need a cache rebuild). Google-synced
events are unaffected: ``singleEvents=true`` means Google already materialized
them server-side, and those rows carry no rrule.

Recurrence semantics follow the wall-clock rule users expect: a timed series
is expanded in the event's OWN timezone, so "every Monday at 09:00" stays
09:00 across a DST transition rather than drifting an hour. All-day series
expand naively (no zone at all), so a yearly birthday can never shift a day.
"""

from __future__ import annotations

import logging
from datetime import UTC, date, datetime, timedelta, tzinfo

from dateutil.rrule import rrulestr

log = logging.getLogger(__name__)

# Structural bounds, not strategy — these cap work per request, they do not
# decide anything about content.
# arch:deterministic — expansion work bound per master event per window
MAX_OCCURRENCES_PER_EVENT = 750
# arch:deterministic — RFC-5545 property prefix accepted on stored rrules
_RRULE_PREFIX = "RRULE:"


class RecurrenceError(ValueError):
    """An rrule string that cannot be parsed or is unusable for expansion."""


# ── parsing ──────────────────────────────────────────────────────────


def parse_start(raw: str) -> tuple[datetime, bool]:
    """Parse an event ``start``/``end`` into ``(datetime, is_all_day)``.

    Accepts a bare ``YYYY-MM-DD`` (all-day → naive midnight, floating) or any
    ISO datetime, with or without an offset. Raises ``ValueError`` on garbage,
    which callers surface as a 4xx rather than storing an unsortable row.
    """
    raw = (raw or "").strip()
    if not raw:
        raise ValueError("start is required")
    if "T" not in raw:
        # Bare date → all-day, floating (no zone, deliberately).
        return datetime.combine(date.fromisoformat(raw[:10]), datetime.min.time()), True
    return datetime.fromisoformat(raw), False


def normalize_rrule(raw: str) -> str:
    """Return a stored-form rrule: trimmed, ``RRULE:`` prefix stripped, upper.

    Empty input returns empty (the "not recurring" state) — normalization
    never invents a rule.
    """
    text = (raw or "").strip()
    if not text:
        return ""
    if text.upper().startswith(_RRULE_PREFIX):
        text = text[len(_RRULE_PREFIX):].strip()
    return text.upper()


def validate_rrule(raw: str, *, dtstart: datetime | None = None) -> str:
    """Normalize and prove an rrule is expandable. Returns the stored form.

    Raises :class:`RecurrenceError` with the underlying reason, so a bad rule
    is rejected at the write boundary instead of silently producing an event
    that never recurs (the failure would otherwise only show up as a
    mysteriously empty calendar weeks later).
    """
    normalized = normalize_rrule(raw)
    if not normalized:
        return ""
    anchor = dtstart or datetime(2000, 1, 1)  # noqa: DTZ001 — naive probe anchor
    if anchor.tzinfo is not None:
        anchor = anchor.replace(tzinfo=None)
    try:
        rule = rrulestr(normalized, dtstart=anchor)
        # Force one materialization — rrulestr accepts some strings that only
        # fail when iterated (e.g. an impossible BYMONTHDAY combination).
        next(iter(rule), None)
    except Exception as exc:  # noqa: BLE001 — any parse/iteration failure is user input
        raise RecurrenceError(f"Unusable recurrence rule: {exc}") from exc
    return normalized


# ── sort keys ────────────────────────────────────────────────────────


def compute_sort_key(raw: str, *, tz: tzinfo, event_tz: str = "") -> str:
    """Return the UTC-instant sort key for one ``start``/``end`` string.

    ``tz`` is the user's configured zone (used to anchor all-day dates and to
    localize naive datetimes); ``event_tz`` optionally names the event's own
    zone for naive timed values. Returns ``''`` for empty input so an absent
    ``end`` stays absent rather than becoming a fabricated instant.
    """
    raw = (raw or "").strip()
    if not raw:
        return ""
    try:
        parsed, is_all_day = parse_start(raw)
    except ValueError:
        # Unparseable legacy row — leave the key empty rather than guess. The
        # store's window query falls back to the raw string for these.
        return ""
    if is_all_day:
        # Floating date anchored at the user's local midnight.
        return parsed.replace(tzinfo=tz).astimezone(UTC).isoformat()
    if parsed.tzinfo is None:
        zone = _zone_or(tz, event_tz)
        parsed = parsed.replace(tzinfo=zone)
    return parsed.astimezone(UTC).isoformat()


def _zone_or(default: tzinfo, name: str) -> tzinfo:
    """Resolve an IANA name to a tzinfo, falling back to ``default``."""
    if not name:
        return default
    try:
        from zoneinfo import ZoneInfo

        return ZoneInfo(name)
    except Exception:  # noqa: BLE001 — unknown/absent zone → user's configured one
        return default


def inclusive_end_to_exclusive(start: str, end: str) -> str:
    """Convert a HUMAN-STATED all-day end (the event's LAST day, inclusive)
    to the store's RFC-5545 exclusive form (+1 day).

    People and LLMs say "3–5 November" meaning through the 5th; RFC 5545,
    Google and Graph all store DTEND as the day AFTER. Passing the human form
    straight into exclusive storage silently shortens every multi-day all-day
    event by one day — the live case was a 3-day conference stored as 2 days.
    This runs at the human/LLM write boundary (``create_agent_event`` /
    ``update_event``); the sync/ICS paths use ``upsert_event`` and already
    carry exclusive ends, so they MUST NOT pass through here.

    Only a bare-date end on a bare-date start converts; ``end == start``
    becomes ``start + 1`` (the proper RFC single-day form, same rendering).
    Timed, empty, unparseable, or before-start ends pass through untouched —
    rejecting bad input is the caller's validation, not a shift's.
    """
    s = (start or "").strip()
    e = (end or "").strip()
    if not e or "T" in e or "T" in s or e < s:
        return end
    try:
        last = date.fromisoformat(e[:10])
    except ValueError:
        return end
    return (last + timedelta(days=1)).isoformat()


def day_bound_to_utc(day_iso: str, *, tz: tzinfo) -> str:
    """Convert a day-granular window boundary (``YYYY-MM-DD``) to a UTC instant.

    Window boundaries and all-day anchors MUST be derived the same way, or a
    day-granular window silently excludes the all-day events on its own edges.
    """
    d = date.fromisoformat((day_iso or "")[:10])
    return datetime.combine(d, datetime.min.time(), tzinfo=tz).astimezone(UTC).isoformat()


# ── expansion ────────────────────────────────────────────────────────


def expand_event(
    event: dict,
    *,
    window_start: str,
    window_end: str,
    tz: tzinfo,
    max_occurrences: int = MAX_OCCURRENCES_PER_EVENT,
) -> tuple[list[dict], bool]:
    """Expand one event row into its occurrences inside a UTC-instant window.

    ``window_start`` / ``window_end`` are UTC-instant ISO strings (from
    :func:`day_bound_to_utc`). Returns ``(occurrences, truncated)``.

    A non-recurring row yields itself (zero or one occurrence). A recurring
    master yields one dict per instance, each carrying:

    - ``start`` / ``end`` rewritten to that instance
    - ``sort_start`` / ``sort_end`` for that instance
    - ``occurrence_key``: the instance's own start, the stable id a reminder
      or an override row points at
    - ``is_occurrence`` / ``master_event_id``

    ``truncated`` is True when the per-event bound cut the expansion short —
    the caller MUST surface that rather than silently showing fewer events
    than exist (Rule 20).
    """
    rrule_text = normalize_rrule(event.get("rrule") or "")
    all_day = bool(event.get("all_day"))
    if not rrule_text:
        key = event.get("sort_start") or compute_sort_key(
            event.get("start") or "", tz=tz, event_tz=event.get("tz") or "",
        )
        end_key = event.get("sort_end") or compute_sort_key(
            event.get("end") or "", tz=tz, event_tz=event.get("tz") or "",
        )
        # OVERLAP, not start-in-window — the same predicate the store's SQL
        # uses for plain rows and `rule.between(after - duration, ...)` gives
        # recurring ones: half-open on both sides, with start-in-window as the
        # fallback when the end is absent or not after the start.
        if key and key < window_end and (end_key > window_start or key >= window_start):
            single = dict(event)
            single["occurrence_key"] = event.get("start") or ""
            single["is_occurrence"] = False
            single["master_event_id"] = ""
            return [single], False
        return [], False

    try:
        dtstart, _ = parse_start(event.get("start") or "")
    except ValueError:
        log.debug("calendar expansion: unparseable start on %s", event.get("event_id"))
        return [], False

    # Excluded instances. Stored either as full occurrence starts or as bare
    # dates; `_materialize` checks both forms, so keep them verbatim.
    exdates = {str(x).strip() for x in (event.get("exdates") or []) if x}

    duration = _event_duration(event, dtstart, all_day)

    # Expansion zone: all-day series stay naive (a birthday can never shift a
    # day); timed series expand in their OWN wall clock so DST doesn't drift
    # a 09:00 meeting to 08:00.
    if all_day:
        rule_start = dtstart.replace(tzinfo=None)
        after = _to_naive_local(window_start, tz)
        before = _to_naive_local(window_end, tz)
    else:
        # Expand against a REAL IANA zone whenever the event names one, even if
        # the stored start already carries an offset. A fixed offset (`+01:00`)
        # does not shift at a DST boundary, so expanding against it silently
        # walks a 09:00 weekly meeting to 10:00 for half the year. Re-localizing
        # the same wall time into the named zone is instant-identical at dtstart
        # and DST-correct at every later occurrence.
        event_zone = (event.get("tz") or "").strip()
        if event_zone:
            zone = _zone_or(tz, event_zone)
            rule_start = dtstart.replace(tzinfo=None).replace(tzinfo=zone)
        elif dtstart.tzinfo is not None:
            # No named zone — the source's fixed offset is all we have.
            rule_start = dtstart
        else:
            rule_start = dtstart.replace(tzinfo=tz)
        after = datetime.fromisoformat(window_start)
        before = datetime.fromisoformat(window_end)

    try:
        rule = rrulestr(rrule_text, dtstart=rule_start)
    except Exception:  # noqa: BLE001 — a stored rule that no longer parses
        log.warning(
            "calendar expansion: unusable rrule on event %s: %r",
            event.get("event_id"), rrule_text,
        )
        return [], False

    occurrences: list[dict] = []
    truncated = False
    try:
        # `inc=True` on the lower bound so an event starting exactly at the
        # window's first instant is included; the upper bound stays exclusive
        # to match the store's half-open [start, end) window contract.
        for instance in rule.between(after - duration, before, inc=True):
            if instance >= before:
                continue
            if instance + duration <= after:
                continue  # ended before the window opened
            if len(occurrences) >= max_occurrences:
                truncated = True
                break
            occurrences.append(_materialize(event, instance, duration, all_day, tz, exdates))
    except Exception:  # noqa: BLE001 — malformed rule surfacing only on iteration
        log.warning(
            "calendar expansion failed for event %s", event.get("event_id"), exc_info=True,
        )
        return [], False

    return [o for o in occurrences if o is not None], truncated


def _event_duration(event: dict, dtstart: datetime, all_day: bool) -> timedelta:
    """Duration of one occurrence, from the master's start/end."""
    raw_end = (event.get("end") or "").strip()
    if not raw_end:
        return timedelta(days=1) if all_day else timedelta(0)
    try:
        dtend, _ = parse_start(raw_end)
    except ValueError:
        return timedelta(days=1) if all_day else timedelta(0)
    if (dtstart.tzinfo is None) != (dtend.tzinfo is None):
        # Mixed awareness (a malformed row) — fall back to a safe default
        # rather than raising deep inside a read path.
        return timedelta(days=1) if all_day else timedelta(0)
    delta = dtend - dtstart
    return delta if delta > timedelta(0) else (timedelta(days=1) if all_day else timedelta(0))


def _to_naive_local(utc_iso: str, tz: tzinfo) -> datetime:
    """UTC-instant ISO → naive local wall time (for all-day expansion)."""
    return datetime.fromisoformat(utc_iso).astimezone(tz).replace(tzinfo=None)


def is_excluded(start_str: str, exdates: set[str]) -> bool:
    """Is the instance starting at ``start_str`` excluded from its series?

    Exclusions are stored in three shapes, and all three must match: the
    occurrence's own key as it was listed (a timed key carries its zone offset,
    ``…T09:00:00+02:00`` — the form "remove this occurrence" sends), its wall
    time without the offset (19 chars), or a bare date (excludes that day).
    Matching only the last two meant removing a TIMED occurrence was reported
    as done and changed nothing (2026-10-02).
    """
    return start_str in exdates or start_str[:19] in exdates or start_str[:10] in exdates


def _materialize(
    event: dict,
    instance: datetime,
    duration: timedelta,
    all_day: bool,
    tz: tzinfo,
    exdates: set[str],
) -> dict | None:
    """Build one occurrence dict from a master row + an instance datetime."""
    if all_day:
        start_str = instance.date().isoformat()
        end_str = (instance + duration).date().isoformat() if duration else ""
    else:
        start_str = instance.isoformat()
        end_str = (instance + duration).isoformat() if duration else ""
    if is_excluded(start_str, exdates):
        return None
    occ = dict(event)
    occ["start"] = start_str
    occ["end"] = end_str
    occ["sort_start"] = compute_sort_key(start_str, tz=tz, event_tz=event.get("tz") or "")
    occ["sort_end"] = (
        compute_sort_key(end_str, tz=tz, event_tz=event.get("tz") or "") if end_str else ""
    )
    occ["occurrence_key"] = start_str
    occ["is_occurrence"] = True
    occ["master_event_id"] = event.get("event_id") or ""
    return occ
