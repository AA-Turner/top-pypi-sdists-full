from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts" / "release-gate.sh"


def test_release_gate_runs_only_the_trace_search_test():
    source = SCRIPT.read_text()

    assert "tests/real_models/test_trace_search.py" in source
    assert "--reruns" not in source
    assert '-m "' not in source
