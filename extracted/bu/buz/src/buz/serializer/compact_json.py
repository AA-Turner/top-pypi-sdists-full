from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from datetime import date, datetime, time
from enum import Enum
from typing import Any
from uuid import UUID


def to_compact_json_bytes(data: Any) -> bytes:
    """Serialize with the standard library, in the same compact format as `orjson.dumps`.

    `orjson.dumps` can write out of bounds when deeply nested arrays close together (CVE-2026-120506).
    The bytes differ from orjson for floats in scientific notation (`1e+20`, not `1e20`) and for `NaN` and the
    infinities, which orjson writes as `null`.
    """
    return json.dumps(data, default=_serialize_value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _serialize_value(value: Any) -> Any:
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    if isinstance(value, Enum):
        return value.value
    if is_dataclass(value) and not isinstance(value, type):
        return asdict(value)
    raise TypeError(f"Type {type(value)} not serializable")
