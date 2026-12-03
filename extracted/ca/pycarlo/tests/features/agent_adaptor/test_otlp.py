import json
from unittest import TestCase

from pycarlo.features.agent_adaptor import (
    OUTPUT_RULES_VERSION,
    SEMCONV_VERSION,
    TraceOutputError,
    canonical_json,
    span_id,
    to_resource_spans,
    trace_id,
    user_feedback,
)
from tests.features.agent_adaptor.helpers import (
    BASE,
    CONVERSATION_ID,
    SECOND,
    builder,
    full_turn,
    sid,
)


def build_traces() -> list:
    """What an adaptor's build_traces does: everything from scratch on each call."""
    turn = full_turn().build()
    rating = user_feedback(
        trace_id=trace_id("fb-1"),
        span_id=span_id("fb-1"),
        rated_trace_id=turn.trace_id,
        conversation_id=CONVERSATION_ID,
        source_agent_id="agent-1",
        label="positive",
        timestamp=BASE + 20 * SECOND,
        progress_ts=BASE + 20 * SECOND,
    )
    return to_resource_spans([turn, rating], {"service.name": "cortex", "cortex.account": 7})


class ResourceSpansTests(TestCase):
    def test_shape(self) -> None:
        output = build_traces()
        self.assertEqual(len(output), 2)
        first = output[0]
        self.assertEqual(
            first["resource"],
            {
                "attributes": [
                    {"key": "cortex.account", "value": {"intValue": "7"}},
                    {"key": "service.name", "value": {"stringValue": "cortex"}},
                ]
            },
        )
        self.assertEqual(list(first["scopeSpans"][0]), ["spans"])  # the runtime sets the scope
        self.assertEqual(len(first["scopeSpans"][0]["spans"]), 5)
        self.assertEqual(output[1]["scopeSpans"][0]["spans"][0]["name"], "user_feedback")

    def test_json_round_trip(self) -> None:
        output = build_traces()
        self.assertEqual(json.loads(canonical_json(output)), output)

    def test_ints_are_decimal_strings(self) -> None:
        text = canonical_json(build_traces())
        self.assertIn('"gen_ai.usage.input_tokens","value":{"intValue":"12"}', text)
        self.assertNotIn('"intValue":12', text)

    def test_resource_attributes_checked(self) -> None:
        for key in ["mcd.account_id", "montecarlo.agent_name", "montecarlo.agent_mcon"]:
            with self.assertRaises(TraceOutputError, msg=key):
                to_resource_spans([], {key: "x"})

    def test_resource_attributes_must_be_a_mapping(self) -> None:
        with self.assertRaisesRegex(TraceOutputError, "must be a mapping"):
            to_resource_spans([], [("service.name", "cortex")])  # type: ignore[arg-type]

    def test_duplicate_traces_rejected(self) -> None:
        turn = full_turn().build()
        with self.assertRaises(TraceOutputError):
            to_resource_spans([turn, turn], {})

    def test_output_does_not_alias_trace(self) -> None:
        turn = full_turn().build()
        to_resource_spans([turn])[0]["scopeSpans"][0]["spans"][0]["name"] = "changed"
        self.assertEqual(turn.spans[0]["name"], "invoke_agent")


class DeterminismTests(TestCase):
    def test_byte_identical_across_runs(self) -> None:
        self.assertEqual(canonical_json(build_traces()), canonical_json(build_traces()))

    def test_plain_json_dumps_is_identical_too(self) -> None:
        # The runtime may serialize with json.dumps; key order is built in, not only sorted.
        self.assertEqual(json.dumps(build_traces()), json.dumps(build_traces()))

    def test_insertion_order_does_not_matter(self) -> None:
        def build(order: list) -> str:
            b = builder()
            b.root(sid("root"), start=BASE, end=BASE + 3 * SECOND)
            steps = {
                "a": lambda: b.step(sid("a"), "a", start=BASE + SECOND, end=BASE + SECOND),
                "b": lambda: b.step(sid("b"), "b", start=BASE + SECOND, end=BASE + SECOND),
                "c": lambda: b.step(sid("c"), "c", start=BASE, end=BASE + SECOND),
            }
            for key in order:
                steps[key]()
            return canonical_json(to_resource_spans([b.build()]))

        self.assertEqual(build(["a", "b", "c"]), build(["c", "b", "a"]))

    def test_build_is_repeatable(self) -> None:
        b = full_turn()
        self.assertEqual(canonical_json(b.build().spans), canonical_json(b.build().spans))


class ConstantTests(TestCase):
    def test_versions(self) -> None:
        self.assertEqual(OUTPUT_RULES_VERSION, "7")
        self.assertEqual(SEMCONV_VERSION, "1.37.0")
