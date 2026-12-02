"""Tests for data models."""

import json
import re
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

import dspy
import pytest

from cmpnd.models import (
    EvalExampleBuilder,
    EvalRunBuilder,
    SpanType,
    TraceStatus,
)
from cmpnd.trace_lifecycle import TraceDraft
from tests._lifecycle import (
    completed_trace_body,
    lone_span,
    span_body,
    started_trace,
    trace_finalize_body,
    trace_start_body,
)

# U+0000 and the UTF-16 surrogate range: valid JSON, un-storable in a Postgres
# jsonb column. Re-declared here rather than imported so the tests pin the
# invariant independently of the implementation's own pattern.
_UNSTORABLE = re.compile("[\x00\ud800-\udfff]")


def assert_jsonb_storable(payload: Any) -> None:
    """Assert every string in ``payload``'s wire body is jsonb-storable.

    Reads the payload the way the server does — serialize, then decode, then
    inspect the *decoded* text (keys included). Scanning the raw wire for the
    literal ``\\u0000`` escape instead would false-alarm on a nested JSON
    document (e.g. the ``repl_history`` attribute), where the escape is itself
    escaped and the column receives harmless literal text.
    """
    stack: list[Any] = [json.loads(json.dumps(payload))]
    while stack:
        node = stack.pop()
        if isinstance(node, str):
            assert not _UNSTORABLE.search(node), f"un-storable code point survived in {node!r}"
        elif isinstance(node, dict):
            for key, val in node.items():
                stack.append(key)
                stack.append(val)
        elif isinstance(node, list):
            stack.extend(node)


class TestSpanType:
    """Tests for SpanType enum."""

    def test_span_type_values(self):
        """Test all span type values exist."""
        assert SpanType.UNKNOWN.value == "unknown"
        assert SpanType.MODULE.value == "module"
        assert SpanType.PREDICT.value == "predict"
        assert SpanType.CHAIN_OF_THOUGHT.value == "chain_of_thought"
        assert SpanType.REACT.value == "react"
        assert SpanType.RETRIEVE.value == "retrieve"
        assert SpanType.LM_CALL.value == "lm_call"
        assert SpanType.ADAPTER_FORMAT.value == "adapter_format"
        assert SpanType.ADAPTER_PARSE.value == "adapter_parse"
        assert SpanType.TOOL.value == "tool"
        assert SpanType.EVALUATION.value == "evaluation"


class TestTraceStatus:
    """Tests for TraceStatus enum."""

    def test_trace_status_values(self):
        """Test all trace status values exist."""
        assert TraceStatus.UNSET.value == "unset"
        assert TraceStatus.OK.value == "ok"
        assert TraceStatus.ERROR.value == "error"


class TestOpenSpan:
    """An open span captures values while it runs, and its close records them."""

    def test_an_open_span_starts_empty(self):
        span = lone_span("test_span")

        assert span.name == "test_span"
        assert span.span_type == SpanType.UNKNOWN
        assert span.inputs == {}
        assert span.outputs == {}
        assert not span.closed

    def test_set_inputs(self):
        span = lone_span()
        span.set_inputs({"question": "What is 2+2?"})

        assert span.inputs == {"question": "What is 2+2?"}

    def test_set_outputs_dict(self):
        span = lone_span()
        span.set_outputs({"answer": "4"})

        assert span.outputs == {"answer": "4"}

    def test_set_outputs_non_dict(self):
        """A value that is not a dict is kept under ``result``."""
        span = lone_span()
        span.set_outputs("simple result")

        assert span.outputs == {"result": "simple result"}

    def test_set_attribute(self):
        span = lone_span()
        span.set_attribute("custom_key", "custom_value")
        span.set_attribute("numeric", 42)

        assert span.attributes["custom_key"] == "custom_value"
        assert span.attributes["numeric"] == "42"

    def test_a_recorded_error_ends_the_span_in_error(self):
        span = lone_span()
        span.set_error(ValueError("something went wrong"))

        closed = span.close()
        assert closed.outcome == "error"
        assert closed.error_message == "something went wrong"
        assert closed.error_type == "ValueError"

    def test_an_error_at_close_ends_the_span_in_error(self):
        closed = lone_span().close(error=KeyError("k"))
        assert (closed.outcome, closed.error_type) == ("error", "KeyError")

    def test_a_span_without_an_error_ends_ok(self):
        closed = lone_span().close()
        assert (closed.outcome, closed.error_message, closed.error_type) == ("ok", None, None)

    def test_a_span_closes_once(self):
        span = lone_span()
        span.close()
        assert span.closed
        with pytest.raises(RuntimeError, match="already closed"):
            span.close()

    def test_add_event(self):
        span = lone_span()
        span.add_event("cache_hit", {"key": "abc123"})

        assert len(span.events) == 1
        assert span.events[0]["name"] == "cache_hit"
        assert span.events[0]["attributes"] == {"key": "abc123"}
        assert "timestamp" in span.events[0]

    def test_the_closed_span_body(self):
        trace_id = uuid4()
        parent_id = uuid4()
        start_time = datetime(2026, 11, 10, tzinfo=timezone.utc)
        end_time = datetime(2026, 11, 10, 0, 0, 2, tzinfo=timezone.utc)

        span = lone_span(
            "test_span",
            SpanType.PREDICT,
            trace_id=trace_id,
            parent_span_id=parent_id,
            at=start_time,
            model_name="gpt-4",
            prompt_tokens=100,
        )
        span.set_inputs({"q": "test"})
        span.set_outputs({"a": "result"})

        body = span_body(span.close(at=end_time))

        assert body["span_id"] == str(span.span_id)
        assert body["trace_id"] == str(trace_id)
        assert body["parent_span_id"] == str(parent_id)
        assert body["name"] == "test_span"
        assert body["span_type"] == "predict"
        assert body["status"] == "ok"
        assert body["start_time"] == start_time.isoformat()
        assert body["end_time"] == end_time.isoformat()
        assert body["model_name"] == "gpt-4"
        assert body["prompt_tokens"] == 100
        assert body["inputs"] == {"q": "test"}
        assert body["outputs"] == {"a": "result"}

    def test_a_closed_span_keeps_what_it_captured_at_close(self):
        span = lone_span()
        span.set_outputs({"a": "first"})
        closed = span.close()
        span.set_outputs({"a": "later"})
        assert span_body(closed)["outputs"] == {"a": "first"}


class TestUnstorableCodePointsStripped:
    """A captured value carrying U+0000 (or a lone UTF-16 surrogate) is valid
    JSON yet cannot be stored in a Postgres jsonb column — the server rejects it
    with SQLSTATE 22P05. The SDK is the producer, so it strips such code points
    at the _safe_serialize chokepoint every input/output/attribute flows through,
    emitting jsonb-storable JSON rather than relying on the server to reject the
    batch. Built with chr(...) at runtime (no escape literal, which the test
    tooling mangles into a raw NUL)."""

    def test_nul_stripped_from_inputs_outputs_attributes(self):
        import json

        nul = chr(0)  # U+0000
        span = lone_span("s", SpanType.MODULE)
        span.set_inputs({"q": "a" + nul + "b"})
        span.set_outputs({"r": "x" + nul + "y"})
        span.set_attribute("note", "p" + nul + "q")

        api = span_body(span.close())
        # Stripped in the returned structure...
        assert api["inputs"]["q"] == "ab"
        assert api["outputs"]["r"] == "xy"
        assert api["attributes"]["note"] == "pq"
        # ...so the serialized wire body carries no NUL in any form.
        wire = json.dumps(api)
        assert "\\u0000" not in wire
        assert nul not in wire

    def test_nul_stripped_from_dict_key(self):
        import json

        span = lone_span("s", SpanType.MODULE)
        span.set_inputs({"k" + chr(0): "v"})
        api = span_body(span.close())
        assert api["inputs"] == {"k": "v"}
        assert "\\u0000" not in json.dumps(api)

    def test_lone_surrogate_stripped(self):
        import json

        span = lone_span("s", SpanType.MODULE)
        span.set_inputs({"q": "a" + chr(0xD800) + "b"})  # lone high surrogate
        api = span_body(span.close())
        assert api["inputs"]["q"] == "ab"
        # json.dumps would emit \ud800 for a surviving lone surrogate.
        assert "\\ud800" not in json.dumps(api).lower()

    def test_trace_tags_metadata_scrubbed(self):
        # Trace-level tags/metadata reach the server's start/finalize/metadata
        # handlers, which cast them via `jsonObj(...)::jsonb` — so an un-storable
        # code point there gets the trace rejected (SQLSTATE 22P05) exactly like
        # span fields do. Scrub them at the same _safe_serialize chokepoint, in
        # both keys and values, across every payload that carries them.
        import json

        nul = chr(0)  # U+0000
        sur = chr(0xD800)  # lone high surrogate
        # Both code points, in both keys and values, across tags and metadata.
        trace = started_trace(tags={"env" + nul: "prod" + sur}, metadata={"user" + sur: "alice" + nul})

        # The maps reach the wire only as labels, scrubbed.
        start = trace_start_body(trace.start_record())
        labels = start["metadata_facts"][0]["labels"]["set"]
        assert labels["env"] == "prod"
        assert labels["user"] == "alice"

        completed = trace.end()
        for payload in (start, completed_trace_body(completed), trace_finalize_body(completed)):
            assert "tags" not in payload
            assert "metadata" not in payload
            wire = json.dumps(payload)
            assert "\\u0000" not in wire
            assert nul not in wire
            assert "\\ud800" not in wire.lower()

    def test_enum_value_scrubbed(self):
        # A value reaches the Enum branch of _safe_serialize only when it is an
        # Enum that is NOT also a str: a str-backed Enum (SpanType, TraceStatus)
        # matches the earlier `isinstance(value, str)` branch and is scrubbed
        # there. So a plain Enum with a string member value is what exercises the
        # Enum branch itself — pre-fix it returned `.value` unscrubbed.
        import json
        from enum import Enum

        class Plain(Enum):
            NUL = "a" + chr(0) + "b"  # U+0000
            SUR = "x" + chr(0xD800) + "y"  # lone high surrogate

        span = lone_span("s", SpanType.MODULE)
        span.set_inputs({"nul": Plain.NUL, "sur": Plain.SUR})

        api = span_body(span.close())
        assert api["inputs"]["nul"] == "ab"
        assert api["inputs"]["sur"] == "xy"
        wire = json.dumps(api)
        assert "\\u0000" not in wire
        assert chr(0) not in wire
        assert "\\ud800" not in wire.lower()

    def test_component_signatures_scrubbed(self):
        # component_signatures is forwarded verbatim by the server into a jsonb
        # column, and program registration is best-effort there (a rejection is
        # only logged), so an un-storable code point in it is lost data with no
        # error anywhere. The SDK is the only place that can prevent it.
        nul = chr(0)
        trace = started_trace(
            component_signatures=[{"name" + nul: "Predict" + chr(0xD800), "instructions": "do" + nul + "it"}]
        )

        for payload in (trace_start_body(trace.start_record()), completed_trace_body(trace.end())):
            assert payload["started_fact"]["component_signatures"] == [{"name": "Predict", "instructions": "doit"}]
            assert_jsonb_storable(payload)

    def test_error_message_scrubbed_on_span_and_trace(self):
        # error_message is a plain string on the wire, bound for a TEXT column —
        # it never passes through _safe_serialize. A NUL is valid UTF-8 but
        # PostgreSQL text cannot hold it, and it is rejected with a different
        # code than the JSON columns use, so it was a 500 of its own. It is also
        # the most likely field to carry one: str(exception) routinely quotes the
        # captured data the code point came from.
        nul = chr(0)
        span = lone_span("root", SpanType.MODULE)
        span.set_error(ValueError("bad input: 'a" + nul + "b'" + chr(0xD800)))
        span_payload = span_body(span.close())
        assert span_payload["error_message"] == "bad input: 'ab'"
        assert_jsonb_storable(span_payload)

        # The start carries no completion (the run has not failed yet); the whole
        # body and the streaming finalize both carry its fact.
        trace = started_trace().end(error="boom" + nul + "tail" + chr(0xDFFF))
        for payload in (completed_trace_body(trace), trace_finalize_body(trace)):
            assert payload["completion_fact"]["error_message"] == "boomtail"
            assert "error_message" not in payload
            assert_jsonb_storable(payload)

    def test_error_message_scrubbed_on_eval_run_and_example(self):
        # eval_runs.error_message and eval_examples.error_message are text
        # columns on the same footing as the trace/span ones.
        nul = chr(0)
        example = EvalExampleBuilder(eval_run_id="ev_x", example_index=0)
        example.set_error(RuntimeError("row 3: 'x" + nul + "y'"))
        ex_payload = example.to_api_dict()
        assert ex_payload["error_message"] == "row 3: 'xy'"
        assert_jsonb_storable(ex_payload)

        run = EvalRunBuilder(eval_run_id="ev_x")
        run.set_error(RuntimeError("failed on 'x" + nul + "y'"))
        run_payload = run.to_api_dict()
        assert run_payload["error_message"] == "failed on 'xy'"
        assert_jsonb_storable(run_payload)

    def test_class_value_repr_scrubbed(self):
        # A captured class serializes as repr(), which a metaclass is free to
        # define — so the text is not structurally bounded. DSPy signatures are
        # exactly that shape: SignatureMeta.__repr__ interpolates the
        # instructions and field metadata.
        class Meta(type):
            def __repr__(cls) -> str:
                return "Sig(" + chr(0) + chr(0xD800) + ")"

        class Signatureish(metaclass=Meta):
            pass

        span = lone_span("s", SpanType.MODULE)
        span.set_inputs({"sig": Signatureish})

        api = span_body(span.close())
        assert api["inputs"]["sig"] == "Sig()"
        assert_jsonb_storable(api)

    def test_object_attribute_names_scrubbed(self):
        # A captured object serializes as its __dict__, so its attribute names
        # become jsonb object keys — the same exposure the dict branch has.
        class Holder:
            pass

        obj = Holder()
        obj.__dict__["a" + chr(0) + "b"] = "v"
        span = lone_span("s", SpanType.MODULE)
        span.set_inputs({"o": obj})

        api = span_body(span.close())
        assert api["inputs"]["o"] == {"ab": "v", "__type__": "Holder"}
        assert_jsonb_storable(api)

    def test_slots_attribute_names_and_type_name_scrubbed(self):
        # CPython requires `class` __slots__ entries to be identifiers, so the
        # only way this branch sees an un-storable name is a __slots__ tuple
        # rebound after class creation with __getattr__ answering for it. Exotic,
        # but it is one scrub call to close rather than reason about.
        slot = "a" + chr(0) + "b"

        class Slotted:
            __slots__ = ("kept",)

            def __getattr__(self, name: str) -> str:
                if name.startswith("__"):  # keep dunder probes (toDict, __dict__) honest
                    raise AttributeError(name)
                return "v"

        Slotted.__slots__ = (slot,)
        span = lone_span("s", SpanType.MODULE)
        span.set_inputs({"o": Slotted()})

        api = span_body(span.close())
        assert api["inputs"]["o"] == {"ab": "v", "__type__": "Slotted"}
        assert_jsonb_storable(api)

    def test_circular_ref_marker_and_type_tag_scrubbed(self):
        # The cycle marker and the __type__ tag both interpolate a class name.
        # CPython refuses an un-storable code point in a real class name, so the
        # only way one arrives is a metaclass answering __name__ itself —
        # defensive rather than expected, but it is one scrub call per site.
        class Meta(type):
            @property
            def __name__(cls) -> str:
                return "a" + chr(0) + "b"

        class Looping(metaclass=Meta):
            pass

        obj = Looping()
        obj.loop = obj
        span = lone_span("s", SpanType.MODULE)
        span.set_inputs({"o": obj})

        api = span_body(span.close())
        assert api["inputs"]["o"]["__type__"] == "ab"
        assert api["inputs"]["o"]["loop"] == "<circular ref: ab>"
        assert_jsonb_storable(api)

    def test_repl_history_nested_json_is_storable(self):
        # repl_history rides as JSON *text* in an attribute value, so it reaches
        # the column through the attributes scrub like any other string. Pin the
        # invariant so it doesn't rest on json.dumps' ensure_ascii default.
        span = lone_span("react", SpanType.REACT)
        span.repl_history = [{"turn": 0, "observation": "a" + chr(0) + "b" + chr(0xD800)}]

        api = span_body(span.close())
        assert_jsonb_storable(api)


class TestUnstorableCodePointsInOptimizationPayloads:
    """The optimization-run and dataset payloads carry the same exposure as
    traces — reflective datasets are raw captured LM inputs/outputs, and a
    compiled program state embeds the user's dataset demos — and land in jsonb
    columns the same way. They must go through the same scrub, so the
    "everything jsonb-bound is scrubbed" claim holds for the whole SDK, not just
    the span path."""

    def test_sanitize_scrubs_string_value_dict_key_and_object_fallback(self):
        from cmpnd.optimizers import tracker

        class Stringly:
            def __str__(self) -> str:
                return "s" + chr(0) + "t"

        out = tracker._sanitize_for_json(
            {
                "value": "a" + chr(0) + "b",
                "k" + chr(0xD800): "clean",
                "obj": Stringly(),
            }
        )
        assert out == {"value": "ab", "k": "clean", "obj": "st"}
        assert_jsonb_storable(out)

    def test_run_payload_scrubbed_end_to_end(self):
        from cmpnd.optimizers import gepa_callback, tracker

        nul = chr(0)
        sur = chr(0xD800)
        trk = tracker.OptimizationTracker(
            optimizer_type="GEPA",
            program_name="P",
            config={"note" + nul: "light" + sur},
        )
        trk.compiled_program_state = {"predict": {"demos": [{"question": "q" + nul, "answer": "a" + sur}]}}
        callback = gepa_callback.CmpndGEPACallback(trk)
        callback.on_candidate_selected({"iteration": 1, "candidate_idx": 0, "candidate": {"predict": "old" + nul}})
        callback.on_evaluation_end({"iteration": 1, "candidate_idx": 0, "scores": [1.0]})
        callback.on_reflective_dataset_built(
            {
                "iteration": 1,
                "candidate_idx": 0,
                "components": ["predict"],
                "dataset": {"predict": [{"Inputs": {"q": "in" + nul}, "Feedback": "fb" + sur}]},
            }
        )
        callback.on_proposal_end({"iteration": 1, "new_instructions": {"predict": "new" + sur}})
        callback.on_iteration_end({"iteration": 1, "proposal_accepted": False})
        trk.candidates.append(
            tracker.CandidateData(
                candidate_idx=0,
                instructions={"predict": "cand" + nul},
                val_scores_by_id={"ex" + sur: 1.0},
            )
        )

        api = trk.to_api_dict()
        assert api["config"] == {"note": "light"}
        assert api["compiled_program_state"] == {"predict": {"demos": [{"question": "q", "answer": "a"}]}}
        iteration = api["iterations"][0]
        assert iteration["reflective_dataset"] == {"predict": [{"Inputs": {"q": "in"}, "Feedback": "fb"}]}
        assert iteration["parent_instructions"] == {"predict": "old"}
        assert iteration["proposed_instructions"] == {"predict": "new"}
        candidate = api["candidates"][0]
        assert candidate["instructions"] == {"predict": "cand"}
        assert candidate["val_scores_by_id"] == {"ex": 1.0}
        assert_jsonb_storable(api)

    def test_folded_reflective_dataset_is_stored_scrubbed(self):
        # The fold scrubs, so the tracker's in-memory record is jsonb-storable
        # whichever emit path reads it later.
        from cmpnd.optimizers import gepa_callback

        fold = gepa_callback.IterationFold(left=lambda row: None)
        fold.observe("on_evaluation_end", {"iteration": 1, "candidate_idx": 0, "scores": [1.0]})
        row = fold.observe(
            "on_reflective_dataset_built",
            {
                "iteration": 1,
                "candidate_idx": 0,
                "components": ["predict"],
                "dataset": {"predict": [{"Feedback": "fb" + chr(0)}]},
            },
        )
        assert row is not None and row.reflective_dataset == {"predict": [{"Feedback": "fb"}]}

    def test_gepa_callback_reflective_dataset_scrubbed(self):
        from cmpnd.optimizers import gepa_callback, tracker

        trk = tracker.OptimizationTracker(optimizer_type="GEPA", program_name="P")
        callback = gepa_callback.CmpndGEPACallback(trk)
        callback.on_evaluation_end({"iteration": 1, "candidate_idx": 0, "scores": [1.0]})
        callback.on_reflective_dataset_built(
            {
                "iteration": 1,
                "candidate_idx": 0,
                "components": ["predict"],
                "dataset": {"predict": [{"Feedback": "fb" + chr(0) + chr(0xD800)}]},
            }
        )
        callback.on_iteration_end({"iteration": 1, "proposal_accepted": False})
        assert trk.iterations[0].reflective_dataset == {"predict": [{"Feedback": "fb"}]}

    def test_dataset_payload_examples_scrubbed(self):
        from cmpnd import dataset_sync

        nul = chr(0)
        payload = dataset_sync.build_dataset_payload(
            devset=[dspy.Example(question="q" + nul, answer="a" + chr(0xD800)).with_inputs("question")],
            dataset_hash="deadbeefdeadbeef",
            include_examples=True,
        )
        example = payload["examples"][0]
        assert example["inputs"] == {"question": "q"}
        assert example["expected_outputs"] == {"answer": "a"}
        # The example hash keys dataset dedup and the per-run split-membership
        # join, so it stays derived from the example as given — scrubbing is a
        # storage concern, not an identity change.
        from cmpnd import identity

        assert example["example_hash"] == identity.compute_example_hash({"question": "q" + nul})
        assert_jsonb_storable(payload)


class TestSpanReplHistory:
    """An RLM span's REPL history rides its attributes."""

    def test_span_repl_history_default_empty(self):
        span = lone_span("predict", SpanType.PREDICT)
        assert span.repl_history == []

    def test_span_repl_history_serialized_in_attributes(self):
        span = lone_span("react", SpanType.REACT)
        span.repl_history = [
            {
                "turn": 0,
                "thought": "I should search",
                "tool_name": "search",
                "tool_args": {"q": "test"},
                "observation": "found it",
            },
            {"turn": 1, "thought": "Now I know", "tool_name": "finish", "tool_args": {}, "observation": "done"},
        ]
        attrs = span_body(span.close())["attributes"]
        assert "repl_history" in attrs
        history = json.loads(attrs["repl_history"])
        assert len(history) == 2
        assert history[0]["thought"] == "I should search"

    def test_span_repl_history_not_in_attributes_when_empty(self):
        attrs = span_body(lone_span("predict", SpanType.PREDICT).close())["attributes"]
        assert "repl_history" not in attrs


class TestTraceStages:
    """A trace's stages: a draft starts, a started trace ends, and each stage's
    record carries the facts its route needs."""

    def test_a_draft_batches_by_default(self):
        assert TraceDraft().streaming is False

    def test_a_draft_starts_once(self):
        draft = TraceDraft()
        draft.start()
        with pytest.raises(RuntimeError, match="already started"):
            draft.start()

    def test_a_trace_ends_once(self):
        trace = started_trace()
        trace.end()
        with pytest.raises(RuntimeError, match="already ended"):
            trace.end()

    def test_a_trace_ends_only_with_its_own_spans(self):
        trace = started_trace()
        stranger = lone_span().close()
        with pytest.raises(ValueError, match="not a span of trace"):
            trace.end([stranger])

    def test_the_whole_body_carries_its_spans(self):
        trace = started_trace()
        span = trace.open_span("test", SpanType.PREDICT)
        body = completed_trace_body(trace.end([span.close()]))
        assert [s["span_id"] for s in body["spans"]] == [str(span.span_id)]

    def test_run_links_ride_the_started_fact(self):
        trace = started_trace(optimization_run_id="op_1", eval_run_id="ev_1")
        body = completed_trace_body(trace.end())
        assert body["started_fact"]["optimization_run_id"] == "op_1"
        assert body["started_fact"]["eval_run_id"] == "ev_1"
        assert "optimization_run_id" not in body
        assert "eval_run_id" not in body

    def test_null_run_ids_in_started_fact(self):
        started = completed_trace_body(started_trace().end())["started_fact"]
        assert started["optimization_run_id"] is None
        assert started["eval_run_id"] is None

    def test_the_whole_body(self):
        start_time = datetime(2026, 3, 23, tzinfo=timezone.utc)
        trace = started_trace(at=start_time, module_class="TestProgram", tags={"test": "true"})
        body = completed_trace_body(trace.end(at=start_time))

        assert body["trace_id"] == str(trace.trace_id)
        assert body["completion_fact"]["status"] == "ok"
        # The body carries the trace's facts and spans, and nothing else.
        assert set(body) == {
            "trace_id",
            "schema_version",
            "started_fact",
            "completion_fact",
            "metadata_facts",
            "spans",
        }
        # The class and the tags travel only as labels.
        labels = body["metadata_facts"][0]["labels"]["set"]
        assert labels["dspy.module_class"] == "TestProgram"
        assert labels["test"] == "true"
        assert body["spans"] == []

    def test_the_start_body(self):
        """The start carries the started fact and the labels, and nothing else."""
        trace = started_trace(
            at=datetime(2026, 3, 23, tzinfo=timezone.utc),
            module_class="TestProgram",
            signature_name="BasicQA",
            signature_summary="question -> answer",
            signature_input_fields=["question"],
            signature_output_fields=["answer"],
        )

        body = trace_start_body(trace.start_record())

        assert set(body) == {"schema_version", "started_fact", "metadata_facts", "trace_id"}
        started = body["started_fact"]
        assert started["start_time"] == "2026-03-23T00:00:00+00:00"
        # The class travels only as the dspy.module_class label.
        assert "module_class" not in started
        assert "program_signature_hash" not in started
        assert started["signature_name"] == "BasicQA"
        assert started["signature_summary"] == "question -> answer"
        assert started["signature_input_fields"] == ["question"]
        assert started["signature_output_fields"] == ["answer"]

    def test_no_body_carries_a_program_version(self):
        """A trace's version is the deployment id serve stamps, so no body carries a
        free-form program_version, and a draft takes none."""
        trace = started_trace()
        start = trace_start_body(trace.start_record())
        completed = trace.end()
        for body in (start, completed_trace_body(completed), trace_finalize_body(completed)):
            assert "program_version" not in body
            assert "program_version" not in body.get("started_fact", {})
        with pytest.raises(TypeError):
            TraceDraft(program_version="1.0")  # type: ignore[call-arg]

    def test_the_start_carries_the_root_span_type(self):
        """The root module's span type rides the start so serve can classify a
        streaming trace at start, before any span lands."""
        assert (
            trace_start_body(started_trace(root_span_type="rlm").start_record())["started_fact"]["root_span_type"]
            == "rlm"
        )
        assert trace_start_body(started_trace().start_record())["started_fact"]["root_span_type"] is None

    def test_the_finalize_body(self):
        """The finalize carries the completion fact and the label changes only."""
        start = datetime(2026, 3, 23, tzinfo=timezone.utc)
        trace = started_trace(at=start, tags={"env": "test"})
        body = trace_finalize_body(trace.end(at=datetime(2026, 3, 23, 0, 0, 5, tzinfo=timezone.utc)))

        assert set(body) == {"schema_version", "completion_fact", "metadata_facts", "trace_id"}
        completion = body["completion_fact"]
        assert completion["status"] == "ok"
        assert completion["end_time"] == "2026-03-23T00:00:05+00:00"
        assert completion["duration_ns"] == 5_000_000_000

    def test_an_error_ends_the_trace_in_error(self):
        completion = trace_finalize_body(started_trace().end(error=ValueError("bad")))["completion_fact"]
        assert (completion["status"], completion["error_message"]) == ("error", "bad")


class TestComponentSignatures:
    def test_component_signatures_default_empty(self):
        assert completed_trace_body(started_trace().end())["started_fact"]["component_signatures"] == []

    def test_component_signatures_serialized(self):
        trace = started_trace(
            component_signatures=[
                {
                    "name": "bodyWriter",
                    "inputs": [{"field": "headline", "type": "str"}],
                    "outputs": [{"field": "article", "type": "str"}],
                },
                {
                    "name": "detailWriter",
                    "inputs": [
                        {"field": "headline", "type": "str"},
                        {"field": "article", "type": "str"},
                    ],
                    "outputs": [{"field": "summary", "type": "str"}],
                },
            ]
        )
        d = completed_trace_body(trace.end())["started_fact"]
        assert len(d["component_signatures"]) == 2
        assert d["component_signatures"][0]["name"] == "bodyWriter"
        assert d["component_signatures"][1]["inputs"][1]["field"] == "article"


def test_closed_span_owns_schema_and_exports_independent_bodies():
    span = lone_span()
    span.signature_input_field_schemas = [{"type": "string"}]
    span.set_inputs({"nested": ["original"]})
    closed = span.close()
    span.signature_input_field_schemas[0]["type"] = "number"
    body: Any = span_body(closed)
    body["inputs"]["nested"].clear()
    body["signature_input_field_schemas"][0]["extra"] = True
    replay = span_body(closed)
    assert replay["inputs"] == {"nested": ["original"]}
    assert replay["signature_input_field_schemas"] == [{"type": "string"}]


def test_finished_trace_refuses_late_work():
    trace = started_trace()
    completed = trace.end()
    with pytest.raises(RuntimeError, match="already ended"):
        trace.change_labels(set={"late": "yes"})
    with pytest.raises(RuntimeError, match="already ended"):
        trace.open_span("late")
    assert trace.metadata_facts == completed.metadata
