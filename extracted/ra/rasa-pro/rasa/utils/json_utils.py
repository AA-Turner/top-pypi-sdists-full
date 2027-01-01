import dataclasses
import datetime
import json
import math
import sys
import uuid
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Text


class DecimalEncoder(json.JSONEncoder):
    """`json.JSONEncoder` that dumps `Decimal`s as `float`s."""

    def default(self, obj: Any) -> Any:
        """Get serializable object for `o`.

        Args:
            obj: Object to serialize.

        Returns:
            `obj` converted to `float` if `o` is a `Decimals`, else the base class
            `default()` method.
        """
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)


class SetEncoder(json.JSONEncoder):
    """`json.JSONEncoder` that dumps `set`s as `list`s."""

    def default(self, obj: Any) -> Any:
        if isinstance(obj, set):
            return list(obj)
        return super().default(obj)


def json_default(obj: Any) -> Any:
    """`default` hook for `json.dumps` that handles common non-JSON types.

    Covers the types `orjson` used to serialize natively, so callers moving to
    the standard library keep the same output: datetimes, dates and times
    (ISO 8601), UUIDs, enums, dataclass instances and numpy arrays and scalars.

    Args:
        obj: Object `json` could not serialize on its own.

    Returns:
        A JSON-serializable representation of `obj`.

    Raises:
        TypeError: If `obj` has no known JSON representation.
    """
    if isinstance(obj, (datetime.datetime, datetime.date, datetime.time)):
        return obj.isoformat()
    if isinstance(obj, uuid.UUID):
        return str(obj)
    if isinstance(obj, Enum):
        return obj.value
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        # Not `dataclasses.asdict`: it deep-copies every value, and fails on
        # values that cannot be copied. `json` calls this hook again for each
        # field value it cannot serialize, nested dataclasses included.
        return {
            field.name: getattr(obj, field.name) for field in dataclasses.fields(obj)
        }
    # Only look at numpy when it is already loaded: no numpy value can exist
    # otherwise, and importing it here would slow down every caller.
    numpy = sys.modules.get("numpy")
    if numpy is not None:
        if isinstance(obj, numpy.ndarray):
            if _is_low_precision_float(obj.dtype):
                # `tolist()` would widen each value to a 64-bit float with
                # extra digits, so convert element by element instead.
                if obj.ndim == 0:
                    return json_default(obj[()])
                return [json_default(item) for item in obj]
            return obj.tolist()
        if isinstance(obj, numpy.floating) and _is_low_precision_float(obj.dtype):
            # `item()` widens float32 0.1 to 0.10000000149011612. Its string
            # form is the shortest that round-trips: 0.1, as orjson wrote it.
            return float(str(obj))
        if isinstance(obj, numpy.generic):
            return obj.item()
    raise TypeError(f"{type(obj).__name__} object is not JSON serializable")


def _is_low_precision_float(dtype: Any) -> bool:
    """Whether `dtype` is a numpy float narrower than Python's 64-bit float."""
    return dtype.kind == "f" and dtype.itemsize < 8


def dumps_compact(obj: Any) -> str:
    """Serialize `obj` to a compact JSON string using the standard library.

    No whitespace between tokens and non-ASCII characters kept as is, the same
    shape `orjson.dumps(...).decode()` produced. NaN and Infinity are written as
    `null`, as orjson did: the `NaN` and `Infinity` tokens the standard library
    writes by default are not valid JSON, and a browser's `JSON.parse` rejects
    the whole message.

    Args:
        obj: Object to serialize. Types outside plain JSON go through
            `json_default`.

    Returns:
        The JSON string.
    """
    try:
        return _dumps_strict(obj)
    except ValueError:
        # Raised for NaN and Infinity. Rare, so only then pay for a second pass:
        # convert to plain JSON types, so numpy values are Python floats too.
        plain = json.loads(json.dumps(obj, default=json_default))
        return _dumps_strict(_replace_non_finite_floats(plain))


def _dumps_strict(obj: Any) -> str:
    """Serialize `obj` compactly, raising `ValueError` on NaN or Infinity."""
    return json.dumps(
        obj,
        default=json_default,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )


def _replace_non_finite_floats(value: Any) -> Any:
    """Return `value` with NaN and Infinity replaced by `None`, at any depth."""
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {key: _replace_non_finite_floats(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_replace_non_finite_floats(item) for item in value]
    return value


def replace_floats_with_decimals(obj: Any, round_digits: int = 9) -> Any:
    """Convert all instances in `obj` of `float` to `Decimal`.

    Args:
        obj: Input object.
        round_digits: Rounding precision of `Decimal` values.

    Returns:
        Input `obj` with all `float` types replaced by `Decimal`s rounded to
        `round_digits` decimal places.
    """

    def _float_to_rounded_decimal(s: Text) -> Decimal:
        return Decimal(s).quantize(Decimal(10) ** -round_digits)

    return json.loads(json.dumps(obj), parse_float=_float_to_rounded_decimal)


def replace_decimals_with_floats(obj: Any) -> Any:
    """Convert all instances in `obj` of `Decimal` to `float`.

    Args:
        obj: A `List` or `Dict` object.

    Returns:
        Input `obj` with all `Decimal` types replaced by `float`s.
    """
    return json.loads(json.dumps(obj, cls=DecimalEncoder))


def extract_values(data: Dict, keys: List[Text]) -> Dict:
    """Extracts values for given keys from a dictionary."""
    return {key: data.get(key) for key in keys if data.get(key)}
