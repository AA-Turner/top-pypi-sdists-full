"""Job schedules: when SegmentStream's scheduler runs a named job.

The cron dialect has five fields: minute hour day-of-month month day-of-week. The minute is
a single number, so a schedule ticks at most once an hour. The other fields accept ``*``,
lists, ranges and steps, with JAN-DEC and SUN-SAT names; 0 and 7 are Sunday. When both day
fields are other than ``*``, a day matches if either does. tests/fixtures/cron-schedules.json
pins this dialect for the SDK and the backend scheduler, which evaluates it.
"""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from functools import cache
from zoneinfo import ZoneInfo, available_timezones

import dagster as dg

from segmentstream.authoring._errors import AuthoringError, AuthoringIssue

SCHEDULE_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,127}$")
TIMEZONE_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_+-]*(?:/[A-Za-z0-9_+-]+)*$")
MAXIMUM_SCHEDULES = 50
MAXIMUM_PARTITIONS = 31
_MONTHS = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")
_DAYS = ("SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT")
_ITEM = re.compile(r"(\*|[0-9A-Za-z]+(?:-[0-9A-Za-z]+)?)(?:/(\d{1,2}))?")
_NUMBER = re.compile(r"\d{1,2}")
# Long enough to reach the next 29 February from any date, including across 2100.
_HORIZON_DAYS = 366 * 9


@dataclass(frozen=True)
class LatestPartitions:
    """Run the newest ``count`` complete daily partitions on each tick (1 to 31).

    A tick also reaches back to the first date after the last submitted window, so a delayed
    or skipped tick leaves no gap, up to 31 days.
    """

    count: int = 1

    def __post_init__(self) -> None:
        if type(self.count) is not int or not 1 <= self.count <= MAXIMUM_PARTITIONS:
            raise _issue(
                f"LatestPartitions count must be an integer from 1 to {MAXIMUM_PARTITIONS}.",
                "partitions",
            )


@dataclass(frozen=True)
class ScheduleDeclaration:
    name: str
    job: str
    cron: str
    timezone: str | None
    partitions: LatestPartitions | None
    description: str | None


def schedule(
    name: str,
    *,
    job: object,
    cron: str,
    timezone: str | None = None,
    partitions: LatestPartitions | None = None,
    description: str | None = None,
) -> ScheduleDeclaration:
    """Run a named job on a cron schedule, at most once an hour.

    ``timezone`` defaults to the job's partition calendar timezone, or UTC for unpartitioned
    jobs. Daily jobs run ``partitions`` (default ``s.LatestPartitions(1)``); unpartitioned jobs
    take no partitions. While a run of the same assets for overlapping dates is active, a tick
    waits for it; the next tick replaces a waiting one.
    """
    if not isinstance(name, str) or SCHEDULE_NAME.fullmatch(name) is None:
        raise _issue(
            "Schedule name must be an identifier of letters, digits and underscores, "
            "at most 128 characters.",
            "name",
        )
    job_name = getattr(job, "name", job)
    if not isinstance(job_name, str) or not job_name:
        raise _issue("job must be an s.job(...) declaration or its name.", f"{name}.job")
    if not isinstance(cron, str):
        raise _issue("cron must be a five-field cron expression string.", f"{name}.cron")
    problem = cron_problem(cron)
    if problem is not None:
        raise _issue(_CRON_PROBLEMS[problem], f"{name}.cron")
    if timezone is not None and not valid_timezone(timezone):
        raise _issue(
            f"timezone {timezone!r} is not an IANA timezone name such as 'Europe/London'.",
            f"{name}.timezone",
        )
    if partitions is not None and not isinstance(partitions, LatestPartitions):
        raise _issue("partitions must be s.LatestPartitions(count).", f"{name}.partitions")
    if description is not None and not isinstance(description, str):
        raise _issue("description must be a string.", f"{name}.description")
    return ScheduleDeclaration(
        name, job_name, " ".join(cron.split()), timezone, partitions, description
    )


def _issue(message: str, parameter: str) -> AuthoringError:
    return AuthoringError(
        [AuthoringIssue("invalid_schedule", message, parameter=f"schedules.{parameter}")]
    )


_CRON_PROBLEMS = {
    "fields": "cron must have five fields: minute hour day-of-month month day-of-week.",
    "minute": (
        "The cron minute must be a single number from 0 to 59; schedules run at most once an hour."
    ),
    "hour": "The cron hour field must use 0-23 with *, lists, ranges or steps.",
    "day_of_month": "The cron day-of-month field must use 1-31 with *, lists, ranges or steps.",
    "month": "The cron month field must use 1-12 or JAN-DEC with *, lists, ranges or steps.",
    "day_of_week": (
        "The cron day-of-week field must use 0-7 or SUN-SAT with *, lists, ranges or steps."
    ),
    "never_fires": "The cron expression matches no calendar date.",
}


def _value(text: str, names: Sequence[str], offset: int) -> int | None:
    if _NUMBER.fullmatch(text):
        return int(text)
    upper = text.upper()
    return names.index(upper) + offset if upper in names else None


def _field(
    text: str, low: int, high: int, names: Sequence[str] = (), offset: int = 0
) -> set[int] | None:
    values: set[int] = set()
    for item in text.split(","):
        match = _ITEM.fullmatch(item)
        if match is None:
            return None
        base, step_text = match.group(1), match.group(2)
        first: int | None
        last: int | None
        if base == "*":
            first, last = low, high
        elif "-" in base:
            first, last = (_value(part, names, offset) for part in base.split("-"))
        elif step_text is None:
            first = last = _value(base, names, offset)
        else:
            return None
        step = 1 if step_text is None else int(step_text)
        if first is None or last is None or first < low or last > high or first > last or step < 1:
            return None
        values.update(range(first, last + 1, step))
    return values


def cron_problem(expression: str) -> str | None:
    """The first problem with a cron expression in the schedule dialect, or None."""
    fields = expression.split()
    if len(fields) != 5:
        return "fields"
    minute, hour, day, month, weekday = fields
    if _NUMBER.fullmatch(minute) is None or int(minute) > 59:
        return "minute"
    if _field(hour, 0, 23) is None:
        return "hour"
    days = _field(day, 1, 31)
    if days is None:
        return "day_of_month"
    months = _field(month, 1, 12, _MONTHS, 1)
    if months is None:
        return "month"
    weekdays = _field(weekday, 0, 7, _DAYS)
    if weekdays is None:
        return "day_of_week"
    either = day != "*" and weekday != "*"
    sundays = {value % 7 for value in weekdays}
    start = date(2000, 1, 1)
    for offset in range(_HORIZON_DAYS):
        current = start + timedelta(days=offset)
        day_matches = current.day in days
        weekday_matches = current.isoweekday() % 7 in sundays
        if current.month in months and (
            (day_matches or weekday_matches) if either else (day_matches and weekday_matches)
        ):
            return None
    return "never_fires"


def next_tick(expression: str, timezone: str, after: datetime) -> datetime | None:
    """The first tick of ``expression`` in ``timezone`` strictly after ``after``, in UTC.

    Mirrors the scheduler's wall-clock rules (docs/job-schedules.md, pinned by
    tests/fixtures/cron-schedules.json): a repeated local time fires at its first occurrence, and
    a local time in a spring-forward gap is skipped when the hour field is ``*`` or a step, and
    otherwise fires at the first instant after the gap. None for an invalid expression or when no
    tick falls within the horizon.
    """
    if after.tzinfo is None:
        raise ValueError("after must be timezone-aware.")
    if cron_problem(expression) is not None:
        return None
    minute_text, hour_text, day_text, month_text, weekday_text = expression.split()
    hours = sorted(_field(hour_text, 0, 23) or ())
    days = _field(day_text, 1, 31) or set()
    months = _field(month_text, 1, 12, _MONTHS, 1) or set()
    weekdays = {value % 7 for value in (_field(weekday_text, 0, 7, _DAYS) or ())}
    either = day_text != "*" and weekday_text != "*"
    skips_gap = hour_text == "*" or "/" in hour_text
    zone = ZoneInfo(timezone)
    minute = int(minute_text)
    first = after.astimezone(zone).date() - timedelta(days=1)
    for index in range(_HORIZON_DAYS + 1):
        day = first + timedelta(days=index)
        day_matches = day.day in days
        weekday_matches = day.isoweekday() % 7 in weekdays
        if day.month not in months or not (
            (day_matches or weekday_matches) if either else (day_matches and weekday_matches)
        ):
            continue
        instants = [
            instant
            for hour in hours
            if (instant := _wall_instant(day, hour, minute, zone, skips_gap)) is not None
            and instant > after
        ]
        if instants:
            return min(instants)
    return None


def _wall_instant(
    day: date, hour: int, minute: int, zone: ZoneInfo, skips_gap: bool
) -> datetime | None:
    """The UTC instant of a local wall time on ``day``, under the scheduler's DST rules."""
    wall = datetime(day.year, day.month, day.day, hour, minute)
    # fold=0 is the first occurrence of a repeated time; a time in a gap does not survive the
    # round trip through UTC.
    instant = wall.replace(tzinfo=zone).astimezone(UTC)
    if instant.astimezone(zone).replace(tzinfo=None) == wall:
        return instant
    if skips_gap:
        return None
    # In a spring-forward gap: fire at the transition, the first instant past the wall time.
    # Transitions fall on whole seconds, so the search runs over epoch seconds.
    bounds = sorted(int(wall.replace(tzinfo=zone, fold=fold).timestamp()) for fold in (0, 1))
    low, high = bounds[0], bounds[1]
    while high - low > 1:
        middle = (low + high) // 2
        if datetime.fromtimestamp(middle, zone).replace(tzinfo=None) > wall:
            high = middle
        else:
            low = middle
    return datetime.fromtimestamp(high, UTC)


@cache
def _timezones() -> frozenset[str]:
    return frozenset(available_timezones())


def valid_timezone(name: object) -> bool:
    return (
        isinstance(name, str)
        and len(name) <= 100
        and TIMEZONE_NAME.fullmatch(name) is not None
        and name in _timezones()
    )


def compile_schedules(
    schedules: Sequence[ScheduleDeclaration],
    calendars: Mapping[str, dg.DailyPartitionsDefinition | None],
) -> tuple[dict[str, list[dict[str, object]]], list[AuthoringIssue]]:
    """Resolve each schedule against its job, keyed by job name, with any authoring issues.

    ``calendars`` maps every named job to its partition calendar, or None when unpartitioned.
    """
    issues: list[AuthoringIssue] = []
    by_job: dict[str, list[dict[str, object]]] = {}
    names: set[str] = set()
    if not isinstance(schedules, Sequence) or isinstance(schedules, (str, bytes)):
        return {}, [
            AuthoringIssue(
                "invalid_schedule",
                "schedules must be a list of s.schedule(...).",
                parameter="schedules",
            )
        ]
    if len(schedules) > MAXIMUM_SCHEDULES:
        issues.append(
            AuthoringIssue(
                "invalid_schedule",
                f"A workspace can declare at most {MAXIMUM_SCHEDULES} schedules.",
                parameter="schedules",
            )
        )
    for declaration in schedules:
        if not isinstance(declaration, ScheduleDeclaration):
            issues.append(
                AuthoringIssue(
                    "invalid_schedule",
                    "schedules must contain s.schedule(...) declarations.",
                    parameter="schedules",
                )
            )
            continue
        parameter = f"schedules.{declaration.name}"
        if declaration.name in names:
            issues.append(
                AuthoringIssue(
                    "duplicate_key",
                    f"Schedule {declaration.name!r} is registered more than once.",
                    parameter=parameter,
                )
            )
            continue
        names.add(declaration.name)
        if declaration.job not in calendars:
            issues.append(
                AuthoringIssue(
                    "invalid_schedule",
                    f"Schedule {declaration.name!r} names job {declaration.job!r}, which is "
                    "not declared with s.job(...).",
                    parameter=f"{parameter}.job",
                    candidates=tuple(sorted(calendars)),
                )
            )
            continue
        calendar = calendars[declaration.job]
        if calendar is None and declaration.partitions is not None:
            issues.append(
                AuthoringIssue(
                    "invalid_schedule",
                    f"Schedule {declaration.name!r} sets partitions, but job "
                    f"{declaration.job!r} is unpartitioned.",
                    parameter=f"{parameter}.partitions",
                )
            )
            continue
        timezone = declaration.timezone or (calendar.timezone if calendar else "UTC")
        partitions = declaration.partitions or (LatestPartitions() if calendar else None)
        by_job.setdefault(declaration.job, []).append(
            {
                "name": declaration.name,
                "cronSchedule": declaration.cron,
                "timezone": timezone,
                **({"description": declaration.description} if declaration.description else {}),
                **(
                    {"partitions": {"type": "latest", "count": partitions.count}}
                    if partitions
                    else {}
                ),
            }
        )
    return {
        job: sorted(items, key=lambda item: str(item["name"])) for job, items in by_job.items()
    }, issues


def published_schedules(job_name: str, value: object) -> list[dict[str, object]]:
    """Validate schedules read back from a compiled job's metadata for the manifest."""
    if not isinstance(value, list):
        raise ValueError(f"Job {job_name} schedule metadata must be a list.")
    result = []
    for item in value:
        if (
            not isinstance(item, Mapping)
            or not isinstance(item.get("name"), str)
            or SCHEDULE_NAME.fullmatch(item["name"]) is None
            or not isinstance(item.get("cronSchedule"), str)
            or cron_problem(item["cronSchedule"]) is not None
            or not valid_timezone(item.get("timezone"))
        ):
            raise ValueError(f"Job {job_name} has an invalid schedule; declare it with s.schedule.")
        result.append({**item, "jobName": job_name})
    return result


__all__ = ["LatestPartitions", "ScheduleDeclaration", "schedule"]
