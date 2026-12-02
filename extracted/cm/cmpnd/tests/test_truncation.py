"""A closed span bounds each captured value by its byte budget."""

import json
import os
from pathlib import Path
from typing import Any

import pytest

from cmpnd.models import SpanType, truncate_field
from tests._lifecycle import lone_span, span_body


def test_span_large_inputs_truncated():
    # Structural truncation (CMP-489): the inputs dict keeps its key; only the
    # oversized value becomes a _truncated envelope — not a flat top-level blob.
    span = lone_span(name="test")
    span.inputs = {"question": "x" * 100000}
    api_dict = span_body(span.close())
    assert isinstance(api_dict["inputs"], dict)
    assert "question" in api_dict["inputs"]
    field = api_dict["inputs"]["question"]
    assert field["_truncated"] is True
    assert field["_type"] == "string"
    assert field["_size_chars"] == 100000
    assert len(field["_preview"]) == 1000


def test_span_large_outputs_truncated():
    span = lone_span(name="test")
    span.outputs = {"answer": "y" * 100000}
    api_dict = span_body(span.close())
    assert isinstance(api_dict["outputs"], dict)
    assert "answer" in api_dict["outputs"]
    assert api_dict["outputs"]["answer"]["_truncated"] is True
    assert api_dict["outputs"]["answer"]["_size_chars"] == 100000


def test_span_large_structured_output_stays_a_tree():
    # The CMP-489 repro shape: a big list under a named key stays a list with a
    # summarized tail, rather than the whole outputs collapsing to a string.
    span = lone_span(name="test")
    span.outputs = {
        "tagging": [{"span": f"s{i}", "label": "ORG", "text": "t" * 200} for i in range(720)],
        "summary": "short summary",
    }
    api_dict = span_body(span.close())
    assert set(api_dict["outputs"]) >= {"tagging", "summary"}  # keys preserved
    assert api_dict["outputs"]["summary"] == "short summary"  # small value intact
    tagging = api_dict["outputs"]["tagging"]
    assert tagging["_truncated"] is True
    assert tagging["_type"] == "list"
    assert tagging["_total_items"] == 720
    assert 0 < tagging["_shown_items"] <= 10
    # The whole truncated payload is valid JSON (the old flat _preview was a
    # mid-object string slice that was not).
    import json

    json.loads(json.dumps(api_dict["outputs"]))


def test_span_small_inputs_not_truncated():
    span = lone_span(name="test")
    span.inputs = {"question": "What is 2+2?"}
    api_dict = span_body(span.close())
    assert api_dict["inputs"]["question"] == "What is 2+2?"


def test_span_small_outputs_not_truncated():
    span = lone_span(name="test")
    span.outputs = {"answer": "4"}
    api_dict = span_body(span.close())
    assert api_dict["outputs"]["answer"] == "4"


def test_span_empty_inputs_not_truncated():
    span = lone_span(name="test")
    span.inputs = {}
    api_dict = span_body(span.close())
    assert api_dict["inputs"] == {}


def test_span_none_inputs_not_truncated():
    """If inputs serialize to None/falsy, no truncation should occur."""
    span = lone_span(name="test")
    span.inputs = {}
    api_dict = span_body(span.close())
    assert api_dict["inputs"] == {}


def test_truncation_preserves_other_span_fields():
    """Truncation should not affect non-input/output fields."""
    span = lone_span(name="test_span")
    span.span_type = SpanType.LM_CALL
    span.model_name = "gpt-4"
    span.inputs = {"question": "x" * 100000}
    api_dict = span_body(span.close())
    assert api_dict["name"] == "test_span"
    assert api_dict["span_type"] == "lm_call"
    assert api_dict["model_name"] == "gpt-4"


# ---------------------------------------------------------------------------
# Structural truncation of dicts (CMP-489): value-aware allocation + key ceiling
# ---------------------------------------------------------------------------


class TestStructuralDictTruncation:
    """models.truncate_field is the single structural truncator; the flat
    _truncate_serialized it replaced is gone (CMP-489)."""

    def test_default_limit_is_65536(self):
        from cmpnd.models import truncate_field

        small = {"data": "x" * 100}
        assert truncate_field(small) == small  # under 64 KB: unchanged

        large = {"data": "x" * 100000}
        result = truncate_field(large)
        assert result["data"]["_truncated"] is True  # per-field, key preserved

    def test_custom_max_size_respected(self):
        from cmpnd.models import truncate_field

        # A cap large enough that the field's truncated preview (<=1000 chars)
        # fits, so the key survives as a truncated envelope rather than being
        # shed by the whole-payload guard.
        data = {"data": "x" * 100000}
        assert truncate_field(data, max_size=200000) == data
        assert truncate_field(data, max_size=2000)["data"]["_truncated"] is True

    def test_value_aware_keeps_every_key(self):
        """A big early value never drops a later small key — every key survives,
        small values whole, the large one truncated in place."""
        from cmpnd.models import truncate_field

        data = {"huge": "x" * 100000, "a": 1, "b": "small", "c": [1, 2, 3]}
        result = truncate_field(data, max_size=2000)
        assert set(result) == {"huge", "a", "b", "c"}
        assert result["a"] == 1
        assert result["b"] == "small"
        assert result["c"] == [1, 2, 3]
        assert result["huge"]["_truncated"] is True

    def test_nested_dict_over_ceiling_is_key_capped(self):
        """A nested dict with more than the key ceiling keeps the first K keys
        and records the total via the dict envelope."""
        from cmpnd.models import _MAX_DICT_KEYS, truncate_field

        # Values sized so the whole exceeds max_size (the ceiling engages) but
        # the 50 kept keys fit within it (the whole-payload guard doesn't trim
        # further) — isolating the key-ceiling behavior.
        n = _MAX_DICT_KEYS + 25
        nested = {f"k{i}": "v" * 80 for i in range(n)}
        result = truncate_field({"blob": nested}, max_size=5000)
        capped = result["blob"]
        assert capped["_truncated"] is True
        assert capped["_type"] == "dict"
        assert capped["_total_keys"] == n
        assert capped["_shown_keys"] == _MAX_DICT_KEYS
        # Kept keys nest under _preview (like list/string/scalar), not inline
        # next to the markers.
        assert "k0" in capped["_preview"]
        assert len(capped["_preview"]) == _MAX_DICT_KEYS

    def test_capped_dict_marker_key_does_not_clobber_user_field(self):
        # CMP-489 regression: markers once sat inline next to the kept keys, so
        # a user nested dict with > _MAX_DICT_KEYS keys that included a key named
        # like a marker (e.g. "_truncated") had that field overwritten. Nesting
        # the kept keys under _preview keeps the user's value intact.
        from cmpnd.models import _MAX_DICT_KEYS, truncate_field

        sentinel = "user-value-should-survive"
        # Insert the colliding key first so it lands within the kept first-K keys.
        nested = {"_truncated": sentinel}  # a user key that collides with a marker
        nested.update({f"k{i}": "v" * 4000 for i in range(_MAX_DICT_KEYS + 25)})
        envelope = truncate_field({"blob": nested}, max_size=5000)["blob"]
        assert envelope["_truncated"] is True  # the marker, not the user value
        assert envelope["_preview"]["_truncated"] == sentinel  # user value survives

    def test_clean_inputs_caps_nested_dict_field_value(self):
        # CMP-489 regression: clean_inputs enters per-field-value truncation, so
        # a field VALUE is nested user data, not the signature's field set. It
        # was truncated at depth 0 (the root key-cap exemption), so an
        # over-budget many-key dict field value skipped the key cap. clean_inputs
        # now passes depth=1, matching to_dict where field values are depth 1.
        from cmpnd import helpers
        from cmpnd.models import _MAX_DICT_KEYS

        # Small values so the ceiling (not the whole-payload guard) is what caps
        # the key count here.
        big_field = {f"k{i}": "x" * 80 for i in range(_MAX_DICT_KEYS + 30)}
        out = helpers.clean_inputs({"field": big_field}, None, 5000)
        capped = out["field"]
        assert capped["_truncated"] is True
        assert capped["_type"] == "dict"
        assert capped["_total_keys"] == _MAX_DICT_KEYS + 30
        assert capped["_shown_keys"] == _MAX_DICT_KEYS
        assert "k0" in capped["_preview"]  # kept keys nest under _preview

        # A small-dict field value stays inline (not capped).
        small = helpers.clean_inputs({"field": {"a": 1, "b": 2}}, None, 5000)
        assert "_total_keys" not in small["field"]

    def test_root_dict_bounded_by_whole_payload_cap(self):
        """max_size is a whole-payload bound: the root keeps every key when the
        payload fits, and is trimmed (with a dict envelope) when it doesn't —
        the root is exempt from the key ceiling but not from the size cap."""
        import json

        from cmpnd.models import _MAX_DICT_KEYS, truncate_field

        # A small root under the cap passes through unchanged, all keys kept, no
        # markers (the common case — a real signature's few small fields).
        small_root = {f"field{i}": "v" for i in range(_MAX_DICT_KEYS + 25)}
        small = truncate_field(small_root, max_size=65536)  # depth 0, fits
        assert "_total_keys" not in small
        assert len(small) == _MAX_DICT_KEYS + 25

        # A root whose assembled payload exceeds the cap is now trimmed: keys are
        # shed (with _total_keys/_shown_keys) until the payload serializes within
        # max_size, even though the root is exempt from the nested key ceiling.
        big_root = {f"field{i}": "v" * 4000 for i in range(_MAX_DICT_KEYS + 25)}
        result = truncate_field(big_root, max_size=5000)  # depth 0
        assert result["_truncated"] is True
        assert result["_type"] == "dict"
        assert result["_total_keys"] == _MAX_DICT_KEYS + 25
        assert result["_shown_keys"] < result["_total_keys"]  # trimmed
        assert len(json.dumps(result, default=str)) <= 5000

    def test_output_always_within_max_size(self):
        """truncate_field's output serializes within max_size at the top level
        (depth 0) across pathological shapes — the whole-payload invariant."""
        import json

        from cmpnd.models import truncate_field

        shapes = {
            "many small fields": ({f"f{i}": "yy" for i in range(75)}, 500),
            "few huge fields": ({f"field{i}": "x" * 60000 for i in range(5)}, 65536),
            "many medium fields": ({f"k{i}": "v" * 100 for i in range(200)}, 8000),
            "long list": (["z" * 20000 for _ in range(40)], 4000),
            "deep nesting": ({"a": {"b": {"c": ["q" * 90000] * 20}}}, 65536),
        }
        for name, (value, cap) in shapes.items():
            out = truncate_field(value, max_size=cap)
            size = len(json.dumps(out, default=str))
            assert size <= cap, f"{name}: {size} > {cap}"

    def test_truncated_payload_round_trips_as_json(self):
        import json

        from cmpnd.models import truncate_field

        data = {"items": [{"i": i, "pad": "z" * 100} for i in range(500)], "note": "hi"}
        result = truncate_field(data, max_size=1000)
        json.loads(json.dumps(result))  # valid JSON, unlike the old mid-object slice

    def test_string_gates_on_serialized_json_length(self):
        # CMP-489 regression: max_size is a serialized-JSON budget (the exporter
        # ships json.dumps(payload), ensure_ascii default). The string branch
        # once gated on len(value) (char count), then on UTF-8 byte size — both
        # undercount the wire size, because json.dumps escapes each non-ASCII
        # BMP char to \uXXXX (6 bytes), not its 3 UTF-8 bytes. Such a string
        # could be under the cap by chars and by UTF-8 bytes yet over it once
        # serialized, and slipped through untruncated.
        import json

        from cmpnd.models import truncate_field

        # 20000 chars, 60000 UTF-8 bytes (< cap), but json.dumps escapes to
        # ~120 KB (> cap): only the serialized measure catches it.
        escaped = "界" * 20000
        assert len(escaped) < 65536
        assert len(escaped.encode("utf-8")) < 65536 < len(json.dumps(escaped))

        result = truncate_field(escaped, max_size=65536)
        assert isinstance(result, dict)
        assert result["_truncated"] is True
        assert result["_type"] == "string"
        assert result["_size_chars"] == 20000  # char count, not byte/wire count

        # An ASCII string of a char count that fits when serialized stays whole
        # (guard against over-truncating).
        ascii_small = "x" * 40000
        assert truncate_field(ascii_small, max_size=65536) == ascii_small

        # A dict field holding such a string gets truncated too.
        field_result = truncate_field({"field": escaped}, max_size=65536)
        assert isinstance(field_result["field"], dict)
        assert field_result["field"]["_truncated"] is True

    def test_oversized_first_item_still_appears_in_preview(self):
        # CMP-489 regression: when a list's first item alone exceeds the budget,
        # the old budget-gated loop broke before appending anything, so the
        # envelope reported _shown_items == 0 with an empty _preview and the
        # list's structure was lost. The first item must survive as its own
        # nested truncated envelope.
        import json

        from cmpnd.models import truncate_field

        result = truncate_field({"items": ["x" * 100000, "small"]}, max_size=2000)
        preview = result["items"]
        assert preview["_type"] == "list"
        assert preview["_shown_items"] >= 1
        assert len(preview["_preview"]) == preview["_shown_items"]
        first = preview["_preview"][0]
        assert isinstance(first, dict)
        assert first["_truncated"] is True  # the huge head, recursively truncated
        json.loads(json.dumps(result))  # whole thing round-trips


# ---------------------------------------------------------------------------
# Tests for consistent truncation markers
# ---------------------------------------------------------------------------


class TestTruncationMarkerConsistency:
    """Callback and models should use the same truncation marker format."""

    def test_callback_truncation_uses_truncated_marker(self):
        """truncate_field should use _truncated marker."""
        from cmpnd.helpers import truncate_field

        big_string = "x" * 100000
        result = truncate_field(big_string, max_size=1000)
        assert isinstance(result, dict)
        assert "_truncated" in result


# ---------------------------------------------------------------------------
# Configured limits, bounded attributes, and by-value list allocation
# ---------------------------------------------------------------------------


def _reset_config():
    import cmpnd.configuration

    cmpnd.configuration._config = None


class TestConfiguredLimits:
    """``to_api_dict`` bounds each field with the limits the span was built under."""

    def teardown_method(self):
        _reset_config()

    def test_a_raised_input_limit_is_honoured_on_the_wire(self):
        span = lone_span(name="test", max_input_size=200_000)
        span.inputs = {"question": "x" * 100_000}
        assert span_body(span.close())["inputs"] == {"question": "x" * 100_000}

    def test_a_raised_output_limit_is_honoured_on_the_wire(self):
        span = lone_span(name="test", max_output_size=200_000)
        span.outputs = {"answer": "y" * 100_000}
        assert span_body(span.close())["outputs"] == {"answer": "y" * 100_000}

    def test_a_lowered_limit_bounds_the_whole_object(self):
        span = lone_span(name="test", max_input_size=2_000, max_output_size=3_000)
        span.inputs = {"a": "x" * 1_500, "b": "y" * 1_500}
        span.outputs = {"answer": "z" * 10_000}
        wire = span_body(span.close())
        assert len(json.dumps(wire["inputs"])) <= 2_000
        assert len(json.dumps(wire["outputs"])) <= 3_000

    def test_the_process_configuration_is_the_fallback(self):
        from cmpnd.configuration import configure

        configure(api_key="k", endpoint="http://localhost:8000", max_input_size=200_000)
        span = lone_span(name="test")
        span.inputs = {"question": "x" * 100_000}
        assert span_body(span.close())["inputs"] == {"question": "x" * 100_000}

    def test_the_default_still_truncates_at_64_kib(self):
        span = lone_span(name="test")
        span.inputs = {"question": "x" * 100_000}
        assert span_body(span.close())["inputs"]["question"]["_truncated"] is True

    def test_the_callback_stamps_its_limits_on_the_spans_it_builds(self):
        """An explicit callback limit reaches the wire, not just the capture path."""
        pytest.importorskip("dspy")
        import dspy
        from dspy.utils.dummies import DummyLM

        from cmpnd.configuration import configure
        from cmpnd.context import clear_context
        from tests import _traced_run

        configure(api_key="k", endpoint="http://localhost:8000")
        try:
            cb = _traced_run.make_callback(max_input_field_size=200_000, max_output_field_size=200_000)
            question = "q" * 100_000
            _, exp = _traced_run.run(
                dspy.Predict("question -> answer"),
                DummyLM([{"answer": "a"}]),
                dspy.ChatAdapter(),
                callback=cb,
                question=question,
            )
            (predict,) = _traced_run.of_type(exp.wire(), "predict")
            assert predict["inputs"]["question"] == question
        finally:
            clear_context()


class TestBoundedAttributes:
    """``attributes``, ``events`` and ``demos`` are bounded by the output limit."""

    def test_repl_history_is_truncated_structurally_and_stays_parseable(self):
        span = lone_span(name="RLM.forward", span_type=SpanType.RLM, max_output_size=20_000)
        span.repl_history = [
            {"turn": i, "reasoning": f"step {i} " + "r" * 3_000, "code": "print(1)", "output": "o" * 5_000}
            for i in range(10)
        ]
        raw = span_body(span.close())["attributes"]["repl_history"]
        assert len(raw) <= 20_000
        entries = json.loads(raw)
        # Still a list of turn dicts, every one of them, with its keys and its
        # small values whole, so the notebook can still rebuild every cell.
        assert isinstance(entries, list)
        assert [e["turn"] for e in entries] == list(range(10))
        for e in entries:
            assert set(e) == {"turn", "reasoning", "code", "output"}
            assert e["code"] == "print(1)"
            assert isinstance(e["reasoning"], str) and e["reasoning"].startswith(f"step {e['turn']} ")
            assert isinstance(e["output"], str)
        assert "truncated" in entries[0]["output"]

    def test_repl_history_below_the_limit_is_byte_identical(self):
        span = lone_span(name="RLM.forward", span_type=SpanType.RLM)
        span.repl_history = [{"turn": 0, "reasoning": "r", "code": "c", "output": "o"}]
        assert span_body(span.close())["attributes"]["repl_history"] == json.dumps(span.repl_history)

    def test_an_oversized_attribute_value_stays_a_string(self):
        span = lone_span(name="test", max_output_size=4_000)
        span.attributes["extended_signature"] = "s" * 50_000
        span.attributes["small"] = "ok"
        attrs = span_body(span.close())["attributes"]
        assert isinstance(attrs["extended_signature"], str)
        assert len(attrs["extended_signature"]) <= 4_000
        assert attrs["extended_signature"].startswith("sss")
        assert "50000 chars" in attrs["extended_signature"]
        assert attrs["small"] == "ok"

    def test_the_attributes_object_as_a_whole_is_bounded(self):
        """Each value under the limit is not enough: many values together can
        still overrun it. The large values are cut further until the object
        fits, and no key is dropped."""
        span = lone_span(name="test", max_output_size=20_000)
        for i in range(200):
            span.attributes[f"small.{i}"] = f"v{i}"
        for name in ("big.a", "big.b", "big.c"):
            span.attributes[name] = name + " " + "x" * 18_000
        attrs = span_body(span.close())["attributes"]
        assert len(json.dumps(attrs)) <= 20_000
        assert set(attrs) == set(span.attributes)
        assert all(isinstance(v, str) for v in attrs.values())
        for i in range(200):
            assert attrs[f"small.{i}"] == f"v{i}"
        for name in ("big.a", "big.b", "big.c"):
            assert attrs[name].startswith(name + " xxx")
            assert "18006 chars total" in attrs[name]

    def test_repl_history_shrinks_with_the_attributes_and_still_parses(self):
        span = lone_span(name="RLM.forward", span_type=SpanType.RLM, max_output_size=20_000)
        span.attributes["rlm.prev_output"] = "p" * 19_000
        span.repl_history = [{"turn": i, "code": "print(1)", "output": "o" * 4_000} for i in range(6)]
        attrs = span_body(span.close())["attributes"]
        assert len(json.dumps(attrs)) <= 20_000
        entries = json.loads(attrs["repl_history"])
        assert [e["turn"] for e in entries] == list(range(6))
        assert attrs["rlm.prev_output"].startswith("ppp")

    def test_events_and_demos_are_bounded(self):
        span = lone_span(name="test", max_output_size=5_000)
        span.events = [{"name": "e", "attributes": {"blob": "b" * 20_000}}]
        span.demos = [{"question": "q" * 20_000, "answer": "a"}]
        wire = span_body(span.close())
        assert len(json.dumps(wire["events"])) <= 5_000
        assert len(json.dumps(wire["demos"])) <= 5_000
        assert wire["demo_count"] == 1

    def test_small_events_and_demos_are_unchanged(self):
        span = lone_span(name="test")
        span.events = [{"timestamp": "t", "name": "e", "attributes": {}}]
        span.demos = [{"question": "q", "answer": "a"}]
        wire = span_body(span.close())
        assert wire["events"] == span.events
        assert wire["demos"] == span.demos


class TestListAllocationByValue:
    """The list branch keeps small items whole and shares the rest among large ones."""

    def test_golden_two_message_prompt(self):
        """The shape that lost prompts: a system message and one big user message.

        A 66 KB two-message prompt used to keep a tenth of the budget per item.
        Now the system message survives whole and the user message's content is
        the only thing cut.
        """
        from cmpnd.models import truncate_field

        system = {"role": "system", "content": "S" * 6_000}
        user = {"role": "user", "content": "U" * 60_000}
        result = truncate_field([system, user])
        assert result == {
            "_truncated": True,
            "_type": "list",
            "_total_items": 2,
            "_shown_items": 2,
            "_size_bytes": len(json.dumps([system, user])),
            "_preview": [
                system,
                {
                    "role": "user",
                    "content": {"_truncated": True, "_type": "string", "_size_chars": 60_000, "_preview": "U" * 1_000},
                },
            ],
        }

    def test_golden_structured_items_share_the_remainder(self):
        """Large structured items split what the small ones leave, not a tenth each."""
        from cmpnd.models import truncate_field

        small = [{"id": i} for i in range(3)]
        large = [{"id": 10 + i, "rows": [f"r{j:04d}" for j in range(400)]} for i in range(2)]
        result = truncate_field(small + large, max_size=3_000)

        assert result["_type"] == "list"
        assert result["_shown_items"] == 5
        preview = result["_preview"]
        assert preview[:3] == small
        for item in preview[3:]:
            assert item["id"] >= 10
            assert item["rows"]["_type"] == "list"
            assert item["rows"]["_total_items"] == 400
        assert len(json.dumps(result)) <= 3_000

    def test_the_first_ten_items_are_still_the_preview(self):
        from cmpnd.models import truncate_field

        value = [f"item {i} " + "x" * 200 for i in range(50)]
        result = truncate_field(value, max_size=4_000)
        assert result["_total_items"] == 50
        assert 1 <= result["_shown_items"] <= 10
        assert result["_preview"][0].startswith("item 0 ")

    def test_a_list_below_the_limit_is_returned_as_is(self):
        from cmpnd.models import truncate_field

        value = [{"role": "user", "content": "hi"}]
        assert truncate_field(value) is value


# ---------------------------------------------------------------------------
# The worker's envelopes, pinned to these
# ---------------------------------------------------------------------------

# The worker degrades a trace that does not fit its reply budget by replacing
# span bodies with truncation envelopes of its own making
# (`worker-wasm/src/degrade.rs`). Serve reads either producer's envelope with
# one rule, so the two emitters must agree to the byte. This fixture is that
# agreement: the SDK writes it, and the SDK and the worker both assert against
# it. Regenerate it after a deliberate change to `truncate_field` with
#   CMPND_REGENERATE_ENVELOPE_VECTORS=1 uv run python -m pytest tests/test_truncation.py -k golden
ENVELOPE_VECTORS = Path(__file__).parents[2] / "worker-wasm" / "tests" / "fixtures" / "truncation-envelopes.json"


def _envelope_vector_inputs() -> list[tuple[str, Any, int]]:
    """(name, value, max_size) for every case the worker must reproduce.

    The dict branch keeps keys in insertion order and drops the trailing ones,
    so the fixture keeps every object's key order as written, and two cases put
    their keys deliberately out of sorted order. The strings mix an escaped quote, a newline, a non-ASCII letter and an
    astral emoji, because `truncate_field` measures in `json.dumps` characters
    (`ensure_ascii`) and cuts a preview by code point. Those are where a port
    that counts bytes goes wrong."""
    mixed = 'café "q" \U0001f600\n'
    return [
        ("string", mixed * 200, 64),
        ("string_under_budget", mixed, 4096),
        (
            "list",
            [mixed * 30, 7, None, True, 1.5, {"a": mixed * 10, "b": 2}, *[f"item {i} {mixed}" for i in range(12)]],
            400,
        ),
        ("list_of_one_huge_item", [mixed * 500], 128),
        # By-value allocation: the small item stays whole and the large one gets
        # what it leaves, rather than each getting a fixed share.
        ("list_of_a_small_and_a_large_item", [mixed * 3, "plain ascii text " * 400], 1400),
        ("list_of_more_than_ten_items", [mixed * (i + 1) for i in range(14)], 1500),
        (
            "dict",
            {
                "a_small": 1,
                "b_long": mixed * 300,
                "c_list": [mixed * 20 for _ in range(15)],
                "d_nested": {"e": "é" * 300, "f": [1, 2, 3]},
                "e_flag": False,
            },
            2500,
        ),
        # Keys out of sorted order: the large value comes first, and the keys the
        # whole-payload guard drops are the last inserted, not the last sorted.
        ("dict_whose_large_value_is_the_first_key", {"z_big": mixed * 300, "a_small": 1, "m_mid": mixed * 5}, 3000),
        (
            "dict_that_drops_its_last_inserted_keys",
            {f"key_{i:02d}": mixed * 20 for i in reversed(range(30))},
            4000,
        ),
        ("dict_over_the_nested_key_ceiling", {"outer": {f"k{i:02d}": mixed * 3 for i in range(60)}}, 1500),
        ("dict_at_zero_budget", {"a": mixed * 10, "b": mixed * 10}, 0),
        ("scalar_int", 12345678901234567890, 8),
        ("scalar_float_scientific", 1.5e-07, 3),
        ("scalar_float_fixed", 1234567.125, 4),
        ("scalar_bool", True, 2),
    ]


def _envelope_vectors() -> dict[str, Any]:
    return {
        "cases": [
            {"name": name, "max_size": max_size, "input": value, "expected": truncate_field(value, max_size)}
            for name, value, max_size in _envelope_vector_inputs()
        ]
    }


def test_golden_envelope_vectors_match_the_sdk():
    generated = _envelope_vectors()
    if os.environ.get("CMPND_REGENERATE_ENVELOPE_VECTORS"):
        ENVELOPE_VECTORS.write_text(json.dumps(generated, indent=2, ensure_ascii=False) + "\n")
    committed = json.loads(ENVELOPE_VECTORS.read_text())
    # Key order is part of the contract, so it is compared too.
    assert json.dumps(committed) == json.dumps(generated), (
        "truncate_field changed shape: regenerate worker-wasm/tests/fixtures/truncation-envelopes.json "
        "and make worker-wasm/src/degrade.rs agree before committing it"
    )
    # Every case but one really truncates, so none passes vacuously on either
    # side. The exception pins the identity for a value under its budget.
    for case in committed["cases"]:
        if case["name"] == "string_under_budget":
            assert case["expected"] == case["input"]
        else:
            assert case["expected"] != case["input"], case["name"]


def _nested_envelopes(value: Any, path: str = "") -> list[str]:
    """Paths where a truncation envelope's _preview is itself an envelope."""
    found: list[str] = []
    if isinstance(value, dict):
        if value.get("_truncated") is True:
            preview = value.get("_preview")
            if isinstance(preview, dict) and preview.get("_truncated") is True:
                found.append(path or "<root>")
        for key, child in value.items():
            found += _nested_envelopes(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found += _nested_envelopes(child, f"{path}[{index}]")
    return found


class TestTruncatingAnEnvelopeAgain:
    """The SDK truncates a field at capture and again in to_dict. A second
    pass over an envelope shrinks its _preview in place and keeps the original
    size, instead of wrapping the first envelope in a new one."""

    def test_list_envelope_stays_one_layer(self):
        items = [f"{i}:" + "L" * 2_000 for i in range(20)]
        first = truncate_field(items, 30_000)
        second = truncate_field(first, 10_000)
        assert _nested_envelopes(second) == []
        assert second["_type"] == "list"
        assert second["_total_items"] == 20
        assert second["_size_bytes"] == len(json.dumps(items))
        assert isinstance(second["_preview"], list)
        assert second["_shown_items"] == len(second["_preview"]) < first["_shown_items"]
        assert len(json.dumps(second)) <= 10_000

    def test_string_envelope_stays_one_layer(self):
        first = truncate_field("x" * 100_000)
        second = truncate_field(first, 600)
        assert _nested_envelopes(second) == []
        assert second["_type"] == "string"
        assert second["_size_chars"] == 100_000
        assert set(second["_preview"]) == {"x"}
        assert len(json.dumps(second)) <= 600

    def test_non_ascii_string_envelope_keeps_what_fits(self):
        # A character can take six bytes in JSON, so the cut must measure the prefix.
        first = truncate_field("é" * 100_000)
        second = truncate_field(first, 600)
        assert _nested_envelopes(second) == []
        assert second["_size_chars"] == 100_000
        assert len(json.dumps(second)) <= 600
        assert len(json.dumps({**second, "_preview": second["_preview"] + "é"})) > 600
        assert len(second["_preview"]) > 50

    def test_dict_envelope_stays_one_layer(self):
        value = {f"k{i:03}": "D" * 1_000 for i in range(80)}
        first = truncate_field(value, 60_000, depth=1)
        assert first["_type"] == "dict"
        second = truncate_field(first, 8_000, depth=1)
        assert _nested_envelopes(second) == []
        assert second["_type"] == "dict"
        assert second["_total_keys"] == 80
        assert isinstance(second["_preview"], dict)
        assert second["_shown_keys"] == len(second["_preview"]) < first["_shown_keys"]
        assert len(json.dumps(second)) <= 8_000

    def test_envelope_that_fits_is_unchanged(self):
        first = truncate_field("x" * 100_000)
        assert truncate_field(first) == first

    def test_user_dict_shaped_like_an_envelope_is_user_data(self):
        # An extra non-marker key makes it user data: kept, never read as an envelope.
        value = {"_truncated": True, "_type": "list", "_preview": ["P" * 40_000], "label": "mine"}
        result = truncate_field(value, 10_000, depth=1)
        assert result["label"] == "mine"
        assert result["_preview"]["_type"] == "list"

    def test_span_inputs_truncated_at_capture_stay_one_layer(self):
        # The prod shape: two large fields each truncated to 64 KB at capture,
        # together over the 64 KB whole-payload limit to_dict applies.
        views = [{"capture_date": "2025-03", "notes": f"{i}:" + "V" * 4_000} for i in range(30)]
        captured = {
            "views": truncate_field(views, 65_536, depth=1),
            "aerial": truncate_field("A" * 40_000, 65_536, depth=1),
            "stop_name": "Main & 1st",
        }
        assert captured["views"]["_type"] == "list"
        assert len(json.dumps(captured)) > 65_536
        span = lone_span(name="test")
        span.inputs = captured
        inputs = span_body(span.close())["inputs"]
        assert _nested_envelopes(inputs) == []
        assert inputs["views"]["_size_bytes"] == len(json.dumps(views))
