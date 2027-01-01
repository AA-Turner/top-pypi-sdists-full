"""A connector call dropped because its connection moved mid sign-in renewal feeds the no-progress breaker."""
from xpander_sdk.modules.backend.frameworks.agno import _NO_PROGRESS_MARKERS

# verbatim from the agents service controllers/agents/operations.py
MOVED = (
    "The {name} connection was changed while its sign-in was being renewed, so this call was not sent. "
    "Call the tool again and it uses the updated connection, or if the work is already done, answer now."
)


def test_refresh_target_moved_is_no_progress() -> None:
    assert any(marker in MOVED.format(name="Gmail") for marker in _NO_PROGRESS_MARKERS)


# verbatim from the api-caller, deployment-manager and agents services
REMOVED = (
    "The credential this connection pointed at was removed from the Vault. Pick or add a secret "
    "on the connection in Agent settings, and the call works from then on. If the rest of the "
    "work is already complete, give the final answer now."
)
UNAVAILABLE = (
    "The connection's credential could not be read from the Vault right now. The connection is "
    "intact; call the tool again in a moment. If the rest of the work is already complete, give "
    "the final answer now."
)


def test_a_removed_vault_value_is_no_progress() -> None:
    assert any(marker in REMOVED for marker in _NO_PROGRESS_MARKERS)


def test_an_unreadable_vault_value_is_no_progress() -> None:
    assert any(marker in UNAVAILABLE for marker in _NO_PROGRESS_MARKERS)
