import sys
from unittest import TestCase, skipUnless

from pycarlo.features.agent_adaptor import TraceOutputError, scoped_id, span_id, trace_id

# Produced by build_agentforce_trace in monte-carlo-data/data-collector
# (lambdas/transformers/platform_trace_export/agentforce.py, main at 5e6eb2c0), which hashes
# trace_id(org, api_name, interaction_id), the root span (..., "root") and each step
# (..., "step", step_id). Matching them keeps Agentforce's trace ids unchanged.
AGENTFORCE_VECTORS = [
    {
        "parts": ["00D000000000001AAA", "Support_Agent", "turn-1"],
        "trace": "ee49721ca6ebeade154866175dde83b0",
        "root": "cb4c638047512e95",
        "step": "cd76736a26aa94be",
    },
    {
        # Non-ASCII and quotes: the JSON keeps raw UTF-8 (ensure_ascii=False).
        "parts": ["00D000000000001AAA", "Agente_Señal", 'tú-1 "q"'],
        "trace": "1dcf8ae12c13a08c06b153465132c658",
        "root": "2f85a4ebc879d4fc",
        "step": "04a40521e4e4eea1",
    },
]


class IdTests(TestCase):
    def test_matches_agentforce_converter(self) -> None:
        for vector in AGENTFORCE_VECTORS:
            parts = vector["parts"]
            self.assertEqual(trace_id(*parts), vector["trace"])
            self.assertEqual(span_id(*parts, "root"), vector["root"])
            self.assertEqual(span_id(*parts, "step", "model-step-1"), vector["step"])

    def test_widths(self) -> None:
        self.assertRegex(trace_id("a"), r"^[0-9a-f]{32}$")
        self.assertRegex(span_id("a"), r"^[0-9a-f]{16}$")

    def test_span_id_is_prefix_of_same_hash(self) -> None:
        self.assertEqual(span_id("a", "b"), trace_id("a", "b")[:16])

    def test_parts_are_not_concatenated(self) -> None:
        self.assertNotEqual(trace_id("ab", "c"), trace_id("a", "bc"))

    def test_int_and_str_parts_differ(self) -> None:
        self.assertNotEqual(span_id("conv", 1, 2), span_id("conv", "1", "2"))

    def test_rejects_bad_parts(self) -> None:
        for parts in [(), (True,), (None,), (1.5,), (["a"],)]:
            with self.assertRaises(TraceOutputError):
                trace_id(*parts)

    def test_rejects_lone_surrogates(self) -> None:
        with self.assertRaisesRegex(TraceOutputError, "valid Unicode"):
            trace_id("a\ud800")
        with self.assertRaisesRegex(TraceOutputError, "valid Unicode"):
            span_id("conv", 1, "a\udfff")

    @skipUnless(
        getattr(sys, "get_int_max_str_digits", lambda: 0)() > 0,
        "str(int) has no digit limit on this interpreter",
    )
    def test_rejects_int_too_long_for_json(self) -> None:
        with self.assertRaises(TraceOutputError):
            trace_id(10**5000)

    def test_scoped_id(self) -> None:
        self.assertEqual(scoped_id("cortex", "acct", "conv:1"), "cortex:acct:conv:1")
        with self.assertRaises(TraceOutputError):
            scoped_id("cortex", "a:b", "c")
        with self.assertRaises(TraceOutputError):
            scoped_id("cortex", "", "c")
