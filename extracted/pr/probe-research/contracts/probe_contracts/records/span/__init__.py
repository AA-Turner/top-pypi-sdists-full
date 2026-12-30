"""The Span record and what counts as a failed one."""

from .span import Span
from .status import FAILED_SPAN_STATUSES, SpanOutcome, SpanStatus, is_failed_span

__all__ = ["FAILED_SPAN_STATUSES", "Span", "SpanOutcome", "SpanStatus", "is_failed_span"]
