"""What a test does where its network namespace cannot be made."""

import sys

import pytest
from network_namespace import run_in_network_namespace

pytestmark = pytest.mark.skipif(
    sys.platform != "linux" or sys.version_info < (3, 12),
    reason="os.unshare needs Linux and Python 3.12",
)


def _outcome_where_it_cannot_run() -> pytest.ExceptionInfo[BaseException]:
    # Both are caught, or a skip would skip the test that expects a failure.
    with pytest.raises(
        (pytest.skip.Exception, pytest.fail.Exception),
        # The second is the prelude's, where this computer forbids namespaces.
        match="no such queue|no unprivileged network namespace",
    ) as outcome:
        run_in_network_namespace(
            """
print("no such queue", file=sys.stderr)
sys.exit(77)
"""
        )
    return outcome


def test_it_is_skipped(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LEDFX_REQUIRE_NETWORK_NAMESPACE", raising=False)
    assert _outcome_where_it_cannot_run().type is pytest.skip.Exception


def test_it_fails_where_it_is_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LEDFX_REQUIRE_NETWORK_NAMESPACE", "1")
    assert _outcome_where_it_cannot_run().type is pytest.fail.Exception
