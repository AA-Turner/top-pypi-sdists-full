import re
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Literal, NamedTuple, Optional, Tuple

from dlt.common import Decimal
from dlt.common.schema.typing import TColumnType

TReflectionLevel = Literal["full", "full_with_precision"]

TValueConverter = Callable[[str], Any]

COLUMN_TYPE_HINTS = ("data_type", "precision", "scale", "timezone")
"""Column hints that make up the loaded type of a column."""

SESSION_STATEMENTS: Tuple[str, ...] = (
    # first: setting NLS_CALENDAR resets NLS_DATE_FORMAT to the default
    "ALTER SESSION SET NLS_CALENDAR = 'GREGORIAN'",
    # signed years: without the sign MINE_VALUE formats a year BC like the same year AD
    "ALTER SESSION SET NLS_DATE_FORMAT = 'SYYYY-MM-DD HH24:MI:SS'",
    "ALTER SESSION SET NLS_TIMESTAMP_FORMAT = 'SYYYY-MM-DD HH24:MI:SS.FF6'",
    "ALTER SESSION SET NLS_TIMESTAMP_TZ_FORMAT = 'SYYYY-MM-DD HH24:MI:SS.FF6TZH:TZM'",
    "ALTER SESSION SET NLS_NUMERIC_CHARACTERS = '.,'",
    "ALTER SESSION SET TIME_ZONE = '+00:00'",
)
"""MINE_VALUE formats values with the session settings, the converters parse only these."""

_INTERVAL_YM = re.compile(r"([+-])(\d+)-(\d+)")
_INTERVAL_DS = re.compile(r"([+-])(\d+) (\d+):(\d+):(\d+(?:\.\d+)?)")

_TIMESTAMP = re.compile(r"^TIMESTAMP(?:\((\d)\))?( WITH (LOCAL )?TIME ZONE)?$")
# UROWID is not listed: MINE_VALUE returns NULL for it, so it must be excluded
_KINDS: Dict[str, str] = {
    "NUMBER": "number",
    "FLOAT": "double",
    "BINARY_FLOAT": "double",
    "BINARY_DOUBLE": "double",
    "VARCHAR2": "text",
    "NVARCHAR2": "text",
    "CHAR": "text",
    "NCHAR": "text",
    "DATE": "date",
    "RAW": "raw",
    "ROWID": "rowid",
}
TABLE_UNSUPPORTED_TYPES = frozenset({"BOOLEAN"})
"""Types that make LogMiner return every change of their table as UNSUPPORTED (23ai)."""
MAX_TIMESTAMP_PRECISION = 6
"""Python datetimes hold microseconds, finer Oracle fractions are cut."""


class OracleColumn(NamedTuple):
    name: str
    data_type: str
    precision: Optional[int] = None
    scale: Optional[int] = None
    length: Optional[int] = None
    nullable: bool = True


def column_kind(column: OracleColumn) -> str:
    match = _TIMESTAMP.match(column.data_type)
    if match:
        if match.group(3):
            return "timestamp_ltz"
        return "timestamp_tz" if match.group(2) else "timestamp"
    if column.data_type.startswith("INTERVAL YEAR"):
        return "interval_ym"
    if column.data_type.startswith("INTERVAL DAY"):
        return "interval_ds"
    return _KINDS.get(column.data_type, "unsupported")


def is_supported(column: OracleColumn) -> bool:
    """Tells if MINE_VALUE can read the column: LOBs, LONG, XML, JSON and objects it cannot."""
    return column_kind(column) != "unsupported"


def _timestamp_precision(column: OracleColumn) -> int:
    if column.data_type == "DATE":
        return 0
    match = _TIMESTAMP.match(column.data_type)
    if match and match.group(1) is not None:
        digits = int(match.group(1))
    else:
        digits = 6 if column.scale is None else column.scale
    return min(digits, MAX_TIMESTAMP_PRECISION)


def _int_bits(digits: int) -> int:
    if digits <= 4:
        return 16
    return 32 if digits <= 9 else 64


def _number_type(column: OracleColumn, with_precision: bool) -> TColumnType:
    precision, scale = column.precision, column.scale
    if precision is None and scale is None:
        return {"data_type": "decimal"}
    # INTEGER is NUMBER(*,0): no precision, scale 0
    precision = 38 if precision is None else precision
    scale = 0 if scale is None else scale
    if scale < 0:
        return {"data_type": "decimal", "precision": precision - scale, "scale": 0}
    if scale == 0 and precision <= 18:
        if with_precision:
            return {"data_type": "bigint", "precision": _int_bits(precision)}
        return {"data_type": "bigint"}
    return {"data_type": "decimal", "precision": max(precision, scale), "scale": scale}


def to_dlt_column_type(
    column: OracleColumn, reflection_level: TReflectionLevel = "full"
) -> TColumnType:
    """Maps an Oracle column to a dlt column type, the same for snapshot and replication.

    `full` leaves out text lengths and integer sizes, so later changes of them fit.
    RAW never has a length.
    """
    kind = column_kind(column)
    with_precision = reflection_level == "full_with_precision"
    if kind == "number":
        return _number_type(column, with_precision)
    if kind == "double":
        return {"data_type": "double"}
    if kind == "raw":
        # a length makes pyarrow use fixed_size_binary, which rejects shorter values
        return {"data_type": "binary"}
    if kind == "text":
        if with_precision and column.length:
            return {"data_type": "text", "precision": column.length}
        return {"data_type": "text"}
    if kind in ("date", "timestamp", "timestamp_tz", "timestamp_ltz"):
        return {
            "data_type": "timestamp",
            "timezone": kind in ("timestamp_tz", "timestamp_ltz"),
            "precision": _timestamp_precision(column),
        }
    return {"data_type": "text"}


def column_type_fits(
    existing: TColumnType, column: OracleColumn, decimal_precision: Tuple[int, int]
) -> bool:
    """Tells if every value of `column` fits a destination column of the `existing` type.

    A decimal without precision or scale has the destination default `decimal_precision`.
    """
    new = to_dlt_column_type(column, "full_with_precision")
    data_type = existing.get("data_type")
    if new["data_type"] == "bigint" and data_type == "decimal":
        # an integer NUMBER(p,0) fits a decimal with p integer digits
        precision, scale = existing.get("precision"), existing.get("scale")
        precision = decimal_precision[0] if precision is None else precision
        scale = decimal_precision[1] if scale is None else scale
        return (column.precision or 38) <= precision - scale
    if data_type != new["data_type"]:
        return False
    precision = existing.get("precision")
    if data_type == "bigint":
        return new.get("precision", 64) <= (precision or 64)
    if data_type == "decimal":
        scale = existing.get("scale")
        precision = decimal_precision[0] if precision is None else precision
        scale = decimal_precision[1] if scale is None else scale
        if "precision" not in new:
            # unbounded NUMBER fits only the default column created for it
            return (precision, scale) == tuple(decimal_precision)
        return new["scale"] <= scale and new["precision"] - new["scale"] <= precision - scale
    if data_type in ("text", "binary"):
        return precision is None or new.get("precision", precision + 1) <= precision
    if data_type == "timestamp":
        if existing.get("timezone", True) != new.get("timezone", True):
            return False
        return precision is None or new["precision"] <= precision
    return True


def format_column_type(column: TColumnType) -> str:
    """Formats a dlt column type for messages, ie. `decimal(10,2)`."""
    params = [str(column[h]) for h in ("precision", "scale") if column.get(h) is not None]  # type: ignore[literal-required]
    formatted = column["data_type"] + (f"({','.join(params)})" if params else "")
    if column["data_type"] == "timestamp" and column.get("timezone") is False:
        formatted += " without time zone"
    return formatted


_LENGTH_TYPES = frozenset({"VARCHAR2", "NVARCHAR2", "CHAR", "NCHAR", "RAW"})


def format_oracle_type(column: OracleColumn) -> str:
    """Formats an Oracle column type for messages, ie. `NUMBER(12,4)`."""
    if column.data_type == "NUMBER" and column.precision is not None:
        return f"NUMBER({column.precision},{column.scale or 0})"
    if column.data_type == "FLOAT" and column.precision is not None:
        return f"FLOAT({column.precision})"
    if column.data_type in _LENGTH_TYPES and column.length:
        return f"{column.data_type}({column.length})"
    return column.data_type


SIGNED_YEAR_KINDS = frozenset({"date", "timestamp", "timestamp_tz", "timestamp_ltz"})
"""Kinds whose text starts with a signed year: a space before years AD, a minus before years BC."""


def _parse_signed(value: str) -> datetime:
    """Parses date and time text with a signed year, raises for years BC."""
    if value.startswith("-"):
        # python datetimes start at 1 AD
        raise ValueError(f"year before 1 AD: {value!r}")
    return datetime.fromisoformat(value.removeprefix(" "))


def _to_timestamp(value: str) -> datetime:
    # DATE and TIMESTAMP have no time zone, they load into columns without one
    return _parse_signed(value)


def to_timestamp_tz(value: str) -> datetime:
    parsed = _parse_signed(value)
    if parsed.tzinfo is None:
        # naive text would be read as the host's local time
        raise ValueError(f"timestamp without a UTC offset: {value!r}")
    return parsed.astimezone(timezone.utc)


def _to_timestamp_ltz(value: str) -> datetime:
    # the session time zone is UTC
    return _parse_signed(value).replace(tzinfo=timezone.utc)


def _to_interval_ym(value: str) -> str:
    match = _INTERVAL_YM.fullmatch(value)
    if not match:
        raise ValueError(f"not an INTERVAL YEAR TO MONTH: {value!r}")
    sign, years, months = match.groups()
    return f"{'-' if sign == '-' else ''}P{int(years)}Y{int(months)}M"


def _to_interval_ds(value: str) -> str:
    match = _INTERVAL_DS.fullmatch(value)
    if not match:
        raise ValueError(f"not an INTERVAL DAY TO SECOND: {value!r}")
    sign, days, hours, minutes, seconds = match.groups()
    seconds_text = format(Decimal(seconds).normalize(), "f")
    return f"{'-' if sign == '-' else ''}P{int(days)}DT{int(hours)}H{int(minutes)}M{seconds_text}S"


def get_value_converter(column: OracleColumn) -> TValueConverter:
    """Returns the function that converts the MINE_VALUE text of `column` to a Python value."""
    kind = column_kind(column)
    if kind == "number":
        return int if to_dlt_column_type(column)["data_type"] == "bigint" else Decimal
    converters: Dict[str, TValueConverter] = {
        "double": float,
        "date": _to_timestamp,
        "timestamp": _to_timestamp,
        "timestamp_tz": to_timestamp_tz,
        "timestamp_ltz": _to_timestamp_ltz,
        "raw": bytes.fromhex,
        "interval_ym": _to_interval_ym,
        "interval_ds": _to_interval_ds,
    }
    return converters.get(kind, str)
