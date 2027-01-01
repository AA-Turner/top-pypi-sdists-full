"""A memory write refused because memory is switched off feeds the no-progress breaker."""
import pytest

from xpander_sdk.modules.backend.frameworks.agno import _NO_PROGRESS_MARKERS

# verbatim from agent-controller agent_gateway/tools.py (_MEM_OFF) and gateway_builtins.py (MEMORY_OFF)
_MEM_OFF = (
    "{scope} memories are turned off {where}, so this one stays unsaved by design. "
    "Carry on with the task, and if the work is done, answer now."
)
MEMORY_OFF = "Memory is turned off for you in xpander, so nothing was saved. Continue with the task, and if the work is done, answer now."


@pytest.mark.parametrize("scope", ["User", "Agent"])
@pytest.mark.parametrize("where", ["on this installation", "by your organization", "for this person's group"])
def test_gateway_memory_off_is_no_progress(scope: str, where: str) -> None:
    message = _MEM_OFF.format(scope=scope, where=where)
    assert any(marker in message for marker in _NO_PROGRESS_MARKERS)


def test_mcp_memory_off_is_no_progress() -> None:
    assert any(marker in MEMORY_OFF for marker in _NO_PROGRESS_MARKERS)


def test_personal_switch_refusal_is_no_progress() -> None:
    # verbatim from agent-controller agent_gateway/tools.py
    assert any(marker in "Memory is off for this user; nothing saved." for marker in _NO_PROGRESS_MARKERS)
