"""Reminder dispatcher — the loop that makes a stored reminder actually arrive.

Calendar v2 P2 (2026-07-27). P1 shipped reminders as *records*: a table, CRUD,
UI chips, per-category lead times in YAML. Nothing fired them. This is the
half that turns a row into a message on the user's phone.

**Why a dedicated loop and not a cron job.** The cron scheduler's tick is
sequential with a 3600 s per-handler timeout, so one slow job delays every
other due job — acceptable for a nightly sync, not for "tell me 15 minutes
before the meeting". This follows ``automation/scheduler.py`` instead: a small
asyncio loop with its own cadence, owned by the scheduler process.

**Catch-up, and its limit.** A laptop that was asleep at 08:45 must still get
the 09:00 meeting reminder when it wakes at 08:55. So on each pass the
dispatcher fires anything whose due moment has passed but is still inside
``catch_up_grace_minutes``. Beyond that window a reminder is marked
``expired`` with an activity event — **never silently dropped, and never
delivered a day late as though it were fresh**. A reminder that arrives long
after the thing it was about is worse than one that doesn't arrive: it teaches
the user the alerts can't be trusted.

**Quiet hours are the delivery layer's job**, not this module's. A reminder
due inside quiet hours comes back ``deferred``, stays ``pending``, and is
retried on the next pass — which is why the grace window is measured against
the DUE time, not the attempt time.

Occurrence-aware by construction: a reminder attached to a recurring event has
no single due moment, so due times are computed by expanding the event through
the same ``list_occurrences`` every other surface reads (Rule 25).
"""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime, timedelta
from typing import Any

log = logging.getLogger(__name__)

# Structural bounds, not strategy.
# arch:deterministic — how far ahead occurrences are expanded per pass. Only
# needs to cover the largest lead time (a week) plus slack.
_LOOKAHEAD_DAYS = 21
# arch:deterministic — work bound per pass; a personal calendar never
# approaches this, and it stops a pathological vault from stalling the loop.
_MAX_REMINDERS_PER_PASS = 200


class ReminderDispatcher:
    """Fires due calendar reminders through the shared delivery path."""

    def __init__(
        self,
        store: Any,
        *,
        channels: Any = None,
        activity: Any = None,
        skill_loader: Any = None,
        decisions: Any = None,
        now_fn: Any = None,
    ) -> None:
        self._store = store
        self._channels = channels
        self._activity = activity
        self._skills = skill_loader
        self._decisions = decisions
        self._now = now_fn or (lambda: datetime.now(UTC))
        self._task: asyncio.Task | None = None
        self._stopping = False

    # ── config (Rule 12: policy lives in YAML) ──

    def _policy(self) -> dict:
        if self._skills is None:
            return {}
        try:
            cfg = self._skills.load_skill_config_file("calendar-policy", "reminders.yaml")
            return cfg if isinstance(cfg, dict) else {}
        except Exception:  # noqa: BLE001 — config read must never stop the loop
            log.debug("calendar-policy reminders.yaml unreadable", exc_info=True)
            return {}

    @property
    def poll_interval_seconds(self) -> float:
        try:
            return float(self._policy().get("poll_interval_seconds") or 60)
        except (TypeError, ValueError):
            return 60.0

    @property
    def catch_up_grace_minutes(self) -> int:
        try:
            return int(self._policy().get("catch_up_grace_minutes") or 180)
        except (TypeError, ValueError):
            return 180

    @property
    def all_day_fire_hour(self) -> int:
        """Hour (local) at which all-day reminders fire.

        Midnight is technically correct and practically useless — nobody wants
        a birthday reminder at 00:00.
        """
        try:
            hour = int(self._policy().get("all_day_fire_hour", 9))
        except (TypeError, ValueError):
            return 9
        return hour if 0 <= hour <= 23 else 9

    # ── lifecycle ──

    def start(self) -> None:
        """Arm the loop. Idempotent; safe to call when already running."""
        if self._task is not None and not self._task.done():
            return
        self._stopping = False
        try:
            self._task = asyncio.create_task(self._loop(), name="calendar-reminder-dispatcher")
            log.info(
                "Reminder dispatcher armed (poll %.0fs, catch-up grace %dm)",
                self.poll_interval_seconds, self.catch_up_grace_minutes,
            )
        except RuntimeError:
            # No running loop (sync caller in tests) — nothing to arm.
            log.debug("reminder dispatcher: no running loop; not armed")

    async def stop(self) -> None:
        self._stopping = True
        task = self._task
        if task is not None and not task.done():
            task.cancel()
            try:
                await task
            except (asyncio.CancelledError, Exception):  # noqa: BLE001
                pass
        self._task = None

    async def _loop(self) -> None:
        while not self._stopping:
            try:
                await self.run_once()
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001 — a bad pass must not kill the loop
                log.exception("reminder dispatcher pass failed")
            try:
                await asyncio.sleep(self.poll_interval_seconds)
            except asyncio.CancelledError:
                raise

    # ── the pass ──

    async def run_once(self) -> dict:
        """One dispatch pass. Never raises; returns a report dict."""
        report: dict[str, Any] = {
            "considered": 0, "fired": 0, "deferred": 0, "expired": 0, "queued": 0,
        }
        if self._store is None:
            return report

        now = self._now()
        grace = timedelta(minutes=self.catch_up_grace_minutes)

        try:
            pending = await self._store.list_reminders(status="pending")
        except Exception:  # noqa: BLE001
            log.debug("reminder dispatcher: could not list reminders", exc_info=True)
            return report
        items = (pending.get("items") or [])[:_MAX_REMINDERS_PER_PASS]
        if not items:
            return report

        due_map = await self._due_times(items, now)
        quiet_cfg = self._load_quiet_hours()

        for reminder in items:
            report["considered"] += 1
            due = due_map.get(reminder.get("reminder_id") or "")
            if due is None:
                continue
            if due > now:
                continue  # not yet
            if now - due > grace:
                # Too old to be useful. Marked, counted, and announced —
                # a reminder that vanishes without a trace is indistinguishable
                # from one that was never set.
                await self._expire(reminder, due)
                report["expired"] += 1
                continue
            outcome = await self._fire(reminder, due, quiet_cfg, now)
            report[outcome] = report.get(outcome, 0) + 1

        return report

    def _load_quiet_hours(self) -> dict:
        from agntspace.activity.delivery import load_quiet_hours

        return load_quiet_hours(self._skills)

    async def _due_times(self, reminders: list[dict], now: datetime) -> dict[str, datetime]:
        """Resolve each pending reminder to its next due instant.

        Absolute (``at_utc``) reminders are their own due time. Offset
        reminders hang off an OCCURRENCE, so the events are expanded through
        the same window query every other surface uses — a yearly birthday has
        no single start, and hardcoding "the master's start" would fire it once
        in 2026 and never again.
        """
        out: dict[str, datetime] = {}
        offset_reminders = [r for r in reminders if r.get("at_utc") in (None, "")]
        for r in reminders:
            at_utc = (r.get("at_utc") or "").strip()
            if at_utc:
                parsed = _parse_instant(at_utc)
                if parsed is not None:
                    out[r["reminder_id"]] = parsed
        if not offset_reminders:
            return out

        # One window query covers every offset reminder in the pass.
        try:
            from agntspace.infra.timezone import get_tz

            local_now = now.astimezone(get_tz())
            start = (local_now.date() - timedelta(days=1)).isoformat()
            end = (local_now.date() + timedelta(days=_LOOKAHEAD_DAYS)).isoformat()
            window = await self._store.list_occurrences(start=start, end=end, limit=500)
        except Exception:  # noqa: BLE001
            log.debug("reminder dispatcher: occurrence expansion failed", exc_info=True)
            return out

        by_event: dict[str, list[dict]] = {}
        for ev in window.get("events") or []:
            by_event.setdefault(ev.get("event_id") or "", []).append(ev)

        for r in offset_reminders:
            event_id = r.get("event_id") or ""
            occurrences = by_event.get(event_id) or []
            if not occurrences:
                continue
            key = (r.get("occurrence_key") or "").strip()
            if key:
                occurrences = [o for o in occurrences if (o.get("occurrence_key") or "") == key]
                if not occurrences:
                    continue
            try:
                offset = int(r.get("offset_minutes") or 0)
            except (TypeError, ValueError):
                offset = 0
            # The soonest occurrence whose reminder moment hasn't passed the
            # grace window yet; falls back to the earliest so a just-missed one
            # still gets the expiry treatment rather than being ignored.
            candidates: list[datetime] = []
            for occ in occurrences:
                anchor = self._occurrence_instant(occ)
                if anchor is None:
                    continue
                candidates.append(anchor + timedelta(minutes=offset))
            if not candidates:
                continue
            future = [c for c in candidates if c >= now]
            out[r["reminder_id"]] = min(future) if future else max(candidates)
        return out

    def _occurrence_instant(self, occurrence: dict) -> datetime | None:
        """The UTC instant an occurrence 'starts' for reminder purposes.

        All-day events anchor at ``all_day_fire_hour`` LOCAL rather than at
        midnight — the whole point of the setting.
        """
        if occurrence.get("all_day"):
            raw_date = (occurrence.get("start") or "")[:10]
            if not raw_date:
                return None
            try:
                from agntspace.infra.timezone import get_tz

                day = datetime.fromisoformat(raw_date).date()
                return datetime.combine(
                    day, datetime.min.time(), tzinfo=get_tz(),
                ).replace(hour=self.all_day_fire_hour).astimezone(UTC)
            except (TypeError, ValueError):
                return None
        return _parse_instant(occurrence.get("sort_start") or occurrence.get("start") or "")

    async def _fire(
        self, reminder: dict, due: datetime, quiet_cfg: dict, now: datetime,
    ) -> str:
        """Deliver one reminder. Returns the report key to increment."""
        from agntspace.activity.delivery import deliver_to_user

        event = None
        try:
            event = await self._store.get_event(reminder.get("event_id") or "")
        except Exception:  # noqa: BLE001
            log.debug("reminder dispatcher: event lookup failed", exc_info=True)
        summary = (event or {}).get("summary") or "your calendar event"
        category = (event or {}).get("category") or ""

        # An imminent timed reminder is allowed to pierce quiet hours (the
        # YAML decides which purposes may); a week-ahead birthday nudge is not.
        minutes_out = (self._event_start_delta(event, due) or timedelta(0)).total_seconds() / 60
        purpose = (
            "reminder-imminent"
            if 0 <= minutes_out <= float(self._policy().get("imminent_window_minutes", 30) or 30)
            else f"reminder-{category or 'event'}"
        )

        message = _render(summary, event, minutes_out)
        delivery = await deliver_to_user(
            self._channels, message,
            purpose=purpose,
            activity=self._activity,
            quiet_hours=quiet_cfg,
            channel_hint=str(reminder.get("channel_hint") or ""),
        )
        status = delivery.get("status")

        if status == "deferred":
            # Stays pending; retried next pass. The grace window is measured
            # against DUE time, so a long quiet window can still expire it —
            # which is correct: 07:00 is not the time for last night's alert.
            return "deferred"

        if status == "sent":
            await self._set_status(reminder, "fired")
            self._log_event(
                "reminder_fired",
                f"Reminder delivered via {delivery.get('channel')}: {summary}",
                {
                    "reminder_id": reminder.get("reminder_id"),
                    "event_id": reminder.get("event_id"),
                    "channel": delivery.get("channel"),
                    "due": due.isoformat(),
                    "late_seconds": max(0, int((now - due).total_seconds())),
                },
                "medium",
            )
            return "fired"

        # queued — no channel took it. Mark fired anyway? NO: leaving it
        # pending means it retries when a channel connects, which is the
        # behaviour a user expects after plugging in Telegram.
        self._log_event(
            "reminder_undelivered",
            f"Reminder for '{summary}' could not be delivered (no channel)",
            {"reminder_id": reminder.get("reminder_id"), "due": due.isoformat()},
            "high",
        )
        return "queued"

    def _event_start_delta(self, event: dict | None, due: datetime) -> timedelta | None:
        """How long after ``due`` the event itself starts."""
        if not event:
            return None
        start = _parse_instant(event.get("sort_start") or "")
        if start is None:
            return None
        return start - due

    async def _expire(self, reminder: dict, due: datetime) -> None:
        await self._set_status(reminder, "expired")
        self._log_event(
            "reminder_expired",
            (
                f"Reminder missed its window (due {due.isoformat()}) and was not "
                "delivered — the app was not running when it came due."
            ),
            {"reminder_id": reminder.get("reminder_id"), "event_id": reminder.get("event_id"),
             "due": due.isoformat()},
            "medium",
        )

    async def _set_status(self, reminder: dict, status: str) -> None:
        try:
            await self._store.set_reminder_status(reminder.get("reminder_id") or "", status)
        except Exception:  # noqa: BLE001
            log.warning("reminder dispatcher: could not set status=%s", status, exc_info=True)

    def _log_event(self, action: str, summary: str, details: dict, importance: str) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(
                category="user", action=action, summary=summary,
                details=details, importance=importance,
            )
        except Exception:  # noqa: BLE001
            log.debug("reminder dispatcher activity log failed", exc_info=True)


def _parse_instant(value: str) -> datetime | None:
    """Parse an ISO instant, normalising naive values to UTC."""
    raw = (value or "").strip()
    if not raw:
        return None
    try:
        parsed = datetime.fromisoformat(raw)
    except (TypeError, ValueError):
        return None
    return parsed.replace(tzinfo=UTC) if parsed.tzinfo is None else parsed


def _render(summary: str, event: dict | None, minutes_out: float) -> str:
    """The reminder text. A template, never an LLM call — a reminder must
    survive a provider outage (the same reasoning outreach uses)."""
    when = ""
    if minutes_out >= 1440:
        days = int(round(minutes_out / 1440))
        when = f" in {days} day{'s' if days != 1 else ''}"
    elif minutes_out >= 60:
        hours = int(round(minutes_out / 60))
        when = f" in {hours} hour{'s' if hours != 1 else ''}"
    elif minutes_out >= 1:
        when = f" in {int(minutes_out)} minutes"
    elif minutes_out > -1:
        when = " now"

    category = (event or {}).get("category") or ""
    if category in ("birthday", "anniversary"):
        # "X's birthday in 7 days" reads better than "Reminder: X's birthday".
        return f"🎂 {summary}{when}."
    location = (event or {}).get("location") or ""
    tail = f" — {location}" if location else ""
    return f"⏰ {summary}{when}.{tail}"
