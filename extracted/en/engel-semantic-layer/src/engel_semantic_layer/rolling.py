"""Calendar boundaries and SQL frames for query-time rolling comparisons."""

from __future__ import annotations

from datetime import date, timedelta

from .models import RollingComparison


# A source bucket must fit wholly inside the comparison window.
GRAINS_BY_UNIT = {
    "day": {"daily"},
    "week": {"daily", "weekly"},
    "month": {"daily", "monthly"},
}
MAX_PERIODS = {"day": 366, "week": 52, "month": 12}
ORDER_BY_UNIT = {
    "day": "UNIX_DATE(time)",
    "week": "DATE_DIFF(time, DATE '0001-01-01', WEEK(MONDAY))",
    "month": "EXTRACT(YEAR FROM time) * 12 + EXTRACT(MONTH FROM time)",
}


def comparison_column(window: RollingComparison) -> str:
    suffix = f"_{window.aggregation}" if window.aggregation else ""
    return f"rolling_{window.periods}_{window.unit}{suffix}"


def validate_windows(windows: list[RollingComparison], grain: str | None, start: date) -> None:
    if len(windows) > 4:
        raise ValueError("rollingComparisons accepts at most four windows")
    if (grain == "weekly" and start.weekday() != 0) or (grain == "monthly" and start.day != 1):
        raise ValueError("rollingComparisons requires fromDate aligned to timeGrain")
    columns = set()
    for window in windows:
        if grain not in GRAINS_BY_UNIT.get(window.unit, set()):
            raise ValueError(f"rollingComparisons does not support {window.unit!r} with timeGrain={grain!r}")
        if type(window.periods) is not int or not 1 <= window.periods <= MAX_PERIODS[window.unit]:
            raise ValueError(f"rollingComparisons periods must be 1–{MAX_PERIODS[window.unit]} for {window.unit}")
        if window.aggregation not in {None, "sum", "average"}:
            raise ValueError("rollingComparisons aggregation must be sum or average")
        column = comparison_column(window)
        if column in columns:
            raise ValueError(f"Duplicate rolling comparison: {column}")
        columns.add(column)


def window_start(start: date, window: RollingComparison) -> date:
    if window.unit == "day":
        return start - timedelta(days=window.periods)
    if window.unit == "week":
        return start - timedelta(days=start.weekday(), weeks=window.periods)
    month_index = start.year * 12 + start.month - 1 - window.periods
    year, month = divmod(month_index, 12)
    return date(year, month + 1, 1)


def window_frame(unit: str, periods: int, dimensions: list[str], *, include_current: bool = False) -> str:
    partition = f"PARTITION BY {', '.join(dimensions)} " if dimensions else ""
    first = periods - 1 if include_current else periods
    last = "CURRENT ROW" if include_current else "1 PRECEDING"
    return f"{partition}ORDER BY {ORDER_BY_UNIT[unit]} RANGE BETWEEN {first} PRECEDING AND {last}"


def rolling_ratio(numerator: str, denominator: str, frame: str, empty_count_columns: tuple[str, ...] = ()) -> str:
    def total(column: str) -> str:
        expression = f"SUM({column}) OVER ({frame})"
        return f"COALESCE({expression}, 0)" if column in empty_count_columns else expression

    return f"SAFE_DIVIDE({total(numerator)}, NULLIF({total(denominator)}, 0))"
