"""Schedule ticks on the SegmentStream engine.

A deployment's cron jobs call the service once an hour per schedule, at the UTC minutes on which
the schedule's own minute falls in its timezone; Vercel's cron jobs know only UTC. Each call
starts the latest tick of the schedule within the hour before it, under the scheduler's
wall-clock rules, if there is one. A call that arrives late still finds its tick, and a repeated
call finds the same tick, whose run id is derived from it, so one tick starts at most one run.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from segmentstream.authoring._schedules import ScheduleDeclaration, next_tick
from segmentstream.engine.core import DailyCalendar, Graph

_RUN_NAMESPACE = uuid.UUID("5f0c6d0e-61f1-4d1c-9a43-1c5b7c6c2f8e")
_LOOKBACK = timedelta(hours=1)


@dataclass(frozen=True)
class Tick:
    """A due tick of a schedule: when it fell, the run it starts and the dates that run covers."""

    schedule: str
    job: str
    at: datetime
    run_id: str
    start: date | None
    end: date | None


def job_calendar(graph: Graph, job: str) -> DailyCalendar | None:
    """The daily calendar of the job's partitioned assets, or None for an unpartitioned job."""
    for key in graph.jobs[job].assets:
        calendar = graph.assets[key].calendar
        if calendar is not None:
            return calendar
    return None


def schedule_timezone(declaration: ScheduleDeclaration, calendar: DailyCalendar | None) -> str:
    """The schedule's own timezone, else its job's calendar timezone, else UTC."""
    if declaration.timezone is not None:
        return declaration.timezone
    return calendar.timezone if calendar is not None else "UTC"


def tick_at(declaration: ScheduleDeclaration, timezone: str, now: datetime) -> datetime | None:
    """The latest tick of the schedule within the hour up to ``now``, in UTC, or None."""
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware.")
    latest: datetime | None = None
    tick = next_tick(declaration.cron, timezone, now - _LOOKBACK)
    while tick is not None and tick <= now:
        latest = tick
        tick = next_tick(declaration.cron, timezone, tick)
    return latest


def due_tick(graph: Graph, declaration: ScheduleDeclaration, now: datetime) -> Tick | None:
    """The tick a cron call at ``now`` starts, or None when none is due.

    A partitioned job's run covers the newest ``partitions.count`` complete days of its calendar
    at the tick (one by default); an unpartitioned job's run covers none.
    """
    calendar = job_calendar(graph, declaration.job)
    at = tick_at(declaration, schedule_timezone(declaration, calendar), now)
    if at is None:
        return None
    start: date | None = None
    end: date | None = None
    if calendar is not None:
        count = declaration.partitions.count if declaration.partitions is not None else 1
        window = calendar.latest(count, at)
        if window is None:
            return None
        start, end = window
    run_id = str(uuid.uuid5(_RUN_NAMESPACE, f"{declaration.name}@{at.isoformat()}"))
    return Tick(declaration.name, declaration.job, at, run_id, start, end)


__all__ = ["Tick", "due_tick", "job_calendar", "schedule_timezone", "tick_at"]
