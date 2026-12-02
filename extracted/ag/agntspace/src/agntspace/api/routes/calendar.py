"""HTTP routes for the calendar VIEW surface (2026-07-24).

The H4 substrate (2026-07-21) shipped the queryable ``CalendarStore``,
the ``list_calendar_events`` / ``create_event`` agent tools, and the
morning-briefing calendar section — but NO user-facing HTTP surface, so
the ``/calendar`` UI page and the ``calendar`` CLI command had nothing to
call. This module closes the Rule 8 (CLI parity) + Rule 24 (UI parity)
gap by exposing the same store the agent already reads:

- GET  /api/calendar/events    — events in a date window (read, Rule 20 shape)
- GET  /api/calendar/upcoming  — today + next N days, day-bucketed (briefing shape)
- POST /api/calendar/events    — create a LOCAL event (confirm: ``create_event``)
- DELETE /api/calendar/events/{event_id} — cancel/tombstone (confirm: ``schedule_calendar``)

The mutating routes share the SAME store methods the agent's tools call
(``create_agent_event`` / ``mark_cancelled``), so a user-created event and
an agent-created event are byte-identical rows and both surface in the
briefing (Rule 25 shared-path corollary). Contract enforcement is the
middleware's job (POST→``create_event`` confirm, DELETE→``schedule_calendar``
confirm — both live in the "Calendar management" trust domain); the
routes stay thin. Every manual mutation emits an ``ActivityLogger`` event
so the agent sees what the user did by hand (Rule 13).

Google write-back is out of scope BY SETTLED DECISION (owner, 2026-07-27,
plan Q3): ``create_agent_event`` writes a LOCAL ``source='agent'`` row and
never touches Google. The write side is native events + Outlook + ICS;
Google stays a one-way mirror on a read-only OAuth scope. Recorded as an ADR
in tasks/decisions.md — this is a closed question, not a gap awaiting work.
"""

from __future__ import annotations

import logging
from datetime import date, timedelta

from fastapi import APIRouter, HTTPException, Request, Response

from agntspace.infra.timezone import local_today

log = logging.getLogger(__name__)

router = APIRouter(tags=["calendar"])

# Structural bounds, not strategy: a window longer than two months is a
# report, not a calendar view; a page bigger than this is pagination abuse.
# arch:deterministic — request-shape clamps, not a content decision
_MAX_WINDOW_DAYS = 62
_MAX_LIMIT = 200
# Snooze bounds. Structural clamps on a request value, not a policy about how
# long a person should snooze — the default matches the near-universal
# alarm-clock convention.
_DEFAULT_SNOOZE_MINUTES = 10
_MAX_SNOOZE_MINUTES = 1440
# arch:bounded-by-domain — an ICS export is a whole-calendar dump; this is a
# work bound, and the response reports what it exported vs the true total.
_MAX_EXPORT_EVENTS = 5000


def _get_store(request: Request):
    store = getattr(request.app.state, "calendar_store", None)
    if store is None:
        raise HTTPException(
            status_code=503,
            detail="Calendar store not available in this deployment",
        )
    return store


def _get_service(request: Request):
    service = getattr(request.app.state, "calendar_service", None)
    if service is None:
        raise HTTPException(
            status_code=503,
            detail="Calendar service not available in this deployment",
        )
    return service


def _log_activity(request: Request, *, action: str, summary: str, details: dict, importance: str) -> None:
    """Emit a Rule-13 event for a manual calendar mutation. Best-effort —
    a logging failure never fails the user's action."""
    activity = getattr(request.app.state, "activity_logger", None)
    if activity is None:
        return
    try:
        activity.log(
            category="knowledge",
            action=action,
            summary=summary,
            details=details,
            importance=importance,
        )
    except Exception:  # noqa: BLE001 — activity logging is never load-bearing
        log.debug("calendar activity log failed", exc_info=True)


def _parse_start(raw: str) -> str:
    """Return a validated ISO ``YYYY-MM-DD`` start, defaulting to the
    user's-timezone today. Raises 400 on an unparseable value."""
    raw = (raw or "").strip()
    if not raw:
        return local_today()
    try:
        # Accept a bare date or a datetime; window boundaries are day-granular.
        return date.fromisoformat(raw[:10]).isoformat()
    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=400, detail="start must be an ISO date (YYYY-MM-DD)"
        ) from exc


# ── reads ────────────────────────────────────────────────────────────


@router.get("/calendar/events")
async def list_events(
    request: Request,
    start: str = "",
    days: int = 7,
    include_cancelled: bool = False,
    limit: int = 50,
) -> dict:
    """Events whose start falls in ``[start, start+days)``, ordered by
    start. Returns ``{events, total, has_more, window}`` — ``total`` is a
    true pre-limit COUNT from the store (Rule 20), never the sliced length.
    Mirrors the ``list_calendar_events`` agent tool's window language
    (start + days) so tool, UI, and CLI ask the same question."""
    store = _get_store(request)
    start_iso = _parse_start(start)
    days = max(1, min(int(days), _MAX_WINDOW_DAYS))
    limit = max(1, min(int(limit), _MAX_LIMIT))
    end_iso = (date.fromisoformat(start_iso) + timedelta(days=days)).isoformat()
    # v2: occurrences, not raw rows — a recurring event is ONE stored row, so a
    # row query would render an empty day the series actually falls on.
    result = await store.list_occurrences(
        start=start_iso, end=end_iso, include_cancelled=include_cancelled, limit=limit,
    )
    result["window"] = {"start": start_iso, "end": end_iso, "days": days}
    return result


@router.get("/calendar/upcoming")
async def upcoming(request: Request, days: int = 7) -> dict:
    """Today + the next ``days - 1`` day(s), day-bucketed — the SAME
    ``build_calendar_snapshot`` the morning briefing renders, so the UI's
    agenda and the briefing can never disagree. Returns
    ``{available, days, total}``; fail-open to an empty snapshot."""
    from agntspace.integrations.calendar_store import build_calendar_snapshot

    store = _get_store(request)
    days = max(1, min(int(days), _MAX_WINDOW_DAYS))
    return await build_calendar_snapshot(store, days=days)


# ── writes ───────────────────────────────────────────────────────────


@router.post("/calendar/events")
async def create_event(request: Request) -> dict:
    """Create a LOCAL calendar event (``source='agent'`` row — same as the
    ``create_event`` agent tool). Does NOT write to Google Calendar.
    Confirm-gated by the ``create_event`` contract action (middleware)."""
    store = _get_store(request)
    body: dict = {}
    try:
        body = await request.json()
    except Exception:  # noqa: BLE001 — tolerate empty/garbled body → validation below
        body = {}
    reminders: list[dict] = []
    for raw_offset in body.get("reminder_minutes_before") or []:
        try:
            reminders.append({"offset_minutes": -abs(int(raw_offset))})
        except (TypeError, ValueError):
            continue
    try:
        row = await store.create_agent_event(
            summary=str(body.get("summary") or ""),
            start=str(body.get("start") or ""),
            end=str(body.get("end") or ""),
            location=str(body.get("location") or ""),
            description=str(body.get("description") or ""),
            rrule=str(body.get("rrule") or ""),
            category=str(body.get("category") or ""),
            reminders=reminders,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    _log_activity(
        request,
        action="calendar_event_created",
        summary=(
            f"User created calendar event '{row.get('summary', '')}' "
            f"starting {row.get('start', '')}"
        ),
        details={
            "event_id": row.get("event_id", ""),
            "start": row.get("start", ""),
            "end": row.get("end", ""),
            "location": row.get("location", ""),
            "source": "user",
        },
        importance="medium",
    )
    return {
        "created": True,
        "event": row,
        "note": (
            "Local event only — not written to Google Calendar "
            "(read-only connection)."
        ),
    }


@router.delete("/calendar/events/{event_id}")
async def cancel_event(request: Request, event_id: str) -> dict:
    """Cancel (tombstone) an event. The row stays for audit; window
    queries exclude it by default. Confirm-gated by the
    ``schedule_calendar`` contract action (middleware)."""
    store = _get_store(request)
    existing = await store.get_event(event_id)
    if existing is None:
        raise HTTPException(status_code=404, detail="Event not found")
    ok = await store.mark_cancelled(event_id)
    if not ok:
        # Already cancelled (idempotent) — report honestly, don't 500.
        return {"cancelled": False, "event_id": event_id, "reason": "already cancelled"}
    _log_activity(
        request,
        action="calendar_event_cancelled",
        summary=f"User cancelled calendar event '{existing.get('summary', '')}'",
        details={
            "event_id": event_id,
            "start": existing.get("start", ""),
            "source": existing.get("source", ""),
        },
        importance="low",
    )
    return {"cancelled": True, "event_id": event_id}


@router.patch("/calendar/events/{event_id}")
async def update_event(request: Request, event_id: str) -> dict:
    """Edit a LOCAL calendar event — reschedule, rename, change recurrence.

    Confirm-gated by the ``update_event`` contract action (middleware). Rows
    mirroring an external calendar return 409: editing them here would be
    silently reverted by the next sync, and a change that quietly disappears is
    worse than a refusal naming where to make it.
    """
    store = _get_store(request)
    try:
        body = await request.json()
    except Exception:  # noqa: BLE001 — garbled body → validation below
        body = {}
    patch = {
        key: body[key]
        for key in (
            "summary", "start", "end", "location", "description",
            "rrule", "category", "all_day",
        )
        if key in body
    }
    if not patch:
        raise HTTPException(status_code=422, detail="No updatable fields in request body")
    try:
        row = await store.update_event(event_id, patch)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="Event not found") from exc
    except PermissionError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    _log_activity(
        request,
        action="calendar_event_updated",
        summary=(
            f"User updated calendar event '{row.get('summary', '')}' "
            f"({', '.join(sorted(patch))})"
        ),
        details={
            "event_id": event_id,
            "fields": sorted(patch),
            "start": row.get("start", ""),
            "rrule": row.get("rrule", ""),
        },
        importance="medium",
    )
    return {"updated": True, "event": row}


@router.patch("/calendar/events/{event_id}/occurrence")
async def update_occurrence(request: Request, event_id: str) -> dict:
    """Edit ONE occurrence of a recurring series, or the series from one of its
    occurrences.

    Body: ``occurrence_start`` (the occurrence's key, as listed), ``scope``
    (``"this"`` — default — or ``"all"``), and the fields to change. Same
    ``update_event`` contract action as the series PATCH (PATCH on
    ``/api/calendar/events``). Before this route, the editor could only PATCH
    the series with an occurrence's own start, which moved the whole series
    to that occurrence (2026-10-02).
    """
    store = _get_store(request)
    try:
        body = await request.json()
    except Exception:  # noqa: BLE001 — garbled body → validation below
        body = {}
    occurrence = str(body.get("occurrence_start") or "").strip()
    if not occurrence:
        raise HTTPException(status_code=422, detail="occurrence_start is required")
    scope = str(body.get("scope") or "this").strip().lower()
    patch = {
        key: body[key]
        for key in ("summary", "start", "end", "location", "description", "rrule", "category")
        if key in body
    }
    if not patch:
        raise HTTPException(status_code=422, detail="No updatable fields in request body")
    try:
        row = await store.edit_occurrence(event_id, occurrence, patch, scope=scope)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="Event not found") from exc
    except PermissionError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    which = "every occurrence of" if scope == "all" else f"the {occurrence} occurrence of"
    _log_activity(
        request,
        action="calendar_occurrence_updated",
        summary=(
            f"User changed {which} '{row.get('summary', '')}' "
            f"({', '.join(sorted(patch))})"
        ),
        details={
            "event_id": event_id,
            "occurrence_start": occurrence,
            "scope": scope,
            "fields": sorted(patch),
            "edited_event_id": row.get("event_id", ""),
            "start": row.get("start", ""),
        },
        importance="medium",
    )
    return {"updated": True, "scope": scope, "event": row}


@router.post("/calendar/events/{event_id}/skip-occurrence")
async def skip_occurrence(request: Request, event_id: str) -> dict:
    """Exclude ONE occurrence of a recurring series ("delete just this one")."""
    store = _get_store(request)
    try:
        body = await request.json()
    except Exception:  # noqa: BLE001
        body = {}
    occurrence = str(body.get("occurrence_start") or "").strip()
    if not occurrence:
        raise HTTPException(status_code=422, detail="occurrence_start is required")
    existing = await store.get_event(event_id)
    if existing is None:
        raise HTTPException(status_code=404, detail="Event not found")
    ok = await store.add_exdate(event_id, occurrence)
    if ok:
        _log_activity(
            request,
            action="calendar_occurrence_skipped",
            summary=(
                f"User removed the {occurrence} occurrence of "
                f"'{existing.get('summary', '')}'"
            ),
            details={"event_id": event_id, "occurrence_start": occurrence},
            importance="low",
        )
    return {"skipped": ok, "event_id": event_id, "occurrence_start": occurrence}


@router.get("/calendar/outlook/status")
async def outlook_status(request: Request) -> dict:
    """Outlook/M365 calendar connection state.

    Reports the CALENDAR scope separately from the connection, because those
    are genuinely different states: an account connected before
    ``Calendars.Read`` was requested refreshes fine and is denied on every
    calendar call. Collapsing them into one "connected" boolean is what turns
    that into a mystery empty calendar.
    """
    from agntspace.integrations.catalog import outlook_calendar_status

    return outlook_calendar_status(getattr(request.app.state, "m365_calendar_oauth", None))


@router.post("/calendar/outlook/sync")
async def outlook_sync(request: Request) -> dict:
    """Pull Outlook events now. Confirm-gated by ``sync_calendar_external``."""
    sync = getattr(request.app.state, "m365_calendar_sync", None)
    if sync is None:
        raise HTTPException(
            status_code=503, detail="Outlook calendar sync not available in this deployment",
        )
    report = await sync.sync()
    _log_activity(
        request,
        action="outlook_calendar_sync_triggered",
        summary=(
            f"User triggered an Outlook calendar sync "
            f"({report.get('upserted', 0)} event(s) updated)"
        ),
        details=report,
        importance="low",
    )
    return report


@router.get("/calendar/conflicts")
async def check_conflicts(
    request: Request, start: str = "", end: str = "", exclude: str = "",
) -> dict:
    """Events overlapping ``[start, end)`` — ADVISORY only.

    Deliberately a read, never a validation gate on save: a person is allowed
    to double-book themselves, and a calendar that refuses the booking is
    worse than one that mentions the clash. All-day events are excluded
    because "overlapping a birthday" is not a conflict.
    """
    store = _get_store(request)
    start = (start or "").strip()
    if not start:
        raise HTTPException(status_code=422, detail="start is required")
    try:
        conflicts = await store.find_conflicts(
            start=start, end=(end or "").strip(), exclude_event_id=exclude,
        )
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=f"unusable window: {exc}") from exc
    return {"conflicts": conflicts, "total": len(conflicts), "has_more": False}


@router.get("/calendar/free-slots")
async def free_slots(
    request: Request,
    start: str = "",
    days: int = 7,
    duration_minutes: int = 0,
    limit: int = 0,
    with_person: str = "",
) -> dict:
    """Times a meeting of ``duration_minutes`` could actually take (P5).

    The same ``CalendarService.find_free_slots`` the agent tool and the CLI
    call, so the availability the user sees on screen and the availability the
    agent quotes in chat are computed once (Rule 25 shared-path).

    ``with_person`` attaches what we know about them — when they were last seen,
    what is already booked — and deliberately does NOT filter the slots: we have
    no access to anyone else's calendar and must not imply otherwise (Rule 16).
    """
    service = _get_service(request)
    try:
        return await service.find_free_slots(
            start=start,
            days=days,
            duration_minutes=duration_minutes,
            limit=limit,
            with_person=with_person,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/calendar/last-met")
async def last_met(request: Request, person: str = "", lookback_days: int = 0) -> dict:
    """When the user last saw ``person``, and what is next on the books.

    Reports HOW each meeting was matched (``link`` / ``attendee`` / ``summary``)
    so a linked event and a title-text guess are never presented as equally
    certain, and returns ``last_met: null`` rather than a plausible invention
    when there is no record.
    """
    service = _get_service(request)
    try:
        return await service.last_met(person, lookback_days=lookback_days)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/calendar/export.ics")
async def export_ics(request: Request, start: str = "", days: int = 365) -> Response:
    """Export a date window as a standard ICS file.

    This is what "you own your data" means for a subsystem that deliberately
    keeps no markdown mirror (plan D9): the calendar walks out as one file
    Google, Outlook and Apple Calendar all read. Recurring events export as
    ONE VEVENT carrying their RRULE — not as expanded occurrences — so the
    series stays a series in the importing calendar.
    """
    from agntspace.integrations.calendar_ics import render_calendar

    store = _get_store(request)
    start_iso = _parse_start(start)
    days = max(1, min(int(days), 3660))
    end_iso = (date.fromisoformat(start_iso) + timedelta(days=days)).isoformat()
    # Raw rows, NOT occurrences: exporting expansions would turn one yearly
    # birthday into N copies in the user's other calendar.
    window = await store.list_window(start=start_iso, end=end_iso, limit=_MAX_EXPORT_EVENTS)
    body = render_calendar(window["events"], name="AgntSpace Calendar")
    total = window.get("total", 0)
    exported = len(window["events"])
    headers = {
        "Content-Disposition": 'attachment; filename="agntspace-calendar.ics"',
        # Rule 20 — if the export was capped, SAY so in a header rather than
        # letting a short file read as the whole calendar.
        "X-Events-Exported": str(exported),
        "X-Events-Total": str(total),
    }
    return Response(content=body, media_type="text/calendar; charset=utf-8", headers=headers)


@router.post("/calendar/import.ics")
async def import_ics(request: Request) -> dict:
    """Import a VCALENDAR file into the calendar (P4).

    Accepts either a multipart file upload or a raw ``text/calendar`` body, so
    the UI's file picker and a plain ``curl --data-binary`` both work.

    The response carries honest counts AND the parser's skip list: an import
    that quietly drops half a file is indistinguishable from a file that only
    had half as many events (Rule 20), so every skipped event says why.

    Imported events are LOCALLY OWNED and editable — a file has no upstream to
    revert an edit, unlike a Google/Outlook mirror.
    """
    service = _get_service(request)
    label = (request.query_params.get("calendar") or "").strip()

    content_type = (request.headers.get("content-type") or "").lower()
    text = ""
    if content_type.startswith("multipart/form-data"):
        form = await request.form()
        upload = form.get("file")
        raw = await upload.read() if hasattr(upload, "read") else None
        if raw is None:
            raise HTTPException(status_code=422, detail="no file in the upload")
        if not label and getattr(upload, "filename", ""):
            label = str(upload.filename).rsplit(".", 1)[0][:120]
        text = _decode_ics(raw)
    else:
        text = _decode_ics(await request.body())

    if "BEGIN:VCALENDAR" not in text.upper():
        # Refuse early with a useful message rather than reporting a
        # cheerful "0 imported" for a file that was never a calendar.
        raise HTTPException(
            status_code=422,
            detail="that does not look like an ICS calendar (no BEGIN:VCALENDAR)",
        )

    result = await service.import_ics(text, calendar_label=label)
    _log_activity(
        request,
        action="calendar_ics_imported",
        summary=(
            f"Imported {result['imported']} event(s) from an ICS file "
            f"into '{result['calendar']}'"
        ),
        details=result,
        importance="medium",
    )
    return result


def _decode_ics(raw: bytes) -> str:
    """Decode an uploaded calendar.

    UTF-8 per RFC 5545, but real files come out of Outlook and older exporters
    in latin-1, and a hard decode error would reject an otherwise fine
    calendar. Falls back with replacement so a single bad byte costs one
    character, not the import.
    """
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _get_feeds(request: Request):
    service = getattr(request.app.state, "calendar_feed_service", None)
    if service is None:
        raise HTTPException(
            status_code=503, detail="Calendar feed service not available in this deployment",
        )
    return service


@router.get("/calendar/feeds")
async def list_feeds(request: Request) -> dict:
    """Subscribed ICS calendars, with the outcome of each one's last fetch.

    ``last_status`` / ``last_error`` are the point of this route, not decoration:
    a feed that has been failing for a week looks exactly like a calendar with
    nothing in it, so the failure has to be visible on the feed itself.

    Rule 26 completes that: a visible failure the user cannot act on is only
    half the job, so failing feeds also carry ``cause`` + ``remedies``.
    """
    result = await _get_feeds(request).list_feeds()

    # Only feeds that are actually unhealthy. `last_status` is non-empty on a
    # healthy feed too ("ok"), so annotating unconditionally would stamp a
    # catch-all failure explanation onto working subscriptions.
    from agntspace.automation.remediation import annotate_remediation

    feeds = result.get("items") if isinstance(result, dict) else None
    if isinstance(feeds, list):
        unhealthy = [
            f for f in feeds
            if isinstance(f, dict)
            and (f.get("last_error") or f.get("last_status") not in ("", "ok", None))
        ]
        annotate_remediation(
            unhealthy,
            getattr(request.app.state, "remediation_catalog", None),
            signal_keys=("last_status",),
            error_keys=("last_error", "last_status"),
        )
    return result


@router.post("/calendar/feeds")
async def add_feed(request: Request) -> dict:
    """Subscribe to an ICS feed and fetch it once.

    The first fetch happens here on purpose: a wrong URL, or one needing auth,
    should fail while the user is still looking at it rather than silently on a
    cron six hours later.
    """
    service = _get_feeds(request)
    try:
        body = await request.json()
    except Exception:  # noqa: BLE001 — an empty/invalid body is a 422, not a 500
        body = {}
    url = str((body or {}).get("url") or "").strip()
    label = str((body or {}).get("label") or "").strip()[:120]
    if not url:
        raise HTTPException(status_code=422, detail="url is required")
    try:
        result = await service.add_feed(url, label=label)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    _log_activity(
        request,
        action="calendar_feed_added",
        summary=f"Subscribed to calendar feed: {label or url}",
        details={"url": url, "label": label, "refresh": result.get("refresh", {})},
        importance="medium",
    )
    return result


@router.post("/calendar/feeds/{feed_id}/refresh")
async def refresh_feed(request: Request, feed_id: str) -> dict:
    """Re-fetch one feed now."""
    result = await _get_feeds(request).refresh_feed(feed_id)
    if result.get("error") == "feed_not_found":
        raise HTTPException(status_code=404, detail="feed not found")
    _log_activity(
        request,
        action="calendar_feed_refreshed",
        summary=f"Refreshed calendar feed {feed_id}",
        details=result,
        importance="low",
    )
    return result


@router.delete("/calendar/feeds/{feed_id}")
async def remove_feed(request: Request, feed_id: str, delete_events: bool = True) -> dict:
    """Unsubscribe. Deletes the feed's events by default.

    Keeping them is offered but not the default: an unrefreshed mirror is a
    frozen copy that drifts from the real calendar while still looking
    authoritative, which is worse than an empty view.
    """
    result = await _get_feeds(request).remove_feed(feed_id, delete_events=delete_events)
    if not result.get("removed"):
        raise HTTPException(status_code=404, detail="feed not found")
    _log_activity(
        request,
        action="calendar_feed_removed",
        summary=f"Unsubscribed from calendar feed {feed_id}",
        details=result,
        importance="medium",
    )
    return result


@router.get("/calendar/categories")
async def list_categories(request: Request) -> dict:
    """Event category vocabulary from the calendar-policy skill (Rule 12).

    Bounded by domain — the vocabulary is a hand-maintained YAML list, never
    paginated.
    """
    # arch:bounded-by-domain — fixed YAML vocabulary, not a growing dataset
    service = _get_service(request)
    categories = service.categories()
    return {"categories": categories, "total": len(categories)}


@router.get("/calendar/person-dates")
async def list_person_dates(request: Request, days: int = 60) -> dict:
    """Upcoming birthdays / anniversaries. Same aggregation the agent reads."""
    service = _get_service(request)
    days = max(1, min(int(days), 366))
    return await service.upcoming_person_dates(days=days)


@router.post("/calendar/person-dates")
async def record_person_date(request: Request) -> dict:
    """Record a birthday/anniversary — writes the graph fact AND the yearly
    event through ONE service call, so they can never disagree.

    Confirm-gated by the ``create_event`` contract action (middleware).
    """
    service = _get_service(request)
    try:
        body = await request.json()
    except Exception:  # noqa: BLE001
        body = {}
    try:
        result = await service.record_person_date(
            person=str(body.get("person") or ""),
            date_iso=str(body.get("date") or ""),
            kind=str(body.get("kind") or "birthday"),
            note=str(body.get("note") or ""),
            authority="explicit",
            source="user",
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    _log_activity(
        request,
        action="person_date_recorded",
        summary=(
            f"User recorded {result.get('person', '')}'s {result.get('kind', '')} "
            f"({result.get('date', '')})"
        ),
        details=result,
        importance="medium",
    )
    return result


# ── reminders ────────────────────────────────────────────────────────


@router.get("/calendar/reminders")
async def list_reminders(request: Request, event_id: str = "", status: str = "") -> dict:
    """Reminders, optionally filtered by event or status (Rule 20 shape)."""
    store = _get_store(request)
    return await store.list_reminders(event_id=event_id, status=status)


@router.post("/calendar/events/{event_id}/reminders")
async def add_reminder(request: Request, event_id: str) -> dict:
    """Attach a reminder to an event. Confirm-gated by ``update_event``."""
    store = _get_store(request)
    if await store.get_event(event_id) is None:
        raise HTTPException(status_code=404, detail="Event not found")
    try:
        body = await request.json()
    except Exception:  # noqa: BLE001
        body = {}
    raw_minutes = body.get("minutes_before")
    try:
        offset = -abs(int(raw_minutes)) if raw_minutes is not None else None
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail="minutes_before must be an integer") from exc
    try:
        reminder = await store.add_reminder(
            event_id,
            offset_minutes=offset,
            at_utc=str(body.get("at_utc") or ""),
            channel_hint=str(body.get("channel_hint") or ""),
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    _log_activity(
        request,
        action="calendar_reminder_added",
        summary=f"User added a reminder to calendar event {event_id}",
        details={"event_id": event_id, "minutes_before": raw_minutes},
        importance="low",
    )
    return {"added": True, "reminder": reminder}


@router.post("/calendar/reminders/{reminder_id}/snooze")
async def snooze_reminder(request: Request, reminder_id: str) -> dict:
    """Push a reminder out by N minutes (default 10).

    Implemented as an ABSOLUTE re-due (``at_utc``), not as a status flag: the
    dispatcher decides what is due purely from timing, so "snoozed" has to
    move the time or it would fire again on the very next pass.
    """
    store = _get_store(request)
    existing = await store.get_reminder(reminder_id)
    if existing is None:
        raise HTTPException(status_code=404, detail="Reminder not found")
    try:
        body = await request.json()
    except Exception:  # noqa: BLE001
        body = {}
    try:
        minutes = int(body.get("minutes") or _DEFAULT_SNOOZE_MINUTES)
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail="minutes must be an integer") from exc
    minutes = max(1, min(minutes, _MAX_SNOOZE_MINUTES))
    ok = await store.snooze_reminder(reminder_id, minutes)
    if not ok:
        raise HTTPException(status_code=404, detail="Reminder not found")
    _log_activity(
        request,
        action="calendar_reminder_snoozed",
        summary=f"User snoozed a reminder for {minutes} minutes",
        details={"reminder_id": reminder_id, "minutes": minutes},
        importance="low",
    )
    return {"snoozed": True, "reminder_id": reminder_id, "minutes": minutes}


@router.post("/calendar/reminders/{reminder_id}/dismiss")
async def dismiss_reminder(request: Request, reminder_id: str) -> dict:
    """Dismiss a reminder without deleting it — it stays as an audit row."""
    store = _get_store(request)
    if await store.get_reminder(reminder_id) is None:
        raise HTTPException(status_code=404, detail="Reminder not found")
    await store.set_reminder_status(reminder_id, "dismissed")
    _log_activity(
        request,
        action="calendar_reminder_dismissed",
        summary="User dismissed a calendar reminder",
        details={"reminder_id": reminder_id},
        importance="low",
    )
    return {"dismissed": True, "reminder_id": reminder_id}


@router.delete("/calendar/reminders/{reminder_id}")
async def delete_reminder(request: Request, reminder_id: str) -> dict:
    """Remove a reminder. Confirm-gated by ``update_event``."""
    store = _get_store(request)
    ok = await store.delete_reminder(reminder_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Reminder not found")
    _log_activity(
        request,
        action="calendar_reminder_deleted",
        summary=f"User deleted calendar reminder {reminder_id}",
        details={"reminder_id": reminder_id},
        importance="low",
    )
    return {"deleted": True, "reminder_id": reminder_id}
