"""The catalog's refusal for a Google service account aimed at a non-Google server feeds the no-progress breaker."""
from xpander_sdk.modules.backend.frameworks.agno import _NO_PROGRESS_MARKERS

# verbatim from catalog api_caller/utils/headers.py (GOOGLE_SA_FOREIGN_HOST_REFUSAL)
GOOGLE_SA_FOREIGN_HOST_REFUSAL = (
    "A Google service account only signs requests to googleapis.com. Reset the connection's server URL. "
    "If the rest of the work is already complete, give the final answer now."
)


def test_foreign_host_refusal_is_no_progress() -> None:
    assert any(marker in GOOGLE_SA_FOREIGN_HOST_REFUSAL for marker in _NO_PROGRESS_MARKERS)
