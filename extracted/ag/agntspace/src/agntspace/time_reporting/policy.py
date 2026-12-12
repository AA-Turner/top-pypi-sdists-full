"""Load the time-reporting skill. Vault copy wins; the shipped YAML is the floor."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import yaml

from agntspace.time_reporting.calc import (
    WEEKDAYS,
    normalize_weekdays,
    parse_rate,
    valid_color,
    valid_slug,
)
from agntspace.time_reporting.errors import TimeError

_SKILL = "time-reporting"

# Periods the engine knows how to bound. The skill chooses which of these
# are offered. A name outside this tuple is a missing implementation.
_BUDGET_PERIODS = ("year", "quarter", "month", "week", "custom")  # arch:deterministic — engine capability, not a content rule

# Vault copies of policy.yaml written before budgets omit these keys.
# A key that is present always wins. These values match the shipped file.
_BUDGET_FLOOR = {  # arch:deterministic — migration floor for a pre-budget policy.yaml
    "budget_periods": list(_BUDGET_PERIODS),
    "budget_count_kinds": ["work", "overtime"],
    "budget_over_action": "warn",
    "code_budget_periods": ["year", "quarter", "month", "week"],
    "max_budget_minutes": 5_270_400,
    "max_budget_days": 3660,
}

# Vault copies written before a year frame omit these keys. A present key wins.
_YEAR_FLOOR = {  # arch:deterministic — migration floor for a pre-year-balance policy.yaml
    "hours_per_day": 8,
    "working_weekdays": ["monday", "tuesday", "wednesday", "thursday", "friday"],
    "year_cover_kinds": ["work", "absence"],
    "holiday_name_max": 200,
}
# Vault copies written before report v2 omit this key.
_REPORT_FLOOR = {  # arch:deterministic — migration floor for a pre-report-v2 policy.yaml
    "report_bucket_auto": {"day_max_days": 31, "week_max_days": 183},
}
# Vault copies written before the timer rounds omit these keys.
_TIMER_FLOOR = {  # arch:deterministic — migration floor for a pre-rounds policy.yaml
    "timer_focus_minutes": 25,
    "timer_break_minutes": 5,
    "timer_align_clock": False,
    "timer_presets": [{"id": "pomodoro", "focus": 25, "break": 5}],
    "timer_stop_step_minutes": 30,
}
# Structural bounds on one round, not a preference: a round longer than four
# hours is a planned end, not a round.
TIMER_FOCUS_RANGE = (1, 240)  # arch:deterministic — input bounds
TIMER_BREAK_RANGE = (0, 120)  # arch:deterministic — input bounds
# Rounds on the clock repeat inside the hour, so a round must divide 60.
CLOCK_PERIOD_MINUTES = 60  # arch:deterministic — minutes in an hour
_REQUIRED_POLICY = (  # arch:deterministic — required keys of the skill YAML, not a content rule
    "minute_increment",
    "max_minutes_per_entry",
    "warn_day_minutes",
    "max_report_days",
    "page_max",
    "note_max",
    "week_starts_on",
    "default_currency",
    "rate_cascade",
    "closed_project_statuses",
    "kinds",
    "max_multiplier",
    "money",
)


def bundled_config_dir() -> Path | None:
    """Shipped ``config/`` next to the package, or in the repo checkout."""
    here = Path(__file__).resolve()
    package_dir = here.parents[1] / "defaults" / "skills" / "core" / _SKILL / "config"
    if package_dir.is_dir():
        return package_dir
    for parent in here.parents:
        candidate = parent / "defaults" / "skills" / "core" / _SKILL / "config"
        if candidate.is_dir():
            return candidate
    return None


def load_time_config(skill_loader: object | None = None, config_dir: Path | None = None) -> dict:
    """Return policy, codes, and calendars, or raise ``TimeError``.

    A vault copy of ``calendars.yaml`` wins when it is a non-empty mapping.
    A missing vault file falls through to the shipped file. The shipped file
    is required. An old vault that has not copied it still boots.
    """
    policy_raw = _read("policy.yaml", skill_loader, config_dir)
    codes_raw = _read("time-codes.yaml", skill_loader, config_dir)
    calendars_raw = _read("calendars.yaml", skill_loader, config_dir)
    week_raw = _read("week.yaml", skill_loader, config_dir)
    policy = _normalize_policy(policy_raw)
    codes = _normalize_codes(codes_raw, policy)
    calendars = _normalize_calendars(calendars_raw, policy)
    week = _normalize_week(week_raw)
    return {"policy": policy, "codes": codes, "calendars": calendars, "week": week}


def _read(filename: str, skill_loader: object | None, config_dir: Path | None) -> dict:
    if skill_loader is not None:
        loader = getattr(skill_loader, "load_skill_config_file", None)
        if loader is not None:
            loaded = loader(_SKILL, filename)
            if isinstance(loaded, dict) and loaded:
                return loaded
    directory = config_dir or bundled_config_dir()
    if directory is None:
        raise TimeError(
            "time_policy_missing",
            f"time-reporting/{filename} is not in the vault or the install.",
        )
    path = directory / filename
    if not path.is_file():
        raise TimeError("time_policy_missing", f"Missing {path}.")
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise TimeError("time_policy_invalid", f"{filename} is not valid YAML: {exc}") from exc
    if not isinstance(loaded, dict):
        raise TimeError("time_policy_invalid", f"{filename} must be a mapping.")
    return loaded


def _normalize_policy(raw: dict) -> dict:
    missing = [key for key in _REQUIRED_POLICY if key not in raw]
    if missing:
        raise TimeError("time_policy_invalid", "policy.yaml is missing: " + ", ".join(missing))
    money = raw["money"]
    if not isinstance(money, dict):
        raise TimeError("time_policy_invalid", "policy.yaml money must be a mapping.")
    for key in ("rate_decimals", "amount_decimals", "rounding"):
        if key not in money:
            raise TimeError("time_policy_invalid", f"policy.yaml money.{key} is missing.")
    week = str(raw["week_starts_on"])
    if week not in ("monday", "sunday"):
        raise TimeError("time_policy_invalid", "week_starts_on must be monday or sunday.")
    cascade = raw["rate_cascade"]
    if not isinstance(cascade, list) or not cascade:
        raise TimeError("time_policy_invalid", "rate_cascade must be a non-empty list.")
    kinds = raw["kinds"]
    if not isinstance(kinds, list) or not kinds:
        raise TimeError("time_policy_invalid", "kinds must be a non-empty list.")
    closed = raw["closed_project_statuses"]
    if not isinstance(closed, list):
        raise TimeError("time_policy_invalid", "closed_project_statuses must be a list.")
    try:
        increment = int(raw["minute_increment"])
        max_entry = int(raw["max_minutes_per_entry"])
        warn_day = int(raw["warn_day_minutes"])
        max_report = int(raw["max_report_days"])
        page_max = int(raw["page_max"])
        note_max = int(raw["note_max"])
        rate_decimals = int(money["rate_decimals"])
        amount_decimals = int(money["amount_decimals"])
        max_multiplier = Decimal(str(raw["max_multiplier"]))
    except (TypeError, ValueError, ArithmeticError) as exc:
        raise TimeError("time_policy_invalid", f"policy.yaml has a non-numeric cap: {exc}") from exc
    if increment < 1 or max_entry < increment or warn_day < 1:
        raise TimeError("time_policy_invalid", "Duration caps must be positive.")
    if page_max < 1 or max_report < 1 or note_max < 1:
        raise TimeError("time_policy_invalid", "page_max, max_report_days, and note_max must be positive.")
    currency = str(raw["default_currency"]).strip().upper()
    if len(currency) != 3 or not currency.isalpha():
        raise TimeError("time_policy_invalid", "default_currency must be a 3-letter code.")
    budget = _budget_policy(raw, [str(item) for item in kinds])
    return {
        "minute_increment": increment,
        "max_minutes_per_entry": max_entry,
        "warn_day_minutes": warn_day,
        "max_report_days": max_report,
        "page_max": page_max,
        "note_max": note_max,
        "week_starts_on": week,
        "default_currency": currency,
        "rate_cascade": [str(item) for item in cascade],
        "closed_project_statuses": [str(item) for item in closed],
        "kinds": [str(item) for item in kinds],
        "max_multiplier": str(max_multiplier),
        "rate_decimals": rate_decimals,
        "amount_decimals": amount_decimals,
        "rounding": str(money["rounding"]),
        **budget,
        **_year_frame(raw, [str(item) for item in kinds]),
        "report_bucket_auto": _report_bucket_auto(raw),
        **_timer_rounds(raw),
        "weekdays": list(WEEKDAYS),
    }


def _budget_policy(raw: dict, kinds: list[str]) -> dict:
    """Normalize budget keys. A missing key uses the pre-budget floor."""
    periods = raw["budget_periods"] if "budget_periods" in raw else list(_BUDGET_FLOOR["budget_periods"])
    count_kinds = (
        raw["budget_count_kinds"] if "budget_count_kinds" in raw
        else list(_BUDGET_FLOOR["budget_count_kinds"])
    )
    action = raw["budget_over_action"] if "budget_over_action" in raw else _BUDGET_FLOOR["budget_over_action"]
    code_periods = (
        raw["code_budget_periods"] if "code_budget_periods" in raw
        else list(_BUDGET_FLOOR["code_budget_periods"])
    )
    if "max_budget_minutes" in raw:
        max_minutes = raw["max_budget_minutes"]
    else:
        max_minutes = _BUDGET_FLOOR["max_budget_minutes"]
    if "max_budget_days" in raw:
        max_days = raw["max_budget_days"]
    else:
        max_days = _BUDGET_FLOOR["max_budget_days"]
    if not isinstance(periods, list) or not periods:
        raise TimeError("time_policy_invalid", "budget_periods must be a non-empty list.")
    seen: set[str] = set()
    clean_periods: list[str] = []
    for item in periods:
        name = str(item)
        if name not in _BUDGET_PERIODS:
            known = ", ".join(_BUDGET_PERIODS)
            raise TimeError(
                "time_policy_invalid",
                f"budget period {name!r} is not implemented ({known}).",
            )
        if name in seen:
            raise TimeError("time_policy_invalid", f"budget period {name!r} is repeated.")
        seen.add(name)
        clean_periods.append(name)
    if not isinstance(count_kinds, list) or not count_kinds:
        raise TimeError("time_policy_invalid", "budget_count_kinds must be a non-empty list.")
    kind_set = set(kinds)
    clean_kinds: list[str] = []
    for item in count_kinds:
        name = str(item)
        if name not in kind_set:
            raise TimeError(
                "time_policy_invalid",
                f"budget_count_kinds entry {name!r} is not a time-code kind.",
            )
        if name not in clean_kinds:
            clean_kinds.append(name)
    if str(action) != "warn":
        raise TimeError(
            "time_policy_invalid",
            "budget_over_action must be warn. A budget does not hide logged hours.",
        )
    try:
        max_minutes_n = int(max_minutes)
        max_days_n = int(max_days)
    except (TypeError, ValueError) as exc:
        raise TimeError("time_policy_invalid", f"budget caps must be whole numbers: {exc}") from exc
    if max_minutes_n < 1 or max_days_n < 1:
        raise TimeError("time_policy_invalid", "max_budget_minutes and max_budget_days must be positive.")
    if not isinstance(code_periods, list) or not code_periods:
        raise TimeError("time_policy_invalid", "code_budget_periods must be a non-empty list.")
    clean_code_periods: list[str] = []
    for item in code_periods:
        name = str(item)
        if name == "custom" or name not in _BUDGET_PERIODS:
            known = ", ".join(period for period in _BUDGET_PERIODS if period != "custom")
            raise TimeError(
                "time_policy_invalid",
                f"A time-code limit period must be one of: {known}.",
            )
        if name not in clean_code_periods:
            clean_code_periods.append(name)
    return {
        "budget_periods": clean_periods,
        "budget_count_kinds": clean_kinds,
        "budget_over_action": "warn",
        "code_budget_periods": clean_code_periods,
        "max_budget_minutes": max_minutes_n,
        "max_budget_days": max_days_n,
    }


def _report_bucket_auto(raw: dict) -> dict:
    """How long a period may be before its chart counts weeks, then months."""
    block = raw["report_bucket_auto"] if "report_bucket_auto" in raw else _REPORT_FLOOR["report_bucket_auto"]
    if not isinstance(block, dict):
        raise TimeError("time_policy_invalid", "report_bucket_auto must be a mapping.")
    try:
        day_max = int(block["day_max_days"])
        week_max = int(block["week_max_days"])
    except (KeyError, TypeError, ValueError) as exc:
        raise TimeError(
            "time_policy_invalid",
            f"report_bucket_auto needs whole-number day_max_days and week_max_days: {exc}",
        ) from exc
    if day_max < 1 or week_max < day_max:
        raise TimeError("time_policy_invalid", "report_bucket_auto: 1 <= day_max_days <= week_max_days.")
    return {"day_max_days": day_max, "week_max_days": week_max}


def _year_frame(raw: dict, kinds: list[str]) -> dict:
    """Hours in a working day, which weekdays count, and which kinds cover a day."""
    hours = raw["hours_per_day"] if "hours_per_day" in raw else _YEAR_FLOOR["hours_per_day"]
    weekdays = raw["working_weekdays"] if "working_weekdays" in raw else list(_YEAR_FLOOR["working_weekdays"])
    cover = raw["year_cover_kinds"] if "year_cover_kinds" in raw else list(_YEAR_FLOOR["year_cover_kinds"])
    name_max = raw["holiday_name_max"] if "holiday_name_max" in raw else _YEAR_FLOOR["holiday_name_max"]
    try:
        hours_n = int(hours)
        name_max_n = int(name_max)
    except (TypeError, ValueError) as exc:
        raise TimeError("time_policy_invalid", f"Year frame caps must be whole numbers: {exc}") from exc
    if hours_n < 1 or hours_n > 24:
        raise TimeError("time_policy_invalid", "hours_per_day must be from 1 to 24.")
    if name_max_n < 1:
        raise TimeError("time_policy_invalid", "holiday_name_max must be positive.")
    if not isinstance(weekdays, list) or not weekdays:
        raise TimeError("time_policy_invalid", "working_weekdays must be a non-empty list.")
    try:
        clean_days = normalize_weekdays([str(item) for item in weekdays])
    except TimeError as exc:
        raise TimeError("time_policy_invalid", exc.message) from exc
    if not isinstance(cover, list) or not cover:
        raise TimeError("time_policy_invalid", "year_cover_kinds must be a non-empty list.")
    kind_set = set(kinds)
    clean_cover: list[str] = []
    for item in cover:
        name = str(item)
        if name not in kind_set:
            raise TimeError(
                "time_policy_invalid",
                f"year_cover_kinds entry {name!r} is not a time-code kind.",
            )
        if name not in clean_cover:
            clean_cover.append(name)
    return {
        "hours_per_day": hours_n,
        "working_weekdays": clean_days,
        "year_cover_kinds": clean_cover,
        "holiday_name_max": name_max_n,
    }


def timer_round(focus: object, rest: object, *, code: str = "time_timer_round_invalid") -> tuple[int, int]:
    """One round's work and break minutes, checked against the round bounds."""
    try:
        focus_n = int(str(focus).strip())
        rest_n = int(str(rest).strip())
    except (TypeError, ValueError) as exc:
        raise TimeError(code, "Timer rounds are whole minutes, such as 25 and 5.") from exc
    low, high = TIMER_FOCUS_RANGE
    if focus_n < low or focus_n > high:
        raise TimeError(code, f"A round's work time must be from {low} to {high} minutes.")
    low, high = TIMER_BREAK_RANGE
    if rest_n < low or rest_n > high:
        raise TimeError(code, f"A break must be from {low} to {high} minutes.")
    return focus_n, rest_n


def round_fits_clock(focus: int, rest: int) -> bool:
    """True when rounds of this length can start at the same minutes every hour."""
    length = focus + rest
    return length > 0 and CLOCK_PERIOD_MINUTES % length == 0


def _timer_rounds(raw: dict) -> dict:
    """The default round, its presets, and whether rounds follow the clock."""
    focus = raw["timer_focus_minutes"] if "timer_focus_minutes" in raw else _TIMER_FLOOR["timer_focus_minutes"]
    rest = raw["timer_break_minutes"] if "timer_break_minutes" in raw else _TIMER_FLOOR["timer_break_minutes"]
    focus_n, rest_n = timer_round(focus, rest, code="time_policy_invalid")
    align = raw["timer_align_clock"] if "timer_align_clock" in raw else _TIMER_FLOOR["timer_align_clock"]
    if not isinstance(align, bool):
        raise TimeError("time_policy_invalid", "timer_align_clock must be true or false.")
    if align and not round_fits_clock(focus_n, rest_n):
        raise TimeError(
            "time_policy_invalid",
            "timer_align_clock needs a round (work + break) that divides 60 minutes.",
        )
    presets_raw = raw["timer_presets"] if "timer_presets" in raw else _TIMER_FLOOR["timer_presets"]
    if not isinstance(presets_raw, list) or not presets_raw:
        raise TimeError("time_policy_invalid", "timer_presets must be a non-empty list.")
    presets: list[dict] = []
    seen: set[str] = set()
    for item in presets_raw:
        if not isinstance(item, dict) or not str(item.get("id") or "").strip():
            raise TimeError("time_policy_invalid", "Each timer preset needs an id, focus and break.")
        preset_id = str(item["id"]).strip()
        if preset_id in seen:
            raise TimeError("time_policy_invalid", f"Timer preset {preset_id!r} is listed twice.")
        seen.add(preset_id)
        p_focus, p_rest = timer_round(item.get("focus"), item.get("break"), code="time_policy_invalid")
        presets.append({
            "id": preset_id,
            "focus_minutes": p_focus,
            "break_minutes": p_rest,
            "fits_clock": round_fits_clock(p_focus, p_rest),
        })
    step = raw["timer_stop_step_minutes"] if "timer_stop_step_minutes" in raw else _TIMER_FLOOR["timer_stop_step_minutes"]
    if isinstance(step, bool) or not isinstance(step, int) or step < 0 or (step and CLOCK_PERIOD_MINUTES % step):
        raise TimeError(
            "time_policy_invalid",
            "timer_stop_step_minutes must be 0 or a whole number of minutes that divides 60.",
        )
    return {
        "timer_focus_minutes": focus_n,
        "timer_break_minutes": rest_n,
        "timer_align_clock": align,
        "timer_presets": presets,
        "timer_stop_step_minutes": step,
    }


_WEEK_FLOOR = {  # arch:deterministic — migration floor for a vault without week.yaml keys
    "reminder": {
        "enabled": True,
        "asks": [
            {"weekday": "friday", "week": "current", "include_today_after_hour": 16},
            {"weekday": "monday", "week": "previous", "include_today_after_hour": None},
        ],
    },
    "calendar_drafts": {
        "include_all_day": False,
        "skip_categories": ["birthday", "anniversary"],
        "min_minutes": 1,
        "max_days": 31,
    },
}


def _normalize_week(raw: dict) -> dict:
    """Reminder asks and which calendar events can become a time draft."""
    reminder_raw = raw.get("reminder", _WEEK_FLOOR["reminder"])
    drafts_raw = raw.get("calendar_drafts", _WEEK_FLOOR["calendar_drafts"])
    if not isinstance(reminder_raw, dict) or not isinstance(drafts_raw, dict):
        raise TimeError("time_policy_invalid", "week.yaml reminder and calendar_drafts must be mappings.")
    enabled = reminder_raw.get("enabled", True)
    if not isinstance(enabled, bool):
        raise TimeError("time_policy_invalid", "week.yaml reminder.enabled must be true or false.")
    asks_raw = reminder_raw.get("asks", _WEEK_FLOOR["reminder"]["asks"])
    if not isinstance(asks_raw, list) or not asks_raw:
        raise TimeError("time_policy_invalid", "week.yaml reminder.asks must be a non-empty list.")
    asks: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for index, ask in enumerate(asks_raw):
        if not isinstance(ask, dict):
            raise TimeError("time_policy_invalid", f"Reminder ask #{index + 1} is not a mapping.")
        weekday = str(ask.get("weekday") or "").strip().lower()
        week = str(ask.get("week") or "").strip().lower()
        if weekday not in WEEKDAYS:
            raise TimeError("time_policy_invalid", f"Reminder weekday {weekday!r} is not a weekday.")
        if week not in {"current", "previous"}:
            raise TimeError("time_policy_invalid", f"Reminder week {week!r} must be current or previous.")
        if (weekday, week) in seen:
            raise TimeError("time_policy_invalid", f"Reminder {weekday} {week} is listed twice.")
        seen.add((weekday, week))
        hour = ask.get("include_today_after_hour")
        if hour is None:
            clean_hour = None
        else:
            try:
                clean_hour = int(hour)
            except (TypeError, ValueError) as exc:
                raise TimeError(
                    "time_policy_invalid",
                    "include_today_after_hour must be an hour from 0 to 23.",
                ) from exc
            if clean_hour < 0 or clean_hour > 23:
                raise TimeError(
                    "time_policy_invalid",
                    "include_today_after_hour must be an hour from 0 to 23.",
                )
        asks.append({
            "weekday": weekday,
            "week": week,
            "include_today_after_hour": clean_hour,
        })
    include_all_day = drafts_raw.get("include_all_day", False)
    if not isinstance(include_all_day, bool):
        raise TimeError("time_policy_invalid", "calendar_drafts.include_all_day must be true or false.")
    categories = drafts_raw.get("skip_categories", _WEEK_FLOOR["calendar_drafts"]["skip_categories"])
    if not isinstance(categories, list) or not all(isinstance(item, str) and item.strip() for item in categories):
        raise TimeError("time_policy_invalid", "calendar_drafts.skip_categories must be a list of names.")
    try:
        min_minutes = int(drafts_raw.get("min_minutes", 1))
        max_days = int(drafts_raw.get("max_days", 31))
    except (TypeError, ValueError) as exc:
        raise TimeError("time_policy_invalid", "calendar_drafts limits must be whole numbers.") from exc
    if min_minutes < 1 or max_days < 1 or max_days > 366:
        raise TimeError("time_policy_invalid", "calendar_drafts limits are out of range.")
    return {
        "reminder": {"enabled": enabled, "asks": asks},
        "calendar_drafts": {
            "include_all_day": include_all_day,
            "skip_categories": [item.strip().casefold() for item in categories],
            "min_minutes": min_minutes,
            "max_days": max_days,
        },
    }


def _normalize_codes(raw: dict, policy: dict) -> list[dict]:
    rows = raw.get("codes")
    if not isinstance(rows, list) or not rows:
        raise TimeError("time_policy_invalid", "time-codes.yaml codes must be a non-empty list.")
    kinds = set(policy["kinds"])
    seen: set[str] = set()
    out: list[dict] = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise TimeError("time_policy_invalid", f"Time code #{index + 1} is not a mapping.")
        slug = str(row.get("slug") or "").strip()
        if slug in seen or not valid_slug(slug):
            raise TimeError("time_policy_invalid", f"Time code slug {slug!r} is missing, repeated, or not a slug.")
        seen.add(slug)
        kind = str(row.get("kind") or "")
        if kind not in kinds:
            raise TimeError("time_policy_invalid", f"Time code {slug} has kind {kind!r}.")
        names = row.get("names") if isinstance(row.get("names"), dict) else {}
        name = str(names.get("en") or row.get("name") or slug).strip()
        if not name:
            raise TimeError("time_policy_invalid", f"Time code {slug} has no name.")
        color = str(row.get("color") or "")
        if not valid_color(color):
            raise TimeError("time_policy_invalid", f"Time code {slug} color {color!r} is not #RRGGBB.")
        multiplier = parse_rate(
            str(row.get("multiplier")),
            decimals=4,
            rounding=policy["rounding"],
            max_multiplier=Decimal(policy["max_multiplier"]),
        )
        if multiplier == "":
            raise TimeError("time_policy_invalid", f"Time code {slug} needs a multiplier.")
        out.append({
            "slug": slug,
            "name": name,
            "names": {str(k): str(v) for k, v in names.items() if v},
            "kind": kind,
            "multiplier": multiplier,
            "billable": bool(row.get("billable")),
            "requires_project": bool(row.get("requires_project")),
            "color": color,
            "sort_order": int(row.get("sort_order") or (index + 1) * 10),
        })
    return out


def _normalize_calendars(raw: dict, policy: dict) -> list[dict]:
    """Country calendars. The dates are rules. The year is expanded later."""
    rows = raw.get("calendars")
    if not isinstance(rows, list):
        raise TimeError("time_policy_invalid", "calendars.yaml needs a calendars list.")
    calendars: list[dict] = []
    seen: set[str] = set()
    cap = int(policy["max_minutes_per_entry"])
    for row in rows:
        if not isinstance(row, dict):
            raise TimeError("time_policy_invalid", "A calendar must be a mapping.")
        calendar_id = str(row.get("id") or "").strip()
        if calendar_id in seen or not valid_slug(calendar_id):
            raise TimeError(
                "time_policy_invalid",
                f"Calendar id {calendar_id!r} is missing, repeated, or not a slug.",
            )
        seen.add(calendar_id)
        names = row.get("names") if isinstance(row.get("names"), dict) else {}
        clean_names = {str(key): str(value).strip() for key, value in names.items() if str(value).strip()}
        if not clean_names.get("en"):
            raise TimeError("time_policy_invalid", f"Calendar {calendar_id} needs names.en.")
        holiday_code = str(row.get("holiday_code") or "holiday").strip()
        if not valid_slug(holiday_code):
            raise TimeError(
                "time_policy_invalid",
                f"Calendar {calendar_id} holiday_code {holiday_code!r} is not a slug.",
            )
        holidays = _normalize_holiday_rules(calendar_id, row.get("holidays"), cap)
        calendars.append({
            "id": calendar_id,
            "name": clean_names["en"],
            "names": clean_names,
            "holiday_code": holiday_code,
            "holidays": holidays,
        })
    return calendars


def _normalize_holiday_rules(calendar_id: str, rows: object, cap: int) -> list[dict]:
    if not isinstance(rows, list) or not rows:
        raise TimeError("time_policy_invalid", f"Calendar {calendar_id} needs holidays.")
    holidays: list[dict] = []
    seen: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            raise TimeError("time_policy_invalid", f"A holiday in {calendar_id} must be a mapping.")
        holiday_id = str(row.get("id") or "").strip()
        if holiday_id in seen or not valid_slug(holiday_id):
            raise TimeError(
                "time_policy_invalid",
                f"Holiday id {holiday_id!r} in {calendar_id} is missing, repeated, or not a slug.",
            )
        seen.add(holiday_id)
        names = row.get("names") if isinstance(row.get("names"), dict) else {}
        clean_names = {str(key): str(value).strip() for key, value in names.items() if str(value).strip()}
        if not clean_names.get("en"):
            raise TimeError("time_policy_invalid", f"Holiday {holiday_id} needs names.en.")
        rule = _holiday_rule(calendar_id, holiday_id, row)
        minutes = row.get("minutes")
        if minutes is not None:
            try:
                minutes = int(minutes)
            except (TypeError, ValueError) as exc:
                raise TimeError(
                    "time_policy_invalid",
                    f"Holiday {holiday_id} minutes must be a whole number.",
                ) from exc
            if minutes <= 0 or minutes > cap:
                raise TimeError(
                    "time_policy_invalid",
                    f"Holiday {holiday_id} minutes must be from 1 to {cap}.",
                )
        holidays.append({
            "id": holiday_id,
            "name": clean_names["en"],
            "names": clean_names,
            "minutes": minutes,
            **rule,
        })
    eves = {item["id"] for item in holidays if item.get("eve_of")}
    known = {item["id"] for item in holidays}
    for item in holidays:
        target = item.get("eve_of")
        if not target:
            continue
        if target not in known or target in eves or target == item["id"]:
            raise TimeError(
                "time_policy_invalid",
                f"Holiday {item['id']} is the eve of {target!r}, which is not a dated holiday.",
            )
    return holidays


def _holiday_rule(calendar_id: str, holiday_id: str, row: dict) -> dict:
    """Exactly one way to place the date. The year is not known yet."""
    fixed = "month" in row or "day" in row
    easter = "easter_offset" in row
    window = any(key in row for key in ("weekday", "start_month", "start_day", "end_month", "end_day"))
    eve = "eve_of" in row
    chosen = [name for name, flag in (
        ("date", fixed), ("easter", easter), ("weekday", window), ("eve", eve),
    ) if flag]
    if len(chosen) != 1:
        raise TimeError(
            "time_policy_invalid",
            f"Holiday {holiday_id} in {calendar_id} needs one of a date, an Easter offset, a weekday window, or an eve.",
        )
    if fixed:
        try:
            month = int(row["month"])
            day = int(row["day"])
        except (KeyError, TypeError, ValueError) as exc:
            raise TimeError(
                "time_policy_invalid",
                f"Holiday {holiday_id} needs a month and a day.",
            ) from exc
        if month < 1 or month > 12 or day < 1 or day > 31:
            raise TimeError("time_policy_invalid", f"Holiday {holiday_id} is not a real month and day.")
        return {"month": month, "day": day}
    if easter:
        try:
            offset = int(row["easter_offset"])
        except (TypeError, ValueError) as exc:
            raise TimeError(
                "time_policy_invalid",
                f"Holiday {holiday_id} Easter offset must be a whole number of days.",
            ) from exc
        if offset < -366 or offset > 366:
            raise TimeError("time_policy_invalid", f"Holiday {holiday_id} Easter offset is out of range.")
        return {"easter_offset": offset}
    if window:
        weekday = str(row.get("weekday") or "").strip().lower()
        if weekday not in WEEKDAYS:
            raise TimeError(
                "time_policy_invalid",
                f"Holiday {holiday_id} weekday must be one of: {', '.join(WEEKDAYS)}.",
            )
        try:
            start_month = int(row["start_month"])
            start_day = int(row["start_day"])
            end_month = int(row["end_month"])
            end_day = int(row["end_day"])
        except (KeyError, TypeError, ValueError) as exc:
            raise TimeError(
                "time_policy_invalid",
                f"Holiday {holiday_id} needs the start and end of its weekday window.",
            ) from exc
        return {
            "weekday": weekday,
            "start_month": start_month,
            "start_day": start_day,
            "end_month": end_month,
            "end_day": end_day,
        }
    target = str(row.get("eve_of") or "").strip()
    if not valid_slug(target):
        raise TimeError("time_policy_invalid", f"Holiday {holiday_id} eve_of is not a holiday id.")
    return {"eve_of": target}
