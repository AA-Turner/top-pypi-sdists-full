"""Versioned, model-independent trajectory and supervision facts."""

from enum import Enum


SCHEMA_VERSION = "1.1.0"
SUPPORTED_SCHEMA_VERSIONS = ("1.0.0", SCHEMA_VERSION)


class FinishReason(str, Enum):
    """Observed generation boundary, after protocol and capture validation."""

    STOP = "stop"
    TOOL_CALLS = "tool_calls"
    LENGTH = "length"
    CONTEXT_LIMIT = "context_limit"
    STOP_SEQUENCE = "stop_sequence"
    CONTENT_FILTER = "content_filter"
    REFUSAL = "refusal"
    PAUSE_TURN = "pause_turn"
    INCOMPLETE = "incomplete"
    INTERRUPTED = "interrupted"
    UNKNOWN = "unknown"


class Unrepresentable(ValueError):
    """An observed call cannot be faithfully represented by the trajectory schema."""


def message_finish_reason(message):
    """Read legacy messages without inventing successful completion or mutating them."""
    return FinishReason(message.get("finish_reason", FinishReason.UNKNOWN))
