from typing import Any, Dict, List
from unittest import TestCase

from pycarlo.features.agent_adaptor import (
    CostInputs,
    TraceBuilder,
    TraceOutputError,
    user_feedback,
)
from tests.features.agent_adaptor.helpers import (
    BASE,
    CONVERSATION_ID,
    SECOND,
    attrs,
    builder,
    sid,
    typed,
)

COST = CostInputs(
    new_input_tokens=900,
    cache_read_input_tokens=300,
    cache_write_input_tokens=100,
    query_id="01b2c3d4-0000-1111-0000-000123456789",
)


def _one_span(b: TraceBuilder) -> Dict[str, Any]:
    return b.build().spans[-1]


class AgentVersionAliasAndRoleTests(TestCase):
    def test_stamped_on_every_span(self) -> None:
        b = builder(agent_version="v3", agent_version_alias="production", user_role="ANALYST")
        b.root(sid("root"), start=BASE, end=BASE + SECOND)
        b.step(sid("plan"), "plan", start=BASE, end=BASE + SECOND)
        for span in b.build().spans:
            values = attrs(span)
            self.assertEqual(values["montecarlo.agent_version"], "v3")
            self.assertEqual(values["montecarlo.agent_version_alias"], "production")
            self.assertEqual(values["montecarlo.user_role"], "ANALYST")

    def test_left_out_when_not_given(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE)
        values = attrs(b.build().spans[0])
        self.assertNotIn("montecarlo.agent_version_alias", values)
        self.assertNotIn("montecarlo.user_role", values)

    def test_rejects_empty_and_non_text(self) -> None:
        cases: List[Dict[str, Any]] = [
            {"agent_version_alias": ""},
            {"agent_version_alias": 3},
            {"user_role": ""},
            {"user_role": ["ANALYST"]},
        ]
        for kwargs in cases:
            with self.subTest(kwargs=kwargs), self.assertRaises(TraceOutputError):
                builder(**kwargs)

    def test_feedback_carries_them_too(self) -> None:
        trace = user_feedback(
            span_id=sid("fb"),
            trace_id="2" * 32,
            rated_trace_id="1" * 32,
            conversation_id=CONVERSATION_ID,
            source_agent_id="agent-1",
            timestamp=BASE,
            progress_ts=BASE,
            label="positive",
            agent_version_alias="production",
            user_role="ANALYST",
        )
        values = attrs(trace.spans[0])
        self.assertEqual(values["montecarlo.agent_version_alias"], "production")
        self.assertEqual(values["montecarlo.user_role"], "ANALYST")


class WorkflowTests(TestCase):
    def test_stamped_on_every_span(self) -> None:
        b = builder(workflow="agent")
        b.root(sid("root"), start=BASE, end=BASE + SECOND)
        b.step(sid("plan"), "plan", start=BASE, end=BASE + SECOND)
        for span in b.build().spans:
            self.assertEqual(attrs(span)["montecarlo.workflow"], "agent")

    def test_left_out_when_not_given(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE)
        self.assertNotIn("montecarlo.workflow", attrs(b.build().spans[0]))

    def test_rejects_empty_and_non_text(self) -> None:
        for value in ("", 1):
            with self.subTest(value=value), self.assertRaises(TraceOutputError):
                builder(workflow=value)

    def test_attributes_cannot_set_it(self) -> None:
        b = builder()
        with self.assertRaisesRegex(TraceOutputError, "set by the helpers"):
            b.root(sid("root"), start=BASE, end=BASE, attributes={"montecarlo.workflow": "x"})


class RequestTypeTests(TestCase):
    def test_every_span_method_writes_it(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE + SECOND, request_type="agent_turn")
        b.step(sid("step"), "plan", start=BASE, end=BASE + SECOND, request_type="reasoning")
        b.llm_call(
            sid("llm"), model="claude-sonnet", start=BASE, end=BASE + SECOND, request_type="chat"
        )
        b.tool_call(
            sid("tool"), tool_name="sql", start=BASE, end=BASE + SECOND, request_type="tool"
        )
        b.retrieval(
            sid("search"), tool_name="search", start=BASE, end=BASE + SECOND, request_type="search"
        )
        got = {s["spanId"]: attrs(s).get("llm.request.type") for s in b.build().spans}
        self.assertEqual(
            got,
            {
                sid("root"): "agent_turn",
                sid("step"): "reasoning",
                sid("llm"): "chat",
                sid("tool"): "tool",
                sid("search"): "search",
            },
        )

    def test_left_out_when_not_given(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE)
        self.assertNotIn("llm.request.type", attrs(b.build().spans[0]))

    def test_rejects_empty_and_non_text(self) -> None:
        for value in ("", 1, ["tool"]):
            b = builder()
            with self.subTest(value=value), self.assertRaises(TraceOutputError):
                b.root(sid("root"), start=BASE, end=BASE, request_type=value)  # type: ignore[arg-type]


class CostInputTests(TestCase):
    def test_written_as_montecarlo_cost_keys(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE)
        b.llm_call(sid("llm"), model="claude-sonnet", start=BASE, end=BASE, cost=COST)
        values = typed(_one_span(b))
        self.assertEqual(values["montecarlo.cost.new_input_tokens"], {"intValue": "900"})
        self.assertEqual(values["montecarlo.cost.cache_read_input_tokens"], {"intValue": "300"})
        self.assertEqual(values["montecarlo.cost.cache_write_input_tokens"], {"intValue": "100"})
        self.assertEqual(values["montecarlo.cost.query_id"], {"stringValue": COST.query_id})

    def test_accepted_on_every_span_kind(self) -> None:
        # Today's Cortex export stamps cost inputs on any span that has them, such as the
        # query id on the SystemExecuteSQLTool tool span.
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE, cost=CostInputs(new_input_tokens=1))
        b.step(sid("step"), "plan", start=BASE, end=BASE, cost=CostInputs(new_input_tokens=2))
        b.tool_call(
            sid("tool"), tool_name="sql", start=BASE, end=BASE, cost=CostInputs(query_id="q-1")
        )
        b.retrieval(
            sid("search"), tool_name="s", start=BASE, end=BASE, cost=CostInputs(query_id="q-2")
        )
        spans = {s["spanId"]: attrs(s) for s in b.build().spans}
        self.assertEqual(spans[sid("root")]["montecarlo.cost.new_input_tokens"], "1")
        self.assertEqual(spans[sid("step")]["montecarlo.cost.new_input_tokens"], "2")
        self.assertEqual(spans[sid("tool")]["montecarlo.cost.query_id"], "q-1")
        self.assertEqual(spans[sid("search")]["montecarlo.cost.query_id"], "q-2")

    def test_unset_fields_are_left_out(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE)
        b.tool_call(
            sid("tool"), tool_name="sql", start=BASE, end=BASE, cost=CostInputs(query_id="q-1")
        )
        keys = {k for k in attrs(_one_span(b)) if k.startswith("montecarlo.cost.")}
        self.assertEqual(keys, {"montecarlo.cost.query_id"})

    def test_zero_is_kept(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE, cost=CostInputs(new_input_tokens=0))
        values = typed(b.build().spans[0])
        self.assertEqual(values["montecarlo.cost.new_input_tokens"], {"intValue": "0"})

    def test_rejects_bad_values(self) -> None:
        cases: List[Dict[str, Any]] = [
            {"new_input_tokens": -1},
            {"cache_read_input_tokens": True},
            {"cache_write_input_tokens": 1.5},
            {"query_id": 7},
        ]
        for kwargs in cases:
            with self.subTest(kwargs=kwargs), self.assertRaises(TraceOutputError):
                CostInputs(**kwargs)

    def test_keyword_only(self) -> None:
        # The three counts are interchangeable ints; positional order would swap them silently.
        with self.assertRaises(TypeError):
            CostInputs(1, 2, 3, "q")  # type: ignore[misc]

    def test_empty_query_id_means_not_given(self) -> None:
        # Cortex's export leaves out an empty query id; a whole turn must not fail on one.
        self.assertIsNone(CostInputs(query_id="").query_id)
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE, cost=CostInputs(query_id=""))
        self.assertNotIn("montecarlo.cost.query_id", attrs(b.build().spans[0]))

    def test_cost_must_be_cost_inputs(self) -> None:
        b = builder()
        with self.assertRaises(TraceOutputError):
            b.root(sid("root"), start=BASE, end=BASE, cost={"query_id": "q"})  # type: ignore[arg-type]


class HelperOwnedKeyTests(TestCase):
    def test_attributes_cannot_set_the_new_keys(self) -> None:
        for key in (
            "llm.request.type",
            "montecarlo.agent_version_alias",
            "montecarlo.user_role",
            "montecarlo.cost.new_input_tokens",
            "montecarlo.cost.cache_read_input_tokens",
            "montecarlo.cost.cache_write_input_tokens",
            "montecarlo.cost.query_id",
            "montecarlo.cost.other",
        ):
            b = builder()
            with (
                self.subTest(key=key),
                self.assertRaisesRegex(TraceOutputError, "set by the helpers"),
            ):
                b.root(sid("root"), start=BASE, end=BASE, attributes={key: "x"})

    def test_bare_llm_is_a_helper_owned_parent(self) -> None:
        b = builder()
        with self.assertRaisesRegex(TraceOutputError, "parent of keys the helpers write"):
            b.root(sid("root"), start=BASE, end=BASE, attributes={"llm": "x"})


class RejectedSpanTests(TestCase):
    def test_bad_request_type_or_cost_does_not_move_collected_ts(self) -> None:
        late = BASE + 99 * SECOND
        bad_calls: List[Dict[str, Any]] = [
            {"request_type": ""},
            {"cost": {"query_id": "q"}},
        ]
        for bad in bad_calls:
            b = builder()
            with self.subTest(bad=bad):
                with self.assertRaises(TraceOutputError):
                    b.root(sid("root"), start=BASE, end=BASE, progress_ts=late, **bad)
                b.root(sid("root"), start=BASE, end=BASE)
                self.assertEqual(b.build().collected_ts, "2026-01-01T00:00:10.000000000Z")


class DeterminismTests(TestCase):
    def test_same_calls_same_output(self) -> None:
        def build() -> Any:
            b = builder(agent_version_alias="production", user_role="ANALYST")
            b.root(sid("root"), start=BASE, end=BASE, request_type="agent_turn", cost=COST)
            return b.build()

        self.assertEqual(build(), build())
