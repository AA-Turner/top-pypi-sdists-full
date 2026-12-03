"""Internal pieces shared by ``TraceBuilder`` and ``user_feedback``."""

from dataclasses import dataclass, field
from typing import Any, Dict, Mapping, Optional, Tuple

from pycarlo.features.agent_adaptor import constants as c
from pycarlo.features.agent_adaptor.encoding import (
    Timestamp,
    check_utf8,
    encode_attributes,
    to_unix_nanos,
)
from pycarlo.features.agent_adaptor.errors import TraceOutputError
from pycarlo.features.agent_adaptor.ids import is_scoped_id


@dataclass(frozen=True)
class SpanError:
    """A failed step: becomes status ERROR plus an ``exception`` event."""

    type: str
    message: str

    def __post_init__(self) -> None:
        if not isinstance(self.type, str) or not self.type:
            raise TraceOutputError("SpanError.type must be a non-empty string")
        if not isinstance(self.message, str):
            raise TraceOutputError("SpanError.message must be a string")
        check_utf8(self.type, "SpanError.type")
        check_utf8(self.message, "SpanError.message")


@dataclass(frozen=True)
class Trace:
    """One finished trace. ``spans`` are OTLP-JSON span objects, root first."""

    trace_id: str
    collected_ts: str
    spans: Tuple[Dict[str, Any], ...] = field(repr=False)


def text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value:
        raise TraceOutputError(f"{name} must be a non-empty string")
    return check_utf8(value, name)


def optional_text(value: Any, name: str, *, empty_as_none: bool = False) -> Optional[str]:
    """``None`` stays ``None``. With ``empty_as_none``, ``""`` also means "not given".

    Identity fields (``user_id``, ``agent_version``) keep rejecting ``""``: an empty value
    there usually means a broken source mapping, which should fail loudly.
    """
    if value is None or (empty_as_none and value == ""):
        return None
    return text(value, name)


def timestamp(value: Timestamp, name: str) -> int:
    """UTC nanoseconds, rejecting values before 2000-01-01 (milliseconds passed as nanos)."""
    nanos = to_unix_nanos(value, name)
    if nanos < c.MIN_TIMESTAMP_NANOS:
        raise TraceOutputError(
            f"{name} is before 2000-01-01; pass nanoseconds, not seconds or milliseconds"
        )
    return nanos


def validate_conversation_id(value: Any) -> str:
    if not is_scoped_id(value):
        raise TraceOutputError(
            "conversation_id must look like <platform>:<tenant>:<source conversation id>"
        )
    return check_utf8(value, "conversation_id")


def common_attributes(
    *,
    conversation_id: str,
    source_agent_id: str,
    user_id: Optional[str],
    agent_version: Optional[str],
) -> Dict[str, Any]:
    """Validate and return the per-span attributes every span carries."""
    return {
        c.CONVERSATION_ID: validate_conversation_id(conversation_id),
        c.SOURCE_AGENT_ID: text(source_agent_id, "source_agent_id"),
        c.USER_ID: optional_text(user_id, "user_id"),
        c.AGENT_VERSION: optional_text(agent_version, "agent_version"),
    }


def span_dict(
    *,
    trace_id: str,
    span_id: str,
    parent_span_id: Optional[str],
    name: str,
    start: int,
    end: int,
    attributes: Mapping[str, Any],
    status: Optional[Dict[str, Any]],
    error: Optional[SpanError],
) -> Dict[str, Any]:
    """One OTLP-JSON span. ``error`` overrides ``status`` and adds an exception event."""
    result: Dict[str, Any] = {"traceId": trace_id, "spanId": span_id}
    if parent_span_id is not None:
        result["parentSpanId"] = parent_span_id
    result.update(
        {
            "name": name,
            "kind": c.SPAN_KIND_INTERNAL,
            "startTimeUnixNano": str(start),
            "endTimeUnixNano": str(end),
        }
    )
    if status is not None:
        result["status"] = status
    result["attributes"] = encode_attributes(attributes)
    if error is not None:
        result["status"] = {"code": c.STATUS_CODE_ERROR, "message": error.message}
        result["events"] = [
            {
                "name": "exception",
                "timeUnixNano": str(end),
                "attributes": encode_attributes(
                    {"exception.type": error.type, "exception.message": error.message}
                ),
            }
        ]
    return result
