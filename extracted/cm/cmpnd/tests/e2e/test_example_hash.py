"""Example hash consistency tests.

Verify that the SDK's compute_example_hash produces hashes that match
what the backend stores, ensuring eval examples can be linked to
dataset examples across the system.
"""

from __future__ import annotations

import json

import dspy
import pytest

from cmpnd.exporter import BatchExporter
from cmpnd.identity import compute_example_hash
from tests.e2e.conftest import flush_and_wait

pytestmark = pytest.mark.e2e


# ---------------------------------------------------------------------------
# Test data — unique examples to avoid collisions with other tests
# ---------------------------------------------------------------------------

HASH_TEST_DEVSET = [
    dspy.Example(capital="Ottawa", nation="Canada").with_inputs("capital"),
    dspy.Example(capital="Canberra", nation="Australia").with_inputs("capital"),
    dspy.Example(capital="Brasilia", nation="Brazil").with_inputs("capital"),
]


def capital_metric(gold, pred, trace=None):
    expected = gold.get("nation") if hasattr(gold, "get") else getattr(gold, "nation", "")
    actual = getattr(pred, "nation", "")
    return 1.0 if str(expected).strip().lower() in str(actual).strip().lower() else 0.0


# ---------------------------------------------------------------------------
# Eval run ID capture
# ---------------------------------------------------------------------------

_captured_eval_run_ids: list[str] = []
_original_export_eval_run = BatchExporter.export_eval_run


def _patched_export_eval_run(exporter_self, eval_run):
    _captured_eval_run_ids.append(str(eval_run.eval_run_id))
    return _original_export_eval_run(exporter_self, eval_run)


BatchExporter.export_eval_run = _patched_export_eval_run


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def get_eval_examples(server_client, eval_run_id: str, retries: int = 5, delay: float = 3.0) -> list[dict]:
    """Fetch eval examples from ClickHouse via the evals API.

    Retries because the EvalInsertJob is async (Sidekiq) and ClickHouse
    ingestion may lag behind the API response.
    """
    import time

    for attempt in range(retries):
        resp = server_client._client.get(f"/api/v1/evals/{eval_run_id}/examples")
        if resp.status_code == 404 and attempt < retries - 1:
            time.sleep(delay)
            continue
        resp.raise_for_status()
        data = resp.json()
        examples = data if isinstance(data, list) else data.get("examples", [])
        if examples or attempt >= retries - 1:
            return examples
        time.sleep(delay)
    return []


def parse_inputs(inputs_field: str) -> dict:
    """Parse inputs JSON string from ClickHouse."""
    return json.loads(inputs_field)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestExampleHashRoundTrip:
    """Verify that example_hash survives the SDK -> backend -> query round trip."""

    @pytest.fixture(autouse=True)
    def run_eval(self, server_client):
        """Run an eval and capture its eval_run_id."""
        _captured_eval_run_ids.clear()

        program = dspy.Predict("capital -> nation")
        evaluator = dspy.Evaluate(devset=HASH_TEST_DEVSET, metric=capital_metric, num_threads=1)

        try:
            evaluator(program)
        except Exception:
            pass

        flush_and_wait(seconds=5)

        assert len(_captured_eval_run_ids) > 0, "No eval run ID captured"
        self.eval_run_id = _captured_eval_run_ids[-1]

    def test_eval_example_hashes_match_local_computation(self, server_client):
        """Each eval example's hash should match compute_example_hash on its inputs."""
        examples = get_eval_examples(server_client, self.eval_run_id)
        assert len(examples) > 0, "No eval examples found"

        for ex in examples:
            stored_hash = ex.get("example_hash", "")
            if not stored_hash:
                continue

            inputs = parse_inputs(ex.get("inputs", {}))
            local_hash = compute_example_hash(inputs)
            assert stored_hash == local_hash, (
                f"Hash mismatch for inputs {inputs}: stored={stored_hash}, local={local_hash}"
            )

    def test_known_input_produces_expected_hash(self, server_client):
        """The hash for {"capital": "Ottawa"} should match the backend's algorithm.

        Backend: Digest::SHA256.hexdigest('{"capital":"Ottawa"}')[0, 16]
        """
        import hashlib

        inputs = {"capital": "Ottawa"}
        sdk_hash = compute_example_hash(inputs)

        ruby_json = json.dumps(inputs, sort_keys=True, separators=(",", ":"))
        expected = hashlib.sha256(ruby_json.encode()).hexdigest()[:16]

        assert sdk_hash == expected, f"SDK hash {sdk_hash} doesn't match expected backend hash {expected}"

    def test_all_devset_examples_have_hashes(self, server_client):
        """Every eval example should have a non-empty example_hash."""
        examples = get_eval_examples(server_client, self.eval_run_id)
        assert len(examples) == len(HASH_TEST_DEVSET), f"Expected {len(HASH_TEST_DEVSET)} examples, got {len(examples)}"

        for ex in examples:
            assert ex.get("example_hash", "") != "", f"Example at index {ex.get('example_index')} has empty hash"
