"""Routines today (ARMS plan, Phase 2): the scheduler's day, job by job.

One read over every scheduled job for the user's local calendar day: the
user's routines (an agent's recurring task) and the system's own jobs, the
same set the system map's Routines ring counts. Per job:

- each run that started today, from the run history, with what became of it
  (done, failed, needs you, running);
- each slot the engine skipped today because this computer was off or asleep
  past the catch-up window. These come from ``blocked_runs``, expanded slot by
  slot: the engine writes ONE history row per gap, at the moment it noticed
  the gap, so reading the history alone would put one "missed" at the wrong
  time instead of one per slot at the time it was due;
- its next run: whether it falls today, how many more follow today, and
  whether it is already due and waiting for the scheduler.

Read by ``GET /api/routines/today``, ``agntspace routines today`` and the
``list_automations`` tool with ``today: true`` — one path, so the panel, the
CLI and the agent cannot disagree (Rule 25). Every count is over the whole
day, never a page of it (Rule 20).
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, time, timedelta, tzinfo
from typing import Any

from agntspace.automation.routines import list_routines, scheduled_job_label

log = logging.getLogger(__name__)

# The engine's run statuses (cron.py) as the day view names them.
_RUN_STATES: dict[str, str] = {  # arch:deterministic — the cron engine's own status enum mapped onto this view's closed vocabulary; structural, not strategy
    "success": "done",
    "error": "failed",
    "timeout": "failed",
    "awaiting_user": "needs_you",
    "running": "running",
}
_BLOCKED = "blocked_offline"

# A job's headline, in the order the panel lists them: what needs a look first.
_RANK: dict[str, int] = {  # arch:deterministic — display order of a closed state set, not a tunable policy
    "running": 0,
    "needs_you": 1,
    "failed": 2,
    "missed": 3,
    "queued": 4,
    "scheduled": 5,
    "done": 6,
    "paused": 7,
    "not_today": 8,
}

# One run a minute for a whole day: the most slots a schedule can place in a
# day, so a slot walk can never run away on a bad expression.
_SLOT_CAP = 1440  # arch:deterministic — minutes in a day; a bound, not a threshold


def _parse(value: Any) -> datetime | None:
    if value is None or value == "":
        return None
    try:
        moment = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=UTC)


def _iso(moment: datetime) -> str:
    return moment.astimezone(UTC).isoformat()


def _next_slot(schedule: str, after: datetime, zone: tzinfo) -> datetime | None:
    """The next slot, read in the same zone as the day: a cron schedule is wall
    clock time, so "0 */6" in Stockholm and in UTC are different instants."""
    from agntspace.automation.cron import CronScheduler

    try:
        return _parse(CronScheduler._compute_next_run(schedule, _iso(after), zone))  # noqa: SLF001 — the engine's own slot rule is the authority
    except (ValueError, TypeError, KeyError, ImportError):
        return None


def _slots_from(
    schedule: str, first: datetime, count: int, start: datetime, end: datetime, zone: tzinfo
) -> list[datetime]:
    """``first`` and the slots after it, ``count`` in all, kept when in ``[start, end)``."""
    out: list[datetime] = []
    slot: datetime | None = first
    for _ in range(max(0, min(count, _SLOT_CAP))):
        if slot is None or slot >= end:
            break
        if slot >= start:
            out.append(slot)
        slot = _next_slot(schedule, slot, zone)
    return out


def _more_today(schedule: str, after: datetime, end: datetime, zone: tzinfo) -> int:
    """How many slots follow ``after`` before ``end``."""
    count = 0
    slot = _next_slot(schedule, after, zone)
    while slot is not None and slot < end and count < _SLOT_CAP:
        count += 1
        slot = _next_slot(schedule, slot, zone)
    return count


def _headline(runs: list[dict], *, enabled: bool, queued: bool, next_today: bool) -> str:
    if any(r["status"] == "running" for r in runs):
        return "running"
    latest = runs[-1]["status"] if runs else ""
    if latest in ("needs_you", "failed", "missed"):
        return latest
    if enabled and queued:
        return "queued"
    if enabled and next_today:
        return "scheduled"
    if runs:
        return "done"
    return "paused" if not enabled else "not_today"


async def build_routines_today(
    cron: Any,
    orchestrator: Any = None,
    *,
    tz: tzinfo | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """The day view. ``tz`` defaults to the user's configured timezone and
    ``now`` to the current time (both injectable for tests)."""
    from agntspace.infra.timezone import get_tz

    zone = tz or get_tz()
    moment = (now or datetime.now(UTC)).astimezone(UTC)
    local_day = moment.astimezone(zone).date()
    start = datetime.combine(local_day, time(0), tzinfo=zone).astimezone(UTC)
    end = datetime.combine(local_day + timedelta(days=1), time(0), tzinfo=zone).astimezone(UTC)

    jobs = [j for j in await cron.list_jobs() if isinstance(j, dict)]
    routines = {r["name"]: r for r in list_routines(jobs, orchestrator)}

    runs_by_job: dict[str, list[dict]] = {}
    for row in await cron.history_between(_iso(start), _iso(end)):
        raw = str(row.get("status") or "")
        if raw == _BLOCKED:
            continue  # one row per gap; its slots come from blocked_runs below
        at = _parse(row.get("started_at"))
        if at is None or not (start <= at < end):
            continue
        state = _RUN_STATES.get(raw, "failed")
        run: dict[str, Any] = {
            "at": _iso(at),
            "finished_at": row.get("finished_at"),
            "status": state,
            "note": str(row.get("result") or "")[:500],
        }
        if state == "failed":
            run["reason"] = f"cron:{raw or 'unknown'}"
        runs_by_job.setdefault(str(row.get("job_name") or ""), []).append(run)

    # A slot is only skipped after it was due, so a gap noticed before today
    # cannot hold one of today's slots.
    for gap in await cron.list_blocked_runs(since=_iso(start)):
        first = _parse(gap.get("scheduled_for"))
        noticed = _parse(gap.get("detected_at"))
        if first is None or noticed is None:
            continue
        schedule = str(gap.get("schedule") or "")
        # Every skipped slot was due before the gap was noticed; the bound
        # keeps a schedule edited since then from placing one later.
        until = min(end, noticed + timedelta(seconds=1))
        for slot in _slots_from(schedule, first, int(gap.get("missed_slots") or 1), start, until, zone):
            runs_by_job.setdefault(str(gap.get("job_name") or ""), []).append({
                "at": _iso(slot),
                "finished_at": None,
                "status": "missed",
                "note": "",
                "gap": str(gap.get("gap_kind") or "off"),
                "reason": f"cron:{_BLOCKED}",
            })

    items: list[dict[str, Any]] = []
    names = [str(j.get("name") or "") for j in jobs]
    known = set(names)
    # A job removed since it ran today keeps its runs on the day.
    names += sorted(n for n in runs_by_job if n and n not in known)
    by_name = {str(j.get("name") or ""): j for j in jobs}
    for name in names:
        job = by_name.get(name)
        routine = routines.get(name)
        runs = sorted(runs_by_job.get(name, []), key=lambda r: r["at"])
        enabled = bool(job.get("enabled")) if job else False
        schedule = str((job or {}).get("schedule") or "")
        next_at = _parse(job.get("next_run")) if job and enabled else None
        queued = next_at is not None and next_at <= moment
        next_today = next_at is not None and next_at < end
        counts = {s: 0 for s in ("done", "failed", "needs_you", "running", "missed")}
        for run in runs:
            counts[run["status"]] = counts.get(run["status"], 0) + 1
        state = _headline(runs, enabled=enabled, queued=queued, next_today=next_today)
        items.append({
            "name": name,
            "label": scheduled_job_label(name, routine),
            "kind": "routine" if routine else "job",
            "agent_key": (routine or {}).get("agent_key") or "",
            "agent_name": (routine or {}).get("agent_name") or "",
            "conversation_id": (routine or {}).get("conversation_id") or "",
            "schedule": schedule,
            "enabled": enabled,
            "removed": job is None,
            "state": state,
            "runs": runs,
            "counts": counts,
            "next_run": _iso(next_at) if next_at else None,
            "next_in_days": max(0, (next_at.astimezone(zone).date() - local_day).days) if next_at else None,
            "next_today": next_today,
            "queued": queued,
            "more_today": _more_today(schedule, max(next_at, moment), end, zone) if next_today and next_at else 0,
            "today": bool(runs) or next_today,
        })

    def _when(item: dict) -> str:
        if item["state"] in ("queued", "scheduled", "not_today") and item["next_run"]:
            return item["next_run"]
        return item["runs"][-1]["at"] if item["runs"] else (item["next_run"] or "~")

    items.sort(key=lambda i: (_RANK.get(i["state"], 99), _when(i), i["label"].lower()))

    totals = {s: sum(i["counts"][s] for i in items) for s in ("done", "failed", "needs_you", "running", "missed")}
    totals["scheduled"] = sum(1 + i["more_today"] for i in items if i["next_today"])

    upcoming = [i for i in items if i["next_run"]]
    nxt = None
    if upcoming:
        soonest = min(i["next_run"] for i in upcoming)
        same = sorted((i for i in upcoming if i["next_run"] == soonest), key=lambda i: i["label"].lower())
        nxt = {
            "name": same[0]["name"],
            "label": same[0]["label"],
            "at": soonest,
            "in_days": same[0]["next_in_days"],
            "also": len(same) - 1,
        }

    return {
        "day": local_day.isoformat(),
        "timezone": str(zone),
        "generated_at": _iso(moment),
        "counts": totals,
        "items": items,
        # bounded by domain — every scheduled job, never paginated
        "total": len(items),
        "has_more": False,
        "today": sum(1 for i in items if i["today"]),
        "next": nxt,
    }


def explain_failures(day: dict[str, Any], catalog: Any) -> dict[str, Any]:
    """Give each failed or missed run its cause and remedies from the failure
    catalog (Rule 26), in place. The route and the agent tool both call it,
    so the panel and the agent explain a run the same way."""
    from agntspace.automation.remediation import annotate_remediation

    failing = [run for item in day.get("items", []) for run in item.get("runs", []) if run.get("status") in ("failed", "missed")]
    annotate_remediation(failing, catalog, signal_keys=("reason",), error_keys=("note",))
    return day
