"""Free/busy interval algebra — the deterministic half of free-slot finding.

Calendar v2 **P5**. This module answers "given these busy intervals and these
working windows, where does a 60-minute meeting fit?" and nothing else. It has
no database, no config file, no clock and no timezone resolution of its own:
every input arrives as an aware ``datetime`` the caller already resolved.

**Why it is separate from the service.** Interval merging and subtraction are
exactly the kind of thing Rule 12 names as legitimately deterministic — a
"sort/filter/traversal algorithm". Everything a *person* would reasonably want
different (which hours count as working hours, how much buffer to leave around
a meeting, whether a birthday blocks the afternoon) is strategy and lives in
``defaults/skills/core/calendar-policy/config/scheduling.yaml``. Keeping the two
apart means the algorithm is testable with hand-written intervals and no vault,
and tuning the policy never touches Python.

**DST correctness.** Working windows are built with
``datetime.combine(day, time, tzinfo=tz)`` and days are advanced on ``date``
objects, never by adding ``timedelta(days=1)`` to an aware datetime. That is
the difference between "09:00 local every day" and "09:00 local until the clocks
change, then 08:00". Slot arithmetic *inside* a day uses timedelta on aware
datetimes, which is correct because a slot never spans a DST boundary at a
working-hours edge in any real configuration — and if it did, the resulting
instant is still the right one, only its wall-clock label shifts.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, tzinfo

# Structural clamps on the search itself, not policy about what a good meeting
# time is. They bound the work this module can be asked to do; the *defaults*
# for duration, buffer and horizon live in the skill YAML.
# arch:deterministic — work bounds, not content decisions
_MAX_DAYS = 366
_MAX_WINDOWS_PER_DAY = 8


@dataclass(frozen=True, order=True)
class Interval:
    """A half-open ``[start, end)`` span of aware datetimes."""

    start: datetime
    end: datetime

    @property
    def minutes(self) -> int:
        """Length in whole minutes (floor)."""
        return int((self.end - self.start).total_seconds() // 60)

    def is_empty(self) -> bool:
        return self.end <= self.start


def merge_intervals(intervals: Iterable[Interval]) -> list[Interval]:
    """Sort and coalesce overlapping/adjacent intervals.

    Adjacent spans (``a.end == b.start``) merge too: back-to-back meetings are
    one busy block, and leaving them separate would let a zero-length "gap"
    survive into the candidate list.
    """
    ordered = sorted((i for i in intervals if not i.is_empty()), key=lambda i: (i.start, i.end))
    merged: list[Interval] = []
    for current in ordered:
        if merged and current.start <= merged[-1].end:
            previous = merged[-1]
            if current.end > previous.end:
                merged[-1] = Interval(previous.start, current.end)
            continue
        merged.append(current)
    return merged


def subtract(base: Interval, busy: Sequence[Interval]) -> list[Interval]:
    """Return the parts of ``base`` not covered by ``busy``.

    ``busy`` need not be sorted or merged — it is normalised here, so callers
    can't produce wrong answers by forgetting to merge first.
    """
    if base.is_empty():
        return []
    free: list[Interval] = []
    cursor = base.start
    for block in merge_intervals(busy):
        if block.end <= cursor:
            continue
        if block.start >= base.end:
            break
        if block.start > cursor:
            free.append(Interval(cursor, min(block.start, base.end)))
        cursor = max(cursor, block.end)
        if cursor >= base.end:
            break
    if cursor < base.end:
        free.append(Interval(cursor, base.end))
    return [gap for gap in free if not gap.is_empty()]


def parse_hour_ranges(raw: object) -> list[tuple[time, time]]:
    """Parse ``["09:00-12:00", "13:00-17:00"]`` into time pairs.

    Unparseable or inverted entries are dropped rather than raised on: a typo in
    a user-editable YAML should cost that one range, not the whole feature. A
    range whose end is not strictly after its start (including one crossing
    midnight) is dropped — overnight working hours are not supported, and
    silently reinterpreting one would produce slots at 03:00.
    """
    out: list[tuple[time, time]] = []
    if not isinstance(raw, list):
        return out
    for entry in raw[:_MAX_WINDOWS_PER_DAY]:
        if not isinstance(entry, str) or "-" not in entry:
            continue
        left, _, right = entry.partition("-")
        try:
            start = time.fromisoformat(left.strip())
            end = time.fromisoformat(right.strip())
        except ValueError:
            continue
        if end <= start:
            continue
        out.append((start, end))
    return out


def working_windows(
    *,
    window_start: datetime,
    window_end: datetime,
    hours_by_weekday: dict[int, list[tuple[time, time]]],
    tz: tzinfo,
) -> list[Interval]:
    """Expand per-weekday working hours across a date range.

    ``hours_by_weekday`` is keyed 0=Monday..6=Sunday (``date.weekday()``). A
    weekday with no entry contributes nothing — that is how "no work on
    weekends" is expressed, and why the result can legitimately be empty.
    """
    if window_end <= window_start:
        return []
    windows: list[Interval] = []
    day: date = window_start.astimezone(tz).date()
    last_day: date = window_end.astimezone(tz).date()
    guard = 0
    while day <= last_day and guard < _MAX_DAYS:
        guard += 1
        for start_t, end_t in hours_by_weekday.get(day.weekday(), []):
            begin = datetime.combine(day, start_t, tzinfo=tz)
            finish = datetime.combine(day, end_t, tzinfo=tz)
            clipped = Interval(max(begin, window_start), min(finish, window_end))
            if not clipped.is_empty():
                windows.append(clipped)
        day += timedelta(days=1)
    return merge_intervals(windows)


def snap_up(moment: datetime, granularity_minutes: int, tz: tzinfo) -> datetime:
    """Round ``moment`` up to the next local clock boundary.

    A slot proposed at 10:07 is technically free and practically useless — nobody
    schedules a meeting at 10:07. Snapping is done against LOCAL midnight so the
    boundaries land on the wall clock the user reads, not on a UTC grid that is
    offset by 30 or 45 minutes in some zones.
    """
    if granularity_minutes <= 1:
        return moment
    local = moment.astimezone(tz)
    midnight = datetime.combine(local.date(), time(0, 0), tzinfo=tz)
    elapsed = (local - midnight).total_seconds() / 60.0
    if elapsed < 0:  # DST fold near midnight — leave it alone rather than guess
        return moment
    steps = int(-(-elapsed // granularity_minutes))  # ceil without float error
    snapped = midnight + timedelta(minutes=steps * granularity_minutes)
    return snapped if snapped >= local else local


def compute_free_slots(
    *,
    busy: Sequence[Interval],
    windows: Sequence[Interval],
    duration_minutes: int,
    tz: tzinfo,
    buffer_minutes: int = 0,
    granularity_minutes: int = 15,
    earliest_start: datetime | None = None,
    candidates_per_gap: int = 3,
) -> list[Interval]:
    """Candidate slots of ``duration_minutes`` that fit inside ``windows``.

    Returns them all, chronologically — the caller paginates. Rule 20: a
    truncated list cannot report an honest total, so truncation is not this
    function's job.

    ``buffer_minutes`` pads each busy block on BOTH sides, which is what makes
    the result usable: a slot starting the instant the previous meeting ends is
    not really free. ``earliest_start`` drops slots too soon to be actionable
    (the caller passes ``now + min_lead``).

    **Why candidates are spread, not enumerated.** A free 09:00–17:00 day admits
    33 distinct quarter-hour starts for a 60-minute meeting, and they are all the
    same suggestion wearing different hats. Taking only the earliest is the
    opposite failure — every proposal lands at 09:00 and the afternoon is
    invisible. So each gap contributes up to ``candidates_per_gap`` starts spread
    evenly from the earliest fit to the latest, which is what a person means by
    "give me some options". The spread is deterministic (no sampling), so the
    same calendar always yields the same suggestions.
    """
    duration = max(1, int(duration_minutes))
    pad = timedelta(minutes=max(0, int(buffer_minutes)))
    padded = [Interval(b.start - pad, b.end + pad) for b in busy if not b.is_empty()]
    blocked = merge_intervals(padded)

    span = timedelta(minutes=duration)
    per_gap = max(1, int(candidates_per_gap))
    seen: set[datetime] = set()
    slots: list[Interval] = []
    for window in windows:
        for gap in subtract(window, blocked):
            first = gap.start
            if earliest_start is not None and first < earliest_start:
                first = earliest_start
            last = gap.end - span
            if last < first:
                continue
            total_slack = (last - first).total_seconds()
            for index in range(per_gap):
                offset = 0.0 if per_gap == 1 else total_slack * index / (per_gap - 1)
                start = snap_up(first + timedelta(seconds=offset), granularity_minutes, tz)
                # Snapping can push the last candidate past the end of the gap;
                # that candidate simply does not exist.
                if start + span > gap.end or start in seen:
                    continue
                seen.add(start)
                slots.append(Interval(start, start + span))
    slots.sort(key=lambda s: (s.start, s.end))
    return slots
