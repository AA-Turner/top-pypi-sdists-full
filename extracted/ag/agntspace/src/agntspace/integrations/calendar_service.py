"""Calendar domain logic above the store (Calendar v2, 2026-07-27).

``CalendarStore`` is bookkeeping — rows, windows, expansion. This module is
the layer that knows what a calendar entry MEANS to the rest of the system:
that a birthday is simultaneously a fact about a person and a yearly event,
that reminder lead times come from a skill YAML rather than from Python, and
that categories are a user-editable vocabulary.

**The one-call-site rule.** ``record_person_date`` is called by the agent tool,
by the ``/api/calendar/person-dates`` route, and by the promotion-proposal
approve path. All three go through this single function, so the graph fact and
the calendar event can never disagree about whose birthday it is, and neither
caller can forget the reminders (Rule 25 shared-path corollary — the same
reason ``add_predicate`` was extracted for the ontology loop).

**Why the graph too, not just an event.** An event answers "what is on
2027-07-18". It cannot answer "whose birthday is coming up?", "how old is
Aurelijus?", or "what do I know about this person" — those need the fact
attached to the PERSON. Writing only the event is how the agent ends up
confabulating about people it has records for (Rule 25 axis E).
"""

from __future__ import annotations

import logging
from datetime import date, datetime, time, timedelta

from agntspace.integrations.calendar_freebusy import (
    Interval,
    compute_free_slots,
    parse_hour_ranges,
    working_windows,
)

log = logging.getLogger(__name__)

# date.weekday() index → the key used in scheduling.yaml.
_WEEKDAY_KEYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")  # arch:deterministic — ISO weekday names

# Predicate written for each kind of personal date. These are ontology terms,
# not tunable strategy — they must match the predicate vocabulary in
# defaults/skills/core/knowledge-extraction/config/ontology.yaml.
_KIND_PREDICATES = {"birthday": "has_birthday", "anniversary": "has_anniversary"}  # arch:deterministic — ontology predicate names

# Fallback reminder policy, used ONLY when the skill YAML is unreadable. Kept
# deliberately minimal: the real values live in
# defaults/skills/core/calendar-policy/config/reminders.yaml (Rule 12).
_FALLBACK_REMINDERS = {"birthday": [10080, 0], "anniversary": [10080, 0], "default": []}  # arch:deterministic — degraded-mode floor, not the policy

# Same contract for scheduling: the real policy is scheduling.yaml. This exists
# only so a free-slot search still answers something sane on an install whose
# skill config is missing, and the degraded state is logged.
# arch:deterministic — degraded-mode floor, not the policy
_FALLBACK_SCHEDULING = {
    "working_hours": {d: ["09:00-17:00"] for d in ("mon", "tue", "wed", "thu", "fri")},
    "default_duration_minutes": 60,
    "buffer_minutes": 10,
    "granularity_minutes": 15,
    "candidates_per_gap": 3,
    "min_lead_minutes": 60,
    "max_horizon_days": 30,
    "max_slots": 20,
    "non_blocking_categories": ["birthday", "anniversary"],
    "all_day_blocks_day": False,
    "assumed_duration_minutes": 30,
    "last_met_lookback_days": 365,
    "last_met_lookahead_days": 90,
}

# Degraded-mode floor for ICS import. The real policy (including the Windows
# timezone alias map) is calendar-policy/config/ics.yaml.
# arch:deterministic — degraded-mode floor, not the policy
_FALLBACK_ICS = {"max_events": 5000, "tzid_aliases": {}, "source_label": "agent"}

# How many raw occurrences a single free/busy or last-met scan may pull. A
# structural work bound, not a content decision — the horizon caps that matter
# to the user are in scheduling.yaml.
_SCAN_LIMIT = 500  # arch:deterministic — query work bound


class CalendarService:
    """Domain operations over the calendar store + knowledge graph."""

    def __init__(
        self,
        store,
        *,
        graph=None,
        activity_logger=None,
        skill_loader=None,
        now_fn=None,
        tz_fn=None,
    ) -> None:
        self._store = store
        self._graph = graph
        self._activity = activity_logger
        self._skills = skill_loader
        # Injectable clock, mirroring CalendarStore's own now_fn/tz_fn contract.
        # Scheduling answers are entirely a function of "now", so a test that
        # cannot pin the clock can only assert vague properties — and a
        # free/busy bug is precisely the kind that hides behind "roughly right".
        self._now_fn = now_fn
        self._tz_fn = tz_fn

    def _tz(self):
        if self._tz_fn is not None:
            return self._tz_fn()
        from agntspace.infra.timezone import get_tz

        return get_tz()

    def _now(self) -> datetime:
        if self._now_fn is not None:
            return self._now_fn().astimezone(self._tz())
        from agntspace.infra.timezone import now_local

        return now_local()

    # ── policy ──

    def reminder_policy(self) -> dict:
        """Reminder config from the calendar-policy skill (Rule 12).

        Fails open to a minimal floor — a missing YAML must not stop an event
        being created, but the degraded state is logged rather than silently
        pretended away.
        """
        if self._skills is None:
            return {"defaults_by_category": _FALLBACK_REMINDERS}
        try:
            cfg = self._skills.load_skill_config_file("calendar-policy", "reminders.yaml")
            if isinstance(cfg, dict) and cfg.get("defaults_by_category"):
                return cfg
        except Exception:  # noqa: BLE001 — config read must never break a write
            log.debug("calendar-policy reminders.yaml unreadable", exc_info=True)
        log.info("calendar: falling back to built-in reminder defaults (skill config unavailable)")
        return {"defaults_by_category": _FALLBACK_REMINDERS}

    def categories(self) -> list[dict]:
        """The event-category vocabulary from the calendar-policy skill."""
        if self._skills is None:
            return []
        try:
            cfg = self._skills.load_skill_config_file("calendar-policy", "categories.yaml")
            if isinstance(cfg, dict):
                cats = cfg.get("categories")
                if isinstance(cats, list):
                    return [c for c in cats if isinstance(c, dict) and c.get("key")]
        except Exception:  # noqa: BLE001
            log.debug("calendar-policy categories.yaml unreadable", exc_info=True)
        return []

    def scheduling_policy(self) -> dict:
        """Free/busy + scheduling config from the calendar-policy skill (Rule 12).

        Fails open to :data:`_FALLBACK_SCHEDULING`. A missing YAML degrades the
        *quality* of the suggestions (weekday 09–17, no lunch break) rather than
        removing the feature — and says so in the log, because a silently
        different working week is worse than an absent one.
        """
        if self._skills is not None:
            try:
                cfg = self._skills.load_skill_config_file("calendar-policy", "scheduling.yaml")
                if isinstance(cfg, dict) and cfg.get("working_hours"):
                    return cfg
            except Exception:  # noqa: BLE001 — config read must never break a search
                log.debug("calendar-policy scheduling.yaml unreadable", exc_info=True)
        log.info("calendar: falling back to built-in scheduling defaults (skill config unavailable)")
        return dict(_FALLBACK_SCHEDULING)

    def _working_hours(self, policy: dict) -> dict[int, list]:
        """``{0: [(09:00, 17:00)], …}`` keyed by ``date.weekday()``."""
        raw = policy.get("working_hours")
        if not isinstance(raw, dict):
            raw = _FALLBACK_SCHEDULING["working_hours"]
        out: dict[int, list] = {}
        for index, key in enumerate(_WEEKDAY_KEYS):
            parsed = parse_hour_ranges(raw.get(key))
            if parsed:
                out[index] = parsed
        return out

    def default_reminders_for(self, category: str) -> list[int]:
        """Default lead times (minutes before) for an event category."""
        policy = self.reminder_policy().get("defaults_by_category") or {}
        raw = policy.get((category or "").strip().lower())
        if raw is None:
            raw = policy.get("default") or []
        out: list[int] = []
        for value in raw if isinstance(raw, list) else []:
            try:
                out.append(int(value))
            except (TypeError, ValueError):
                continue
        return out

    # ── scheduling (P5) ──

    async def find_free_slots(
        self,
        *,
        start: str = "",
        days: int = 7,
        duration_minutes: int = 0,
        limit: int = 0,
        with_person: str = "",
    ) -> dict:
        """Candidate times a meeting of ``duration_minutes`` could take.

        The single aggregation behind the ``find_free_slots`` agent tool, the
        ``/api/calendar/free-slots`` route and the ``calendar-free`` CLI command,
        so all three can never disagree about the user's availability (Rule 25
        shared-path corollary).

        ``with_person`` does not filter the search — we do not have anyone
        else's calendar and must not pretend to (Rule 16). It attaches the real
        thing we DO know: when the user last met them and whether something is
        already booked. Saying "you last met Anna in March" is knowledge;
        claiming Anna is free on Thursday would be invention.

        Returns the Rule-20 shape ``{items, total, has_more, …}`` where ``total``
        counts every slot found, not the page.
        """
        policy = self.scheduling_policy()
        tz = self._tz()
        now = self._now()

        duration = _positive(duration_minutes) or _positive(policy.get("default_duration_minutes")) or 60
        horizon_cap = _positive(policy.get("max_horizon_days")) or 30
        days = max(1, min(_positive(days) or 7, horizon_cap))
        page = max(1, min(_positive(limit) or _positive(policy.get("max_slots")) or 20, 200))

        try:
            first_day = date.fromisoformat((start or "").strip()[:10]) if start else now.date()
        except ValueError as exc:
            raise ValueError("start must be an ISO date (YYYY-MM-DD)") from exc
        last_day = first_day + timedelta(days=days)

        window = await self._store.list_occurrences(
            start=first_day.isoformat(), end=last_day.isoformat(), limit=_SCAN_LIMIT,
        )
        occurrences = window.get("events") or []
        busy = _busy_intervals(occurrences, policy=policy, tz=tz)

        windows = working_windows(
            window_start=datetime.combine(first_day, time(0, 0), tzinfo=tz),
            window_end=datetime.combine(last_day, time(0, 0), tzinfo=tz),
            hours_by_weekday=self._working_hours(policy),
            tz=tz,
        )
        slots = compute_free_slots(
            busy=busy,
            windows=windows,
            duration_minutes=duration,
            tz=tz,
            buffer_minutes=_non_negative(policy.get("buffer_minutes")),
            granularity_minutes=_positive(policy.get("granularity_minutes")) or 15,
            candidates_per_gap=_positive(policy.get("candidates_per_gap")) or 3,
            earliest_start=now + timedelta(minutes=_non_negative(policy.get("min_lead_minutes"))),
        )

        out: dict = {
            "items": [_render_slot(s, tz) for s in slots[:page]],
            # A true count of everything found, then the page — never len() of
            # the slice (Rule 20: the shape is necessary, the value is the test).
            "total": len(slots),
            "has_more": len(slots) > page,
            "window": {"start": first_day.isoformat(), "days": days},
            "duration_minutes": duration,
            "busy_events_considered": len(busy),
        }
        if not slots:
            # An honest "why nothing" beats an empty list the user has to guess
            # at — the overwhelmingly common cause is a window with no working
            # hours in it (a weekend), not a genuinely full calendar.
            out["reason"] = "no_working_hours" if not windows else "fully_booked"
        if with_person:
            out["with_person"] = await self.last_met(with_person)
        return out

    async def last_met(self, person: str, *, lookback_days: int = 0) -> dict:
        """When the user last saw ``person``, and what is next on the books.

        Deliberately transparent about HOW each meeting was matched
        (``match`` is one of ``link`` / ``attendee`` / ``summary``), because a
        summary-text match is a good guess and a linked event is a fact — and a
        prep brief that presents the two identically is the shape Rule 16 warns
        about.

        Returns ``last_met: None`` when there is no record. That is a real
        answer; inventing a plausible "a few months ago" is not.
        """
        person = (person or "").strip()
        if not person:
            raise ValueError("person is required")

        policy = self.scheduling_policy()
        tz = self._tz()
        now = self._now()
        back = _positive(lookback_days) or _positive(policy.get("last_met_lookback_days")) or 365
        ahead = _positive(policy.get("last_met_lookahead_days")) or 90

        slug = ""
        if self._graph is not None:
            try:
                slug = self._graph.registry.resolve(person) or ""
            except Exception:  # noqa: BLE001 — an unresolvable name is not an error
                slug = ""

        linked: set[str] = set()
        for target in {slug, person} - {""}:
            try:
                linked.update(await self._store.events_for_target(kind="entity", target=target))
            except Exception:  # noqa: BLE001 — link lookup is one signal of three
                log.debug("calendar: event-link lookup failed for %s", target, exc_info=True)

        window = await self._store.list_occurrences(
            start=(now.date() - timedelta(days=back)).isoformat(),
            end=(now.date() + timedelta(days=ahead)).isoformat(),
            limit=_SCAN_LIMIT,
        )

        past: list[dict] = []
        future: list[dict] = []
        for occurrence in window.get("events") or []:
            # A birthday is a date about a person, not a meeting with them.
            if (occurrence.get("category") or "") in _KIND_PREDICATES:
                continue
            match = _match_person(occurrence, person=person, linked=linked)
            if not match:
                continue
            instant = _occurrence_start(occurrence, tz)
            if instant is None:
                continue
            entry = {
                "summary": occurrence.get("summary") or "",
                "start": occurrence.get("start") or "",
                "event_id": occurrence.get("event_id") or "",
                "location": occurrence.get("location") or "",
                "match": match,
            }
            (past if instant < now else future).append({**entry, "_at": instant})

        past.sort(key=lambda e: e["_at"], reverse=True)
        future.sort(key=lambda e: e["_at"])
        newest = past[0] if past else None
        soonest = future[0] if future else None
        return {
            "person": person,
            "entity": slug,
            "last_met": _strip_sort_key(newest),
            "days_since": (now - newest["_at"]).days if newest else None,
            "next_meeting": _strip_sort_key(soonest),
            "meetings_found": len(past) + len(future),
            "lookback_days": back,
        }

    # ── ICS import (P4) ──

    def ics_policy(self) -> dict:
        """ICS-import config from the calendar-policy skill (Rule 12)."""
        if self._skills is not None:
            try:
                cfg = self._skills.load_skill_config_file("calendar-policy", "ics.yaml")
                if isinstance(cfg, dict) and cfg:
                    return cfg
            except Exception:  # noqa: BLE001 — config read must never break an import
                log.debug("calendar-policy ics.yaml unreadable", exc_info=True)
        return dict(_FALLBACK_ICS)

    async def import_ics(
        self, text: str, *, calendar_label: str = "", source: str = "",
    ) -> dict:
        """Import a VCALENDAR document into the calendar store.

        Returns honest counts plus the parser's skip list: an import that
        silently drops half a file is indistinguishable from a file that only
        had half as many events (Rule 20), so ``skipped`` always travels with
        the totals and every entry says why.

        Idempotent: event ids are derived from ``(calendar, UID)``, so
        re-importing the same file updates in place instead of duplicating —
        the single property that makes re-import safe to offer at all.
        """
        from agntspace.integrations.calendar_ics import parse_calendar

        policy = self.ics_policy()
        aliases = policy.get("tzid_aliases")
        parsed = parse_calendar(
            text or "",
            tz_aliases=aliases if isinstance(aliases, dict) else None,
            max_events=_positive(policy.get("max_events")) or 5000,
        )

        calendar_id = (calendar_label or parsed.get("calendar_name") or "imported").strip()[:120]
        # A one-shot file import writes locally-owned rows (policy default
        # `agent`). A SUBSCRIBED FEED passes source="ics" explicitly, because
        # its rows are a mirror the next refresh will overwrite — the store
        # then refuses local edits on them, which is correct there and wrong
        # for a file (see tasks/decisions.md).
        source = (source or str(policy.get("source_label") or "agent")).strip() or "agent"

        created = 0
        updated = 0
        failed = 0
        for event in parsed["events"]:
            event_id = _ics_event_id(calendar_id, str(event.get("uid") or ""))
            payload = {**event, "event_id": event_id}
            try:
                existed = await self._store.get_event(event_id) is not None
                written = await self._store.upsert_event(
                    payload, calendar_id=calendar_id, source=source,
                )
            except Exception:  # noqa: BLE001 — one bad row must not lose the rest
                log.debug("calendar: ICS row failed to store", exc_info=True)
                failed += 1
                continue
            if not written:
                # upsert_event refuses rows missing an id/summary/start. The
                # parser should have caught those, so this is a real anomaly
                # rather than an expected skip — counted, never swallowed.
                failed += 1
                continue
            if existed:
                updated += 1
            else:
                created += 1

        result = {
            "created": created,
            "updated": updated,
            "imported": created + updated,
            "skipped": parsed["skipped"],
            "skipped_count": len(parsed["skipped"]),
            "failed": failed,
            "events_in_file": len(parsed["events"]) + len(parsed["skipped"]),
            "truncated": parsed["truncated"],
            "calendar": calendar_id,
        }
        if self._activity is not None:
            try:
                self._activity.log(
                    category="knowledge",
                    action="calendar_ics_imported",
                    summary=(
                        f"Imported {result['imported']} event(s) from ICS "
                        f"into '{calendar_id}'"
                        + (f" ({result['skipped_count']} skipped)" if parsed["skipped"] else "")
                    ),
                    importance="medium",
                    details=result,
                )
            except Exception:  # noqa: BLE001 — activity logging is never load-bearing
                log.debug("calendar: ICS import activity log failed", exc_info=True)
        return result

    # ── personal dates ──

    async def record_person_date(
        self,
        *,
        person: str,
        date_iso: str,
        kind: str = "birthday",
        note: str = "",
        authority: str = "explicit",
        source: str = "agent",
    ) -> dict:
        """Record a birthday/anniversary as a graph fact AND a yearly event.

        Idempotent per (person, kind): calling it again with a new date updates
        the existing event instead of stacking duplicates, which matters because
        a user re-stating a birthday is a correction, not a second birthday.

        Returns a summary dict. Raises ``ValueError`` on unusable input.
        """
        person = (person or "").strip()
        if not person:
            raise ValueError("person is required")
        kind = (kind or "birthday").strip().lower()
        if kind not in _KIND_PREDICATES:
            raise ValueError(f"kind must be one of {sorted(_KIND_PREDICATES)}")
        date_iso = (date_iso or "").strip()[:10]
        try:
            parsed = date.fromisoformat(date_iso)
        except (TypeError, ValueError) as exc:
            raise ValueError("date must be an ISO date (YYYY-MM-DD)") from exc

        # 1. The fact about the PERSON. Without this the agent has an event but
        #    no idea whose it is — it cannot answer "whose birthday is next?".
        entity_slug = ""
        if self._graph is not None:
            try:
                entity_slug = self._graph.add_entity(
                    person, entity_type="person", authority=authority,
                )
                self._graph.add_triple(
                    person,
                    _KIND_PREDICATES[kind],
                    date_iso,
                    authority=authority,
                    subject_type="person",
                    # "literal", not an entity type: a date must not become a
                    # node, or every person born on July 18 gets wired to one
                    # shared "2026-07-18" entity (the status_is/deadline_is
                    # convention in kb/system_bridge.py).
                    object_type="literal",
                    confidence=1.0 if authority == "explicit" else 0.8,
                    epistemic_status="verified" if authority == "explicit" else "believed",
                    # A birthday does not decay — it is true until the user says
                    # otherwise, which is exactly what `when:superseded` means.
                    decay_condition="when:superseded",
                    source_file="calendar",
                )
                save = getattr(self._graph, "save", None)
                if callable(save):
                    # No trust_reason kwarg: `save()` already stamps
                    # trust_reason="graph_persist" on its own vault writes —
                    # persistence is bookkeeping for a change the caller
                    # already decided on, and the contract gate belongs at the
                    # decision site. Passing it here raised TypeError, which
                    # this except swallowed into a warning; caught by reading
                    # the live log after the first real birthday was recorded.
                    result = save()
                    if hasattr(result, "__await__"):
                        await result
            except Exception:  # noqa: BLE001 — the calendar half must still land
                log.warning("calendar: graph write failed for %s", person, exc_info=True)

        # 2. The yearly event. Recurrence is what makes "and going forward"
        #    real; without an rrule this surfaces once and never again.
        summary = f"{person}'s {kind}"
        existing_id = await self._find_person_event(entity_slug or person, kind)
        reminders = [
            {"offset_minutes": -abs(m)} for m in self.default_reminders_for(kind)
        ]
        if existing_id:
            row = await self._store.update_event(
                existing_id, {"start": date_iso, "summary": summary, "category": kind},
            )
            created = False
        else:
            row = await self._store.create_agent_event(
                summary=summary,
                start=date_iso,
                description=note or "",
                rrule="FREQ=YEARLY",
                category=kind,
                source=source,
                links=[{"kind": "entity", "target": entity_slug or person}],
                reminders=reminders,
            )
            created = True

        if self._activity is not None:
            try:
                self._activity.log(
                    category="knowledge",
                    action="person_date_recorded",
                    summary=(
                        f"{'Recorded' if created else 'Updated'} {person}'s {kind} "
                        f"({date_iso}) — yearly event + graph fact"
                    ),
                    importance="medium",
                    details={
                        "person": person,
                        "entity": entity_slug,
                        "kind": kind,
                        "date": date_iso,
                        "event_id": row.get("event_id", ""),
                        "created": created,
                    },
                )
            except Exception:  # noqa: BLE001 — activity logging is never load-bearing
                log.debug("calendar: person-date activity log failed", exc_info=True)

        return {
            "recorded": True,
            "created": created,
            "person": person,
            "entity": entity_slug,
            "kind": kind,
            "date": date_iso,
            "event_id": row.get("event_id", ""),
            "recurs": "yearly",
            "reminders_set": len(reminders) if created else 0,
            "next_occurrence": _next_occurrence(parsed),
        }

    async def _find_person_event(self, target: str, kind: str) -> str:
        """Existing yearly event for this person+kind, if any."""
        if not target:
            return ""
        try:
            candidates = await self._store.events_for_target(kind="entity", target=target)
        except Exception:  # noqa: BLE001
            return ""
        for event_id in candidates:
            row = await self._store.get_event(event_id)
            if row and (row.get("category") or "") == kind and row.get("status") != "cancelled":
                return event_id
        return ""

    async def upcoming_person_dates(self, *, days: int = 30) -> dict:
        """Birthdays/anniversaries in the next ``days`` days.

        The aggregation behind both the agent's prompt block and the UI, so the
        two can never quote different numbers (Rule 25 shared-path).
        """
        from datetime import timedelta

        from agntspace.infra.timezone import now_local

        today = now_local().date()
        window = await self._store.list_occurrences(
            start=today.isoformat(),
            end=(today + timedelta(days=max(1, int(days)))).isoformat(),
            limit=200,
        )
        items = [
            {
                "summary": ev.get("summary") or "",
                "date": ev.get("start") or "",
                "category": ev.get("category") or "",
                "event_id": ev.get("event_id") or "",
            }
            for ev in window["events"]
            if (ev.get("category") or "") in _KIND_PREDICATES
        ]
        return {"items": items, "total": len(items), "has_more": False}


def _ics_event_id(calendar_id: str, uid: str) -> str:
    """A stable store id for an imported ICS event.

    Hashed over ``(calendar, UID)`` for three reasons: UIDs are arbitrary text
    that may exceed any sane column width or contain anything at all; two
    different feeds are entitled to reuse the same UID and must not collide on
    a primary key; and the SAME file re-imported must produce the SAME ids, or
    every re-import duplicates the whole calendar.
    """
    import hashlib

    digest = hashlib.sha1(f"{calendar_id}|{uid}".encode()).hexdigest()  # noqa: S324 — dedup key, not a security digest
    return f"ics-{digest[:16]}"


def _positive(value: object) -> int:
    """``int(value)`` when it is a usable positive number, else 0.

    Every caller treats 0 as "not specified, use the policy default", so a
    junk YAML value degrades to the default instead of raising.
    """
    try:
        parsed = int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 0
    return parsed if parsed > 0 else 0


def _non_negative(value: object) -> int:
    """``int(value)`` clamped at 0 — for buffers/leads where 0 is meaningful."""
    try:
        return max(0, int(value))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 0


def _parse_instant(raw: str) -> datetime | None:
    """Parse a stored UTC sort key into an aware datetime."""
    raw = (raw or "").strip()
    if not raw:
        return None
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError:
        return None
    from datetime import UTC

    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=UTC)


def _occurrence_start(occurrence: dict, tz) -> datetime | None:
    """The local instant an occurrence begins (all-day → local midnight)."""
    instant = _parse_instant(str(occurrence.get("sort_start") or ""))
    if instant is not None:
        return instant.astimezone(tz)
    raw = str(occurrence.get("start") or "")[:10]
    try:
        return datetime.combine(date.fromisoformat(raw), time(0, 0), tzinfo=tz)
    except ValueError:
        return None


def _busy_intervals(occurrences: list, *, policy: dict, tz) -> list[Interval]:
    """Turn stored occurrences into the busy blocks a free search must avoid.

    Three policy decisions are honoured here and NONE of them are hardcoded:
    which categories don't make you busy, whether an all-day entry consumes its
    day, and how long an event with no end time is assumed to last.
    """
    non_blocking = {
        str(c).strip().lower()
        for c in (policy.get("non_blocking_categories") or [])
        if str(c).strip()
    }
    all_day_blocks = bool(policy.get("all_day_blocks_day"))
    assumed = _positive(policy.get("assumed_duration_minutes")) or 30

    busy: list[Interval] = []
    for occurrence in occurrences:
        if (occurrence.get("status") or "") == "cancelled":
            continue
        if (occurrence.get("category") or "").strip().lower() in non_blocking:
            continue
        begins = _occurrence_start(occurrence, tz)
        if begins is None:
            continue
        if occurrence.get("all_day"):
            if not all_day_blocks:
                continue
            # Local midnight to local midnight — built on the date so it stays
            # a whole day across a DST change.
            local_day = begins.astimezone(tz).date()
            busy.append(
                Interval(
                    datetime.combine(local_day, time(0, 0), tzinfo=tz),
                    datetime.combine(local_day + timedelta(days=1), time(0, 0), tzinfo=tz),
                )
            )
            continue
        ends = _parse_instant(str(occurrence.get("sort_end") or ""))
        finish = ends.astimezone(tz) if ends else begins + timedelta(minutes=assumed)
        if finish <= begins:
            finish = begins + timedelta(minutes=assumed)
        busy.append(Interval(begins, finish))
    return busy


def _render_slot(slot: Interval, tz) -> dict:
    """A free slot in the shapes the UI, the CLI and the agent each need."""
    local_start = slot.start.astimezone(tz)
    local_end = slot.end.astimezone(tz)
    return {
        "start": local_start.isoformat(),
        "end": local_end.isoformat(),
        "date": local_start.date().isoformat(),
        "weekday": local_start.strftime("%a"),
        "start_time": local_start.strftime("%H:%M"),
        "end_time": local_end.strftime("%H:%M"),
        "duration_minutes": slot.minutes,
    }


def _match_person(occurrence: dict, *, person: str, linked: set[str]) -> str:
    """How (or whether) an occurrence involves ``person``.

    Returns ``"link"`` (an explicit event↔entity link — a fact), ``"attendee"``
    (their name or address is on the invitation — also a fact), ``"summary"``
    (their name appears in the title — a good guess), or ``""``.

    The summary path requires a name of at least three characters so initials
    and two-letter nicknames can't match half the calendar.
    """
    ids = {str(occurrence.get("event_id") or ""), str(occurrence.get("master_event_id") or "")}
    if ids & linked:
        return "link"

    needle = person.strip().lower()
    for attendee in occurrence.get("attendees") or []:
        if not isinstance(attendee, dict):
            continue
        name = str(attendee.get("name") or "").strip().lower()
        email = str(attendee.get("email") or "").strip().lower()
        if needle and (needle == name or needle in name.split() or needle == email.split("@")[0]):
            return "attendee"

    if len(needle) >= 3 and needle in str(occurrence.get("summary") or "").lower():
        return "summary"
    return ""


def _strip_sort_key(entry: dict | None) -> dict | None:
    """Drop the internal ``_at`` datetime before the dict crosses a boundary."""
    if not entry:
        return None
    return {k: v for k, v in entry.items() if k != "_at"}


def _next_occurrence(anchor: date) -> str:
    """The next yearly recurrence of ``anchor`` on or after today.

    Feb 29 anchors resolve to Mar 1 in non-leap years rather than raising —
    the alternative (skipping three years out of four) is worse for a reminder.
    """
    from agntspace.infra.timezone import now_local

    today = now_local().date()
    for year in (today.year, today.year + 1):
        try:
            candidate = anchor.replace(year=year)
        except ValueError:
            candidate = date(year, 3, 1)
        if candidate >= today:
            return candidate.isoformat()
    return anchor.isoformat()
