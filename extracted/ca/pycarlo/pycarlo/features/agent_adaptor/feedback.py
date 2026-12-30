"""End-user feedback as the ``user_feedback`` span (Agent Trace Output Rules, Feedback)."""

from typing import Any, Dict, Optional, Sequence

from pycarlo.features.agent_adaptor import constants as c
from pycarlo.features.agent_adaptor._span import Trace, common_attributes, span_dict
from pycarlo.features.agent_adaptor._span import timestamp as nanos
from pycarlo.features.agent_adaptor.encoding import Timestamp, check_utf8, format_timestamp
from pycarlo.features.agent_adaptor.errors import TraceOutputError
from pycarlo.features.agent_adaptor.ids import validate_span_id, validate_trace_id


def _category(value: Any) -> str:
    # Same rule as the AO gateway and the ClickHouse feedback view: not blank, <= 128 bytes.
    if not isinstance(value, str) or not value.strip():
        raise TraceOutputError("Feedback categories must be non-blank strings")
    size = len(check_utf8(value, "Feedback categories").encode("utf-8"))
    if size > c.MAX_FEEDBACK_CATEGORY_BYTES:
        raise TraceOutputError(
            f"Feedback categories must be at most {c.MAX_FEEDBACK_CATEGORY_BYTES} bytes"
        )
    return value


def user_feedback(
    *,
    trace_id: str,
    span_id: str,
    rated_trace_id: str,
    conversation_id: Optional[str],
    source_agent_id: str,
    timestamp: Timestamp,
    progress_ts: Timestamp,
    label: Optional[str] = None,
    explanation: Optional[str] = None,
    categories: Optional[Sequence[str]] = None,
    user_id: Optional[str] = None,
    agent_version: Optional[str] = None,
    agent_version_alias: Optional[str] = None,
    user_role: Optional[str] = None,
) -> Trace:
    """One rating as its own one-span trace.

    Hash the source's feedback id for ``trace_id`` and ``span_id``. ``rated_trace_id`` is
    the rated turn's trace id, built with the same ``trace_id()`` parts as the turn.
    ``label`` is ``positive``, ``negative``, or ``none`` to clear an earlier rating. Leave it
    out for feedback with only a comment or categories; AO stores that with no rating.
    AO keeps only the newest feedback record per rated turn, so a comment-only record sent
    after a rating replaces it and the turn reads as unrated: send the rating and its
    comment in one record.
    ``timestamp`` is when the user gave the feedback, and ``progress_ts`` the feedback's
    own source progress time, which becomes ``montecarlo.collected_ts``.
    ``conversation_id`` is the rated turn's value, or ``None`` when that turn has none.

    The MC runtime must stamp ``montecarlo.agent_name`` on spans, or ``service.name`` must be
    in the resource attributes, or AO drops feedback rows. The instrumentation scope alone
    is not enough.
    """
    validate_trace_id(trace_id)
    validate_span_id(span_id)
    validate_trace_id(rated_trace_id, "rated_trace_id")
    if rated_trace_id == trace_id:
        raise TraceOutputError("Feedback needs its own trace id, not the rated turn's")
    common = common_attributes(
        conversation_id=conversation_id,
        source_agent_id=source_agent_id,
        user_id=user_id,
        agent_version=agent_version,
        agent_version_alias=agent_version_alias,
        user_role=user_role,
    )
    if label is not None and label not in c.FEEDBACK_LABELS:
        raise TraceOutputError(f"label must be one of {', '.join(c.FEEDBACK_LABELS)} or None")
    if explanation is not None:
        if not isinstance(explanation, str):
            raise TraceOutputError("explanation must be a string")
        check_utf8(explanation, "explanation")
    category_list = None
    if categories is not None:
        if isinstance(categories, str) or not isinstance(categories, Sequence):
            raise TraceOutputError("categories must be a list of strings")
        if len(categories) > c.MAX_FEEDBACK_CATEGORIES:
            raise TraceOutputError(f"Feedback has at most {c.MAX_FEEDBACK_CATEGORIES} categories")
        category_list = [_category(category) for category in categories] or None
    if label == "none" and (explanation or category_list):
        # The feedback view drops both when a rating is cleared; don't lose them silently.
        raise TraceOutputError("A cleared rating (label none) has no explanation or categories")
    if label is None and not ((explanation or "").strip() or category_list):
        # Same rule as the AO gateway: an unrated feedback needs a comment or categories.
        raise TraceOutputError("Feedback needs a label, a non-blank explanation or categories")

    at = nanos(timestamp, "timestamp")
    progress = nanos(progress_ts, "progress_ts")
    if at > progress:
        raise TraceOutputError("Feedback timestamp is after its progress timestamp")
    attributes: Dict[str, Any] = {
        c.EVALUATION_NAME: c.USER_FEEDBACK,
        c.EVALUATION_EVALUATOR_TYPE: "human",
        c.EVALUATION_SCORE_LABEL: label,
        c.EVALUATION_EXPLANATION: explanation or None,
        c.FEEDBACK_TRACE_ID: rated_trace_id,
        c.FEEDBACK_CATEGORIES: category_list,
        **common,
        c.COLLECTED_TS: format_timestamp(progress),
    }
    # No status, like the AO gateway's user_feedback span.
    span = span_dict(
        trace_id=trace_id,
        span_id=span_id,
        parent_span_id=None,
        name=c.USER_FEEDBACK,
        start=at,
        end=at,
        attributes=attributes,
        status=None,
        error=None,
    )
    return Trace(trace_id=trace_id, collected_ts=attributes[c.COLLECTED_TS], spans=(span,))
