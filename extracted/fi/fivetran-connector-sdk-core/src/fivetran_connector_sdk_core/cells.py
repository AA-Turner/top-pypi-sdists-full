"""What a row's cells are and which DuckDB type each column gets.

A cell arrives as text (a number, boolean, date and string all look alike), JSON text, bytes or a float. A declared column
gets its declared type; any other column gets the type its values suggest, and falls back to text.
"""
import base64
import decimal
import json
import math
import struct
import sys

from fivetran_connector_sdk_core.constants import (
    CELL_BINARY, CELL_DOUBLE, CELL_FLOAT, CELL_JSON, CELL_NULL, CELL_SCALAR, DATE_PATTERN, DATETIME_PATTERN, DECIMAL_PATTERN,
    DECLARED_TYPES, FLOAT_PATTERN, INT64_RANGE, INTEGER_PATTERN, MOMENT_TYPES, NUMBER_TYPES, TIME_PATTERN)
from fivetran_connector_sdk_core.errors import SdkException
from fivetran_connector_sdk_core.model import DataType


class Json(str):
    """A cell that holds JSON text."""


class Single(float):
    """A float the connector sent as a Java float (a Python float); `text` is what it sent."""
    text = None


class Double(float):
    """A float the connector sent as a Java double (a column declared DOUBLE); `text` is what it sent."""
    text = None


def _decode_scalar(name: str, payload: bytes, stripped: list = None) -> str:
    """The text of a scalar cell with its null characters removed. The column name is added to `stripped` if any were removed."""
    text = payload.decode("utf-8")
    if stripped is not None and "\x00" in text:
        stripped.append(name)
    return text.replace("\x00", "")  # Core removes the null characters of a string


def _decode_float(kind: str, payload: bytes):
    """A `Single` for a Java float or a `Double` for a Java double, keeping the literal the connector sent in `text`."""
    literal = payload.decode("utf-8")
    number = (Single if kind == CELL_FLOAT else Double)(literal)
    number.text = literal
    return number


def _decode_cell(name: str, cell: bytes, stripped: list = None):
    """The value of one cell, decoded by the kind byte it starts with. Raises `SdkException` for an empty or unknown cell."""
    if not cell:
        raise SdkException(f"Empty row_data value for column: {name}")
    kind, payload = cell[0], cell[1:]
    if kind == CELL_NULL:
        return None
    if kind == CELL_SCALAR:
        return _decode_scalar(name, payload, stripped)
    if kind == CELL_JSON:
        return Json(payload.decode("utf-8"))
    if kind == CELL_BINARY:
        return bytes(payload)
    if kind in (CELL_FLOAT, CELL_DOUBLE):
        return _decode_float(kind, payload)
    raise SdkException(f"Failed to parse {kind:x} for column: {name}")


def decode_row_data(row_data: dict, stripped: list = None) -> dict:
    """The cells of a record: None, text, `Json`, bytes or a float. The names of the columns whose text had null characters,
    which are removed, are added to `stripped`."""
    cells = {}
    for name, cell in row_data.items():
        cells[name] = _decode_cell(name, cell, stripped)
    return cells


def declared_type(column):
    """The DuckDB type of a declared column, or None if the schema gave it no type."""
    if column.type is DataType.DECIMAL:
        precision = min(max(column.decimal.precision, 1), 38)
        return f"DECIMAL({precision},{min(column.decimal.scale, precision)})"
    return DECLARED_TYPES.get(column.type)


def _text_type(value: str):
    """The type the Java tester gives a piece of text, or None for an empty string, which gives no column.

    Booleans are true, false, t and f in any case. An integer has no plus sign and, unless it is negative, no leading
    zeros. A float needs a decimal point (it may have an exponent), or is exactly NaN or Infinity. A timestamp may end in
    Z or an offset with a colon, but an offset needs the T separator. Everything else is text."""
    if value == "":
        return None
    if value.lower() in ("true", "false", "t", "f"):
        return "BOOLEAN"
    if INTEGER_PATTERN.fullmatch(value):
        return _integer_type(value)
    if value in ("NaN", "Infinity"):
        return "DOUBLE"
    if FLOAT_PATTERN.fullmatch(value):
        return "DOUBLE" if math.isfinite(float(value)) else "VARCHAR"
    match = DATE_PATTERN.fullmatch(value)
    if match:
        return "DATE" if _valid_date(*match.groups()[:3]) else "VARCHAR"
    match = DATETIME_PATTERN.fullmatch(value)
    if match:
        return _datetime_type(match.groups())
    return "VARCHAR"


def _integer_type(value: str) -> str:
    """BIGINT if the integer fits in 64 bits, else text. A leading zero makes it text, since it is not a plain number."""
    digits = value.lstrip("-")
    if not value.startswith("-") and len(digits) > 1 and digits[0] == "0":
        return "VARCHAR"
    return "BIGINT" if int(value) in INT64_RANGE else "VARCHAR"


def _datetime_type(groups) -> str:
    """TIMESTAMP, or TIMESTAMP WITH TIME ZONE when it has an offset. An invalid date or time, or an offset after a space, is text."""
    year, month, day, separator, time = groups
    time_match = TIME_PATTERN.fullmatch(time)
    if time_match is None:
        return "VARCHAR"
    hour, minute, second, offset = time_match.groups()
    if not _valid_date(year, month, day) or int(hour) > 23 or int(minute) > 59 or int(second or 0) > 59:
        return "VARCHAR"
    if offset and separator == " ":
        return "VARCHAR"
    return "TIMESTAMP WITH TIME ZONE" if offset else "TIMESTAMP"


def _valid_date(year, month, day) -> bool:
    year, month, day = int(year), int(month), int(day)
    leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
    days = [31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    return 1 <= month <= 12 and 1 <= day <= days[month - 1]


def merge(a: str, b: str) -> str:
    """The type that holds both (Core's `leastCommonSupertype`): JSON takes anything, numbers widen along
    boolean < integer < float < double, dates widen to timestamps and then to timestamps with a time zone, and any other
    pair becomes text."""
    if a == b:
        return a
    if "JSON" in (a, b):
        return "JSON"
    for order in (NUMBER_TYPES, MOMENT_TYPES):
        if a in order and b in order:
            return max(a, b, key=order.index)
    return "VARCHAR"


def value_type(value):
    """The type of one cell, or None if it says nothing (a null or an empty string)."""
    if value is None:
        return None
    if isinstance(value, Json):
        return "JSON"
    if isinstance(value, bytes):
        return "BLOB"
    if isinstance(value, Single):
        return "FLOAT"
    if isinstance(value, float):
        return "DOUBLE"
    return _text_type(value)


def _as_float32(value: float) -> float:
    """The nearest 32-bit float to `value`, or an infinity of the same sign if it is too large for 32 bits."""
    try:
        return struct.unpack("f", struct.pack("f", value))[0]
    except OverflowError:
        return math.copysign(math.inf, value)


def _shortest_float32_digits(value: float) -> str:
    """The shortest exponent form of `value`, a 32-bit float, that reads back as the same 32-bit number."""
    return next(s for s in (f"{abs(value):.{n}e}" for n in range(9)) if _as_float32(float(s)) == abs(value))


def _java_digits_text(digits: str, exponent: int) -> str:
    """Decimal notation for exponents from -3 to 6, otherwise `d.dddE<exponent>`."""
    if -3 <= exponent < 7:
        whole = digits[:exponent + 1].ljust(exponent + 1, "0") if exponent >= 0 else "0"
        fraction = (digits[exponent + 1:] if exponent >= 0 else "0" * (-exponent - 1) + digits) or "0"
        return f"{whole}.{fraction}"
    return f"{digits[0]}.{digits[1:] or '0'}E{exponent}"


def java_float_text(value: float) -> str:
    """How Java writes a float (a `Single`) or a double as text, `Float.toString` and `Double.toString`: the shortest digits
    that read back as the same number, decimal from 0.001 up to 10 million and `1.0E22` outside that."""
    if math.isnan(value):
        return "NaN"
    single = isinstance(value, Single)  # the connector sent a Java float: 32 bits
    if single:
        value = _as_float32(value)
    if math.isinf(value):
        return "Infinity" if value > 0 else "-Infinity"
    if value == 0:
        return "-0.0" if math.copysign(1, value) < 0 else "0.0"
    if single:
        shortest = _shortest_float32_digits(value)
    else:
        shortest = repr(abs(value))
    number = decimal.Decimal(shortest).normalize()
    digits, exponent = "".join(map(str, number.as_tuple().digits)), number.adjusted()
    return ("-" if value < 0 else "") + _java_digits_text(digits, exponent)


def stage_text(value, kind: str):
    """The text to load into a column of type `kind` for a cell, or None for NULL. This is how Core converts a value to
    the column's type: JSON takes text as a JSON string and a float as a number, a boolean becomes 1 or 0 in a number
    column, bytes are base64, NaN is NULL, and an empty string is NULL unless the column is text. A float that is too
    small to be normal becomes 0.0, and a decimal is rounded to its scale or, if it has too many digits before the point,
    NULL (Core's value limiter)."""
    text = _convert(value, kind)
    if text is None or isinstance(value, bytes):
        return text
    if kind in ("FLOAT", "DOUBLE"):
        return _limit_float(text, kind)
    if DECIMAL_PATTERN.fullmatch(kind):
        return _limit_decimal(text, kind)
    return text


def null_reason(value, kind: str):
    """Why a cell that has a value is staged as NULL, when the core is the one that makes it NULL: "NaN" or "too many digits"
    (before the point of a decimal). None for an empty string, which is NULL in any column that is not text."""
    if (isinstance(value, float) and math.isnan(value)) or (kind in ("FLOAT", "DOUBLE") and value == "NaN"):
        return "NaN"
    if DECIMAL_PATTERN.fullmatch(kind) and value != "":
        return "too many digits"
    return None


_SMALLEST_NORMAL = {"FLOAT": 1.1754943508222875e-38, "DOUBLE": sys.float_info.min}


def _limit_float(text: str, kind: str):
    """Core's `FloatLimitingStrategy` and `DoubleLimitingStrategy`: a value smaller than the smallest normal number,
    which includes -0.0, is stored as 0.0."""
    try:
        number = float(text)
        if kind == "FLOAT":
            number = struct.unpack("f", struct.pack("f", number))[0]
    except (ValueError, OverflowError):
        return text
    if number == 0 and math.copysign(1, number) > 0:
        return text  # a plain zero stays as it was written
    return "0.0" if abs(number) < _SMALLEST_NORMAL[kind] else text


def _limit_decimal(text: str, kind: str):
    """Core's `BigDecimalLimitingStrategy`: more digits after the point than the scale are rounded half up; more digits
    before it than the column holds make the value NULL. Text that is not a number is left for the load to refuse."""
    precision, scale = map(int, DECIMAL_PATTERN.fullmatch(kind).groups())
    try:
        number = decimal.Decimal(text)
    except decimal.InvalidOperation:
        return text
    if not number.is_finite():
        return text
    if number and number.adjusted() + 1 > max(precision - scale, 0):
        return None
    if -number.as_tuple().exponent > scale:
        with decimal.localcontext() as context:
            context.prec = 100
            return format(number.quantize(decimal.Decimal(1).scaleb(-scale), rounding=decimal.ROUND_HALF_UP), "f")
    return text


def _convert_float(value: float, kind: str):
    if math.isnan(value):
        return None
    if kind in ("VARCHAR", "JSON"):
        return java_float_text(value)
    return value.text if getattr(value, "text", None) else repr(value)


def _convert_bytes(value: bytes, kind: str):
    text = base64.b64encode(value).decode("ascii")
    return json.dumps(text, ensure_ascii=False) if kind == "JSON" else text


def _convert_text(value, kind: str):
    if value == "":
        return value if kind == "VARCHAR" else None
    if kind == "JSON":
        return str(value) if isinstance(value, Json) else json.dumps(value, ensure_ascii=False)
    lowered = value.lower()
    if kind in NUMBER_TYPES[1:] and lowered in ("true", "t", "false", "f"):
        return "1" if lowered in ("true", "t") else "0"
    if kind in ("FLOAT", "DOUBLE") and value == "NaN":
        return None
    return value


def _convert(value, kind: str):
    """What `stage_text` writes for a cell before the limits of the column apply."""
    if value is None:
        return None
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return _convert_float(value, kind)
    if isinstance(value, bytes):
        return _convert_bytes(value, kind)
    return _convert_text(value, kind)
