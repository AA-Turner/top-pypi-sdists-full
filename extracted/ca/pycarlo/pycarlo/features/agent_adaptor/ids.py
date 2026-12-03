"""Deterministic trace and span ids.

The id function matches the Agentforce converter in the MC Data Collector
(``lambdas/transformers/platform_trace_export/agentforce.py``) byte for byte, so traces
built with these helpers keep Agentforce's existing ids.
"""

import hashlib
import re
from typing import Union

from pycarlo.features.agent_adaptor.encoding import canonical_json, check_utf8
from pycarlo.features.agent_adaptor.errors import TraceOutputError

TRACE_ID_LENGTH = 32
SPAN_ID_LENGTH = 16

IdPart = Union[str, int]

_TRACE_ID = re.compile(r"[0-9a-f]{32}")
_SPAN_ID = re.compile(r"[0-9a-f]{16}")


def _hash(parts: tuple, length: int) -> str:
    if not parts:
        raise TraceOutputError("An id needs at least one part")
    for part in parts:
        # bool is an int subclass but serializes as true/false; reject it to keep ids stable.
        if isinstance(part, bool) or not isinstance(part, (str, int)):
            raise TraceOutputError("Id parts must be strings or integers")
    try:
        payload = canonical_json(parts)
    except ValueError:
        # An int too long for str() (Python 3.11+). Don't chain: the text holds the value.
        raise TraceOutputError("Id parts must be strings or integers that fit in JSON") from None
    return hashlib.sha256(check_utf8(payload, "Id parts").encode()).hexdigest()[:length]


def trace_id(*parts: IdPart) -> str:
    """32-hex trace id: SHA-256 over the JSON list of ``parts``, truncated.

    Scope the parts to the source tenant, for example
    ``trace_id(org_id, agent_api_name, interaction_id)``.
    """
    return _hash(parts, TRACE_ID_LENGTH)


def span_id(*parts: IdPart) -> str:
    """16-hex span id: SHA-256 over the JSON list of ``parts``, truncated.

    Where the source has no span id, hash the conversation id, turn index, and step index.
    """
    return _hash(parts, SPAN_ID_LENGTH)


def scoped_id(platform: str, tenant: str, source_id: str) -> str:
    """``<platform>:<tenant>:<source id>``, the shape of ``gen_ai.conversation.id``."""
    for name, value in (("platform", platform), ("tenant", tenant), ("source_id", source_id)):
        if not isinstance(value, str) or not value:
            raise TraceOutputError(f"{name} must be a non-empty string")
    for name, value in (("platform", platform), ("tenant", tenant)):
        if ":" in value:
            raise TraceOutputError(f"{name} must not contain ':'")
    return f"{platform}:{tenant}:{source_id}"


def is_scoped_id(value: object) -> bool:
    if not isinstance(value, str):
        return False
    parts = value.split(":", 2)
    return len(parts) == 3 and all(parts)


def validate_trace_id(value: object, field: str = "trace_id") -> str:
    if not isinstance(value, str) or not _TRACE_ID.fullmatch(value) or int(value, 16) == 0:
        raise TraceOutputError(f"{field} must be 32 lowercase hex characters and not all zero")
    return value


def validate_span_id(value: object, field: str = "span_id") -> str:
    if not isinstance(value, str) or not _SPAN_ID.fullmatch(value) or int(value, 16) == 0:
        raise TraceOutputError(f"{field} must be 16 lowercase hex characters and not all zero")
    return value
