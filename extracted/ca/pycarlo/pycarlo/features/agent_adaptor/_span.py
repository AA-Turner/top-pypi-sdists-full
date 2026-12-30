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


@dataclass(frozen=True, kw_only=True)
class CostInputs:
    """The values AO's cost reads price a span from, written as ``montecarlo.cost.*``.

    Each field is left out when ``None``, which means "not reported". A real 0 is written
    and kept: pass ``new_input_tokens=0`` when every input token came from the cache.
    ``new_input_tokens`` are input tokens neither read from nor written to the prompt cache.
    Unlike the token counts on ``llm_call()``, cost inputs may go on any span.

    ``query_id`` is the warehouse query the span ran, which the cost reads join to the
    account's query cost; an empty one means "not given". Stamp each query id once, on the
    span that ran it. Cortex stamps it on the ``SystemExecuteSQLTool`` span only, not on
    its ``SqlExecution_SystemSQL`` child, or AO lists the query twice.

    AO can't tell which meaning a span's ``input_tokens`` has. A platform whose input count
    leaves out cache reads (Cortex) must pass ``new_input_tokens`` here, so cost reads don't
    subtract the cache reads a second time. Only such a platform passes the cache counts
    here: AO's thread view adds ``cache_read_input_tokens`` to the span's input tokens.
    """

    new_input_tokens: Optional[int] = None
    cache_read_input_tokens: Optional[int] = None
    cache_write_input_tokens: Optional[int] = None
    query_id: Optional[str] = None

    def __post_init__(self) -> None:
        for name in ("new_input_tokens", "cache_read_input_tokens", "cache_write_input_tokens"):
            optional_count(getattr(self, name), f"CostInputs.{name}")
        # An empty query id means "not given", as the export leaves it out.
        query_id = optional_text(self.query_id, "CostInputs.query_id", empty_as_none=True)
        object.__setattr__(self, "query_id", query_id)

    def attributes(self) -> Dict[str, Any]:
        return {
            c.COST_NEW_INPUT_TOKENS: self.new_input_tokens,
            c.COST_CACHE_READ_INPUT_TOKENS: self.cache_read_input_tokens,
            c.COST_CACHE_WRITE_INPUT_TOKENS: self.cache_write_input_tokens,
            c.COST_QUERY_ID: self.query_id,
        }


@dataclass(frozen=True)
class Trace:
    """One finished trace. ``spans`` are OTLP-JSON span objects, root first."""

    trace_id: str
    collected_ts: str
    spans: Tuple[Dict[str, Any], ...] = field(repr=False)


def optional_count(value: Any, name: str) -> Optional[int]:
    """A token count: a non-negative ``int`` (not ``bool``), or ``None`` when not given."""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise TraceOutputError(f"{name} must be a non-negative integer or None")
    return value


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


def conversation_attribute(value: Any) -> Optional[str]:
    """The ``gen_ai.conversation.id`` value, or ``None`` when the turn is in no conversation."""
    if value is None:
        return None
    result = text(value, "conversation_id")
    if not result.strip():
        raise TraceOutputError("conversation_id must not be only whitespace")
    return result


def common_attributes(
    *,
    conversation_id: Optional[str],
    source_agent_id: str,
    user_id: Optional[str],
    agent_version: Optional[str],
    agent_version_alias: Optional[str] = None,
    user_role: Optional[str] = None,
    workflow: Optional[str] = None,
) -> Dict[str, Any]:
    """Validate and return the per-span attributes every span carries."""
    return {
        c.CONVERSATION_ID: conversation_attribute(conversation_id),
        c.SOURCE_AGENT_ID: text(source_agent_id, "source_agent_id"),
        c.USER_ID: optional_text(user_id, "user_id"),
        c.AGENT_VERSION: optional_text(agent_version, "agent_version"),
        c.AGENT_VERSION_ALIAS: optional_text(agent_version_alias, "agent_version_alias"),
        c.USER_ROLE: optional_text(user_role, "user_role"),
        c.WORKFLOW: optional_text(workflow, "workflow"),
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
