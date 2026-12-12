"""Pure timesheet arithmetic. No database and no clock.

Durations are whole minutes. Money is ``Decimal``, never binary float.
The rate cascade order and the rounding scale come from the caller (the
time-reporting skill), so this module does not decide them.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import UTC, date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from agntspace.time_reporting.errors import TimeError

_HOURS = re.compile(r"^(\d+)(?:\.(\d+))?$")
_CLOCK = re.compile(r"^(\d+):(\d{1,2})$")
_PLAN_CLOCK = re.compile(r"^(\d{1,2}):(\d{2})$")
_HM = re.compile(r"^(\d+)\s*h(?:\s*(\d+)\s*m?)?$")
_MINUTES = re.compile(r"^(\d+)\s*m$")
_SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_CURRENCY = re.compile(r"^[A-Z]{3}$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")


def slugify_code(text: str) -> str:
    """ASCII slug for a time-code name. Empty when the name has no letters."""
    norm = unicodedata.normalize("NFKD", (text or "").casefold())
    ascii_text = "".join(ch for ch in norm if not unicodedata.combining(ch))
    out: list[str] = []
    prev_dash = False
    for ch in ascii_text:
        if ch.isascii() and ch.isalnum():
            out.append(ch)
            prev_dash = False
        elif out and not prev_dash:
            out.append("-")
            prev_dash = True
    return "".join(out).strip("-")


def valid_slug(slug: str) -> bool:
    return bool(_SLUG.match(slug or ""))


def valid_currency(code: str) -> bool:
    return bool(_CURRENCY.match(code or ""))


def valid_color(color: str) -> bool:
    return color == "" or bool(_COLOR.match(color))


def parse_date(text: str) -> date:
    raw = (text or "").strip()
    if not _DATE.match(raw):
        raise TimeError("time_date_invalid", f"Date must be YYYY-MM-DD, got {raw!r}.")
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise TimeError("time_date_invalid", f"Date {raw!r} is not a real calendar day.") from exc


def week_bounds(day: date, starts_on: str) -> tuple[date, date]:
    """Inclusive ``[start, start+6]`` for the week that contains ``day``."""
    if starts_on == "sunday":
        delta = (day.weekday() + 1) % 7
    elif starts_on == "monday":
        delta = day.weekday()
    else:
        raise TimeError(
            "time_week_start_invalid",
            "Week start must be monday or sunday.",
        )
    start = day - timedelta(days=delta)
    return start, start + timedelta(days=6)


def week_days(start: date) -> list[str]:
    return [(start + timedelta(days=i)).isoformat() for i in range(7)]


def _month_end(day: date) -> date:
    if day.month == 12:
        return date(day.year, 12, 31)
    return date(day.year, day.month + 1, 1) - timedelta(days=1)


def period_bounds(
    period: str,
    *,
    anchor: date | None,
    start: date | None,
    end: date | None,
    week_starts_on: str,
    allowed: list[str],
    max_days: int,
) -> tuple[date, date]:
    """Inclusive bounds for a time budget.

    ``year``, ``quarter``, and ``month`` are calendar spans containing
    ``anchor``. ``week`` uses the timesheet week. ``custom`` is the
    caller's own dates, refused when longer than ``max_days``.
    """
    if period not in allowed:
        names = ", ".join(allowed) if allowed else "(none)"
        raise TimeError(
            "time_budget_period_invalid",
            f"Period must be one of: {names}.",
        )
    if period == "custom":
        if start is None or end is None:
            raise TimeError(
                "time_budget_range",
                "A custom budget needs a start date and an end date.",
            )
        if end < start:
            raise TimeError("time_date_invalid", "The end date is before the start date.")
        span = (end - start).days + 1
        if span > max_days:
            raise TimeError(
                "time_budget_range",
                f"A budget can cover at most {max_days} days.",
            )
        return start, end
    if anchor is None:
        raise TimeError("time_date_invalid", "Choose a date inside the budget period.")
    if period == "year":
        return date(anchor.year, 1, 1), date(anchor.year, 12, 31)
    if period == "quarter":
        start_month = ((anchor.month - 1) // 3) * 3 + 1
        return date(anchor.year, start_month, 1), _month_end(date(anchor.year, start_month + 2, 1))
    if period == "month":
        return date(anchor.year, anchor.month, 1), _month_end(anchor)
    if period == "week":
        return week_bounds(anchor, week_starts_on)
    raise TimeError(
        "time_budget_period_invalid",
        f"Period {period!r} is not implemented.",
    )


def _rounding(name: str):
    if name == "half_up":
        return ROUND_HALF_UP
    raise TimeError(
        "time_policy_invalid",
        f"money.rounding {name!r} is not implemented (expected half_up).",
    )


def quantize_money(value: Decimal, decimals: int, rounding: str) -> str:
    quantum = Decimal(1).scaleb(-int(decimals))
    return f"{value.quantize(quantum, rounding=_rounding(rounding)):.{int(decimals)}f}"


def parse_rate(text: str, *, decimals: int, rounding: str, max_multiplier: Decimal | None = None) -> str:
    """Non-negative decimal string, quantized. Blank stays blank (inherit)."""
    raw = (text or "").strip()
    if raw == "":
        return ""
    if "," in raw and "." not in raw:
        raw = raw.replace(",", ".")
    try:
        value = Decimal(raw)
    except InvalidOperation as exc:
        raise TimeError("time_rate_invalid", f"Rate {text!r} is not a number.") from exc
    if value < 0:
        raise TimeError("time_rate_invalid", "A rate cannot be negative.")
    if max_multiplier is not None and value > max_multiplier:
        raise TimeError(
            "time_rate_invalid",
            f"Multiplier {value} is above the configured maximum {max_multiplier}.",
        )
    return quantize_money(value, decimals, rounding)


def format_hours(minutes: int) -> str:
    """Decimal hours without trailing zeros: 90 -> ``1.5``, 60 -> ``1``."""
    hours = Decimal(int(minutes)) / Decimal(60)
    text = f"{hours:.2f}".rstrip("0").rstrip(".")
    return text or "0"


def parse_duration(text: str, *, increment: int, max_minutes: int) -> int:
    """Hours (``1.5`` or ``1,5``), ``H:MM``, ``1h30``, or ``90m`` -> minutes.

    Quantized to ``increment`` with half-up. Zero after quantization is refused.
    """
    raw = (text or "").strip().casefold().replace(" ", "")
    if not raw:
        raise TimeError("time_hours_empty", "Enter a duration.")
    if "," in raw and "." not in raw:
        raw = raw.replace(",", ".")
    minutes = _duration_to_minutes(raw)
    if minutes < 0:
        raise TimeError("time_hours_invalid", "A duration cannot be negative.")
    if increment < 1:
        raise TimeError("time_policy_invalid", "minute_increment must be at least 1.")
    steps = (minutes / Decimal(increment)).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    quantized = int(steps) * increment
    if quantized <= 0:
        raise TimeError("time_hours_empty", "That duration rounds down to zero.")
    if quantized > max_minutes:
        raise TimeError(
            "time_hours_too_long",
            f"One entry can be at most {format_hours(max_minutes)} hours "
            f"({max_minutes} minutes).",
        )
    return quantized


def _duration_to_minutes(raw: str) -> Decimal:
    match = _MINUTES.match(raw)
    if match:
        return Decimal(match.group(1))
    match = _HM.match(raw)
    if match:
        hours = Decimal(match.group(1))
        mins = Decimal(match.group(2) or "0")
        if mins >= 60:
            raise TimeError("time_hours_invalid", f"{raw!r} has 60 or more minutes.")
        return hours * 60 + mins
    match = _CLOCK.match(raw)
    if match:
        mins = int(match.group(2))
        if mins >= 60:
            raise TimeError("time_hours_invalid", f"{raw!r} has 60 or more minutes.")
        return Decimal(match.group(1)) * 60 + Decimal(mins)
    match = _HOURS.match(raw)
    if match:
        return Decimal(raw) * 60
    raise TimeError(
        "time_hours_invalid",
        f"Duration {raw!r} is not hours (1.5), H:MM (1:30), 1h30, or 90m.",
    )


def resolve_rates(
    *,
    rates: list[dict],
    project_slug: str,
    task_slug: str,
    cascade: list[str],
    settings_currency: str,
    rate_decimals: int,
    rounding: str,
    subproject_slug: str = "",
) -> dict:
    """Walk ``cascade`` and inherit blank sides from the next row.

    A sub-project row is tried before its parent inside the same cascade step.
    Returns bill_rate, cost_rate, currency, and which scope supplied each side
    (``task``, ``project``, ``default``, or ``none``).
    """
    by_key = {
        (row["scope"], row.get("project_slug") or "", row.get("task_slug") or ""): row
        for row in rates
    }
    leaf = subproject_slug or project_slug

    def rows_for(scope: str) -> list[dict]:
        found: list[dict] = []

        def add(key: tuple[str, str, str]) -> None:
            hit = by_key.get(key)
            if hit is not None and hit not in found:
                found.append(hit)

        if scope == "task":
            if leaf and task_slug:
                add(("task", leaf, task_slug))
            if subproject_slug and project_slug and task_slug:
                add(("task", project_slug, task_slug))
            return found
        if scope == "project":
            if subproject_slug:
                add(("project", subproject_slug, ""))
            if project_slug:
                add(("project", project_slug, ""))
            return found
        if scope == "default":
            add(("default", "", ""))
            return found
        raise TimeError("time_policy_invalid", f"Unknown rate cascade scope {scope!r}.")

    bill = ""
    cost = ""
    currency = ""
    bill_source = "none"
    cost_source = "none"
    for scope in cascade:
        for row in rows_for(scope):
            if not bill and (row.get("bill_rate") or ""):
                bill = str(row["bill_rate"])
                bill_source = scope
            if not cost and (row.get("cost_rate") or ""):
                cost = str(row["cost_rate"])
                cost_source = scope
            if not currency and (row.get("currency") or ""):
                currency = str(row["currency"])
    bill_q = parse_rate(bill or "0", decimals=rate_decimals, rounding=rounding)
    cost_q = parse_rate(cost or "0", decimals=rate_decimals, rounding=rounding)
    return {
        "bill_rate": bill_q,
        "cost_rate": cost_q,
        "currency": currency or settings_currency,
        "bill_source": bill_source if bill else "none",
        "cost_source": cost_source if cost else "none",
        "bill_unset": not bill,
        "cost_unset": not cost,
    }


def price_entry(
    *,
    minutes: int,
    bill_rate: str,
    cost_rate: str,
    multiplier: str,
    billable: bool,
    amount_decimals: int,
    rounding: str,
) -> dict:
    """Bill and cost amounts. A non-billable entry bills zero; cost still applies."""
    hours = Decimal(int(minutes)) / Decimal(60)
    mult = Decimal(multiplier or "0")
    bill = hours * Decimal(bill_rate or "0") * mult if billable else Decimal(0)
    cost = hours * Decimal(cost_rate or "0") * mult
    return {
        "bill_amount": quantize_money(bill, amount_decimals, rounding),
        "cost_amount": quantize_money(cost, amount_decimals, rounding),
    }


def sum_money(rows: list[tuple[str, str]], decimals: int, rounding: str) -> dict[str, str]:
    """``[(currency, amount)]`` -> totals. Currencies are never combined."""
    totals: dict[str, Decimal] = {}
    for currency, amount in rows:
        if not currency:
            continue
        totals[currency] = totals.get(currency, Decimal(0)) + Decimal(amount or "0")
    return {
        currency: quantize_money(value, decimals, rounding)
        for currency, value in sorted(totals.items())
    }


def formula_safe(value: object) -> str:
    """Stop a spreadsheet treating an exported cell as a formula."""
    text = "" if value is None else str(value)
    if text[:1] in ("=", "+", "@"):
        return "'" + text
    return text


def resolve_planned_end(
    started: datetime,
    *,
    clock: str | None,
    duration: str | None,
    zone,
    increment: int,
    max_minutes: int,
) -> datetime | None:
    """Turn one plan into an absolute end.

    ``clock`` is HH:MM in ``zone`` (the next day when that hour is not still
    ahead). ``duration`` is the same shapes as a logged entry (``1.5``,
    ``1:30``, ``90m``) added to the actual start. Both at once is refused.
    Neither means there is no plan.
    """
    clock_text = (clock or "").strip()
    duration_text = (duration or "").strip()
    if clock_text and duration_text:
        raise TimeError(
            "time_plan_both",
            "Enter a planned end as a clock time or as a length, not both.",
        )
    if not clock_text and not duration_text:
        return None
    if started.tzinfo is None:
        started = started.replace(tzinfo=UTC)
    if duration_text:
        minutes = parse_duration(duration_text, increment=increment, max_minutes=max_minutes)
        return started + timedelta(minutes=minutes)
    match = _PLAN_CLOCK.match(clock_text)
    hour = int(match.group(1)) if match else -1
    minute = int(match.group(2)) if match else -1
    if match is None or hour > 23 or minute > 59:
        raise TimeError(
            "time_plan_invalid",
            "A planned end clock time is HH:MM, such as 17:30.",
        )
    local = started.astimezone(zone)
    end_local = local.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if end_local <= local:
        end_local = end_local + timedelta(days=1)
    end = end_local.astimezone(UTC)
    span = int((end - started).total_seconds() // 60)
    if span > max_minutes:
        raise TimeError(
            "time_plan_too_long",
            f"A planned end can be at most {format_hours(max_minutes)} hours after the start.",
        )
    if span <= 0:
        raise TimeError("time_plan_invalid", "The planned end is not after the start.")
    return end


def resolve_started_at(now: datetime, *, clock: str | None, zone, max_minutes: int) -> datetime:
    """The instant a timer began.

    A blank clock is ``now``. ``HH:MM`` is that time today in ``zone``. It
    cannot be later than now, and it does not roll back to yesterday: an
    afternoon clock in the morning is a typo, not an overnight timer.
    """
    text = (clock or "").strip()
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    if not text:
        return now
    match = _PLAN_CLOCK.match(text)
    hour = int(match.group(1)) if match else -1
    minute = int(match.group(2)) if match else -1
    if match is None or hour > 23 or minute > 59:
        raise TimeError("time_start_invalid", "A start time is HH:MM, such as 08:15.")
    local_now = now.astimezone(zone)
    started_local = local_now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    started = started_local.astimezone(UTC)
    if started > now:
        raise TimeError(
            "time_start_ahead",
            "A start time cannot be later than now. Leave it blank to start from the current time.",
        )
    span = int((now - started).total_seconds() // 60)
    if span > max_minutes:
        raise TimeError(
            "time_start_too_early",
            f"A start time can be at most {format_hours(max_minutes)} hours before now.",
        )
    return started


def round_anchor(started: datetime, *, round_minutes: int, zone) -> datetime:
    """Where the first round on the clock began: the start, back to the last
    local minute that is a multiple of ``round_minutes``.

    A 30-minute round started at 09:10 began at 09:00, so the next one starts
    at 09:30. ``round_minutes`` divides 60, so every later round starts at the
    same minutes of every hour. The recorded time is not changed.
    """
    if started.tzinfo is None:
        started = started.replace(tzinfo=UTC)
    if round_minutes <= 0:
        return started
    local = started.astimezone(zone)
    minute = local.minute - local.minute % round_minutes
    return local.replace(minute=minute, second=0, microsecond=0).astimezone(UTC)


def next_clock_mark(now: datetime, *, step_minutes: int, zone) -> datetime:
    """The first local clock time after ``now`` on a ``step_minutes`` grid.

    ``step_minutes`` divides 60, so with 30 the marks are :00 and :30 of every
    hour: 10:12 gives 10:30, and 10:30 exactly gives 11:00.
    """
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    local = now.astimezone(zone)
    hour = local.replace(minute=0, second=0, microsecond=0)
    passed = local.minute // step_minutes + 1
    return (hour + timedelta(minutes=passed * step_minutes)).astimezone(UTC)


def period_end(
    now: datetime, *, anchor: datetime, focus_minutes: int, break_minutes: int,
    planned_end: datetime | None = None, stop_step_minutes: int = 0, zone=None,
) -> datetime:
    """When the period the timer is in ends.

    With a planned end still ahead, that is the planned end. With a stop step
    (the skill's ``timer_stop_step_minutes``), it is the next local clock mark
    on that grid. Otherwise it is the end of the work in the current round,
    or the end of the break when the timer is in one. Rounds count from
    ``anchor`` (the start, or the clock minute before it).
    """
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    if planned_end is not None and planned_end > now:
        return planned_end
    if stop_step_minutes > 0:
        return next_clock_mark(now, step_minutes=stop_step_minutes, zone=zone or UTC)
    focus = timedelta(minutes=max(1, focus_minutes))
    length = focus + timedelta(minutes=max(0, break_minutes))
    elapsed = max(timedelta(0), now - anchor)
    rounds = elapsed // length
    round_start = anchor + length * rounds
    work_end = round_start + focus
    if break_minutes <= 0 or now < work_end:
        return work_end
    return round_start + length


def elapsed_minutes(started: datetime, stopped: datetime, *, increment: int, max_minutes: int) -> int:
    seconds = (stopped - started).total_seconds()
    if seconds < 0:
        raise TimeError("time_timer_clock", "The timer stop is earlier than its start.")
    raw_minutes = Decimal(str(seconds)) / Decimal(60)
    steps = (raw_minutes / Decimal(increment)).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    quantized = int(steps) * increment
    if quantized <= 0:
        raise TimeError(
            "time_timer_too_short",
            "That timer is shorter than the minute grid. It is still running.",
        )
    if quantized > max_minutes:
        quantized = max_minutes
    return quantized


# Calendar weekday names. Which of them are working days is the skill's choice.
WEEKDAYS = (  # arch:deterministic — weekday identifiers, not user-facing copy
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)


def normalize_weekdays(names: list[str]) -> list[str]:
    """Ordered, unique weekday ids. An empty list or an unknown name is an error."""
    if not names:
        raise TimeError("time_working_days_invalid", "Choose at least one working day.")
    seen: set[str] = set()
    chosen: list[str] = []
    for name in names:
        key = str(name).strip().lower()
        if key not in WEEKDAYS:
            known = ", ".join(WEEKDAYS)
            raise TimeError(
                "time_working_days_invalid",
                f"Working day {key!r} must be one of: {known}.",
            )
        if key in seen:
            raise TimeError("time_working_days_invalid", f"Working day {key!r} is repeated.")
        seen.add(key)
        chosen.append(key)
    return chosen


def year_schedule(year: int, working_weekdays: list[str], holidays: dict[str, str]) -> list[dict]:
    """Days a year must cover: each working weekday.

    A holiday on a working day labels that one day. It does not add a second
    day. A holiday on a day off is not scheduled and does not add hours.
    """
    if year < 1 or year > 9999:
        raise TimeError("time_date_invalid", "Year must be a real calendar year.")
    working = set(normalize_weekdays(working_weekdays))
    start = date(year, 1, 1)
    end = date(year, 12, 31)
    days: list[dict] = []
    cursor = start
    while cursor <= end:
        iso = cursor.isoformat()
        holiday = (holidays.get(iso) or "").strip()
        weekday = WEEKDAYS[cursor.weekday()]
        if weekday in working:
            days.append({"date": iso, "weekday": weekday, "holiday": holiday})
        cursor += timedelta(days=1)
    return days


def easter_sunday(year: int) -> date:
    """Gregorian Easter Sunday. # arch:deterministic — computus, not a locale rule."""
    if year < 1 or year > 9999:
        raise TimeError("time_date_invalid", "Year must be a real calendar year.")
    # Anonymous Gregorian algorithm. Month and day come out of the divisions.
    century, year_in_century = divmod(year, 100)
    golden = year % 19
    century_leap, century_remain = divmod(century, 4)
    lunar_correction = (century + 8) // 25
    solar_correction = (century - lunar_correction + 1) // 3
    epact = (19 * golden + century - century_leap - solar_correction + 15) % 30
    year_leap, year_remain = divmod(year_in_century, 4)
    weekday_shift = (32 + 2 * century_remain + 2 * year_leap - epact - year_remain) % 7
    extra = (golden + 11 * epact + 22 * weekday_shift) // 451
    month, day_index = divmod(epact + weekday_shift - 7 * extra + 114, 31)
    return date(year, month, day_index + 1)


def expand_calendar(calendar: dict, year: int) -> list[dict]:
    """One year's holidays from a normalized calendar. Dates outside the year are dropped.

    A full day has ``minutes`` None. ``eve_of`` is the day before that holiday
    in the same expansion, so New Year's Eve is a fixed 31 December rather than
    the eve of 1 January (that eve falls in the previous year).
    """
    if year < 1 or year > 9999:
        raise TimeError("time_date_invalid", "Year must be a real calendar year.")
    easter = easter_sunday(year)
    placed: dict[str, dict] = {}
    located: dict[str, date] = {}
    eves: list[dict] = []
    for holiday in calendar["holidays"]:
        if holiday.get("eve_of"):
            eves.append(holiday)
            continue
        _place_holiday(placed, located, holiday, _holiday_date(holiday, year, easter), year)
    for holiday in eves:
        target = located.get(str(holiday["eve_of"]))
        if target is None:
            raise TimeError(
                "time_policy_invalid",
                f"Holiday {holiday['id']} is the eve of unknown {holiday['eve_of']!r}.",
            )
        _place_holiday(placed, located, holiday, target - timedelta(days=1), year)
    return [placed[key] for key in sorted(placed)]


def _holiday_date(holiday: dict, year: int, easter: date) -> date:
    """# arch:deterministic — the YAML names the rule; this only evaluates it."""
    if "easter_offset" in holiday:
        return easter + timedelta(days=int(holiday["easter_offset"]))
    if holiday.get("weekday"):
        return _weekday_in_window(holiday, year)
    try:
        return date(year, int(holiday["month"]), int(holiday["day"]))
    except ValueError as exc:
        raise TimeError(
            "time_policy_invalid",
            f"Holiday {holiday['id']} is not a real date in {year}.",
        ) from exc


def _weekday_in_window(holiday: dict, year: int) -> date:
    try:
        start = date(year, int(holiday["start_month"]), int(holiday["start_day"]))
        end = date(year, int(holiday["end_month"]), int(holiday["end_day"]))
    except ValueError as exc:
        raise TimeError(
            "time_policy_invalid",
            f"Holiday {holiday['id']} has a window that is not a real date in {year}.",
        ) from exc
    if end < start:
        raise TimeError(
            "time_policy_invalid",
            f"Holiday {holiday['id']} ends before it starts.",
        )
    want = WEEKDAYS.index(str(holiday["weekday"]))
    found: list[date] = []
    cursor = start
    while cursor <= end:
        if cursor.weekday() == want:
            found.append(cursor)
        cursor += timedelta(days=1)
    if len(found) != 1:
        raise TimeError(
            "time_policy_invalid",
            f"Holiday {holiday['id']} must fall on exactly one {holiday['weekday']} in {year}.",
        )
    return found[0]


def _place_holiday(
    placed: dict[str, dict], located: dict[str, date], holiday: dict, found: date, year: int,
) -> None:
    located[str(holiday["id"])] = found
    if found.year != year:
        return
    iso = found.isoformat()
    if iso in placed:
        raise TimeError(
            "time_policy_invalid",
            f"Holidays {placed[iso]['id']} and {holiday['id']} both fall on {iso}.",
        )
    placed[iso] = {
        "date": iso,
        "id": holiday["id"],
        "name": holiday["name"],
        "names": dict(holiday["names"]),
        "minutes": holiday.get("minutes"),
    }


def fill_day_targets(
    day_minutes: int,
    already: int,
    holiday_minutes: int | None,
    schedule_minutes: int | None,
) -> tuple[int, int]:
    """Minutes still to log as ``(holiday, normal day)``.

    ``holiday_minutes is None`` means the date is not a holiday. A number at
    least the day length is the whole day, so the normal day is not used.
    A smaller number is a partial holiday; the rest of the day comes from the
    schedule when one is set. ``schedule_minutes is None`` means there is no
    normal day. Minutes already on the day count toward the holiday first.
    """
    already = max(0, int(already))
    if holiday_minutes is None:
        if schedule_minutes is None:
            return (0, 0)
        return (0, max(0, int(schedule_minutes) - already))
    holiday_target = min(max(0, int(holiday_minutes)), day_minutes)
    holiday_got = min(already, holiday_target)
    holiday_need = holiday_target - holiday_got
    if holiday_target >= day_minutes:
        return (holiday_need, 0)
    if schedule_minutes is None:
        return (holiday_need, 0)
    work_target = min(int(schedule_minutes), day_minutes - holiday_target)
    work_got = already - holiday_got
    return (holiday_need, max(0, work_target - work_got))
