from collections.abc import Iterator

import pytest

from fakes import INFO, FakeHub, FakeSandbox, content
from lazaret_ml import cli


@pytest.fixture(autouse=True)
def fake_hub(monkeypatch: pytest.MonkeyPatch) -> Iterator[FakeHub]:
    """Every test gets a fake Hub, so nothing reaches the network."""
    hub = FakeHub()
    monkeypatch.setattr(cli, "_hub", lambda settings: hub)
    yield hub


@pytest.fixture(autouse=True)
def fake_sandbox(monkeypatch: pytest.MonkeyPatch) -> Iterator[FakeSandbox]:
    """Every test gets a fake sandbox, so no container ever starts."""
    sandbox = FakeSandbox(contents={f.path: content(f.path) for f in INFO.files})
    monkeypatch.setattr(cli, "_sandbox", lambda settings: sandbox)
    yield sandbox


# The independent review's cases (tests/test_review_independent.py, kept byte for byte) that
# are not fixed yet, with the plan item that fixes each. They run as strict xfail: the
# expectation is still checked, and a fix that makes one pass fails the suite until its
# entry here is removed. Never add to this list to hide a regression.
REVIEW_OPEN: dict[str, str] = {}

# Cases whose behaviour is fixed, but through another interface than the case checks.
# Each stays as evidence, expected to fail, with the test that now holds the behaviour.
REVIEW_SUPERSEDED = {
    "test_per_warning_completion_matches_ui": (
        "G3: the page now shows the gate's own per-warning rule from the server "
        "(RunState.review_progress), and no longer reads counted_approvers, which still "
        "means people who signed every warning; see "
        "test_ui.py::test_review_progress_follows_the_gate"
    ),
}


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        if item.nodeid.split("::")[0].endswith("test_review_independent.py"):
            reason = REVIEW_OPEN.get(item.name)
            if reason is not None:
                item.add_marker(pytest.mark.xfail(reason=f"open: {reason}", strict=True))
            superseded = REVIEW_SUPERSEDED.get(item.name)
            if superseded is not None:
                item.add_marker(pytest.mark.xfail(reason=f"superseded: {superseded}", strict=True))
