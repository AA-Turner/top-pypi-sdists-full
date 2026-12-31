"""Queryable calendar store — the H4 substrate (2026-07-21), v2 (2026-07-27).

Google-synced events used to land ONLY as graph material: an `event`
entity with no time on it, plus ``references`` triples that carry
valid_from/valid_until but exist only when an attendee resolves to a
known person. A solo event (most personal calendar entries) was
time-less in the graph, so nothing could answer "what's on tomorrow"
(the H3 briefing note: "no queryable upcoming-events store exists").

This module is that store. It is written by ``GoogleSyncEngine.sync_calendar``
(upsert by Google event id — the same dedup-not-duplicate property Rule 1
gives every SQL substrate), by the agent's confirm-gated ``create_event`` /
``update_event`` tools, and by the ``/api/calendar`` routes. It is read by
the calendar tools, the ``/calendar`` UI, the CLI, and the daily briefing —
all through the SAME ``build_calendar_snapshot`` / ``list_occurrences``
helpers, so the number the agent quotes and the number the UI shows can
never disagree (Rule 25 shared-path corollary).

Pure bookkeeping, zero LLM (the focus/service.py convention). The graph
emission in google_sync.py is unchanged — the graph stays the relationship
layer (who is involved with whom); this table is the time-window layer.

**What v2 changed.** v1's docstring named its own ceiling: *"window
comparisons are lexicographic on those strings with day-granular boundaries
… The store is a view cache over the source calendar, not a scheduler — day
granularity is the contract."* Reminders, week/day views, and conflict
detection all need to cross that line, so v2 adds:

- ``sort_start`` / ``sort_end`` — UTC instants that order timed and all-day
  events on ONE axis (see calendar_recurrence.py for the anchoring rule).
  Raw ``start``/``end`` are still stored exactly as the source gave them.
- ``rrule`` / ``exdates_json`` / ``recurring_event_id`` / ``original_start`` —
  RFC-5545 recurrence for LOCAL events, expanded on read. Google events are
  unaffected: ``singleEvents=true`` means Google materializes them server-side.
- ``reminders`` / ``event_links`` / ``sync_map`` sibling tables.
- ``update_event`` — v1 could create and cancel but never edit.

The store now lives in its own ``calendar.db`` (see infra/calendar_db.py for
the writer-lock rationale); rows are migrated off ``agntspace.db`` at boot.
"""

from __future__ import annotations

import json
import logging
import sqlite3
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta, tzinfo

import aiosqlite

from agntspace.integrations.calendar_recurrence import (
    MAX_OCCURRENCES_PER_EVENT,
    RecurrenceError,
    compute_sort_key,
    day_bound_to_utc,
    expand_event,
    inclusive_end_to_exclusive,
    is_excluded,
    parse_start,
    validate_rrule,
)
from agntspace.security.prompt_guard import neutralize_injection_patterns

log = logging.getLogger(__name__)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS calendar_events (
    event_id TEXT PRIMARY KEY,
    source TEXT NOT NULL DEFAULT 'google',
    calendar_id TEXT NOT NULL DEFAULT '',
    summary TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    location TEXT NOT NULL DEFAULT '',
    start TEXT NOT NULL,
    end TEXT NOT NULL DEFAULT '',
    all_day INTEGER NOT NULL DEFAULT 0,
    organizer_email TEXT NOT NULL DEFAULT '',
    organizer_name TEXT NOT NULL DEFAULT '',
    attendees_json TEXT NOT NULL DEFAULT '[]',
    html_link TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'confirmed',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    tz TEXT NOT NULL DEFAULT '',
    sort_start TEXT NOT NULL DEFAULT '',
    sort_end TEXT NOT NULL DEFAULT '',
    rrule TEXT NOT NULL DEFAULT '',
    exdates_json TEXT NOT NULL DEFAULT '[]',
    recurring_event_id TEXT NOT NULL DEFAULT '',
    original_start TEXT NOT NULL DEFAULT '',
    category TEXT NOT NULL DEFAULT '',
    sync_flags_json TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS calendar_reminders (
    reminder_id TEXT PRIMARY KEY,
    event_id TEXT NOT NULL,
    offset_minutes INTEGER,
    at_utc TEXT NOT NULL DEFAULT '',
    occurrence_key TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending',
    snoozed_until TEXT NOT NULL DEFAULT '',
    fired_at TEXT NOT NULL DEFAULT '',
    channel_hint TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
-- P5: one row per meeting-prep brief already delivered. The occurrence key is
-- half the primary key on purpose: a weekly standup must get a brief EVERY
-- week, and keying on event_id alone would brief the series once and never
-- again. Without this table a restart mid-window re-delivers every brief.
CREATE TABLE IF NOT EXISTS calendar_prep_log (
    event_id TEXT NOT NULL,
    occurrence_key TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'sent',
    sent_at TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (event_id, occurrence_key)
);
-- WFL1-10: one receipt per delegated sent request. Never retain the message
-- bodies or create a delivery record for a private preparation.
CREATE TABLE IF NOT EXISTS calendar_supplier_preparations (
    request_key TEXT PRIMARY KEY,
    revision TEXT NOT NULL,
    status TEXT NOT NULL,
    reply_id TEXT NOT NULL,
    checked_at TEXT NOT NULL
);
-- P4: subscribed ICS feeds. One row per remote calendar the user follows.
-- `last_status` / `last_error` are load-bearing rather than diagnostic: a feed
-- that has been quietly failing for a week looks exactly like a calendar with
-- nothing in it, so the failure has to be visible on the feed itself.
CREATE TABLE IF NOT EXISTS calendar_feeds (
    feed_id TEXT PRIMARY KEY,
    url TEXT NOT NULL,
    label TEXT NOT NULL DEFAULT '',
    enabled INTEGER NOT NULL DEFAULT 1,
    last_fetched TEXT NOT NULL DEFAULT '',
    last_status TEXT NOT NULL DEFAULT '',
    last_error TEXT NOT NULL DEFAULT '',
    event_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS calendar_event_links (
    event_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    target TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (event_id, kind, target)
);

CREATE TABLE IF NOT EXISTS calendar_sync_map (
    provider TEXT NOT NULL,
    remote_id TEXT NOT NULL,
    local_id TEXT NOT NULL,
    remote_calendar_id TEXT NOT NULL DEFAULT '',
    etag TEXT NOT NULL DEFAULT '',
    last_pushed TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (provider, remote_id)
);

CREATE TABLE IF NOT EXISTS calendar_meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL DEFAULT ''
);
"""

# Indexes are created AFTER the v2 column migration, never inside _SCHEMA.
# On a table carried over from v1, `CREATE TABLE IF NOT EXISTS` is a no-op, so
# an index over a v2 column would run against the OLD shape and fail the whole
# script with "no such column: sort_start" — taking the reminders/links tables
# down with it, since executescript is one unit.
_INDEXES = """
CREATE INDEX IF NOT EXISTS idx_calendar_events_start ON calendar_events(start);
CREATE INDEX IF NOT EXISTS idx_calendar_events_status ON calendar_events(status);
CREATE INDEX IF NOT EXISTS idx_calendar_events_sort ON calendar_events(sort_start);
CREATE INDEX IF NOT EXISTS idx_calendar_events_rrule ON calendar_events(rrule);
CREATE INDEX IF NOT EXISTS idx_calendar_events_master ON calendar_events(recurring_event_id);
CREATE INDEX IF NOT EXISTS idx_calendar_reminders_event ON calendar_reminders(event_id);
CREATE INDEX IF NOT EXISTS idx_calendar_reminders_status ON calendar_reminders(status);
CREATE INDEX IF NOT EXISTS idx_calendar_links_target ON calendar_event_links(kind, target);
"""

# v2 columns added to a pre-existing v1 table. Name → DDL type+default.
# arch:deterministic — schema migration table, not strategy
_V2_COLUMNS: tuple[tuple[str, str], ...] = (
    ("tz", "TEXT NOT NULL DEFAULT ''"),
    ("sort_start", "TEXT NOT NULL DEFAULT ''"),
    ("sort_end", "TEXT NOT NULL DEFAULT ''"),
    ("rrule", "TEXT NOT NULL DEFAULT ''"),
    ("exdates_json", "TEXT NOT NULL DEFAULT '[]'"),
    ("recurring_event_id", "TEXT NOT NULL DEFAULT ''"),
    ("original_start", "TEXT NOT NULL DEFAULT ''"),
    ("category", "TEXT NOT NULL DEFAULT ''"),
    ("sync_flags_json", "TEXT NOT NULL DEFAULT '{}'"),
)

# Structural sanity bounds, not strategy.
# arch:deterministic — schema-level input validation
_MAX_SUMMARY_CHARS = 500
# arch:deterministic — recurring masters scanned per window query. A personal
# calendar has tens; this bounds a pathological vault, and the honest-count
# contract below reports when it bites.
_MAX_RECURRING_MASTERS = 500
# Sources whose rows mirror an external system and must be edited at the
# source, not here (a local edit would be silently overwritten by the next
# sync). Local sources are editable.
_READONLY_SOURCES = ("google", "outlook", "ics")  # arch:deterministic — provenance vocabulary; each value is a sync engine that exists in code, not a tunable preference
_META_ANCHOR_TZ = "all_day_anchor_tz"


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


class CalendarStore:
    """SQLite-backed calendar store. All methods are async."""

    def __init__(
        self,
        db: aiosqlite.Connection,
        db_read: aiosqlite.Connection | None = None,
        now_fn: Callable[[], datetime] | None = None,
        tz_fn: Callable[[], tzinfo] | None = None,
    ) -> None:
        self._db = db
        self._db_read = db_read if db_read is not None else db
        # Injectable clock + zone so tests drive window queries deterministically.
        self._now = now_fn or (lambda: datetime.now(UTC))
        self._tz_fn = tz_fn

    def _tz(self) -> tzinfo:
        if self._tz_fn is not None:
            return self._tz_fn()
        from agntspace.infra.timezone import get_tz

        return get_tz()

    def _tz_name(self) -> str:
        """IANA name of the store's effective zone.

        Must go through ``_tz()`` rather than the module-level ``get_tz_name``,
        or an injected ``tz_fn`` is honoured for sort keys and ignored for the
        `tz` column it stamps — a half-wired injection. That divergence is
        invisible wherever the machine's zone happens to equal the injected one
        (every developer box configured to its own zone) and shifts every timed
        event by the offset everywhere else (CI on UTC).
        """
        if self._tz_fn is None:
            from agntspace.infra.timezone import get_tz_name

            return get_tz_name()
        name = str(self._tz())
        return name if name != "UTC+00:00" else "UTC"

    async def init_schema(self) -> None:
        # Order is load-bearing: tables → column migration → indexes. See the
        # comment on _INDEXES for what a v1-shaped table does to the reverse.
        await self._db.executescript(_SCHEMA)
        await self._db.commit()
        await self._migrate_v2_columns()
        await self._db.executescript(_INDEXES)
        await self._db.commit()
        await self.backfill_sort_keys()

    async def _migrate_v2_columns(self) -> None:
        """Add v2 columns to a table created by v1 (or migrated from it).

        ``ALTER TABLE … ADD COLUMN`` is the only safe in-place widening in
        SQLite; each is idempotent-by-inspection because we read the existing
        column set first.
        """
        try:
            async with self._db.execute("PRAGMA table_info(calendar_events)") as cur:
                rows = await cur.fetchall()
            existing = {r["name"] if hasattr(r, "keys") else r[1] for r in rows}
        except Exception:  # noqa: BLE001 — a fresh DB already has every column
            log.debug("calendar: could not inspect schema for v2 migration", exc_info=True)
            return
        for name, ddl in _V2_COLUMNS:
            if name in existing:
                continue
            try:
                await self._db.execute(f"ALTER TABLE calendar_events ADD COLUMN {name} {ddl}")
            except Exception:  # noqa: BLE001 — racing process added it first
                log.debug("calendar: ALTER for column %s skipped", name, exc_info=True)
        await self._db.commit()

    async def backfill_sort_keys(self) -> None:
        """Derive ``sort_start``/``sort_end`` for rows that lack them.

        Runs for (a) rows migrated from v1, which have no keys at all, and
        (b) every all-day row when the configured timezone has CHANGED since
        the keys were derived — an all-day anchor is a frozen function of the
        user's zone, and a derived key that silently disagrees with its input
        is the failure mode this re-derivation exists to prevent.
        """
        tz = self._tz()
        tz_name = str(tz)
        async with self._db.execute(
            "SELECT value FROM calendar_meta WHERE key=?", (_META_ANCHOR_TZ,)
        ) as cur:
            row = await cur.fetchone()
        stored_tz = (row["value"] if row is not None else "") or ""
        tz_changed = bool(stored_tz) and stored_tz != tz_name

        where = "sort_start = ''"
        if tz_changed:
            where = "sort_start = '' OR all_day = 1"
        async with self._db_read.execute(
            f"SELECT event_id, start, end, all_day, tz FROM calendar_events WHERE {where}"
        ) as cur:
            rows = await cur.fetchall()

        updated = 0
        for r in rows:
            d = dict(r)
            sort_start = compute_sort_key(d.get("start") or "", tz=tz, event_tz=d.get("tz") or "")
            sort_end = compute_sort_key(d.get("end") or "", tz=tz, event_tz=d.get("tz") or "")
            if not sort_start:
                continue
            await self._db.execute(
                "UPDATE calendar_events SET sort_start=?, sort_end=? WHERE event_id=?",
                (sort_start, sort_end, d["event_id"]),
            )
            updated += 1
        if stored_tz != tz_name:
            await self._db.execute(
                "INSERT INTO calendar_meta (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (_META_ANCHOR_TZ, tz_name),
            )
        if updated or stored_tz != tz_name:
            await self._db.commit()
        if updated:
            log.info(
                "calendar: derived sort keys for %d event(s)%s",
                updated,
                f" (timezone changed {stored_tz} -> {tz_name})" if tz_changed else "",
            )

    # ── writes ──

    async def upsert_event(
        self, normalized: dict, *, calendar_id: str = "", source: str = "google",
    ) -> bool:
        """Upsert one ``normalize_event``-shaped dict. Returns True when a
        row was written. Re-encountered events update in place (keyed on
        the source event id) — the sync can run forever without growth.
        """
        event_id = (normalized.get("google_id") or normalized.get("event_id") or "").strip()
        summary = (normalized.get("summary") or "").strip()
        start = (normalized.get("start") or "").strip()
        if not event_id or not summary or not start:
            return False
        all_day = 1 if ("T" not in start) else 0
        tz = self._tz()
        event_tz = (normalized.get("tz") or "").strip()
        now_iso = self._now().isoformat()
        end = normalized.get("end") or ""
        await self._db.execute(
            """INSERT INTO calendar_events (
                   event_id, source, calendar_id, summary, description,
                   location, start, end, all_day, organizer_email,
                   organizer_name, attendees_json, html_link, status,
                   created_at, updated_at, tz, sort_start, sort_end,
                   rrule, exdates_json, recurring_event_id, original_start,
                   category, sync_flags_json
               ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'confirmed',
                         ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(event_id) DO UPDATE SET
                   summary=excluded.summary,
                   description=excluded.description,
                   location=excluded.location,
                   start=excluded.start,
                   end=excluded.end,
                   all_day=excluded.all_day,
                   organizer_email=excluded.organizer_email,
                   organizer_name=excluded.organizer_name,
                   attendees_json=excluded.attendees_json,
                   html_link=excluded.html_link,
                   status='confirmed',
                   updated_at=excluded.updated_at,
                   tz=excluded.tz,
                   sort_start=excluded.sort_start,
                   sort_end=excluded.sort_end,
                   recurring_event_id=excluded.recurring_event_id,
                   original_start=excluded.original_start,
                   -- Recurrence is updated ONLY when the incoming row carries
                   -- one. ICS import (P4) is the first source that supplies a
                   -- real rrule, and a re-import of a changed series has to be
                   -- able to correct it; but Google/M365 always send an empty
                   -- rrule (both expand recurrence server-side), so an
                   -- unconditional assignment would let any future sync wipe a
                   -- rule the user set. The CASE keeps both true.
                   rrule=CASE WHEN excluded.rrule != '' THEN excluded.rrule ELSE calendar_events.rrule END,
                   exdates_json=CASE WHEN excluded.exdates_json NOT IN ('', '[]')
                       THEN excluded.exdates_json ELSE calendar_events.exdates_json END""",
            (
                event_id,
                source,
                calendar_id,
                summary[:_MAX_SUMMARY_CHARS],
                normalized.get("description") or "",
                normalized.get("location") or "",
                start,
                end,
                all_day,
                normalized.get("organizer_email") or "",
                normalized.get("organizer_name") or "",
                json.dumps(normalized.get("attendees") or [], ensure_ascii=False),
                normalized.get("html_link") or "",
                now_iso,
                now_iso,
                event_tz,
                compute_sort_key(start, tz=tz, event_tz=event_tz),
                compute_sort_key(end, tz=tz, event_tz=event_tz),
                normalized.get("rrule") or "",
                json.dumps(normalized.get("exdates") or [], ensure_ascii=False),
                normalized.get("recurring_event_id") or "",
                normalized.get("original_start") or "",
                normalized.get("category") or "",
                json.dumps(normalized.get("sync_flags") or {}, ensure_ascii=False),
            ),
        )
        await self._db.commit()
        return True

    async def mark_cancelled(self, event_id: str) -> bool:
        """Tombstone a cancelled event (Google sends status=cancelled for
        deletions inside the sync window). The row stays for audit; window
        queries exclude it by default."""
        event_id = (event_id or "").strip()
        if not event_id:
            return False
        cur = await self._db.execute(
            "UPDATE calendar_events SET status='cancelled', updated_at=? "
            "WHERE event_id=? AND status != 'cancelled'",
            (self._now().isoformat(), event_id),
        )
        await self._db.commit()
        if cur.rowcount > 0:
            # A cancelled event's pending reminders must not fire.
            await self._db.execute(
                "UPDATE calendar_reminders SET status='dismissed', updated_at=? "
                "WHERE event_id=? AND status='pending'",
                (self._now().isoformat(), event_id),
            )
            await self._db.commit()
        return cur.rowcount > 0

    async def create_agent_event(
        self, *, summary: str, start: str, end: str = "", location: str = "",
        description: str = "", all_day: bool | None = None, rrule: str = "",
        category: str = "", tz: str = "", source: str = "agent",
        links: list[dict] | None = None, reminders: list[dict] | None = None,
    ) -> dict:
        """Create a LOCAL event. This does NOT write to Google Calendar — the
        OAuth scope is deliberately read-only (google_oauth.py); a write-back
        is a separate opt-in (plan P4). Raises ValueError on unusable input;
        returns the stored row.

        ``rrule`` is an RFC-5545 recurrence (``FREQ=YEARLY`` for a birthday);
        it is validated here so an unusable rule is rejected at the write
        boundary rather than producing an event that silently never recurs.
        """
        summary = (summary or "").strip()
        if not summary:
            raise ValueError("summary is required")
        start = (start or "").strip()
        try:
            _, parsed_all_day = parse_start(start)
        except ValueError as exc:
            raise ValueError(
                "start must be an ISO date (YYYY-MM-DD) or datetime"
            ) from exc
        end = (end or "").strip()
        if end:
            try:
                parse_start(end)
            except ValueError as exc:
                raise ValueError("end must be an ISO date or datetime") from exc
        # This creator serves the HUMAN/LLM boundaries only (editor route,
        # agent tool, promotion detector) — sync/ICS rows come via
        # upsert_event with exclusive ends already. A bare-date end here is
        # the event's LAST day; convert to the store's exclusive form, or
        # "3–5 November" is silently stored as a 2-day event.
        end = inclusive_end_to_exclusive(start, end)
        try:
            rrule_norm = validate_rrule(rrule)
        except RecurrenceError as exc:
            raise ValueError(str(exc)) from exc

        event_id = f"agnt-{uuid.uuid4().hex[:12]}"
        # Stamp the user's IANA zone on TIMED local events. Without a named
        # zone, a recurring series can only be expanded against whatever fixed
        # offset the start string carries — and a fixed offset doesn't shift at
        # a DST boundary, so a weekly 09:00 meeting would drift to 10:00 for
        # half the year. All-day events stay deliberately floating (no zone).
        event_tz = (tz or "").strip()
        if not event_tz and not parsed_all_day:
            event_tz = self._tz_name()
        row = {
            "event_id": event_id,
            "summary": summary,
            "description": description or "",
            "location": location or "",
            "start": start,
            "end": end,
            "tz": event_tz,
            "rrule": rrule_norm,
            "category": (category or "").strip(),
            "organizer_email": "",
            "organizer_name": "",
            "attendees": [],
            "html_link": "",
        }
        await self.upsert_event(row, source=source)
        # all_day is derived from the start format ("T" present) by upsert;
        # an explicit override wins for the ambiguous case of a date-only
        # start that the caller nonetheless wants treated as timed.
        if all_day is not None and bool(all_day) != parsed_all_day:
            await self._db.execute(
                "UPDATE calendar_events SET all_day=? WHERE event_id=?",
                (1 if all_day else 0, event_id),
            )
            await self._db.commit()
        for link in links or []:
            await self.add_link(
                event_id, kind=str(link.get("kind") or ""), target=str(link.get("target") or ""),
            )
        for rem in reminders or []:
            await self.add_reminder(
                event_id,
                offset_minutes=rem.get("offset_minutes"),
                at_utc=str(rem.get("at_utc") or ""),
                channel_hint=str(rem.get("channel_hint") or ""),
            )
        return await self.get_event(event_id) or row

    # Fields a caller may patch. Anything else is ignored rather than
    # silently written — an unknown key is a caller bug, not a new column.
    _PATCHABLE = ("summary", "description", "location", "start", "end", "all_day", "rrule", "category", "tz")  # arch:deterministic — schema column names, mirrors the CREATE TABLE above

    async def update_event(self, event_id: str, patch: dict) -> dict:
        """Patch a LOCAL event. Returns the updated row.

        Raises ``LookupError`` when the event doesn't exist and ``PermissionError``
        when it mirrors an external calendar — editing those here would be
        silently reverted by the next sync, so the caller is told to edit at the
        source instead of being given a change that quietly disappears.
        """
        event_id = (event_id or "").strip()
        existing = await self._editable(event_id)

        updates: dict = {}
        for key in self._PATCHABLE:
            if key in patch:
                updates[key] = patch[key]
        if not updates:
            return existing

        if "summary" in updates:
            summary = str(updates["summary"] or "").strip()
            if not summary:
                raise ValueError("summary cannot be empty")
            updates["summary"] = summary[:_MAX_SUMMARY_CHARS]
        for key in ("start", "end"):
            if key in updates:
                raw = str(updates[key] or "").strip()
                if raw:
                    try:
                        parse_start(raw)
                    except ValueError as exc:
                        raise ValueError(f"{key} must be an ISO date or datetime") from exc
                elif key == "start":
                    raise ValueError("start cannot be empty")
                updates[key] = raw
        if "rrule" in updates:
            try:
                updates["rrule"] = validate_rrule(str(updates["rrule"] or ""))
            except RecurrenceError as exc:
                raise ValueError(str(exc)) from exc
        if "all_day" in updates:
            updates["all_day"] = 1 if updates["all_day"] else 0

        merged = {**existing, **updates}
        start = str(merged.get("start") or "")
        if "end" in updates and updates["end"]:
            # Same human-boundary rule as create_agent_event: a bare-date end
            # in a PATCH names the event's last day (inclusive); the store
            # keeps the RFC exclusive form. update_event only ever serves
            # local rows (synced ones are refused above), so no exclusive-end
            # caller can reach this shift.
            updates["end"] = inclusive_end_to_exclusive(start, str(updates["end"]))
            merged["end"] = updates["end"]
        end = str(merged.get("end") or "")
        event_tz = str(merged.get("tz") or "")
        tz = self._tz()
        if "start" in updates and "all_day" not in updates:
            updates["all_day"] = 0 if "T" in start else 1
        updates["sort_start"] = compute_sort_key(start, tz=tz, event_tz=event_tz)
        updates["sort_end"] = compute_sort_key(end, tz=tz, event_tz=event_tz)
        updates["updated_at"] = self._now().isoformat()

        assignments = ", ".join(f"{k}=?" for k in updates)
        await self._db.execute(
            f"UPDATE calendar_events SET {assignments} WHERE event_id=?",
            [*updates.values(), event_id],
        )
        await self._db.commit()
        return await self.get_event(event_id) or merged

    async def _editable(self, event_id: str) -> dict:
        """The LOCAL event ``event_id``, or LookupError / PermissionError."""
        existing = await self.get_event(event_id)
        if existing is None:
            raise LookupError(f"Event not found: {event_id}")
        source = (existing.get("source") or "").lower()
        if source in _READONLY_SOURCES:
            raise PermissionError(
                f"'{source}' events mirror an external calendar and are read-only here — "
                f"edit it in {source.title()} and the change syncs back."
            )
        return existing

    # ── one occurrence of a series ─────────────────────────────────────

    # Fields an occurrence edit may carry. `rrule` only for scope "all" — an
    # override is a single instance and cannot itself recur.
    _OCCURRENCE_FIELDS = ("summary", "description", "location", "start", "end", "category")  # arch:deterministic — schema column names, mirrors _PATCHABLE

    async def edit_occurrence(
        self, event_id: str, occurrence_key: str, patch: dict, *, scope: str = "this",
    ) -> dict:
        """Edit ONE occurrence of a recurring LOCAL series, or the whole series
        from one of its occurrences. Returns the row that now carries the edit.

        ``scope="this"`` writes an OVERRIDE row — a plain event with
        ``recurring_event_id`` = the series and ``original_start`` = the
        occurrence key, the model ``list_occurrences`` already reads — and
        excludes the original slot on the series, so the old slot stays empty
        even when the override moves into another week. Editing the same
        occurrence again updates that override instead of adding a second.

        ``scope="all"`` edits the series FROM one of its occurrences: the
        change to that occurrence's time (and length) shifts every occurrence
        by the same amount. The series keeps its own first date; skipped and
        edited occurrences move with it.

        Before this existed, every surface could only PATCH the series with an
        occurrence's own start, which moved the series' start TO that
        occurrence — a rename of the fifth Monday deleted the first four.
        """
        scope = (scope or "").strip().lower()
        if scope not in ("this", "all"):
            raise ValueError("scope must be 'this' (just this occurrence) or 'all' (the whole series)")
        series = await self._editable((event_id or "").strip())
        if not (series.get("rrule") or "").strip():
            raise ValueError("this event is not recurring — edit it directly")
        occurrence = self._occurrence_of(series, occurrence_key)
        if occurrence is None:
            raise ValueError(f"{occurrence_key!r} is not an occurrence of this series")
        key = occurrence["occurrence_key"]
        override = await self._override_for(series["event_id"], key)
        if scope == "all":
            return await self._edit_series_from(series, occurrence, override, patch)
        if override is not None:
            fields = {k: patch[k] for k in self._OCCURRENCE_FIELDS if k in patch}
            return await self.update_event(override["event_id"], fields) if fields else override
        if is_excluded(key, {str(x).strip() for x in series.get("exdates") or [] if x}):
            raise ValueError(f"the {key} occurrence was removed from this series")
        return await self._override_occurrence(series, occurrence, patch)

    def _occurrence_of(self, series: dict, occurrence_key: str) -> dict | None:
        """The instance of ``series`` at ``occurrence_key`` — skipped or not.

        Matched on wall time, so the listed key (`…T09:00:00+02:00`) and a
        hand-typed one (`2026-10-19T09:00`, the CLI) name the same instance.
        """
        try:
            wanted, _ = parse_start((occurrence_key or "").strip())
        except ValueError:
            return None
        tz = self._tz()
        day = wanted.date()
        expanded, _ = expand_event(
            {**series, "exdates": []},
            window_start=day_bound_to_utc((day - timedelta(days=1)).isoformat(), tz=tz),
            window_end=day_bound_to_utc((day + timedelta(days=2)).isoformat(), tz=tz),
            tz=tz,
            max_occurrences=MAX_OCCURRENCES_PER_EVENT,
        )
        wall = wanted.replace(tzinfo=None)
        for occ in expanded:
            try:
                start, _ = parse_start(occ.get("start") or "")
            except ValueError:
                continue
            if start.replace(tzinfo=None) == wall:
                return occ
        return None

    async def _override_for(self, series_id: str, key: str) -> dict | None:
        async with self._db_read.execute(
            "SELECT * FROM calendar_events WHERE recurring_event_id=? AND original_start=? "
            "AND status != 'cancelled' LIMIT 1",
            (series_id, key),
        ) as cur:
            row = await cur.fetchone()
        return _row_to_event(row) if row is not None else None

    async def _override_occurrence(self, series: dict, occurrence: dict, patch: dict) -> dict:
        fields = {k: patch[k] for k in self._OCCURRENCE_FIELDS if k in patch and patch[k] is not None}
        summary = str(fields.get("summary", series.get("summary") or "")).strip()
        if not summary:
            raise ValueError("summary cannot be empty")
        start = str(fields.get("start") or occurrence.get("start") or "").strip()
        try:
            parse_start(start)
        except ValueError as exc:
            raise ValueError("start must be an ISO date or datetime") from exc
        if "end" in fields:
            raw_end = str(fields["end"] or "").strip()
            if raw_end:
                try:
                    parse_start(raw_end)
                except ValueError as exc:
                    raise ValueError("end must be an ISO date or datetime") from exc
            end = inclusive_end_to_exclusive(start, raw_end) if raw_end else ""
        else:
            # Same length as the occurrence, wherever it now starts.
            end = _same_length(occurrence.get("start") or "", occurrence.get("end") or "", start)
        override_id = f"agnt-{uuid.uuid4().hex[:12]}"
        await self.upsert_event(
            {
                "event_id": override_id,
                "summary": summary,
                "description": fields.get("description", series.get("description") or ""),
                "location": fields.get("location", series.get("location") or ""),
                "start": start,
                "end": end,
                "tz": series.get("tz") or "",
                "category": fields.get("category", series.get("category") or ""),
                "recurring_event_id": series["event_id"],
                "original_start": occurrence["occurrence_key"],
                "attendees": series.get("attendees") or [],
                "organizer_email": series.get("organizer_email") or "",
                "organizer_name": series.get("organizer_name") or "",
                "html_link": "",
            },
            source=series.get("source") or "agent",
            calendar_id=series.get("calendar_id") or "",
        )
        # The original slot is excluded on the series as well as shadowed by
        # the override: `list_occurrences` only sees an override that falls
        # inside the window it reads, so an occurrence moved into another week
        # would otherwise show in both weeks.
        await self.add_exdate(series["event_id"], occurrence["occurrence_key"])
        await self._carry_reminders(series["event_id"], occurrence["occurrence_key"], override_id)
        return await self.get_event(override_id) or {}

    async def _carry_reminders(self, series_id: str, key: str, override_id: str) -> None:
        """Series reminders hang off the series id, so an override (its own
        row) would stop being reminded. Copy the series-wide offset reminders;
        MOVE one pinned to this occurrence, which can no longer fire where it is."""
        for rem in (await self.list_reminders(event_id=series_id))["items"]:
            if rem.get("status") != "pending" or rem.get("at_utc"):
                continue
            pinned = (rem.get("occurrence_key") or "").strip()
            if pinned and pinned != key:
                continue
            await self.add_reminder(
                override_id,
                offset_minutes=rem.get("offset_minutes"),
                channel_hint=rem.get("channel_hint") or "",
            )
            if pinned:
                await self.delete_reminder(rem["reminder_id"])

    async def _edit_series_from(
        self, series: dict, occurrence: dict, override: dict | None, patch: dict,
    ) -> dict:
        allowed = (*self._OCCURRENCE_FIELDS, "rrule")
        fields = {k: patch[k] for k in allowed if k in patch and patch[k] is not None}
        series_id = series["event_id"]
        # The occurrence the person edited is where they SAW it — its override
        # if it has one — so the shift is measured from there.
        seen = override or occurrence
        delta = timedelta(0)
        if fields.get("start"):
            delta = _wall(str(fields["start"])) - _wall(seen.get("start") or "")
        updates: dict = {k: v for k, v in fields.items() if k not in ("start", "end")}
        series_start = series.get("start") or ""
        new_start = _shift(series_start, delta) if delta else series_start
        if delta:
            updates["start"] = new_start
        if fields.get("end"):
            # The edited occurrence's new length becomes the series' length.
            seen_start = str(fields.get("start") or seen.get("start") or "")
            end_exclusive = inclusive_end_to_exclusive(seen_start, str(fields["end"]))
            updates["end"] = _same_length(seen_start, end_exclusive, new_start)
        elif delta and series.get("end"):
            updates["end"] = _same_length(series_start, series["end"], new_start)
        if "end" in updates:
            # update_event treats a bare-date end as the INCLUSIVE last day;
            # what is computed here is already the stored (exclusive) form.
            updates["end"] = _exclusive_to_inclusive(new_start, updates["end"])
        row = await self.update_event(series_id, updates) if updates else series
        if delta:
            await self._shift_exceptions(series_id, delta)
            row = await self.get_event(series_id) or row
        return row

    async def _shift_exceptions(self, series_id: str, delta: timedelta) -> None:
        """Skipped and edited occurrences are keyed by their ORIGINAL start;
        when the whole series moves, those keys move with it, or every
        exception would silently re-appear as a normal occurrence.

        Each new key is read off the SHIFTED series (the exact string the
        expansion will produce, offset and all), because overrides are
        matched by exact key — a reconstructed string that is merely the same
        instant would not match."""
        shifted = await self.get_event(series_id)
        if shifted is None:
            return

        def moved(key: str) -> str:
            try:
                wall = _wall(key) + delta
            except ValueError:
                return key
            occ = self._occurrence_of(shifted, wall.isoformat())
            if occ is not None:
                return occ["occurrence_key"]
            return wall.date().isoformat() if "T" not in key else wall.isoformat()[:19]

        exdates = [moved(str(x)) for x in shifted.get("exdates") or [] if x]
        await self._db.execute(
            "UPDATE calendar_events SET exdates_json=?, updated_at=? WHERE event_id=?",
            (json.dumps(exdates, ensure_ascii=False), self._now().isoformat(), series_id),
        )
        async with self._db_read.execute(
            "SELECT event_id, original_start FROM calendar_events WHERE recurring_event_id=?",
            (series_id,),
        ) as cur:
            overrides = await cur.fetchall()
        for row in overrides:
            await self._db.execute(
                "UPDATE calendar_events SET original_start=? WHERE event_id=?",
                (moved(row["original_start"] or ""), row["event_id"]),
            )
        await self._db.commit()

    async def add_exdate(self, event_id: str, occurrence_start: str) -> bool:
        """Exclude one occurrence of a recurring series ("delete just this one")."""
        existing = await self.get_event(event_id)
        if existing is None:
            return False
        exdates = list(existing.get("exdates") or [])
        occurrence_start = (occurrence_start or "").strip()
        if not occurrence_start or occurrence_start in exdates:
            return False
        exdates.append(occurrence_start)
        await self._db.execute(
            "UPDATE calendar_events SET exdates_json=?, updated_at=? WHERE event_id=?",
            (json.dumps(exdates, ensure_ascii=False), self._now().isoformat(), event_id),
        )
        await self._db.commit()
        return True

    # ── subscribed feeds (P4) ──

    async def add_feed(self, *, feed_id: str, url: str, label: str = "") -> dict | None:
        """Register a feed. Returns None when the id is already taken."""
        if not feed_id or not url:
            return None
        now_iso = self._now().isoformat()
        try:
            await self._db.execute(
                "INSERT INTO calendar_feeds (feed_id, url, label, enabled, created_at, updated_at) "
                "VALUES (?, ?, ?, 1, ?, ?)",
                (feed_id, url, label or "", now_iso, now_iso),
            )
        except sqlite3.IntegrityError:
            return None
        await self._db.commit()
        return await self.get_feed(feed_id)

    async def get_feed(self, feed_id: str) -> dict | None:
        async with self._db_read.execute(
            "SELECT * FROM calendar_feeds WHERE feed_id=?", (feed_id,),
        ) as cur:
            row = await cur.fetchone()
        return dict(row) if row else None

    async def list_feeds(self, *, enabled_only: bool = False) -> dict:
        sql = "SELECT * FROM calendar_feeds"
        if enabled_only:
            sql += " WHERE enabled=1"
        sql += " ORDER BY created_at"
        async with self._db_read.execute(sql) as cur:
            rows = await cur.fetchall()
        items = [dict(r) for r in rows]
        # arch:bounded-by-domain — a person follows a handful of calendars; this
        # is never paginated, so the count is always the true total.
        return {"items": items, "total": len(items), "has_more": False}

    async def count_incomplete_feeds(self) -> int:
        """Count pending, failed or partial refreshes without loading private feed URLs."""
        async with self._db_read.execute(
            "SELECT COUNT(*) FROM calendar_feeds WHERE enabled=1 AND last_status <> 'ok'"
        ) as cur:
            return (await cur.fetchone())[0]

    async def update_feed_status(
        self, feed_id: str, *, status: str, error: str = "", event_count: int | None = None,
    ) -> bool:
        """Record the outcome of a fetch. Always called, success or failure —
        a feed whose last attempt failed must say so on its own row."""
        now_iso = self._now().isoformat()
        if event_count is None:
            await self._db.execute(
                "UPDATE calendar_feeds SET last_fetched=?, last_status=?, last_error=?, "
                "updated_at=? WHERE feed_id=?",
                (now_iso, status, error[:500], now_iso, feed_id),
            )
        else:
            await self._db.execute(
                "UPDATE calendar_feeds SET last_fetched=?, last_status=?, last_error=?, "
                "event_count=?, updated_at=? WHERE feed_id=?",
                (now_iso, status, error[:500], int(event_count), now_iso, feed_id),
            )
        await self._db.commit()
        return True

    async def set_feed_enabled(self, feed_id: str, enabled: bool) -> bool:
        await self._db.execute(
            "UPDATE calendar_feeds SET enabled=?, updated_at=? WHERE feed_id=?",
            (1 if enabled else 0, self._now().isoformat(), feed_id),
        )
        await self._db.commit()
        return True

    async def delete_feed(self, feed_id: str, *, delete_events: bool = True) -> int:
        """Remove a feed. Returns how many of its events went with it.

        Deleting the events is the default because a feed's rows are a MIRROR:
        once nothing refreshes them they are a frozen copy that will drift
        silently from the real calendar, which is worse than an empty view.
        """
        removed = 0
        if delete_events:
            async with self._db.execute(
                "DELETE FROM calendar_events WHERE calendar_id=? AND source='ics'", (feed_id,),
            ) as cur:
                removed = cur.rowcount or 0
        await self._db.execute("DELETE FROM calendar_feeds WHERE feed_id=?", (feed_id,))
        await self._db.commit()
        return removed

    # ── meeting-prep bookkeeping (P5) ──

    async def record_supplier_preparation(
        self, *, request_key: str, revision: str, status: str, reply_id: str, checked_at: str,
    ) -> tuple[dict, bool]:
        """A reply is terminal. A retry or stale poll cannot reopen that request."""
        cursor = await self._db.execute(
            """INSERT INTO calendar_supplier_preparations
               (request_key, revision, status, reply_id, checked_at) VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(request_key) DO UPDATE SET
                   revision=excluded.revision, status=excluded.status,
                   reply_id=excluded.reply_id, checked_at=excluded.checked_at
               WHERE status <> 'withdrawn' AND revision <> excluded.revision
                 AND (excluded.status='withdrawn' OR excluded.checked_at >= checked_at)""",
            (request_key, revision, status, reply_id, checked_at),
        )
        await self._db.commit()
        async with self._db.execute(
            "SELECT revision, status, reply_id FROM calendar_supplier_preparations WHERE request_key=?",
            (request_key,),
        ) as read:
            row = dict(await read.fetchone())
        return row, cursor.rowcount == 1 and row["revision"] == revision

    async def prep_already_sent(self, event_id: str, occurrence_key: str = "") -> bool:
        """True if a prep brief was already delivered for this OCCURRENCE.

        Keyed on the occurrence, not the event: a weekly standup must be
        briefed every week, and an event-only key would brief the series once
        and then go quiet forever.
        """
        if not event_id:
            return False
        async with self._db_read.execute(
            "SELECT 1 FROM calendar_prep_log WHERE event_id=? AND occurrence_key=? LIMIT 1",
            (event_id, occurrence_key or ""),
        ) as cur:
            return await cur.fetchone() is not None

    async def record_prep_sent(
        self, event_id: str, occurrence_key: str = "", *, status: str = "sent",
    ) -> bool:
        """Mark this occurrence briefed. ``INSERT OR REPLACE`` so a retry after
        a deferred delivery upgrades the row rather than raising."""
        if not event_id:
            return False
        await self._db.execute(
            "INSERT OR REPLACE INTO calendar_prep_log "
            "(event_id, occurrence_key, status, sent_at) VALUES (?, ?, ?, ?)",
            (event_id, occurrence_key or "", status or "sent", self._now().isoformat()),
        )
        await self._db.commit()
        return True

    # ── links + reminders ──

    async def add_link(self, event_id: str, *, kind: str, target: str) -> bool:
        """Link an event to an entity / project / goal / task / open loop."""
        kind = (kind or "").strip()
        target = (target or "").strip()
        if not event_id or not kind or not target:
            return False
        await self._db.execute(
            "INSERT OR IGNORE INTO calendar_event_links (event_id, kind, target, created_at) "
            "VALUES (?, ?, ?, ?)",
            (event_id, kind, target, self._now().isoformat()),
        )
        await self._db.commit()
        return True

    async def list_links(self, event_id: str) -> list[dict]:
        async with self._db_read.execute(
            "SELECT kind, target FROM calendar_event_links WHERE event_id=? ORDER BY kind, target",
            (event_id,),
        ) as cur:
            rows = await cur.fetchall()
        return [dict(r) for r in rows]

    async def events_for_target(self, *, kind: str, target: str) -> list[str]:
        """Event ids linked to one target — powers "when did I last meet X"."""
        async with self._db_read.execute(
            "SELECT event_id FROM calendar_event_links WHERE kind=? AND target=?",
            (kind, target),
        ) as cur:
            rows = await cur.fetchall()
        return [r["event_id"] for r in rows]

    async def add_reminder(
        self, event_id: str, *, offset_minutes: int | None = None, at_utc: str = "",
        occurrence_key: str = "", channel_hint: str = "",
    ) -> dict | None:
        """Attach a reminder to an event.

        Exactly one of ``offset_minutes`` (relative to each occurrence's start,
        negative = before) or ``at_utc`` (an absolute one-shot) must be given.
        Reminders are stored inert here; the dispatcher that fires them ships
        in P2.
        """
        event_id = (event_id or "").strip()
        if not event_id:
            return None
        at_utc = (at_utc or "").strip()
        if (offset_minutes is None) == (not at_utc):
            raise ValueError("provide exactly one of offset_minutes or at_utc")
        if at_utc:
            try:
                datetime.fromisoformat(at_utc)
            except (TypeError, ValueError) as exc:
                raise ValueError("at_utc must be an ISO datetime") from exc
        reminder_id = f"rem-{uuid.uuid4().hex[:12]}"
        now_iso = self._now().isoformat()
        await self._db.execute(
            "INSERT INTO calendar_reminders (reminder_id, event_id, offset_minutes, at_utc, "
            "occurrence_key, status, channel_hint, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, 'pending', ?, ?, ?)",
            (
                reminder_id, event_id,
                int(offset_minutes) if offset_minutes is not None else None,
                at_utc, occurrence_key, channel_hint, now_iso, now_iso,
            ),
        )
        await self._db.commit()
        return await self.get_reminder(reminder_id)

    async def get_reminder(self, reminder_id: str) -> dict | None:
        async with self._db_read.execute(
            "SELECT * FROM calendar_reminders WHERE reminder_id=?", (reminder_id,)
        ) as cur:
            row = await cur.fetchone()
        return dict(row) if row is not None else None

    async def list_reminders(self, *, event_id: str = "", status: str = "") -> dict:
        """Reminders, optionally filtered. Returns ``{items, total, has_more}``
        with a true pre-limit count (Rule 20).

        Each row carries its event's ``event_summary`` / ``event_start`` /
        ``event_category`` via a LEFT JOIN. Without them every consumer has to
        re-look-up the event, and the one that can't — a UI panel whose loaded
        window doesn't contain a July birthday — falls back to rendering
        "Scheduled event", which tells the user nothing about what they are
        being asked to snooze. LEFT so a reminder whose event was hard-deleted
        still lists rather than silently vanishing.
        """
        where: list[str] = []
        params: list = []
        if event_id:
            where.append("r.event_id=?")
            params.append(event_id)
        if status:
            where.append("r.status=?")
            params.append(status)
        clause = f" WHERE {' AND '.join(where)}" if where else ""
        async with self._db_read.execute(
            "SELECT r.*, e.summary AS event_summary, e.start AS event_start, "
            "e.category AS event_category "
            "FROM calendar_reminders r "
            "LEFT JOIN calendar_events e ON e.event_id = r.event_id"
            f"{clause} ORDER BY r.created_at DESC",
            params,
        ) as cur:
            rows = await cur.fetchall()
        items = [dict(r) for r in rows]
        return {"items": items, "total": len(items), "has_more": False}

    async def set_reminder_status(
        self, reminder_id: str, status: str, *, snoozed_until: str = "",
    ) -> bool:
        """Transition a reminder (fired / snoozed / dismissed / expired)."""
        now_iso = self._now().isoformat()
        fired_at = now_iso if status == "fired" else ""
        cur = await self._db.execute(
            "UPDATE calendar_reminders SET status=?, snoozed_until=?, "
            "fired_at=CASE WHEN ?='' THEN fired_at ELSE ? END, updated_at=? "
            "WHERE reminder_id=?",
            (status, snoozed_until, fired_at, fired_at, now_iso, reminder_id),
        )
        await self._db.commit()
        return cur.rowcount > 0

    async def snooze_reminder(self, reminder_id: str, minutes: int) -> bool:
        """Re-arm a reminder ``minutes`` from now.

        Rewrites it as an ABSOLUTE (``at_utc``) reminder and clears the
        offset. A status flag alone would not work: the dispatcher decides
        what is due purely from timing, so a snoozed-but-still-offset reminder
        would come due again on the very next pass and fire immediately.
        """
        reminder_id = (reminder_id or "").strip()
        if not reminder_id or int(minutes) <= 0:
            return False
        due = self._now() + timedelta(minutes=int(minutes))
        cur = await self._db.execute(
            "UPDATE calendar_reminders SET status='pending', at_utc=?, "
            "offset_minutes=NULL, snoozed_until=?, updated_at=? WHERE reminder_id=?",
            (due.isoformat(), due.isoformat(), self._now().isoformat(), reminder_id),
        )
        await self._db.commit()
        return cur.rowcount > 0

    async def delete_reminder(self, reminder_id: str) -> bool:
        cur = await self._db.execute(
            "DELETE FROM calendar_reminders WHERE reminder_id=?", (reminder_id,)
        )
        await self._db.commit()
        return cur.rowcount > 0

    # ── reads ──

    async def get_event(self, event_id: str) -> dict | None:
        async with self._db_read.execute(
            "SELECT * FROM calendar_events WHERE event_id=?", (event_id,)
        ) as cur:
            row = await cur.fetchone()
        return _row_to_event(row) if row is not None else None

    async def list_window(
        self, *, start: str, end: str, include_cancelled: bool = False,
        limit: int = 50,
    ) -> dict:
        """RAW event rows whose ``start`` falls in ``[start, end)``.

        Kept for callers that want stored rows rather than expanded
        occurrences (sync bookkeeping, audit). Most surfaces want
        :meth:`list_occurrences`, which also materializes recurring series.
        Returns ``{events, total, has_more}`` with a true pre-limit COUNT.
        """
        where = "start >= ? AND start < ?"
        params: list = [start, end]
        if not include_cancelled:
            where += " AND status != 'cancelled'"
        async with self._db_read.execute(
            f"SELECT COUNT(*) AS n FROM calendar_events WHERE {where}", params
        ) as cur:
            row = await cur.fetchone()
            total = int(row["n"] if row is not None else 0)
        async with self._db_read.execute(
            f"SELECT * FROM calendar_events WHERE {where} ORDER BY start LIMIT ?",
            [*params, int(limit)],
        ) as cur:
            rows = await cur.fetchall()
        events = [_row_to_event(r) for r in rows]
        return {"events": events, "total": total, "has_more": total > len(events)}

    async def list_occurrences(
        self, *, start: str, end: str, include_cancelled: bool = False,
        limit: int = 200,
    ) -> dict:
        """Occurrences OVERLAPPING the local-day window ``[start, end)``, recurrence expanded.

        Overlap, not started-in-window: an event running when the window opens
        (a midnight-crossing call, a multi-day conference) is in the window.
        Both bounds are half-open, so an event ending exactly at ``start``
        is not.

        This is THE read primitive every surface uses — tool, briefing, UI, CLI —
        so a recurring birthday shows up identically in all of them.

        Returns ``{events, total, has_more, truncated_events}``. ``total`` is the
        true pre-limit occurrence count; ``truncated_events`` names any series
        whose expansion hit the per-event bound, because a silently shortened
        series is exactly the capped-count lie Rule 20 forbids.
        """
        tz = self._tz()
        try:
            window_start = day_bound_to_utc(start, tz=tz)
            window_end = day_bound_to_utc(end, tz=tz)
        except (TypeError, ValueError) as exc:
            raise ValueError("window bounds must be ISO dates (YYYY-MM-DD)") from exc

        status_clause = "" if include_cancelled else " AND status != 'cancelled'"

        # 1. Non-recurring rows that OVERLAP the window, not merely start in
        #    it — a Tue 23:00 → Wed 01:00 call must appear in a Wednesday
        #    window, and a 3-day conference must appear on its middle days.
        #    The recurring path below has always had these semantics
        #    (`rule.between(after - duration, ...)`), so start-only selection
        #    here was an inconsistency, not a choice. The predicate is
        #    half-open on both sides: `sort_start < window_end AND sort_end >
        #    window_start`, with `sort_start >= window_start` as the fallback
        #    for rows whose end is absent, unparseable, or not after the start
        #    (zero-length events keep their old start-in-window behaviour, and
        #    an event ending exactly AT window_start stays excluded — it covers
        #    nothing of the window). Rows with an empty sort_start
        #    (unparseable legacy) fall back to the raw string so they stay
        #    visible rather than vanishing.
        async with self._db_read.execute(
            "SELECT * FROM calendar_events WHERE rrule = '' AND ("
            "  (sort_start != '' AND sort_start < ? AND (sort_end > ? OR sort_start >= ?)) OR "
            "  (sort_start = '' AND start >= ? AND start < ?)"
            f") {status_clause} ORDER BY sort_start, start",
            (window_end, window_start, window_start, start, end),
        ) as cur:
            plain_rows = await cur.fetchall()

        # 2. Every recurring master (a series starting years ago can have an
        #    occurrence inside this window, so they cannot be pre-filtered by
        #    start). Bounded, and the bound is reported when it bites.
        async with self._db_read.execute(
            f"SELECT * FROM calendar_events WHERE rrule != ''{status_clause} "
            "ORDER BY sort_start LIMIT ?",
            (_MAX_RECURRING_MASTERS + 1,),
        ) as cur:
            master_rows = await cur.fetchall()
        masters_truncated = len(master_rows) > _MAX_RECURRING_MASTERS
        master_rows = master_rows[:_MAX_RECURRING_MASTERS]

        occurrences: list[dict] = [_row_to_event(r) for r in plain_rows]
        for r in occurrences:
            r["occurrence_key"] = r.get("start") or ""
            r["is_occurrence"] = False
            r["master_event_id"] = ""

        # Overrides ("this one occurrence moved") replace the generated instance.
        # The override row surfaces in step 1 only if it lies in THIS window, so
        # the suppression set is read for every live override: one moved into
        # another week must still empty its original slot here.
        async with self._db_read.execute(
            "SELECT recurring_event_id, original_start FROM calendar_events "
            "WHERE recurring_event_id != '' AND status != 'cancelled'"
        ) as cur:
            overridden = {(r[0], r[1]) for r in await cur.fetchall()}

        truncated_events: list[str] = []
        for row in master_rows:
            master = _row_to_event(row)
            expanded, truncated = expand_event(
                master, window_start=window_start, window_end=window_end, tz=tz,
                max_occurrences=MAX_OCCURRENCES_PER_EVENT,
            )
            if truncated:
                truncated_events.append(master.get("event_id") or "")
            for occ in expanded:
                if (occ.get("event_id"), occ.get("occurrence_key")) in overridden:
                    continue
                occurrences.append(occ)

        occurrences.sort(key=lambda e: (e.get("sort_start") or "", e.get("start") or ""))
        total = len(occurrences)
        limited = occurrences[: max(1, int(limit))]
        result = {
            "events": limited,
            "total": total,
            "has_more": total > len(limited),
            "truncated_events": truncated_events,
        }
        if masters_truncated:
            result["masters_truncated"] = True
        return result

    async def find_conflicts(self, *, start: str, end: str, exclude_event_id: str = "") -> list[dict]:
        """Occurrences overlapping ``[start, end)`` (UTC instants).

        Advisory only — the caller surfaces a hint, never blocks a save. A
        person is allowed to double-book themselves.
        """
        if not start:
            return []
        day_start = start[:10]
        # The scan window is HALF-OPEN [day_start, day_end), so the end bound
        # must be the day AFTER the last day of interest — otherwise a
        # same-day conflict check collapses to a zero-width window and
        # cheerfully reports "no conflicts" for a slot that is fully booked.
        last_day = datetime.fromisoformat(end or start).date()
        day_end = (last_day + timedelta(days=1)).isoformat()
        window = await self.list_occurrences(start=day_start, end=day_end, limit=200)
        out: list[dict] = []
        for ev in window["events"]:
            if ev.get("event_id") == exclude_event_id or ev.get("all_day"):
                continue
            ev_start = ev.get("sort_start") or ""
            ev_end = ev.get("sort_end") or ev_start
            if not ev_start:
                continue
            if ev_start < (end or start) and (ev_end or ev_start) > start:
                out.append(ev)
        return out


def _row_to_event(row) -> dict:
    """DB row → event dict with JSON columns decoded."""
    d = dict(row)
    for raw_key, out_key, default in (
        ("attendees_json", "attendees", []),
        ("exdates_json", "exdates", []),
        ("sync_flags_json", "sync_flags", {}),
    ):
        raw = d.pop(raw_key, None)
        try:
            d[out_key] = json.loads(raw) if raw else default
        except (TypeError, ValueError):
            d[out_key] = default
    return d


# ─────────────────────────────────────────────────────────────────────
# Shared snapshot — the ONE aggregation the tool, the briefing, and any
# future surface all read (Rule 25 shared-path corollary).
# ─────────────────────────────────────────────────────────────────────

def _wall(value: str) -> datetime:
    """A start/end string as naive wall-clock time (offset dropped)."""
    parsed, _ = parse_start(value)
    return parsed.replace(tzinfo=None)


def _shift(value: str, delta: timedelta) -> str:
    """Move a series' stored start by ``delta`` of WALL time, keeping its shape:
    a date stays a date, a naive datetime keeps its precision, and a start
    stored with an offset keeps that offset."""
    if not value:
        return value
    parsed, all_day = parse_start(value)
    if all_day:
        return (parsed.date() + timedelta(days=delta.days)).isoformat()
    moved = parsed.replace(tzinfo=None) + delta
    if parsed.tzinfo is not None:
        return moved.replace(tzinfo=parsed.tzinfo).isoformat()
    return moved.isoformat()[: max(len(value), 16)]


def _same_length(old_start: str, old_end: str, new_start: str) -> str:
    """The end that gives ``new_start`` the same length as old_start→old_end."""
    if not old_end:
        return ""
    try:
        length = _wall(old_end) - _wall(old_start)
        start, all_day = parse_start(new_start)
    except ValueError:
        return ""
    if all_day:
        return (start.date() + timedelta(days=max(length.days, 0))).isoformat()
    return (start.replace(tzinfo=None) + length).isoformat()[:19]


def _exclusive_to_inclusive(start: str, end: str) -> str:
    """Undo inclusive_end_to_exclusive for a bare-date end, so update_event's
    own conversion lands back on the exclusive value computed here."""
    try:
        _, start_all_day = parse_start(start)
        end_dt, end_all_day = parse_start(end)
    except ValueError:
        return end
    if start_all_day and end_all_day:
        return (end_dt.date() - timedelta(days=1)).isoformat()
    return end


async def build_calendar_snapshot(
    store: CalendarStore | None, *, now: datetime | None = None, days: int = 2,
) -> dict:
    """Today + the next ``days - 1`` day(s) of events, day-bucketed.

    Recurrence-expanded (v2) — a yearly birthday shows up here on the day it
    falls, not only in the year it was created.

    Fail-open: a missing store or a query error returns an empty
    snapshot with ``available=False`` — the briefing renders its
    empty fallback instead of crashing (the pending_reviews shape).
    """
    if store is None:
        return {"available": False, "days": [], "total": 0}
    if now is None:
        # The user's-timezone "today" — a UTC date would flip the calendar
        # day for evening/early-morning users east of Greenwich (same
        # boundary rule as local_today() in infra/timezone.py).
        from agntspace.infra.timezone import now_local
        now = now_local()
    try:
        start = now.date().isoformat()
        end = (now.date() + timedelta(days=days)).isoformat()
        window = await store.list_occurrences(start=start, end=end, limit=100)
    except Exception:  # noqa: BLE001 — fail-open view over a cache
        log.debug("calendar snapshot query failed", exc_info=True)
        return {"available": False, "days": [], "total": 0}

    buckets: dict[str, list[dict]] = {}
    for ev in window["events"]:
        day = (ev.get("start") or "")[:10]
        buckets.setdefault(day, []).append(ev)
    day_list = [
        {"date": day, "events": buckets[day]} for day in sorted(buckets)
    ]
    # A cached window can be readable even when its upstream feeds failed.
    # Keep known events and report that uncertainty separately from their count.
    try:
        incomplete_feeds = await store.count_incomplete_feeds()
    except Exception:  # noqa: BLE001 — preserve the event window on a failed status read
        log.warning("calendar feed status unavailable", exc_info=True)
        incomplete_feeds = None
    return {
        "available": True, "days": day_list, "total": window["total"],
        "incomplete_feeds": incomplete_feeds,
    }


def render_calendar_context(snapshot: dict) -> str:
    """Plain-text calendar block for the briefing CONTEXT (English by
    convention — LLM context blocks stay English per Rule 11; the model
    phrases the user-facing briefing in the output language). Empty
    string when there is nothing to say.
    """
    if not snapshot.get("available"):
        return ""
    lines: list[str] = []
    incomplete = snapshot.get("incomplete_feeds", 0)
    if incomplete is None or incomplete:
        reason = (
            "Feed status unavailable." if incomplete is None
            else f"Enabled feeds without a complete refresh: {incomplete}."
        )
        lines.append(
            f"Calendar coverage incomplete. {reason} Events may be missing or out of date. "
            "Gaps in the calendar do not establish availability."
        )
    days = snapshot.get("days") or []
    for day in days:
        lines.append(f"{day['date']}:")
        for ev in day["events"]:
            start = ev.get("start") or ""
            when = "all day" if ev.get("all_day") else start[11:16] or start
            # A8 read-path: summaries + locations are authored by external
            # invitees — defang at this prompt surface (never at the store,
            # which stays raw by design; test_prompt_guard_coverage ledger).
            piece = f"  - {when} {neutralize_injection_patterns(ev.get('summary') or '')}"
            if ev.get("location"):
                piece += f" ({neutralize_injection_patterns(ev['location'])})"
            if ev.get("is_occurrence"):
                piece += " [recurring]"
            elif ev.get("source") == "agent":
                piece += " [agent-created]"
            lines.append(piece)
    total = snapshot.get("total", 0)
    shown = sum(len(d["events"]) for d in days)
    if total > shown:
        lines.append(f"  (+{total - shown} more not shown)")
    return "\n".join(lines)
