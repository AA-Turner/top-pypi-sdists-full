"""Outlook / Microsoft 365 calendar sync (Calendar v2 P4, 2026-07-27).

Mirrors ``integrations/google_sync.py``'s calendar half: pull events from a
connected account, normalize them, and upsert into the SAME ``CalendarStore``
every other surface reads. An Outlook event and a Google event become
byte-identical rows apart from ``source``, so the month grid, the agent tool,
the briefing, the reminder dispatcher and the ICS export all pick them up with
no per-provider branching.

**`/me/calendarView`, not `/me/events`.** calendarView expands a recurring
series into concrete occurrences server-side inside the requested window —
exactly what Google's ``singleEvents=true`` does. `/me/events` returns the
series MASTER plus a `recurrence` pattern object that would have to be
translated into an RFC-5545 RRULE, and Microsoft's pattern model does not map
cleanly onto RRULE in every case (notably `relativeMonthly` with
`weekIndex: "last"` and non-Gregorian calendars). The store already treats
synced events as materialized instances, so calendarView keeps one contract
for both providers and avoids inventing a lossy translation.

**Read-only**, matching the Google connection: nothing here writes back to
Outlook. The scope is ``Calendars.Read``.

Multi-account: the M365 OAuth layer already keys tokens per account slug
(work mailbox + personal outlook.com), so the sync loops over
``connected_account_slugs()`` and tags each event's ``calendar_id`` with the
slug it came from.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from typing import Any

from agntspace.infra.timezone import get_tz_name

log = logging.getLogger(__name__)

# Structural bounds, not strategy.
# arch:deterministic — Graph paging bound; a personal calendar never nears this
_MAX_PAGES = 20
# arch:deterministic — Graph's per-request page ceiling for calendarView
_PAGE_SIZE = 100

GRAPH_BASE = "https://graph.microsoft.com/v1.0"  # arch:deterministic — Graph API root


def _text(node: Any) -> str:
    return str(node).strip() if isinstance(node, (str, int, float)) else ""


def _graph_datetime(node: Any) -> tuple[str, str]:
    """Graph ``{dateTime, timeZone}`` → ``(iso_string, iana_zone)``.

    Graph returns a NAIVE local time plus a separate zone name (``"UTC"`` by
    default, or an IANA name when the request asks for one via the
    ``Prefer: outlook.timezone`` header). The two must be kept together: a
    naive string alone is unanchored, and dropping the zone is how a 09:00
    Stockholm meeting becomes 09:00 UTC.

    Windows zone names (``"W. Europe Standard Time"``) are passed through
    unchanged rather than guessed at — the store treats an unrecognized zone
    as absent and falls back to the offset in the timestamp, which is the
    honest degradation. We request IANA explicitly, so this is a rare path.
    """
    if not isinstance(node, dict):
        return "", ""
    raw = _text(node.get("dateTime"))
    zone = _text(node.get("timeZone"))
    if not raw:
        return "", ""
    # Graph emits 7-digit fractional seconds ("2026-09-01T09:00:00.0000000").
    # fromisoformat accepts at most 6, so trim — and drop the fraction
    # entirely when it is all zeros, which is the overwhelmingly common case.
    # Storing a bare "…T09:00:00" keeps the raw value readable and matches the
    # shape Google's normalizer produces, so both providers look alike on disk.
    if "." in raw:
        head, _, frac = raw.partition(".")
        digits = "".join(ch for ch in frac if ch.isdigit())[:6]
        raw = f"{head}.{digits}" if digits.strip("0") else head
    return raw, zone


def normalize_event(raw: dict, *, account_slug: str = "") -> dict | None:
    """Graph event → the ``CalendarStore.upsert_event`` shape.

    Returns ``None`` for anything unusable (no id, no subject, no start) so a
    single malformed event can't abort a sync. Cancelled events are returned
    WITH ``cancelled=True`` rather than dropped — the caller tombstones them,
    which is how a meeting cancelled in Outlook disappears here too.
    """
    if not isinstance(raw, dict):
        return None
    event_id = _text(raw.get("id"))
    if not event_id:
        return None
    summary = _text(raw.get("subject")) or "(no subject)"
    start_iso, start_zone = _graph_datetime(raw.get("start"))
    if not start_iso:
        return None
    end_iso, _ = _graph_datetime(raw.get("end"))
    all_day = bool(raw.get("isAllDay"))
    if all_day:
        # Graph gives all-day events a midnight timestamp and an exclusive end.
        # The store wants bare dates and treats them as FLOATING — pinning them
        # to a zone is how a birthday lands on the wrong day elsewhere.
        start_iso = start_iso[:10]
        end_iso = end_iso[:10] if end_iso else ""
        start_zone = ""

    organizer = raw.get("organizer") or {}
    org_email = ""
    org_name = ""
    if isinstance(organizer, dict):
        addr = organizer.get("emailAddress") or {}
        if isinstance(addr, dict):
            org_email = _text(addr.get("address"))
            org_name = _text(addr.get("name"))

    attendees: list[dict] = []
    for att in raw.get("attendees") or []:
        if not isinstance(att, dict):
            continue
        addr = att.get("emailAddress") or {}
        if not isinstance(addr, dict):
            continue
        email = _text(addr.get("address"))
        name = _text(addr.get("name"))
        if email or name:
            attendees.append({"email": email, "name": name})

    location = ""
    loc = raw.get("location")
    if isinstance(loc, dict):
        location = _text(loc.get("displayName"))

    return {
        # The store keys on this; prefixed so an Outlook id can never collide
        # with a Google id or an `agnt-` local id in the same table.
        "google_id": f"ms-{event_id}",
        "summary": summary,
        "description": _text(raw.get("bodyPreview")),
        "location": location,
        "start": start_iso,
        "end": end_iso,
        "tz": start_zone,
        "organizer_email": org_email,
        "organizer_name": org_name,
        "attendees": attendees,
        "html_link": _text(raw.get("webLink")),
        # Occurrences of a series carry their master's id — kept so a future
        # "this event vs the whole series" UI can group them. calendarView has
        # already expanded them, so no rrule is stored.
        "recurring_event_id": (
            f"ms-{_text(raw.get('seriesMasterId'))}" if raw.get("seriesMasterId") else ""
        ),
        "cancelled": bool(raw.get("isCancelled")),
        "account_slug": account_slug,
    }


class M365CalendarSync:
    """Pulls Outlook calendar events into the shared CalendarStore."""

    def __init__(
        self,
        oauth: Any,
        store: Any,
        *,
        http_client: Any = None,
        activity: Any = None,
        base: str = GRAPH_BASE,
        max_pages: int = _MAX_PAGES,
    ) -> None:
        self._oauth = oauth
        self._store = store
        self._http_client = http_client
        self._activity = activity
        self._base = base.rstrip("/")
        self._max_pages = max_pages

    def _make_client(self):
        import httpx

        if self._http_client is not None:
            return self._http_client, False
        return httpx.AsyncClient(timeout=30.0), True

    async def _get(self, url: str, *, params: dict | None, slug: str) -> dict | None:
        """Authenticated GET → parsed JSON, or None on any failure."""
        try:
            token = await self._oauth.ensure_access_token(slug)
        except TypeError:
            # Single-account OAuth signature (no slug param).
            try:
                token = await self._oauth.ensure_access_token()
            except Exception as exc:  # noqa: BLE001
                log.debug("m365 calendar: token failed for %s: %s", slug, exc)
                return None
        except Exception as exc:  # noqa: BLE001
            log.debug("m365 calendar: token failed for %s: %s", slug, exc)
            return None

        client, should_close = self._make_client()
        # Ask Graph to render times in the USER'S configured zone (an IANA
        # name, which Graph accepts and echoes back in each `timeZone` field,
        # so the sort keys anchor correctly). The stored start/end strings are
        # then wall-clock in that zone — the store's naive-string convention
        # for locally-created events. Until 2026-08-11 this requested "UTC":
        # every synced row carried UTC wall-clock TEXT, and every
        # string-slicing display surface (week-grid position, chip and block
        # time labels) showed a 09:00 Stockholm meeting at 07:00.
        zone = get_tz_name() or "UTC"
        try:
            resp = await client.get(
                url,
                params=params,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Prefer": f'outlook.timezone="{zone}", '
                              "outlook.body-content-type=\"text\"",
                },
            )
        except Exception as exc:  # noqa: BLE001
            log.debug("m365 calendar: GET failed: %s", exc)
            return None
        finally:
            if should_close:
                await client.aclose()

        if resp.status_code == 403:
            # The specific, actionable failure: connected but never consented
            # to calendar access. Surfaced loudly — silence here reads as
            # "you have no meetings".
            log.warning(
                "m365 calendar: account '%s' is connected but lacks the "
                "Calendars.Read scope — reconnect it to grant calendar access",
                slug or "default",
            )
            return None
        if resp.status_code != 200:
            log.debug("m365 calendar: HTTP %s %s", resp.status_code, resp.text[:200])
            return None
        try:
            return resp.json()
        except Exception:  # noqa: BLE001
            return None

    async def fetch_events(
        self, *, slug: str = "", days_back: int = 30, days_ahead: int = 180,
    ) -> list[dict]:
        """calendarView over a window, following @odata.nextLink."""
        now = datetime.now(UTC)
        params = {
            "startDateTime": (now - timedelta(days=days_back)).isoformat(),
            "endDateTime": (now + timedelta(days=days_ahead)).isoformat(),
            "$select": (
                "id,subject,bodyPreview,start,end,isAllDay,location,organizer,"
                "attendees,webLink,isCancelled,seriesMasterId"
            ),
            "$top": str(_PAGE_SIZE),
            "$orderby": "start/dateTime",
        }
        url: str | None = f"{self._base}/me/calendarView"
        page_params: dict | None = params
        out: list[dict] = []
        pages = 0
        while url and pages < self._max_pages:
            data = await self._get(url, params=page_params, slug=slug)
            if not data:
                break
            for item in data.get("value") or []:
                normalized = normalize_event(item, account_slug=slug)
                if normalized is not None:
                    out.append(normalized)
            # nextLink is a full URL carrying its own query string.
            url = data.get("@odata.nextLink")
            page_params = None
            pages += 1
        if pages >= self._max_pages and url:
            # Rule 20 — a truncated pull must not read as the whole calendar.
            log.warning(
                "m365 calendar: stopped at the %d-page bound for '%s'; "
                "later events were not fetched", self._max_pages, slug or "default",
            )
        return out

    async def sync(self, *, days_back: int = 30, days_ahead: int = 180) -> dict:
        """Sync every connected account. Never raises; returns a report."""
        report: dict[str, Any] = {
            "accounts": 0, "fetched": 0, "upserted": 0, "cancelled": 0,
            "skipped_no_scope": [], "errors": 0,
        }
        if self._store is None or self._oauth is None:
            report["error"] = "not_configured"
            return report

        try:
            slugs = list(self._oauth.connected_account_slugs())
        except Exception:  # noqa: BLE001
            slugs = []
        if not slugs:
            # Single-account installs may report nothing here; fall back to the
            # default account when one is connected.
            try:
                if self._oauth.is_connected():
                    slugs = [""]
            except Exception:  # noqa: BLE001
                slugs = []
        if not slugs:
            report["error"] = "not_connected"
            return report

        for slug in slugs:
            # Check the granted scope BEFORE spending a request: an account
            # connected before Calendars.Read existed will 403 on every call,
            # and "0 events" is indistinguishable from an empty calendar.
            try:
                from agntspace.integrations.m365_graph_oauth import CALENDAR_SCOPE

                if not self._oauth.has_scope(CALENDAR_SCOPE, slug or None):
                    report["skipped_no_scope"].append(slug or "default")
                    continue
            except AttributeError:
                pass  # older oauth object without has_scope — attempt the call

            report["accounts"] += 1
            try:
                events = await self.fetch_events(
                    slug=slug, days_back=days_back, days_ahead=days_ahead,
                )
            except Exception:  # noqa: BLE001
                report["errors"] += 1
                log.warning("m365 calendar: fetch failed for %s", slug, exc_info=True)
                continue

            report["fetched"] += len(events)
            for ev in events:
                try:
                    if ev.get("cancelled"):
                        if await self._store.mark_cancelled(ev["google_id"]):
                            report["cancelled"] += 1
                        continue
                    if await self._store.upsert_event(
                        ev, calendar_id=ev.get("account_slug") or "", source="outlook",
                    ):
                        report["upserted"] += 1
                except Exception:  # noqa: BLE001
                    report["errors"] += 1
                    log.debug("m365 calendar: upsert failed", exc_info=True)

        self._log_summary(report)
        return report

    def _log_summary(self, report: dict) -> None:
        if self._activity is None:
            return
        try:
            summary = (
                f"Outlook calendar sync: {report['upserted']} event(s) updated "
                f"from {report['accounts']} account(s)"
            )
            if report["skipped_no_scope"]:
                summary += (
                    f" — {len(report['skipped_no_scope'])} account(s) need "
                    "reconnecting to grant calendar access"
                )
            self._activity.log(
                category="system",
                action="outlook_calendar_synced",
                summary=summary,
                details=report,
                importance="low" if not report["skipped_no_scope"] else "medium",
            )
        except Exception:  # noqa: BLE001
            log.debug("m365 calendar: activity log failed", exc_info=True)


def register_outlook_calendar_cron(cron: Any, sync: M365CalendarSync, *, cadence_hours: int = 6) -> None:
    """Register the recurring pull, mirroring ``register_google_sync_cron``.

    A not-connected vault records a visible skipped line each cadence rather
    than being silently dead — the dead-substrate class this codebase has been
    bitten by before.
    """

    async def _action(**_kwargs: Any) -> dict:
        return await sync.sync()

    try:
        cron.register_handler("outlook_calendar_sync", _action, skip_memory=True)
        cron.add_job(
            name="outlook-calendar-sync",
            schedule=f"every {max(1, int(cadence_hours))}h",
            action="outlook_calendar_sync",
            action_args={},
        )
    except Exception:  # noqa: BLE001 — a cron wiring failure must not break boot
        log.warning("Could not register the Outlook calendar cron", exc_info=True)
