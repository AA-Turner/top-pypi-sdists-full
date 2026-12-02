"""Tests for identity.py hash utilities."""


class TestSignedInt64Conversion:
    """Tests for unsigned to signed int64 conversion."""

    def test_small_value_unchanged(self):
        """Values within signed range are unchanged."""
        from cmpnd.identity import _unsigned_to_signed_int64

        assert _unsigned_to_signed_int64(0) == 0
        assert _unsigned_to_signed_int64(1000) == 1000
        assert _unsigned_to_signed_int64(0x7FFFFFFFFFFFFFFF) == 0x7FFFFFFFFFFFFFFF  # max signed

    def test_large_value_converted_to_negative(self):
        """Values above signed max become negative."""
        from cmpnd.identity import _unsigned_to_signed_int64

        # 2^63 should become -2^63
        assert _unsigned_to_signed_int64(0x8000000000000000) == -0x8000000000000000

        # Max unsigned (2^64 - 1) should become -1
        assert _unsigned_to_signed_int64(0xFFFFFFFFFFFFFFFF) == -1

    def test_problematic_hash_value(self):
        """The specific value that caused the error is converted correctly."""
        from cmpnd.identity import _unsigned_to_signed_int64

        # This was the value that caused the Postgres error
        large_hash = 16875885803926548898
        signed = _unsigned_to_signed_int64(large_hash)

        # Should be negative and within signed int64 range
        assert signed < 0
        assert signed >= -0x8000000000000000

    def test_agrees_with_ctypes_over_every_boundary(self):
        """The arithmetic cast is `ctypes.c_int64(value).value`, exactly.

        The cast used to *be* that call, and dropped it because the wasm guest's
        CPython has no ``_ctypes`` (no libffi for wasi). ctypes is still here on
        every other platform, so the equivalence claim is checkable rather than
        merely asserted in a comment — this is the check.
        """
        import ctypes
        import random

        from cmpnd.identity import _unsigned_to_signed_int64

        boundaries = [
            0,
            1,
            2**53,  # where a JSON number would start losing precision
            2**63 - 2,
            2**63 - 1,  # max signed
            2**63,  # the sign bit: first value that wraps
            2**63 + 1,
            2**64 - 2,
            2**64 - 1,  # max unsigned -> -1
            2**64,  # a full wrap: masks back to 0
            2**64 + 1,
        ]
        # Deterministic sample around and across the boundary, so a failure is
        # reproducible from the test name alone.
        rng = random.Random(20260727)
        sampled = [rng.randrange(0, 2**64) for _ in range(20_000)]

        for value in boundaries + sampled:
            assert _unsigned_to_signed_int64(value) == ctypes.c_int64(value).value, value

    def test_program_hash_for_sig_returns_signed(self):
        """program_hash_for_sig returns values in signed int64 range."""
        from unittest.mock import MagicMock

        from tests._identity_helpers import program_hash_for_sig

        # Create a mock signature
        sig = MagicMock()
        sig.input_fields = {"place": MagicMock(annotation=str)}
        sig.output_fields = {"match": MagicMock(annotation=bool)}

        result = program_hash_for_sig(sig)

        # Result should be within signed int64 range
        assert -0x8000000000000000 <= result <= 0x7FFFFFFFFFFFFFFF


class TestExampleHashMatchesBackend:
    """Verify compute_example_hash matches the backend's Ruby algorithm.

    Backend (dataset_auto_creator.rb):
        Digest::SHA256.hexdigest(inputs.to_json)[0, 16]

    Ruby's .to_json produces compact JSON (no spaces), so the Python
    implementation must use separators=(',', ':') and sort_keys=True.

    Test vectors are computed from the backend spec's sample data.
    """

    def test_matches_backend_for_simple_input(self):
        """Hash of {"question": "What is 2+2?"} must match Ruby's output.

        Ruby: Digest::SHA256.hexdigest('{"question":"What is 2+2?"}')[0, 16]
        """
        from cmpnd.identity import compute_example_hash

        result = compute_example_hash({"question": "What is 2+2?"})
        assert result == "83c079aca4fb4f4e"

    def test_matches_backend_for_multiple_fields(self):
        """Multi-field inputs must sort keys to match Ruby's key ordering."""
        import hashlib
        import json

        from cmpnd.identity import compute_example_hash

        inputs = {"context": "math", "question": "What is 2+2?"}
        # Ruby sorts keys alphabetically in .to_json
        expected = hashlib.sha256(json.dumps(inputs, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:16]

        result = compute_example_hash(inputs)
        assert result == expected

    def test_deterministic(self):
        """Same inputs always produce the same hash."""
        from cmpnd.identity import compute_example_hash

        inputs = {"question": "What is DSPy?", "context": "ML framework"}
        assert compute_example_hash(inputs) == compute_example_hash(inputs)

    def test_order_independent(self):
        """Field order in the dict doesn't change the hash."""
        from cmpnd.identity import compute_example_hash

        hash1 = compute_example_hash({"a": "1", "b": "2"})
        hash2 = compute_example_hash({"b": "2", "a": "1"})
        assert hash1 == hash2

    def test_returns_16_char_hex(self):
        from cmpnd.identity import compute_example_hash

        result = compute_example_hash({"x": "y"})
        assert len(result) == 16
        assert all(c in "0123456789abcdef" for c in result)

    def test_backend_spec_sample_data(self):
        """Single-field vector matches the backend spec's sample data."""
        from cmpnd.identity import compute_example_hash

        assert compute_example_hash({"question": "What is 2+2?"}) == "83c079aca4fb4f4e"

    def test_dataset_sync_uses_same_algorithm(self):
        """build_dataset_payload must produce hashes matching the backend."""
        from cmpnd.identity import compute_example_hash

        # Simulate what dataset_sync.py does
        inputs = {"question": "What is 2+2?"}
        result = compute_example_hash(inputs)
        assert result == "83c079aca4fb4f4e"


# ---------------------------------------------------------------------------
# Tests for compute_metric_hash
# ---------------------------------------------------------------------------


class TestComputeMetricHash:
    """Tests for compute_metric_hash function."""

    def test_compute_metric_hash_consistent(self):
        """Same function produces same hash."""
        from cmpnd.identity import compute_metric_hash

        def my_metric(example, prediction, trace=None):
            return example.answer == prediction.answer

        h1 = compute_metric_hash(my_metric)
        h2 = compute_metric_hash(my_metric)
        assert h1 == h2
        assert len(h1) == 16

    def test_compute_metric_hash_different_logic(self):
        """Different function bodies produce different hashes."""
        from cmpnd.identity import compute_metric_hash

        def metric_a(example, prediction, trace=None):
            return example.answer == prediction.answer

        def metric_b(example, prediction, trace=None):
            return example.answer.lower() == prediction.answer.lower()

        assert compute_metric_hash(metric_a) != compute_metric_hash(metric_b)

    def test_compute_metric_hash_lambda_fallback(self):
        """Built-in callable falls back to name-based hash."""
        import operator

        from cmpnd.identity import compute_metric_hash

        h = compute_metric_hash(operator.eq)
        assert h is not None
        assert len(h) == 16

    def test_compute_metric_hash_builtin_fallback(self):
        """Built-in function falls back to name-based hash."""
        from cmpnd.identity import compute_metric_hash

        h = compute_metric_hash(len)
        assert h is not None
        assert len(h) == 16


class TestCompositeSignatureHash:
    def test_composite_hash_from_multiple_signatures(self):
        from tests._identity_helpers import program_hash_for_predicts

        class MockFieldInfo:
            def __init__(self, annotation):
                self.annotation = annotation

        class MockSig:
            def __init__(self, inputs, outputs):
                self.input_fields = {k: MockFieldInfo(v) for k, v in inputs.items()}
                self.output_fields = {k: MockFieldInfo(v) for k, v in outputs.items()}

        sig_a = MockSig({"headline": str}, {"article": str})
        sig_b = MockSig({"headline": str, "article": str}, {"summary": str})

        h = program_hash_for_predicts([("bodyWriter", sig_a), ("detailWriter", sig_b)])

        assert h != 0
        assert isinstance(h, int)
        assert -(2**63) <= h <= 2**63 - 1

    def test_composite_hash_ignores_attribute_names(self):
        from tests._identity_helpers import program_hash_for_predicts

        class MockFieldInfo:
            def __init__(self, annotation):
                self.annotation = annotation

        class MockSig:
            def __init__(self, inputs, outputs):
                self.input_fields = {k: MockFieldInfo(v) for k, v in inputs.items()}
                self.output_fields = {k: MockFieldInfo(v) for k, v in outputs.items()}

        sig_a = MockSig({"headline": str}, {"article": str})
        sig_b = MockSig({"headline": str, "article": str}, {"summary": str})

        h1 = program_hash_for_predicts([("bodyWriter", sig_a), ("detailWriter", sig_b)])
        h2 = program_hash_for_predicts([("writer", sig_a), ("summarizer", sig_b)])

        assert h1 == h2


class TestRunIDsAreServerOwned:
    """CMP-313: the SDK no longer mints eval/optimization/example ids — they
    are server-assigned and opaque. identity.py must not re-export the old
    minting helpers (their return would re-introduce the SDK↔server id-shape
    coupling this issue removed)."""

    def test_minting_helpers_are_gone(self):
        import cmpnd.identity as identity

        for name in (
            "new_eval_run_id",
            "new_optimization_run_id",
            "new_example_id",
            "_new_prefixed_id",
        ):
            assert not hasattr(identity, name), f"identity.{name} should have been removed"
