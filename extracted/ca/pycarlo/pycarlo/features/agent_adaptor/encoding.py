"""Canonical JSON, timestamps, and OTLP-JSON attribute values."""

import json
import math
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Mapping, Optional, Sequence, Union

from pycarlo.features.agent_adaptor.errors import TraceOutputError

Scalar = Union[str, bool, int, float]
AttributeValue = Union[Scalar, Sequence[Scalar]]
Timestamp = Union[int, datetime]

_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
_NANOS = 1_000_000_000
_INT64_MIN, _INT64_MAX = -(2**63), 2**63 - 1
_ISO = re.compile(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d{1,9}))?(Z|[+-]\d{2}:\d{2})")


def canonical_json(value: Any) -> str:
    """Compact JSON with sorted keys and raw UTF-8, as the Agentforce converter writes it.

    Same value in, same string out, which keeps ids and message attributes byte-identical.
    """
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )


def check_utf8(value: str, name: str) -> str:
    """Return ``value`` if it encodes as UTF-8.

    Lone surrogates, which ``json.loads`` keeps, don't. They would fail later, when the
    output is written.
    """
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        # Don't chain: the original exception text contains the value.
        raise TraceOutputError(f"{name} must be valid Unicode") from None
    return value


def to_unix_nanos(value: Timestamp, field: str = "timestamp") -> int:
    """UTC nanoseconds since the epoch from an int (already nanoseconds) or an aware datetime.

    Naive datetimes are rejected: the adaptor must decide which zone a source column with no
    time zone is in, and says so by attaching the zone.
    """
    if isinstance(value, bool):
        raise TraceOutputError(f"{field} must be nanoseconds or an aware datetime")
    if isinstance(value, int):
        if value < 0:
            raise TraceOutputError(f"{field} must not be before the epoch")
        if value > _INT64_MAX:
            raise TraceOutputError(f"{field} is too far in the future")
        return value
    if isinstance(value, datetime):
        if value.tzinfo is None or value.utcoffset() is None:
            raise TraceOutputError(f"{field} must be timezone-aware")
        delta = value - _EPOCH
        nanos = (delta.days * 86400 + delta.seconds) * _NANOS + delta.microseconds * 1000
        if nanos < 0:
            raise TraceOutputError(f"{field} must not be before the epoch")
        if nanos > _INT64_MAX:
            raise TraceOutputError(f"{field} is too far in the future")
        return nanos
    raise TraceOutputError(f"{field} must be nanoseconds or an aware datetime")


def parse_timestamp(text: str, field: str = "timestamp") -> int:
    """UTC nanoseconds from ISO-8601 text with a zone, keeping up to 9 fractional digits.

    ``datetime`` stops at microseconds; this keeps full source precision.
    """
    match = _ISO.fullmatch(text) if isinstance(text, str) else None
    if not match:
        raise TraceOutputError(f"{field} must be ISO-8601 with a time zone")
    try:
        parsed = datetime.fromisoformat(match[1] + match[3].replace("Z", "+00:00"))
    except ValueError:
        parsed = None
    if parsed is None:
        raise TraceOutputError(f"{field} is not a valid date and time")
    nanos = to_unix_nanos(parsed, field) + int((match[2] or "").ljust(9, "0"))
    return to_unix_nanos(nanos, field)  # the fraction can carry it past the int64 limit


def format_timestamp(nanos: int) -> str:
    """Fixed-width ISO-8601 UTC with nine fractional digits and ``Z``.

    Matches the Agentforce converter's ``montecarlo.collected_ts``, for example
    ``2026-01-01T00:00:03.123456789Z``.
    """
    seconds, fraction = divmod(to_unix_nanos(nanos), _NANOS)
    whole = _EPOCH + timedelta(seconds=seconds)
    return f"{whole:%Y-%m-%dT%H:%M:%S}.{fraction:09d}Z"


def _scalar(value: Any, key: str) -> Dict[str, Any]:
    if isinstance(value, bool):
        return {"boolValue": value}
    if isinstance(value, int):
        if not _INT64_MIN <= value <= _INT64_MAX:
            raise TraceOutputError(f"Attribute {key} does not fit in a 64-bit integer")
        # OTLP-JSON encodes int64 as a decimal string.
        return {"intValue": str(value)}
    if isinstance(value, float):
        if not math.isfinite(value):
            raise TraceOutputError(f"Attribute {key} must be a finite number")
        return {"doubleValue": value}
    if isinstance(value, str):
        return {"stringValue": check_utf8(value, f"Attribute {key}")}
    raise TraceOutputError(f"Attribute {key} has an unsupported type: {type(value).__name__}")


def encode_value(value: Any, key: str) -> Dict[str, Any]:
    """One OTLP-JSON ``AnyValue``. Lists and tuples of scalars become ``arrayValue``."""
    if isinstance(value, (list, tuple)):
        return {"arrayValue": {"values": [_scalar(item, key) for item in value]}}
    return _scalar(value, key)


def encode_attributes(values: Mapping[str, Optional[Any]]) -> List[Dict[str, Any]]:
    """OTLP-JSON ``KeyValue`` list, sorted by key. ``None`` values are left out."""
    return [
        {"key": key, "value": encode_value(value, key)}
        for key, value in sorted(values.items())
        if value is not None
    ]
