from datetime import datetime, timezone
from typing import Any, Dict, List
from unittest import TestCase

from pycarlo.features.agent_adaptor import (
    SpanError,
    TraceBuilder,
    TraceOutputError,
    text_message,
    to_resource_spans,
)
from tests.features.agent_adaptor.helpers import (
    BASE,
    CONVERSATION_ID,
    SECOND,
    TRACE_ID,
    attrs,
    builder,
    full_turn,
    messages,
    sid,
    typed,
)

LLM_SIGNALS = ("gen_ai.request.model", "llm.model_name")


class TraceShapeTests(TestCase):
    def test_one_root_first_children_by_start(self) -> None:
        trace = full_turn().build()
        roots = [s for s in trace.spans if "parentSpanId" not in s]
        self.assertEqual(len(roots), 1)
        self.assertIs(trace.spans[0], roots[0])
        self.assertEqual(
            [s["spanId"] for s in trace.spans],
            [sid("root")] + sorted([sid("plan"), sid("search")]) + [sid("llm"), sid("tool")],
        )
        self.assertTrue(all(s["traceId"] == TRACE_ID for s in trace.spans))

    def test_parents(self) -> None:
        spans = {s["spanId"]: s for s in full_turn().build().spans}
        self.assertEqual(spans[sid("plan")]["parentSpanId"], sid("root"))
        self.assertEqual(spans[sid("search")]["parentSpanId"], sid("root"))
        self.assertEqual(spans[sid("llm")]["parentSpanId"], sid("plan"))
        self.assertEqual(spans[sid("tool")]["parentSpanId"], sid("plan"))

    def test_turn_with_no_children_is_kept(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE)
        self.assertEqual(len(b.build().spans), 1)

    def test_needs_a_root(self) -> None:
        with self.assertRaises(TraceOutputError):
            builder().build()

    def test_only_one_root(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE)
        with self.assertRaises(TraceOutputError):
            b.root(sid("root2"), start=BASE, end=BASE)

    def test_children_need_the_root_first(self) -> None:
        with self.assertRaises(TraceOutputError):
            builder().step(sid("s"), "s", start=BASE, end=BASE)

    def test_orphan_parent_is_rejected(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE)
        b.step(sid("s"), "s", start=BASE, end=BASE, parent=sid("missing"))
        with self.assertRaisesRegex(TraceOutputError, "parent outside"):
            b.build()

    def test_parent_cycle_is_rejected(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE)
        b.step(sid("a"), "a", start=BASE, end=BASE, parent=sid("b"))
        b.step(sid("b"), "b", start=BASE, end=BASE, parent=sid("a"))
        with self.assertRaisesRegex(TraceOutputError, "cycle"):
            b.build()

    def test_forward_parent_reference_is_allowed(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE)
        b.step(sid("child"), "child", start=BASE, end=BASE, parent=sid("parent"))
        b.step(sid("parent"), "parent", start=BASE, end=BASE)
        self.assertEqual(len(b.build().spans), 3)

    def test_duplicate_span_id(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE)
        with self.assertRaises(TraceOutputError):
            b.step(sid("root"), "s", start=BASE, end=BASE)

    def test_id_widths(self) -> None:
        with self.assertRaises(TraceOutputError):
            builder().root(TRACE_ID, start=BASE, end=BASE)  # 32-hex span id
        with self.assertRaises(TraceOutputError):
            builder().root("0" * 16, start=BASE, end=BASE)
        with self.assertRaises(TraceOutputError):
            builder().root(sid("root").upper(), start=BASE, end=BASE)
        for bad in ["0" * 32, TRACE_ID[:16], TRACE_ID.upper()]:
            with self.assertRaises(TraceOutputError):
                TraceBuilder(bad, conversation_id=CONVERSATION_ID, source_agent_id="a")


class ConversationIdTests(TestCase):
    def _conversation_ids(self, b: TraceBuilder) -> List[Any]:
        b.root(sid("root"), start=BASE, end=BASE + SECOND)
        b.step(sid("step"), "step", start=BASE, end=BASE + SECOND)
        return [attrs(span).get("gen_ai.conversation.id") for span in b.build().spans]

    def test_none_leaves_the_key_off_every_span(self) -> None:
        self.assertEqual(self._conversation_ids(builder(conversation_id=None)), [None, None])

    def test_conversation_id_has_no_default(self) -> None:
        with self.assertRaises(TypeError):
            TraceBuilder(TRACE_ID, source_agent_id="agent-1")  # type: ignore[call-arg]

    def test_the_source_id_is_written_as_given(self) -> None:
        for source_id in ["4688880221627858", "copilot_studio:env-1:conv-1", " 12 "]:
            b = builder(conversation_id=source_id)
            self.assertEqual(self._conversation_ids(b), [source_id] * 2)

    def test_conversation_id_must_be_non_blank_utf8(self) -> None:
        for bad in ["", " ", "\t\n", "a\ud800", 7]:
            with self.assertRaises(TraceOutputError, msg=repr(bad)):
                builder(conversation_id=bad)

    def test_conversation_id_is_not_a_pass_through_key(self) -> None:
        with self.assertRaisesRegex(TraceOutputError, "set by the helpers"):
            builder(conversation_id=None).root(
                sid("root"),
                start=BASE,
                end=BASE,
                attributes={"gen_ai.conversation.id": "4688880221627858"},
            )


class TurnTextTests(TestCase):
    def test_written_on_the_root_only(self) -> None:
        b = builder()
        b.root(
            sid("root"),
            start=BASE,
            end=BASE + SECOND,
            user_input="Revenue last week?",
            reply="Revenue was $1.2M.",
        )
        b.step(sid("step"), "step", start=BASE, end=BASE + SECOND)
        root, step = b.build().spans
        self.assertEqual(attrs(root)["montecarlo.turn.user_input"], "Revenue last week?")
        self.assertEqual(attrs(root)["montecarlo.turn.reply"], "Revenue was $1.2M.")
        self.assertNotIn("montecarlo.turn.reply", attrs(step))
        self.assertNotIn("montecarlo.turn.user_input", attrs(step))

    def test_one_side_without_the_other(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE, user_input="Revenue last week?")
        values = attrs(b.build().spans[0])
        self.assertEqual(values["montecarlo.turn.user_input"], "Revenue last week?")
        self.assertNotIn("montecarlo.turn.reply", values)

        b = builder()
        b.root(sid("root"), start=BASE, end=BASE, reply="Revenue was $1.2M.")
        values = attrs(b.build().spans[0])
        self.assertEqual(values["montecarlo.turn.reply"], "Revenue was $1.2M.")
        self.assertNotIn("montecarlo.turn.user_input", values)

    def test_surrounding_whitespace_is_kept(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE, user_input=" Revenue?", reply="$1.2M.\n")
        values = attrs(b.build().spans[0])
        self.assertEqual(values["montecarlo.turn.user_input"], " Revenue?")
        self.assertEqual(values["montecarlo.turn.reply"], "$1.2M.\n")

    def test_empty_or_missing_is_left_out(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE, user_input="", reply=None)
        values = attrs(b.build().spans[0])
        self.assertNotIn("montecarlo.turn.user_input", values)
        self.assertNotIn("montecarlo.turn.reply", values)

    def test_whitespace_only_text_is_written_as_given(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE, user_input=" ", reply="\n")
        values = attrs(b.build().spans[0])
        self.assertEqual(values["montecarlo.turn.user_input"], " ")
        self.assertEqual(values["montecarlo.turn.reply"], "\n")

    def test_bad_values_are_rejected(self) -> None:
        for kwargs in [{"reply": 1}, {"user_input": ["x"]}, {"reply": "a\ud800"}]:
            with self.assertRaises(TraceOutputError):
                builder().root(sid("root"), start=BASE, end=BASE, **kwargs)

    def test_keys_are_helper_owned(self) -> None:
        for key, error in [
            ("montecarlo.turn.reply", "set by the helpers"),
            ("montecarlo.turn.user_input", "set by the helpers"),
        ]:
            with self.assertRaisesRegex(TraceOutputError, error, msg=key):
                builder().root(sid("root"), start=BASE, end=BASE, attributes={key: "x"})


class TimestampTests(TestCase):
    def test_end_before_start_is_rejected(self) -> None:
        with self.assertRaisesRegex(TraceOutputError, "ends before"):
            builder().root(sid("root"), start=BASE + 1, end=BASE)

    def test_nanosecond_precision_is_kept(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE + 123, end=BASE + 456)
        span = b.build().spans[0]
        self.assertEqual(span["startTimeUnixNano"], str(BASE + 123))
        self.assertEqual(span["endTimeUnixNano"], str(BASE + 456))

    def test_datetimes(self) -> None:
        b = builder(progress_ts=datetime(2026, 1, 1, 0, 0, 5, tzinfo=timezone.utc))
        b.root(
            sid("root"),
            start=datetime(2026, 1, 1, tzinfo=timezone.utc),
            end=datetime(2026, 1, 1, 0, 0, 1, 500, tzinfo=timezone.utc),
        )
        span = b.build().spans[0]
        self.assertEqual(span["startTimeUnixNano"], str(BASE))
        self.assertEqual(span["endTimeUnixNano"], str(BASE + SECOND + 500_000))

    def test_naive_datetime_is_rejected(self) -> None:
        with self.assertRaises(TraceOutputError):
            builder().root(sid("root"), start=datetime(2026, 1, 1), end=BASE)

    def test_end_past_int64_is_rejected(self) -> None:
        with self.assertRaisesRegex(TraceOutputError, "too far in the future"):
            builder().root(sid("root"), start=BASE, end=datetime(9999, 12, 31, tzinfo=timezone.utc))

    def test_progress_ts_past_int64_is_rejected(self) -> None:
        with self.assertRaisesRegex(TraceOutputError, "too far in the future"):
            b = builder(progress_ts=10**30)
            b.root(sid("root"), start=BASE, end=BASE)
            b.build()


class CommonAttributeTests(TestCase):
    def test_on_every_span(self) -> None:
        trace = full_turn().build()
        self.assertEqual(trace.collected_ts, "2026-01-01T00:00:10.000000000Z")
        for span in trace.spans:
            values = attrs(span)
            self.assertEqual(values["gen_ai.conversation.id"], CONVERSATION_ID)
            self.assertEqual(values["montecarlo.source_agent_id"], "agent-1")
            self.assertEqual(values["user.id"], "user-1")
            self.assertEqual(values["montecarlo.agent_version"], "v3")
            self.assertEqual(values["montecarlo.collected_ts"], trace.collected_ts)

    def test_optional_ones_left_out(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE)
        values = attrs(b.build().spans[0])
        self.assertNotIn("user.id", values)
        self.assertNotIn("montecarlo.agent_version", values)
        self.assertNotIn("gen_ai.agent.version", values)

    def test_never_sets_runtime_owned(self) -> None:
        for span in full_turn().build().spans:
            for key in attrs(span):
                self.assertNotIn(key, ("montecarlo.agent_name", "montecarlo.agent_mcon"))
                self.assertFalse(key.startswith("mcd."))

    def test_collected_ts_is_max_progress(self) -> None:
        b = builder(progress_ts=BASE + 2 * SECOND)
        b.root(sid("root"), start=BASE, end=BASE + SECOND, progress_ts=BASE + SECOND)
        b.step(sid("s"), "s", start=BASE, end=BASE, progress_ts=BASE + 7 * SECOND + 5)
        trace = b.build()
        self.assertEqual(trace.collected_ts, "2026-01-01T00:00:07.000000005Z")
        self.assertEqual(
            {attrs(s)["montecarlo.collected_ts"] for s in trace.spans}, {trace.collected_ts}
        )

    def test_progress_ts_is_required(self) -> None:
        b = builder(progress_ts=None)
        b.root(sid("root"), start=BASE, end=BASE)
        with self.assertRaisesRegex(TraceOutputError, "progress"):
            b.build()

    def test_progress_before_a_span_start_is_rejected(self) -> None:
        b = builder(progress_ts=BASE + SECOND)
        b.root(sid("root"), start=BASE, end=BASE + 3 * SECOND)
        b.step(sid("s"), "s", start=BASE + 2 * SECOND, end=BASE + 3 * SECOND)
        with self.assertRaisesRegex(TraceOutputError, "starts after"):
            b.build()

    def test_root_starting_after_progress_is_rejected(self) -> None:
        b = builder(progress_ts=BASE + SECOND)
        b.root(sid("root"), start=BASE + 2 * SECOND, end=BASE + 3 * SECOND)
        with self.assertRaisesRegex(
            TraceOutputError, "starts after the trace's progress timestamp"
        ):
            b.build()

    def test_duration_basis(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE)
        b.step(sid("s"), "s", start=BASE, end=BASE, duration_basis="apportioned")
        spans = b.build().spans
        self.assertNotIn("montecarlo.duration_basis", attrs(spans[0]))
        self.assertEqual(attrs(spans[1])["montecarlo.duration_basis"], "apportioned")
        with self.assertRaises(TraceOutputError):
            b.step(sid("t"), "t", start=BASE, end=BASE, duration_basis="guessed")


class SpanTypeTests(TestCase):
    def setUp(self) -> None:
        self.spans = {s["spanId"]: s for s in full_turn().build().spans}

    def test_root(self) -> None:
        root = self.spans[sid("root")]
        values = attrs(root)
        self.assertEqual(root["name"], "invoke_agent")
        self.assertEqual(values["gen_ai.operation.name"], "invoke_agent")
        for key in values:
            self.assertFalse(key.startswith(("gen_ai.usage.", "traceloop.entity.")))
            self.assertNotIn(key, LLM_SIGNALS)
        self.assertEqual(
            values["gen_ai.input.messages"],
            '[{"parts":[{"content":"Revenue last week?","type":"text"}],"role":"user"}]',
        )
        self.assertEqual(
            values["gen_ai.output.messages"],
            '[{"parts":[{"content":"$1.2M","type":"text"}],"role":"assistant"}]',
        )

    def test_llm(self) -> None:
        span = self.spans[sid("llm")]
        values, types = attrs(span), typed(span)
        self.assertEqual(span["name"], "chat claude-sonnet-5-5")
        self.assertEqual(values["gen_ai.operation.name"], "chat")
        self.assertEqual(values["gen_ai.request.model"], "claude-sonnet-5-5")
        self.assertEqual(types["gen_ai.usage.input_tokens"], {"intValue": "12"})
        self.assertEqual(types["gen_ai.usage.output_tokens"], {"intValue": "0"})
        self.assertEqual(
            messages(span, "gen_ai.system_instructions"), [{"type": "text", "content": "Be brief."}]
        )
        self.assertEqual(
            values["gen_ai.input.messages"],
            '[{"parts":[{"content":"Revenue last week?","type":"text"}],"role":"user"}]',
        )
        self.assertEqual(
            values["gen_ai.output.messages"],
            '[{"parts":[{"content":"$1.2M","type":"text"}],"role":"assistant"}]',
        )

    def test_llm_rejects_bad_system_instructions(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE)
        for value in [["Be brief."], [{"content": "x"}], [{"type": 1, "content": "x"}]]:
            with self.assertRaisesRegex(TraceOutputError, "system_instructions", msg=str(value)):
                b.llm_call(
                    sid("llm"),
                    model="m",
                    start=BASE,
                    end=BASE,
                    system_instructions=value,  # type: ignore[arg-type]
                )

    def test_llm_unknown_tokens_left_out(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE)
        b.llm_call(sid("llm"), model="m", start=BASE, end=BASE, operation="text_completion")
        values = attrs(b.build().spans[1])
        self.assertEqual(values["gen_ai.operation.name"], "text_completion")
        self.assertFalse(any(k.startswith("gen_ai.usage.") for k in values))

    def test_llm_rejects_bad_tokens_and_operation(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE)
        cases: List[Dict[str, Any]] = [
            {"input_tokens": -1},
            {"output_tokens": True},
            {"cache_creation_input_tokens": -1},
            {"cache_read_input_tokens": True},
            {"operation": "embed"},
        ]
        for kwargs in cases:
            with self.assertRaises(TraceOutputError):
                b.llm_call(sid("llm"), model="m", start=BASE, end=BASE, **kwargs)
        with self.assertRaises(TraceOutputError):
            b.llm_call(sid("llm"), model="", start=BASE, end=BASE)

    def test_tool(self) -> None:
        span = self.spans[sid("tool")]
        values = attrs(span)
        self.assertEqual(span["name"], "execute_tool run_sql")
        self.assertEqual(values["gen_ai.operation.name"], "execute_tool")
        self.assertEqual(values["gen_ai.tool.name"], "run_sql")
        # No message parts: span evals would score the tool result as an answer.
        self.assertNotIn("gen_ai.input.messages", values)
        self.assertNotIn("gen_ai.output.messages", values)
        # AO's tool-event reader reads the payloads from these keys.
        self.assertEqual(values["gen_ai.tool.call.id"], "call-1")
        self.assertEqual(values["gen_ai.tool.call.arguments"], '{"sql":"select 1"}')
        self.assertEqual(values["gen_ai.tool.call.result"], '{"rows":[[1]]}')
        self.assertFalse(any(k in LLM_SIGNALS or k.startswith("gen_ai.usage.") for k in values))

    def test_tool_type(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE)
        b.tool_call(sid("t"), tool_name="lookup", tool_type="function", start=BASE, end=BASE)
        self.assertEqual(attrs(b.build().spans[1])["gen_ai.tool.type"], "function")

    def test_deeply_nested_arguments_are_rejected(self) -> None:
        nested: dict = {}
        for _ in range(100_000):
            nested = {"a": nested}
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE)
        with self.assertRaisesRegex(TraceOutputError, "arguments"):
            b.tool_call(sid("t"), tool_name="t", start=BASE, end=BASE, arguments=nested)

    def test_tool_without_payloads(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE)
        b.tool_call(sid("t"), tool_name="lookup", start=BASE, end=BASE)
        values = attrs(b.build().spans[1])
        self.assertNotIn("gen_ai.input.messages", values)
        self.assertNotIn("gen_ai.output.messages", values)

    def test_retrieval(self) -> None:
        span = self.spans[sid("search")]
        values = attrs(span)
        self.assertEqual(values["gen_ai.operation.name"], "execute_tool")
        self.assertEqual(values["gen_ai.tool.type"], "datastore")
        self.assertEqual(values["gen_ai.data_source.id"], "kb-1")
        self.assertEqual(values["gen_ai.tool.call.arguments"], "revenue")
        self.assertEqual(values["gen_ai.tool.call.result"], '[{"id":"doc-1"}]')
        self.assertNotIn("gen_ai.input.messages", values)
        self.assertNotIn("gen_ai.output.messages", values)

    def test_step(self) -> None:
        span = self.spans[sid("plan")]
        values = attrs(span)
        self.assertEqual(span["name"], "plan")
        self.assertNotIn("gen_ai.operation.name", values)
        self.assertFalse(any(k in LLM_SIGNALS for k in values))

    def test_kind_is_internal(self) -> None:
        for span in self.spans.values():
            self.assertEqual(span["kind"], 1)

    def test_status_ok_without_errors(self) -> None:
        for span in self.spans.values():
            self.assertEqual(span["status"], {"code": 1})
            self.assertNotIn("events", span)


class MessageTests(TestCase):
    def test_bad_messages(self) -> None:
        b = builder()
        for value in [
            "hello",
            [{"parts": []}],
            [{"role": "user"}],
            [{"role": "user", "parts": ["x"]}],
            [{"role": "user", "parts": [{"type": "text", "content": object()}]}],
        ]:
            with self.assertRaises(TraceOutputError):
                b.root(sid("root"), start=BASE, end=BASE, input_messages=value)  # type: ignore[arg-type]

    def test_empty_messages_left_out(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE, input_messages=[])
        self.assertNotIn("gen_ai.input.messages", attrs(b.build().spans[0]))

    def test_text_message(self) -> None:
        self.assertEqual(
            text_message("user", "hi"),
            {"role": "user", "parts": [{"type": "text", "content": "hi"}]},
        )


class UnicodeTests(TestCase):
    def setUp(self) -> None:
        self.b = builder()
        self.b.root(sid("root"), start=BASE, end=BASE)

    def test_message_text(self) -> None:
        with self.assertRaisesRegex(TraceOutputError, "valid Unicode"):
            builder().root(
                sid("root"),
                start=BASE,
                end=BASE,
                input_messages=[text_message("user", "a\ud800")],
            )

    def test_attribute_values(self) -> None:
        for value in ["a\ud800", ["a\ud800"]]:
            with self.assertRaisesRegex(TraceOutputError, "valid Unicode"):
                self.b.step(sid("s"), "s", start=BASE, end=BASE, attributes={"x": value})

    def test_names_and_tool_names(self) -> None:
        with self.assertRaisesRegex(TraceOutputError, "valid Unicode"):
            self.b.step(sid("s"), "a\ud800", start=BASE, end=BASE)
        with self.assertRaisesRegex(TraceOutputError, "valid Unicode"):
            self.b.tool_call(sid("t"), tool_name="a\ud800", start=BASE, end=BASE)

    def test_common_attributes(self) -> None:
        for kwargs in [{"user_id": "a\ud800"}, {"conversation_id": "a:b:c\ud800"}]:
            with self.assertRaisesRegex(TraceOutputError, "valid Unicode", msg=str(kwargs)):
                builder(**kwargs)

    def test_span_error(self) -> None:
        with self.assertRaisesRegex(TraceOutputError, "valid Unicode"):
            SpanError("a\ud800", "m")
        with self.assertRaisesRegex(TraceOutputError, "valid Unicode"):
            SpanError("Timeout", "a\ud800")


class ErrorTests(TestCase):
    def test_child_error_marks_root(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE + 3 * SECOND)
        b.step(sid("ok"), "ok", start=BASE, end=BASE + SECOND)
        b.tool_call(
            sid("bad2"),
            tool_name="t",
            start=BASE + 2 * SECOND,
            end=BASE + 2 * SECOND,
            error=SpanError("Timeout", "second"),
        )
        b.tool_call(
            sid("bad1"),
            tool_name="t",
            start=BASE + SECOND,
            end=BASE + 2 * SECOND,
            error=SpanError("RateLimit", "first"),
        )
        spans = {s["spanId"]: s for s in b.build().spans}
        self.assertEqual(spans[sid("ok")]["status"], {"code": 1})
        bad = spans[sid("bad1")]
        self.assertEqual(bad["status"], {"code": 2, "message": "first"})
        self.assertEqual(
            bad["events"],
            [
                {
                    "name": "exception",
                    "timeUnixNano": str(BASE + 2 * SECOND),
                    "attributes": [
                        {"key": "exception.message", "value": {"stringValue": "first"}},
                        {"key": "exception.type", "value": {"stringValue": "RateLimit"}},
                    ],
                }
            ],
        )
        root = spans[sid("root")]
        # The earliest failed step, as the Agentforce converter does.
        self.assertEqual(root["status"], {"code": 2, "message": "first"})
        self.assertEqual(root["events"][0]["timeUnixNano"], str(BASE + 3 * SECOND))
        self.assertEqual(
            root["events"][0]["attributes"],
            [
                {"key": "exception.message", "value": {"stringValue": "first"}},
                {"key": "exception.type", "value": {"stringValue": "RateLimit"}},
            ],
        )

    def test_same_start_tie_breaks_on_lower_span_id(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE + SECOND)
        for name in ("x", "y"):
            b.step(
                sid(name),
                name,
                start=BASE,
                end=BASE,
                error=SpanError("Err" + name, "msg-" + name),
            )
        winner = {sid("x"): "x", sid("y"): "y"}[min(sid("x"), sid("y"))]
        root = b.build().spans[0]
        self.assertEqual(root["status"], {"code": 2, "message": "msg-" + winner})
        self.assertEqual(
            root["events"][0]["attributes"],
            [
                {"key": "exception.message", "value": {"stringValue": "msg-" + winner}},
                {"key": "exception.type", "value": {"stringValue": "Err" + winner}},
            ],
        )

    def test_nested_error_marks_root(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE + SECOND)
        parent = b.step(sid("parent"), "parent", start=BASE, end=BASE + SECOND)
        b.tool_call(
            sid("deep"),
            tool_name="t",
            start=BASE,
            end=BASE,
            parent=parent,
            error=SpanError("Deep", "grandchild"),
        )
        spans = {s["spanId"]: s for s in b.build().spans}
        self.assertEqual(spans[sid("parent")]["status"], {"code": 1})
        self.assertEqual(spans[sid("root")]["status"], {"code": 2, "message": "grandchild"})

    def test_root_own_error_wins(self) -> None:
        b = builder()
        b.root(sid("root"), start=BASE, end=BASE, error=SpanError("TurnFailed", "turn"))
        b.step(sid("s"), "s", start=BASE, end=BASE, error=SpanError("StepFailed", "step"))
        root = b.build().spans[0]
        self.assertEqual(root["status"], {"code": 2, "message": "turn"})

    def test_bad_error(self) -> None:
        with self.assertRaises(TraceOutputError):
            SpanError("", "x")
        b = builder()
        with self.assertRaises(TraceOutputError):
            b.root(sid("root"), start=BASE, end=BASE, error="boom")  # type: ignore[arg-type]


class ExtraAttributeTests(TestCase):
    def setUp(self) -> None:
        self.b = builder()
        self.b.root(sid("root"), start=BASE, end=BASE)

    def test_pass_through(self) -> None:
        self.b.step(
            sid("s"),
            "s",
            start=BASE,
            end=BASE,
            attributes={"cortex.step": 3, "cortex.flag": True, "cortex.tags": ["a"], "x": None},
        )
        types = typed(self.b.build().spans[1])
        self.assertEqual(types["cortex.step"], {"intValue": "3"})
        self.assertEqual(types["cortex.flag"], {"boolValue": True})
        self.assertNotIn("x", types)

    def test_forbidden_everywhere(self) -> None:
        for key in [
            "montecarlo.agent_name",
            "montecarlo.agent_mcon",
            "mcd.account_id",
            "gen_ai.conversation.id",
            "montecarlo.collected_ts",
            "gen_ai.operation.name",
            "gen_ai.tool.call.arguments",
            "gen_ai.agent.version",
            "llm.model_name",
            "user.id",
        ]:
            with self.assertRaises(TraceOutputError, msg=key):
                self.b.step(sid("s"), "s", start=BASE, end=BASE, attributes={key: "x"})
            with self.assertRaises(TraceOutputError, msg=key):
                self.b.llm_call(sid("l"), model="m", start=BASE, end=BASE, attributes={key: "x"})

    def test_helper_owned_prefixes(self) -> None:
        for key in ["gen_ai.evaluation.name", "montecarlo.feedback.trace_id", "exception.type"]:
            with self.assertRaisesRegex(TraceOutputError, "set by the helpers", msg=key):
                self.b.step(sid("s"), "s", start=BASE, end=BASE, attributes={key: "x"})

    def test_request_prefix_only_on_llm(self) -> None:
        with self.assertRaisesRegex(TraceOutputError, "allowed on LLM spans only"):
            self.b.step(sid("s"), "s", start=BASE, end=BASE, attributes={"gen_ai.request.x": 1})
        self.b.llm_call(
            sid("l"), model="m", start=BASE, end=BASE, attributes={"gen_ai.request.x": 1}
        )
        self.assertEqual(attrs(self.b.build().spans[1])["gen_ai.request.x"], "1")

    def test_attributes_must_be_a_mapping(self) -> None:
        pairs: Any = [("k", "v")]
        with self.assertRaisesRegex(TraceOutputError, "must be a mapping"):
            builder().root(sid("root"), start=BASE, end=BASE, attributes=pairs)
        with self.assertRaisesRegex(TraceOutputError, "must be a mapping"):
            self.b.step(sid("s"), "s", start=BASE, end=BASE, attributes=pairs)

    def test_list_values_are_copied(self) -> None:
        tags = ["a"]
        for name in ("s1", "s2", "s3"):
            self.b.step(sid(name), name, start=BASE, end=BASE, attributes={"cortex.tags": tags})
            tags.append(name)
        spans = {s["name"]: s for s in self.b.build().spans}
        for name, count in (("s1", 1), ("s2", 2), ("s3", 3)):
            self.assertEqual(len(attrs(spans[name])["cortex.tags"]["values"]), count, name)

    def test_request_and_response_only_on_llm(self) -> None:
        for key in ["gen_ai.request.temperature", "gen_ai.response.model"]:
            with self.assertRaises(TraceOutputError, msg=key):
                self.b.tool_call(sid("t"), tool_name="t", start=BASE, end=BASE, attributes={key: 1})
        self.b.llm_call(
            sid("l"),
            model="m",
            start=BASE,
            end=BASE,
            attributes={"gen_ai.request.temperature": 0.2, "gen_ai.response.model": "m-1"},
        )

    def test_traceloop_rejected_on_every_span(self) -> None:
        # On the root it routes the turn to the legacy MV; on a tool span it replaces
        # gen_ai.tool.call.arguments in AO's tool events.
        with self.assertRaises(TraceOutputError):
            builder().root(
                sid("root"), start=BASE, end=BASE, attributes={"traceloop.entity.input": "x"}
            )
        with self.assertRaises(TraceOutputError):
            self.b.tool_call(
                sid("t"),
                tool_name="t",
                start=BASE,
                end=BASE,
                attributes={"traceloop.entity.input": "{}"},
            )

    def test_rejected_span_leaves_builder_unchanged(self) -> None:
        with self.assertRaises(TraceOutputError):
            self.b.step(sid("s"), "s", start=BASE, end=BASE, attributes={"bad": {"a": 1}})
        self.assertEqual(len(self.b.build().spans), 1)
        self.b.step(sid("s"), "s", start=BASE, end=BASE)

    def test_rejected_span_does_not_move_collected_ts(self) -> None:
        late = BASE + 99 * SECOND
        with self.assertRaisesRegex(TraceOutputError, "ends before"):
            self.b.step(sid("s"), "s", start=BASE + 1, end=BASE, progress_ts=late)
        with self.assertRaises(TraceOutputError):
            self.b.step(
                sid("t"), "t", start=BASE, end=BASE, duration_basis="guessed", progress_ts=late
            )
        trace = self.b.build()
        self.assertEqual(len(trace.spans), 1)
        self.assertEqual(trace.collected_ts, "2026-01-01T00:00:10.000000000Z")


class ReadPathRuleTests(TestCase):
    """Rules that keep spans readable by AO's tool events, spans view and turn rollup."""

    def setUp(self) -> None:
        self.b = builder()
        self.b.root(sid("root"), start=BASE, end=BASE + SECOND)

    def test_string_tool_payloads_are_written_as_given(self) -> None:
        self.b.tool_call(
            sid("t"), tool_name="t", start=BASE, end=BASE, arguments="a b", result="ok"
        )
        values = attrs(self.b.build().spans[1])
        self.assertEqual(values["gen_ai.tool.call.arguments"], "a b")
        self.assertEqual(values["gen_ai.tool.call.result"], "ok")
        self.assertNotIn("gen_ai.tool.call.id", values)

    def test_retrieval_writes_tool_payload_keys(self) -> None:
        self.b.retrieval(sid("r"), tool_name="kb", start=BASE, end=BASE, query="q", documents=[1])
        values = attrs(self.b.build().spans[1])
        self.assertEqual(values["gen_ai.tool.call.arguments"], "q")
        self.assertEqual(values["gen_ai.tool.call.result"], "[1]")

    def test_tool_payload_keys_are_helper_owned(self) -> None:
        for key in ["gen_ai.tool.call.id", "gen_ai.tool.call.arguments", "gen_ai.tool.call.result"]:
            with self.assertRaises(TraceOutputError, msg=key):
                self.b.tool_call(
                    sid("t"), tool_name="t", start=BASE, end=BASE, attributes={key: "x"}
                )

    def test_namespaces_ao_reads_are_rejected(self) -> None:
        # Each key is in a namespace AO's readers interpret.
        keys = [
            "session.id",
            "montecarlo.association_properties.thread_id",
            "montecarlo.turn.reply_source",
            "montecarlo.task",
            "snow.ai.observability.agent.thread_id",
            "snow.ai.observability.agent.planning.model",
            "snow.ai.observability.agent.planning.token_count.input",
            "traceloop.span.kind",
            "traceloop.association.properties.call_purpose",
            "openinference.span.kind",
            "ai.observability.record_root.input",
            "gcp.vertex.agent.tool_response",
            "llm.input_messages.0.message.content",
            "llm.token_count.total",
            "gen_ai.prompt.0.content",
            "gen_ai.completion.0.content",
            "gen_ai.usage.prompt_tokens",
            "gen_ai.usage.total_tokens",
        ]
        for key in keys:
            for add in (
                lambda: self.b.step(sid("s"), "s", start=BASE, end=BASE, attributes={key: "x"}),
                lambda: self.b.llm_call(
                    sid("l"), model="m", start=BASE, end=BASE, attributes={key: "x"}
                ),
                lambda: builder().root(sid("root"), start=BASE, end=BASE, attributes={key: "x"}),
            ):
                with self.assertRaisesRegex(TraceOutputError, "namespace AO reads", msg=key):
                    add()
        self.assertEqual(len(self.b.build().spans), 1)

    def test_parents_of_helper_keys_are_rejected(self) -> None:
        for key in ["gen_ai", "gen_ai.input", "gen_ai.output", "gen_ai.tool.call", "user"]:
            with self.assertRaises(TraceOutputError, msg=key):
                builder().root(sid("root"), start=BASE, end=BASE, attributes={key: "x"})
            with self.assertRaises(TraceOutputError, msg=key):
                self.b.llm_call(sid("l"), model="m", start=BASE, end=BASE, attributes={key: "x"})

    def test_keys_nested_under_helper_keys_are_rejected(self) -> None:
        for key in ["user.id.hash", "gen_ai.input.messages.count", "gen_ai.tool.call.id.x"]:
            with self.assertRaisesRegex(TraceOutputError, "nested under", msg=key):
                builder(user_id="u1").root(sid("root"), start=BASE, end=BASE, attributes={key: "h"})
            with self.assertRaisesRegex(TraceOutputError, "nested under", msg=key):
                self.b.step(sid("s"), "s", start=BASE, end=BASE, attributes={key: "h"})

    def test_source_namespaces_and_standard_keys_pass_through(self) -> None:
        extra = {
            "cortex.step": 1,
            "salesforce.usage.status": "unavailable",
            "acme.anything": "x",
            "gen_ai.agent.name": "a",
            "gen_ai.tool.description": "d",
            "gen_ai.provider.name": "openai",
        }
        self.b.step(sid("s"), "s", start=BASE, end=BASE, attributes=extra)
        values = attrs(self.b.build().spans[1])
        for key in extra:
            self.assertIn(key, values)

    def test_resource_attributes_reject_namespaces_ao_reads(self) -> None:
        for key in ["snow.user.name", "session.id", "llm.provider"]:
            with self.assertRaisesRegex(TraceOutputError, "namespace AO reads", msg=key):
                to_resource_spans([], {key: "x"})
        to_resource_spans([], {"service.name": "s", "cortex.account": "a"})

    def test_cache_tokens(self) -> None:
        self.b.llm_call(
            sid("l"),
            model="m",
            start=BASE,
            end=BASE,
            input_tokens=100,
            cache_read_input_tokens=50,
            cache_creation_input_tokens=25,
        )
        values = typed(self.b.build().spans[1])
        self.assertEqual(values["gen_ai.usage.cache_read.input_tokens"], {"intValue": "50"})
        self.assertEqual(values["gen_ai.usage.cache_creation.input_tokens"], {"intValue": "25"})
        for key in ["gen_ai.usage.cache_read.input_tokens", "gen_ai.usage.cache_creation.x"]:
            with self.assertRaises(TraceOutputError, msg=key):
                self.b.llm_call(sid("x"), model="m", start=BASE, end=BASE, attributes={key: 1})
        with self.assertRaises(TraceOutputError):
            self.b.llm_call(sid("x"), model="m", start=BASE, end=BASE, cache_read_input_tokens=-1)

    def test_empty_optional_tool_fields_mean_not_given(self) -> None:
        self.b.tool_call(sid("t"), tool_name="t", start=BASE, end=BASE, call_id="", tool_type="")
        self.b.retrieval(sid("r"), tool_name="kb", start=BASE, end=BASE, data_source_id="")
        for span in self.b.build().spans[1:]:
            values = attrs(span)
            for key in ["gen_ai.tool.call.id", "gen_ai.tool.type", "gen_ai.data_source.id"]:
                if key == "gen_ai.tool.type" and span["spanId"] == sid("r"):
                    continue  # retrieval always sets datastore
                self.assertNotIn(key, values)

    def test_empty_identity_fields_still_fail(self) -> None:
        for kwargs in [{"user_id": ""}, {"agent_version": ""}]:
            with self.assertRaises(TraceOutputError, msg=str(kwargs)):
                builder(**kwargs)

    def test_timestamps_before_2000_are_rejected(self) -> None:
        millis = BASE // 1_000_000  # a millisecond value passed as nanoseconds
        with self.assertRaisesRegex(TraceOutputError, "before 2000"):
            self.b.step(sid("s"), "s", start=millis, end=millis)
        with self.assertRaisesRegex(TraceOutputError, "before 2000"):
            self.b.step(sid("s"), "s", start=BASE, end=BASE, progress_ts=millis)
        with self.assertRaisesRegex(TraceOutputError, "before 2000"):
            builder(progress_ts=1)
        self.assertEqual(len(self.b.build().spans), 1)

    def test_root_accepts_turns_with_text_on_one_side(self) -> None:
        tool_only: Dict[str, Any] = {
            "role": "assistant",
            "parts": [{"type": "tool_call", "id": "c1", "name": "t", "arguments": {}}],
        }
        image_only: Dict[str, Any] = {
            "role": "user",
            "parts": [{"type": "uri", "modality": "image", "uri": "https://x/y.png"}],
        }
        cases: List[Dict[str, Any]] = [
            {"input_messages": [text_message("user", "hi")], "output_messages": [tool_only]},
            {"input_messages": [image_only], "output_messages": [text_message("assistant", "a")]},
            {"input_messages": [text_message("system", "only instructions")]},
        ]
        for kwargs in cases:
            b = builder()
            b.root(sid("root"), start=BASE, end=BASE, **kwargs)
            self.assertEqual(len(b.build().spans), 1, msg=str(kwargs))

    def test_root_accepts_other_roles_alongside(self) -> None:
        b = builder()
        b.root(
            sid("root"),
            start=BASE,
            end=BASE,
            input_messages=[text_message("system", "be brief"), text_message("user", "hi")],
            output_messages=[text_message("assistant", "hello"), text_message("tool", "x")],
        )
        self.assertIn("gen_ai.input.messages", attrs(b.build().spans[0]))

    def test_child_spans_accept_any_role(self) -> None:
        self.b.step(
            sid("s"), "s", start=BASE, end=BASE, input_messages=[text_message("system", "x")]
        )
        self.assertEqual(len(self.b.build().spans), 2)
