"""A call to an attached custom function that is not ready feeds the no-progress breaker."""
from xpander_sdk.modules.backend.frameworks.agno import _NO_PROGRESS_MARKERS

# verbatim from the agents service utils/custom_agents.py
BLOCKED = "This tool is unavailable: Blocked by the security check: the code reads a private address."
ANALYSING = "This tool is still being analysed, try again in a minute."


def test_a_blocked_custom_function_is_no_progress() -> None:
    assert any(marker in BLOCKED for marker in _NO_PROGRESS_MARKERS)


def test_an_analysing_custom_function_is_no_progress() -> None:
    # the model cannot wait a minute inside a run, so repeated calls must trip the breaker
    assert any(marker in ANALYSING for marker in _NO_PROGRESS_MARKERS)


def test_the_controllers_not_ready_sentence_is_no_progress() -> None:
    # verbatim from agent-controller utils/unavailable_tools.py not_ready_sentence
    sentence = "This custom function is not ready to run yet: its code is still being checked. Continue without it, or if the work is already done, answer now."
    assert any(marker in sentence for marker in _NO_PROGRESS_MARKERS)


def test_every_not_ready_sentence_in_the_controller_is_no_progress() -> None:
    import re
    from pathlib import Path

    import pytest

    source = Path(__file__).resolve().parents[2] / "services/agent-controller/src/utils/unavailable_tools.py"
    if not source.exists():
        pytest.skip("the controller source is not in this checkout")
    sentences = re.findall(r'"(This custom function is not ready to run yet[^"]*)"', source.read_text())
    assert sentences
    for sentence in sentences:
        assert any(marker in sentence for marker in _NO_PROGRESS_MARKERS), sentence
