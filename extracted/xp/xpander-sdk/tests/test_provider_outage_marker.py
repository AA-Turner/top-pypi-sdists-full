"""The controller's provider breaker answer feeds the no-progress breaker."""
from xpander_sdk.modules.backend.frameworks.agno import _NO_PROGRESS_MARKERS

# verbatim start of agent-controller utils/provider_outage.py (provider_outage_statement)
PROVIDER_OUTAGE_STATEMENT = (
    "This call was not sent: the provider at api.example/person did not answer the last 2 calls in this task "
    "(it is unreachable), so the platform stopped calling it for now."
)


def test_provider_outage_statement_is_no_progress() -> None:
    assert any(marker in PROVIDER_OUTAGE_STATEMENT for marker in _NO_PROGRESS_MARKERS)
