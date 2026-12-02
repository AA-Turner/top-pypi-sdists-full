"""Subscribed ICS feeds — Calendar v2 **P4**, 2026-07-27.

A one-shot file import (``CalendarService.import_ics``) answers "put my old
calendar in". A *feed* answers "follow this calendar" — a team roster, a
fixtures list, a shared family calendar — by re-fetching a URL on a schedule.

**The mirror rule.** Feed rows are written with ``source="ics"``, which the
store treats as read-only. That is the opposite of a file import, and it is
correct here for the reason ``_READONLY_SOURCES`` exists at all: the next
refresh overwrites them, so a local edit would silently vanish. Deleting a feed
deletes its events by default for the same reason — an unrefreshed mirror is a
frozen copy that drifts from reality while still looking authoritative.

**Failure has to be visible.** A feed that has been 404ing for a week looks
exactly like a calendar with nothing in it. Every fetch writes ``last_status``
and ``last_error`` onto the feed row whether it succeeded or not, and the UI
reads them — the same reason the M365 importer reports ``needs_reconnect``
instead of letting a scope failure read as an empty calendar.

**SSRF is a real concern here**, because the URL is user-supplied and fetched
by the SERVER on a timer. Every fetch goes through
``url_safety.classify_url_resolved`` (DNS-resolving, so a hostname pointing at
a private address is caught, not just a literal private IP).
"""

from __future__ import annotations

import hashlib
import logging
from typing import Any

log = logging.getLogger(__name__)

# arch:deterministic — transport bounds on an untrusted remote fetch
_FETCH_TIMEOUT_SECONDS = 30.0
_MAX_FEED_BYTES = 20 * 1024 * 1024
# webcal:// is how calendar apps advertise a subscription; it is plain HTTPS
# underneath and every client rewrites it the same way.
_SCHEME_REWRITES = {"webcal://": "https://", "webcals://": "https://"}  # arch:deterministic — de-facto URI convention


def feed_id_for(url: str) -> str:
    """A stable id for a feed URL.

    Derived from the URL so re-adding the same feed is idempotent rather than
    creating a second copy of the same calendar.
    """
    return "feed-" + hashlib.sha1(url.strip().encode("utf-8")).hexdigest()[:16]  # noqa: S324 — dedup key, not a security digest


def normalize_feed_url(url: str) -> str:
    """Trim and rewrite ``webcal://`` to ``https://``."""
    cleaned = (url or "").strip()
    for prefix, replacement in _SCHEME_REWRITES.items():
        if cleaned.lower().startswith(prefix):
            return replacement + cleaned[len(prefix):]
    return cleaned


class CalendarFeedService:
    """Add, refresh and remove subscribed ICS calendars."""

    def __init__(
        self,
        store: Any,
        *,
        service: Any = None,
        activity: Any = None,
        fetcher: Any = None,
    ) -> None:
        self._store = store
        self._service = service
        self._activity = activity
        # Injectable so tests exercise the real refresh logic without network
        # I/O. Production leaves it None and uses the httpx path below.
        self._fetcher = fetcher

    # ── fetching ──

    async def _fetch(self, url: str) -> tuple[str, str]:
        """Fetch a feed. Returns ``(text, error)`` — never raises.

        The safety classification happens on EVERY fetch, not only when the
        feed is added: DNS can be re-pointed at a private address long after a
        URL was approved, and the scheduled refresh is exactly the moment
        nobody is watching.
        """
        from agntspace.infra.url_safety import classify_url_resolved

        verdict = classify_url_resolved(url)
        if not verdict.allowed:
            return "", f"blocked_url:{verdict.reason}"

        if self._fetcher is not None:
            try:
                return str(await self._fetcher(url)), ""
            except Exception as exc:  # noqa: BLE001 — a fetch failure is data, not a crash
                return "", f"fetch_failed:{type(exc).__name__}"

        import httpx

        try:
            async with httpx.AsyncClient(
                timeout=_FETCH_TIMEOUT_SECONDS, follow_redirects=True,
            ) as client:
                response = await client.get(url, headers={"Accept": "text/calendar"})
        except Exception as exc:  # noqa: BLE001
            return "", f"fetch_failed:{type(exc).__name__}"
        if response.status_code != 200:
            return "", f"http_{response.status_code}"
        raw = response.content[:_MAX_FEED_BYTES]
        for encoding in ("utf-8-sig", "utf-8", "latin-1"):
            try:
                return raw.decode(encoding), ""
            except UnicodeDecodeError:
                continue
        return raw.decode("utf-8", errors="replace"), ""

    # ── operations ──

    async def add_feed(self, url: str, *, label: str = "") -> dict:
        """Subscribe to a feed and fetch it once.

        The first fetch is part of adding on purpose: a URL that is wrong, or
        that needs auth, should fail while the user is still looking at it —
        not silently on a cron six hours later.
        """
        normalized = normalize_feed_url(url)
        if not normalized:
            raise ValueError("url is required")
        from agntspace.infra.url_safety import classify_url_resolved

        verdict = classify_url_resolved(normalized)
        if not verdict.allowed:
            raise ValueError(f"that URL cannot be fetched ({verdict.reason})")

        feed_id = feed_id_for(normalized)
        existing = await self._store.get_feed(feed_id)
        if existing is None:
            created = await self._store.add_feed(
                feed_id=feed_id, url=normalized, label=label or "",
            )
            if created is None:  # lost a race with another writer
                existing = await self._store.get_feed(feed_id)
        result = await self.refresh_feed(feed_id)
        feed = await self._store.get_feed(feed_id)
        self._log(
            "calendar_feed_added" if existing is None else "calendar_feed_refreshed",
            f"Subscribed to calendar feed '{(feed or {}).get('label') or normalized}'",
            {"feed_id": feed_id, "url": normalized, **result},
        )
        return {"feed": feed, "refresh": result, "already_subscribed": existing is not None}

    async def refresh_feed(self, feed_id: str) -> dict:
        """Re-fetch one feed and import it. Never raises."""
        feed = await self._store.get_feed(feed_id)
        if feed is None:
            return {"ok": False, "error": "feed_not_found"}
        if self._service is None:
            await self._store.update_feed_status(
                feed_id, status="error", error="calendar service unavailable",
            )
            return {"ok": False, "error": "service_unavailable"}

        text, error = await self._fetch(str(feed.get("url") or ""))
        if error:
            await self._store.update_feed_status(feed_id, status="error", error=error)
            log.info("calendar feed %s failed: %s", feed_id, error)
            return {"ok": False, "error": error}
        if "BEGIN:VCALENDAR" not in text.upper():
            await self._store.update_feed_status(
                feed_id, status="error", error="not_a_calendar",
            )
            return {"ok": False, "error": "not_a_calendar"}

        # source="ics" — a feed's rows are a mirror, so the store must refuse
        # local edits on them (unlike a one-shot file import).
        imported = await self._service.import_ics(
            text, calendar_label=feed_id, source="ics",
        )
        # `partial` rather than `ok` when the file had events we could not read:
        # a green tick over a half-read feed is the lie the skip list exists to
        # prevent (Rule 20).
        status = "partial" if imported.get("skipped_count") else "ok"
        await self._store.update_feed_status(
            feed_id,
            status=status,
            error="" if status == "ok" else f"{imported['skipped_count']} event(s) skipped",
            event_count=imported.get("imported", 0),
        )
        return {"ok": True, "status": status, **imported}

    async def refresh_all(self) -> dict:
        """Refresh every enabled feed. Used by the cron job."""
        listing = await self._store.list_feeds(enabled_only=True)
        report = {"feeds": 0, "ok": 0, "partial": 0, "failed": 0, "events": 0}
        for feed in listing["items"]:
            report["feeds"] += 1
            result = await self.refresh_feed(str(feed.get("feed_id") or ""))
            if not result.get("ok"):
                report["failed"] += 1
                continue
            report[result.get("status", "ok")] = report.get(result.get("status", "ok"), 0) + 1
            report["events"] += int(result.get("imported", 0) or 0)
        if report["feeds"]:
            self._log(
                "calendar_feeds_refreshed",
                (
                    f"Refreshed {report['feeds']} calendar feed(s): "
                    f"{report['events']} event(s), {report['failed']} failed"
                ),
                report,
                importance="high" if report["failed"] else "low",
            )
        return report

    async def remove_feed(self, feed_id: str, *, delete_events: bool = True) -> dict:
        feed = await self._store.get_feed(feed_id)
        if feed is None:
            return {"removed": False, "error": "feed_not_found"}
        removed = await self._store.delete_feed(feed_id, delete_events=delete_events)
        self._log(
            "calendar_feed_removed",
            f"Unsubscribed from calendar feed '{feed.get('label') or feed.get('url')}'",
            {"feed_id": feed_id, "events_removed": removed},
        )
        return {"removed": True, "events_removed": removed}

    async def list_feeds(self) -> dict:
        return await self._store.list_feeds()

    # ── plumbing ──

    def _log(self, action: str, summary: str, details: dict, importance: str = "medium") -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(
                category="knowledge", action=action, summary=summary,
                details=details, importance=importance,
            )
        except Exception:  # noqa: BLE001 — activity logging is never load-bearing
            log.debug("calendar feeds: activity log failed", exc_info=True)


def register_feed_refresh_cron(
    cron: Any, feeds: CalendarFeedService, *, cadence_hours: int = 6,
) -> None:
    """Register the recurring feed refresh, mirroring the Outlook pull.

    A vault with no feeds still records a visible line each cadence (the
    report's ``feeds: 0``) rather than being silently dead — the dead-substrate
    class this codebase keeps getting bitten by.
    """

    async def _action(**_kwargs: Any) -> dict:
        return await feeds.refresh_all()

    try:
        cron.register_handler("calendar_feed_refresh", _action, skip_memory=True)
        cron.add_job(
            name="calendar-feed-refresh",
            schedule=f"every {max(1, int(cadence_hours))}h",
            action="calendar_feed_refresh",
            action_args={},
        )
    except Exception:  # noqa: BLE001 — a cron wiring failure must not break boot
        log.warning("Could not register the calendar-feed refresh cron", exc_info=True)
