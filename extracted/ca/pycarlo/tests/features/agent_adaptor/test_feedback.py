from typing import Any, Dict
from unittest import TestCase

from pycarlo.features.agent_adaptor import (
    Trace,
    TraceOutputError,
    span_id,
    trace_id,
    user_feedback,
)
from tests.features.agent_adaptor.helpers import (
    BASE,
    CONVERSATION_ID,
    SECOND,
    TRACE_ID,
    attrs,
    typed,
)

FEEDBACK_TRACE = trace_id("cortex", "acct", "feedback", "fb-1")
FEEDBACK_SPAN = span_id("cortex", "acct", "feedback", "fb-1")


def feedback(**kwargs: Any) -> Trace:
    options: Dict[str, Any] = {
        "trace_id": FEEDBACK_TRACE,
        "span_id": FEEDBACK_SPAN,
        "rated_trace_id": TRACE_ID,
        "conversation_id": CONVERSATION_ID,
        "source_agent_id": "agent-1",
        "label": "negative",
        "timestamp": BASE + 60 * SECOND,
        "progress_ts": BASE + 61 * SECOND,
    }
    options.update(kwargs)
    return user_feedback(**options)


class UserFeedbackTests(TestCase):
    def test_span(self) -> None:
        trace = feedback(
            explanation="Wrong numbers",
            categories=["accuracy", "data"],
            user_id="user-1",
            agent_version="v3",
        )
        self.assertEqual(trace.trace_id, FEEDBACK_TRACE)
        self.assertEqual(len(trace.spans), 1)
        span = trace.spans[0]
        self.assertEqual(span["name"], "user_feedback")
        self.assertEqual(span["traceId"], FEEDBACK_TRACE)
        self.assertEqual(span["spanId"], FEEDBACK_SPAN)
        self.assertNotIn("parentSpanId", span)
        self.assertEqual(span["startTimeUnixNano"], str(BASE + 60 * SECOND))
        self.assertEqual(span["endTimeUnixNano"], str(BASE + 60 * SECOND))
        self.assertEqual(
            attrs(span),
            {
                "gen_ai.evaluation.name": "user_feedback",
                "gen_ai.evaluation.evaluator.type": "human",
                "gen_ai.evaluation.score.label": "negative",
                "gen_ai.evaluation.explanation": "Wrong numbers",
                "montecarlo.feedback.trace_id": TRACE_ID,
                "montecarlo.feedback.categories": {
                    "values": [{"stringValue": "accuracy"}, {"stringValue": "data"}]
                },
                "gen_ai.conversation.id": CONVERSATION_ID,
                "montecarlo.source_agent_id": "agent-1",
                "user.id": "user-1",
                "montecarlo.agent_version": "v3",
                "montecarlo.collected_ts": "2026-01-01T00:01:01.000000000Z",
            },
        )
        self.assertIn("arrayValue", typed(span)["montecarlo.feedback.categories"])

    def test_minimal(self) -> None:
        values = attrs(feedback(label="positive").spans[0])
        self.assertEqual(values["gen_ai.evaluation.score.label"], "positive")
        for key in ["gen_ai.evaluation.explanation", "montecarlo.feedback.categories", "user.id"]:
            self.assertNotIn(key, values)
        for key in values:
            self.assertNotIn(key, ("montecarlo.agent_name", "montecarlo.agent_mcon"))

    def test_clear(self) -> None:
        self.assertEqual(
            attrs(feedback(label="none").spans[0])["gen_ai.evaluation.score.label"], "none"
        )
        with self.assertRaises(TraceOutputError):
            feedback(label="none", explanation="x")
        with self.assertRaises(TraceOutputError):
            feedback(label="none", categories=["x"])

    def test_invalid(self) -> None:
        for kwargs in [
            {"label": "thumbs_up"},
            {"rated_trace_id": "0" * 32},
            {"rated_trace_id": TRACE_ID[:16]},
            {"rated_trace_id": FEEDBACK_TRACE},
            {"span_id": FEEDBACK_TRACE},
            {"conversation_id": " "},
            {"source_agent_id": ""},
            {"categories": "accuracy"},
            {"categories": ["x"] * 21},
            {"categories": [" \t"]},
            {"categories": ["é" * 65]},  # 130 bytes
            {"categories": [1]},
            {"categories": ["a\ud800"]},
            {"explanation": "a\ud800"},
            {"user_id": "a\ud800"},
            {"progress_ts": BASE},  # before the feedback timestamp
        ]:
            with self.assertRaises(TraceOutputError, msg=str(kwargs)):
                feedback(**kwargs)

    def test_category_limits(self) -> None:
        values = attrs(feedback(categories=["x" * 128] * 20).spans[0])
        self.assertEqual(len(values["montecarlo.feedback.categories"]["values"]), 20)


class UnratedFeedbackTests(TestCase):
    def test_comment_only_feedback_has_no_label(self) -> None:
        values = attrs(feedback(label=None, explanation="Too slow").spans[0])
        self.assertNotIn("gen_ai.evaluation.score.label", values)
        self.assertEqual(values["gen_ai.evaluation.explanation"], "Too slow")

    def test_categories_only_feedback(self) -> None:
        values = attrs(feedback(label=None, categories=["speed"]).spans[0])
        self.assertNotIn("gen_ai.evaluation.score.label", values)

    def test_label_is_optional_by_default(self) -> None:
        trace = user_feedback(
            trace_id=FEEDBACK_TRACE,
            span_id=FEEDBACK_SPAN,
            rated_trace_id=TRACE_ID,
            conversation_id=CONVERSATION_ID,
            source_agent_id="agent-1",
            timestamp=BASE,
            progress_ts=BASE,
            explanation="x",
        )
        self.assertEqual(len(trace.spans), 1)

    def test_empty_unrated_feedback_is_rejected(self) -> None:
        for kwargs in [{}, {"explanation": " "}, {"categories": []}]:
            with self.assertRaises(TraceOutputError, msg=str(kwargs)):
                feedback(label=None, **kwargs)

    def test_timestamps_before_2000_are_rejected(self) -> None:
        with self.assertRaisesRegex(TraceOutputError, "before 2000"):
            feedback(timestamp=BASE // 1_000_000)


class FeedbackConversationIdTests(TestCase):
    def test_the_source_id_is_written_as_given(self) -> None:
        span = feedback(conversation_id="4688880221627858").spans[0]
        self.assertEqual(attrs(span)["gen_ai.conversation.id"], "4688880221627858")

    def test_none_leaves_the_key_off(self) -> None:
        span = feedback(conversation_id=None).spans[0]
        self.assertNotIn("gen_ai.conversation.id", attrs(span))

    def test_conversation_id_has_no_default(self) -> None:
        with self.assertRaisesRegex(TypeError, "conversation_id"):
            user_feedback(  # type: ignore[call-arg]
                trace_id=FEEDBACK_TRACE,
                span_id=FEEDBACK_SPAN,
                rated_trace_id=TRACE_ID,
                source_agent_id="agent-1",
                timestamp=BASE,
                progress_ts=BASE,
                label="positive",
            )
