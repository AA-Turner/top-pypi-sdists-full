"""Over-booking detector (Calendar v2 **P5**).

Finds meetings that overlap in time and proposes moving one of them — never
moves anything itself. A person is allowed to double-book; the calendar's job
is to make sure they did it on purpose. That is why the conflict surfaces as a
reviewable proposal at ``/proposals`` and never as an automatic reschedule
(the same "conflicts surface, never auto-resolve" line the calendar plan set
out, and Rule 21's shape generally).

**Deterministic end to end — no LLM.** "Do these two intervals overlap" is
arithmetic, and "which of the two may be moved" is a property of the row
(``source``), not a judgment. What IS strategy — how much overlap is worth
mentioning, which categories can conflict at all, how far to look ahead — lives
in ``defaults/skills/_meta/overbooking-detect/config/detect.yaml``.

**The suggested alternative is what makes it actionable.** A proposal that only
says "these clash" leaves the user exactly where they were. So the detector
asks ``CalendarService.find_free_slots`` — the same free/busy implementation
behind the agent tool, the route and the CLI — for a real opening, and the
approve path moves the event there. When there is no opening it says so and
degrades to advisory, rather than inventing a time.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

_KIND = "calendar-overbooking"

# Sources whose rows are read-only mirrors of an external calendar. Moving one
# locally would be reverted by the next sync, so they can never be the event we
# propose to move. Mirrors CalendarStore._READONLY_SOURCES; kept in sync by
# tests/unit/automation/test_overbooking_detector.py.
_READONLY_SOURCES = ("google", "outlook", "ics")  # arch:deterministic — provider round-trip constraint, not a preference

# arch:deterministic — query work bound per pass
_SCAN_LIMIT = 300


class OverbookingDetector:
    """Proposes a fix for calendar entries that collide."""

    def __init__(
        self,
        vault_dir: Path,
        *,
        store: Any = None,
        service: Any = None,
        config: dict | None = None,
        now_fn: Any = None,
    ) -> None:
        self._vault_dir = Path(vault_dir)
        self._store = store
        self._service = service
        self._config = config or {}
        self._now = now_fn or (lambda: datetime.now(UTC))
        self._activity = None  # set by main.py wiring

    # ── config (Rule 12) ──

    def _int(self, key: str, default: int) -> int:
        try:
            return int(self._config.get(key, default))
        except (TypeError, ValueError):
            return default

    @property
    def enabled(self) -> bool:
        value = self._config.get("enabled", True)
        return bool(value) if isinstance(value, bool) else str(value).lower() not in ("false", "0", "no")

    @property
    def cadence_hours(self) -> float:
        try:
            return float(self._config.get("cadence_hours", 24) or 24)
        except (TypeError, ValueError):
            return 24.0

    @property
    def horizon_days(self) -> int:
        return max(1, self._int("horizon_days", 14))

    @property
    def min_overlap_minutes(self) -> int:
        return max(1, self._int("min_overlap_minutes", 5))

    @property
    def max_proposals_per_cycle(self) -> int:
        return max(1, self._int("max_proposals_per_cycle", 3))

    @property
    def ignored_categories(self) -> set[str]:
        raw = self._config.get("ignored_categories")
        if not isinstance(raw, list):
            return {"birthday", "anniversary"}
        return {str(c).strip().lower() for c in raw}

    # ── the pass ──

    async def detect_and_propose(self) -> dict:
        """One scan. Never raises; returns a report dict."""
        report: dict[str, Any] = {
            "events_examined": 0, "conflicts_found": 0, "proposals_written": 0,
            "skipped_dedup": 0, "skipped_unmovable": 0, "capped": False,
        }
        if not self.enabled:
            report["disabled"] = True
            return report
        if self._store is None:
            return report
        try:
            return await self._scan(report)
        except Exception:  # noqa: BLE001 — a bad scan must not kill the heartbeat
            log.exception("overbooking detector scan failed")
            report["error"] = "scan_failed"
            return report

    async def _scan(self, report: dict) -> dict:
        from agntspace.automation.capability_proposals import (
            list_pending,
            stable_proposal_id,
            write_proposal,
        )

        now = self._now()
        tz = self._tz()
        today = now.astimezone(tz).date()
        window = await self._store.list_occurrences(
            start=today.isoformat(),
            end=(today + timedelta(days=self.horizon_days)).isoformat(),
            limit=_SCAN_LIMIT,
        )
        occurrences = [
            occurrence for occurrence in (window.get("events") or [])
            if self._is_schedulable(occurrence)
        ]
        report["events_examined"] = len(occurrences)

        conflicts = find_overlaps(
            occurrences,
            min_overlap_minutes=self.min_overlap_minutes,
            now=now,
        )
        report["conflicts_found"] = len(conflicts)
        if not conflicts:
            return report

        existing = {p.proposal_id for p in list_pending(self._vault_dir, _KIND)}
        for left, right, overlap in conflicts:
            if report["proposals_written"] >= self.max_proposals_per_cycle:
                report["capped"] = True
                # Rule 20 — a silent cap reads as "that's all of them".
                log.info(
                    "overbooking: %d conflict(s) found, %d proposed this cycle (capped)",
                    len(conflicts), report["proposals_written"],
                )
                break

            movable = _movable_of(left, right)
            if movable is None:
                # Both sides are read-only mirrors of an external calendar;
                # moving either locally would be undone by the next sync.
                report["skipped_unmovable"] += 1
                continue

            target = _conflict_key(left, right)
            if stable_proposal_id(_KIND, target) in existing:
                report["skipped_dedup"] += 1
                continue

            alternative = await self._suggest_slot(movable)
            proposal, err = write_proposal(
                self._vault_dir, _KIND,
                target=target,
                title=f"Double-booked: {_title(left)} and {_title(right)}",
                description=_describe(left, right, overlap, movable, alternative),
                rationale=(
                    "Two entries overlap by "
                    f"{overlap} minutes. Approving moves "
                    f"\"{_title(movable)}\" to the suggested time; rejecting leaves both "
                    "exactly as they are."
                    if alternative else
                    "Two entries overlap by "
                    f"{overlap} minutes. No free slot was found nearby, so this is "
                    "advisory only — approving just acknowledges it."
                ),
                proposed_by="overbooking-detector",
                payload={
                    "event_id": str(movable.get("event_id") or ""),
                    "master_event_id": str(movable.get("master_event_id") or ""),
                    "occurrence_key": str(movable.get("occurrence_key") or ""),
                    "summary": _title(movable),
                    "current_start": str(movable.get("start") or ""),
                    "current_end": str(movable.get("end") or ""),
                    "conflicts_with": _title(right if movable is left else left),
                    "overlap_minutes": overlap,
                    "suggested_start": (alternative or {}).get("start", ""),
                    "suggested_end": (alternative or {}).get("end", ""),
                    "advisory_only": alternative is None,
                },
            )
            if proposal is None:
                log.debug("overbooking: proposal not written (%s)", err)
                continue
            report["proposals_written"] += 1
            self._log_proposed(left, right, overlap, alternative)
        return report

    def _is_schedulable(self, occurrence: dict) -> bool:
        """Only timed, live, non-marker events can over-book each other."""
        if (occurrence.get("status") or "") == "cancelled":
            return False
        if occurrence.get("all_day"):
            # Overlapping a birthday is not a conflict.
            return False
        return (occurrence.get("category") or "").strip().lower() not in self.ignored_categories

    async def _suggest_slot(self, movable: dict) -> dict | None:
        """A real free opening for the movable event, or None.

        Uses the same aggregation as the ``find_free_slots`` tool, so the time
        proposed here and the times the agent quotes in chat come from one
        implementation (Rule 25 shared-path) — and so a suggestion can never be
        a slot the free/busy view would call busy.
        """
        if self._service is None:
            return None
        duration = _duration_minutes(movable)
        start_day = str(movable.get("start") or "")[:10]
        try:
            result = await self._service.find_free_slots(
                start=start_day,
                days=max(1, self._int("suggest_within_days", 3)),
                duration_minutes=duration,
                limit=1,
            )
        except Exception:  # noqa: BLE001 — no suggestion is a fine outcome
            log.debug("overbooking: free-slot lookup failed", exc_info=True)
            return None
        items = result.get("items") or []
        return items[0] if items else None

    # ── plumbing ──

    def _tz(self):
        if self._service is not None:
            tz_fn = getattr(self._service, "_tz", None)
            if callable(tz_fn):
                return tz_fn()
        from agntspace.infra.timezone import get_tz

        return get_tz()

    def _log_proposed(self, left: dict, right: dict, overlap: int, alternative: dict | None) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(
                category="agent",
                action="overbooking_proposed",
                summary=(
                    f"Double-booking found: \"{_title(left)}\" overlaps "
                    f"\"{_title(right)}\" by {overlap} minutes"
                ),
                details={
                    "left": _title(left),
                    "right": _title(right),
                    "overlap_minutes": overlap,
                    "suggested_start": (alternative or {}).get("start", ""),
                    "advisory_only": alternative is None,
                },
                importance="medium",
            )
        except Exception:  # noqa: BLE001 — activity logging is never load-bearing
            log.debug("overbooking: activity log failed", exc_info=True)


# ── pure helpers (deterministic, unit-testable without a store) ──────


def find_overlaps(
    occurrences: list[dict], *, min_overlap_minutes: int = 5, now: datetime | None = None,
) -> list[tuple[dict, dict, int]]:
    """Every pair of occurrences that overlap by at least the threshold.

    Sweep-line over the start-sorted list, so a day with N back-to-back
    meetings costs O(N log N) rather than the O(N²) of comparing every pair.
    Returns ``(earlier, later, overlap_minutes)`` triples.

    The threshold exists because a one-minute touch is usually a rounding
    artefact of two calendars disagreeing, not a double-booking anyone cares
    about.
    """
    parsed: list[tuple[datetime, datetime, dict]] = []
    for occurrence in occurrences:
        begins = _instant(occurrence.get("sort_start"))
        ends = _instant(occurrence.get("sort_end"))
        if begins is None:
            continue
        if ends is None or ends <= begins:
            ends = begins + timedelta(minutes=_duration_minutes(occurrence))
        if now is not None and ends <= now:
            continue  # already over; nothing to reschedule
        parsed.append((begins, ends, occurrence))
    parsed.sort(key=lambda item: item[0])

    out: list[tuple[dict, dict, int]] = []
    active: list[tuple[datetime, datetime, dict]] = []
    for begins, ends, occurrence in parsed:
        active = [item for item in active if item[1] > begins]
        for other_start, other_end, other in active:
            overlap = int(
                (min(ends, other_end) - max(begins, other_start)).total_seconds() // 60
            )
            if overlap >= min_overlap_minutes:
                out.append((other, occurrence, overlap))
        active.append((begins, ends, occurrence))
    return out


def _instant(raw: object) -> datetime | None:
    text = str(raw or "").strip()
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=UTC)


def _duration_minutes(occurrence: dict, default: int = 60) -> int:
    begins = _instant(occurrence.get("sort_start"))
    ends = _instant(occurrence.get("sort_end"))
    if begins is None or ends is None or ends <= begins:
        return default
    return max(1, int((ends - begins).total_seconds() // 60))


def _movable_of(left: dict, right: dict) -> dict | None:
    """Which of the two may actually be rescheduled locally.

    Prefers the LATER one when both are movable: the earlier entry is more
    likely the one already committed to, and moving the thing you agreed to
    second is the smaller social cost.
    """
    candidates = [e for e in (left, right) if str(e.get("source") or "") not in _READONLY_SOURCES]
    if not candidates:
        return None
    return candidates[-1]


def _title(occurrence: dict) -> str:
    return str(occurrence.get("summary") or "(untitled)")


def _conflict_key(left: dict, right: dict) -> str:
    """Stable dedup key for one conflicting PAIR of occurrences.

    Includes both occurrence keys so a weekly clash is proposed once per week
    rather than once ever, and sorts the two ids so the same pair discovered in
    either order produces the same proposal id.
    """
    ids = sorted(
        f"{e.get('event_id') or ''}@{e.get('occurrence_key') or e.get('start') or ''}"
        for e in (left, right)
    )
    return "|".join(ids)


def _describe(
    left: dict, right: dict, overlap: int, movable: dict, alternative: dict | None,
) -> str:
    lines = [
        f"\"{_title(left)}\" ({str(left.get('start') or '')[:16]}) overlaps "
        f"\"{_title(right)}\" ({str(right.get('start') or '')[:16]}) by {overlap} minutes.",
    ]
    if alternative:
        lines.append(
            f"Suggested: move \"{_title(movable)}\" to "
            f"{alternative.get('date', '')} {alternative.get('start_time', '')}"
            f"-{alternative.get('end_time', '')}."
        )
    else:
        lines.append(
            f"No free slot was found nearby for \"{_title(movable)}\", so no move is "
            "suggested — this is a heads-up, not a fix."
        )
    return "\n".join(lines)


# ── approve / reject ────────────────────────────────────────────────


async def approve_overbooking_proposal(
    vault_dir: Path,
    proposal_id: str,
    *,
    calendar_store: Any = None,
    activity: Any = None,
    overrides: dict | None = None,
) -> tuple[bool, str, dict]:
    """Apply an over-booking proposal: move the event, or acknowledge it.

    Returns ``(ok, message, result)``. ``overrides`` may carry a different
    ``start``/``end`` than the suggestion — the user's chosen time always wins
    over the computed one.
    """
    from agntspace.automation.capability_proposals import get_proposal, reject_proposal

    proposal = get_proposal(vault_dir, _KIND, proposal_id)
    if proposal is None:
        return False, "proposal_not_found", {}
    payload = dict(getattr(proposal, "payload", None) or {})
    overrides = overrides if isinstance(overrides, dict) else {}

    start = str(overrides.get("start") or payload.get("suggested_start") or "")
    end = str(overrides.get("end") or payload.get("suggested_end") or "")
    event_id = str(payload.get("master_event_id") or payload.get("event_id") or "")
    # An over-booking is about ONE occurrence. For an occurrence of a series,
    # `update_event` on the series moved EVERY occurrence to the suggested slot
    # (2026-10-02); only this one moves now.
    occurrence_key = str(payload.get("occurrence_key") or "")
    one_occurrence = bool(payload.get("master_event_id")) and bool(occurrence_key)

    moved = False
    if start and event_id and calendar_store is not None:
        try:
            patch = {"start": start} if not end else {"start": start, "end": end}
            if one_occurrence:
                await calendar_store.edit_occurrence(event_id, occurrence_key, patch, scope="this")
            else:
                await calendar_store.update_event(event_id, patch)
            moved = True
        except LookupError:
            return False, "event_no_longer_exists", {}
        except PermissionError:
            # A synced row refuses local edits; the proposal should never have
            # named one as movable, but the store is the authority.
            return False, "event_is_read_only", {}
        except ValueError as exc:
            return False, f"unusable_time: {exc}", {}

    result = {
        "event_id": event_id,
        "summary": payload.get("summary", ""),
        "moved": moved,
        "new_start": start if moved else "",
        "acknowledged_only": not moved,
    }
    if activity is not None:
        try:
            activity.log(
                category="knowledge",
                action="overbooking_resolved" if moved else "overbooking_acknowledged",
                summary=(
                    f"Moved \"{payload.get('summary', '')}\" to {start}"
                    if moved
                    else f"Acknowledged double-booking: {payload.get('summary', '')}"
                ),
                details=result,
                importance="medium",
            )
        except Exception:  # noqa: BLE001
            log.debug("overbooking: approve activity log failed", exc_info=True)

    reject_proposal(vault_dir, _KIND, proposal_id)  # consume it either way
    return True, ("moved" if moved else "acknowledged"), result
