"""Unit tests for the find_dataset_by_hash polling helper (CMP-150).

These exercise the retry/backoff control-flow of the e2e test helper
``find_dataset_by_hash`` in isolation, using a fake HTTP client. They are
deliberately NOT e2e tests — they make no claim about a live server and only
assert that the helper polls the check endpoint until the dataset becomes
visible (Rails creates datasets asynchronously via Sidekiq) and gives up after
a bounded timeout. The real integration behavior is still covered by the e2e
suite hitting a live backend.

The helper is imported from ``tests.e2e.helpers`` rather than the e2e test
module on purpose: that module imports ``tests.e2e.conftest``, which patches
``BatchExporter.export_trace`` at import time, and the patch would leak into
this non-e2e run. The helpers module is free of such side effects.
"""

from __future__ import annotations

from tests.e2e.helpers import find_dataset_by_hash

DATASET_ID = "ds-123"
DATASET_PAYLOAD = {"id": DATASET_ID, "input_fields": ["animal"], "output_fields": ["habitat"]}


class _FakeResponse:
    def __init__(self, status_code: int, payload: dict) -> None:
        self.status_code = status_code
        self._payload = payload

    def json(self) -> dict:
        return self._payload

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class _FakeHTTPClient:
    """Returns exists=false for the first ``exists_after`` check calls, then exists=true."""

    def __init__(self, exists_after: int) -> None:
        self.exists_after = exists_after
        self.check_calls = 0

    def get(self, url: str) -> _FakeResponse:
        if "/datasets/check/" in url:
            self.check_calls += 1
            exists = self.check_calls > self.exists_after
            return _FakeResponse(200, {"exists": exists, "dataset_id": DATASET_ID if exists else None})
        if url == f"/api/v1/datasets/{DATASET_ID}":
            return _FakeResponse(200, DATASET_PAYLOAD)
        return _FakeResponse(404, {})


class _FakeServerClient:
    def __init__(self, http: _FakeHTTPClient) -> None:
        self._client = http


def test_returns_immediately_when_present():
    http = _FakeHTTPClient(exists_after=0)
    client = _FakeServerClient(http)

    dataset = find_dataset_by_hash(client, "abcd", timeout=5.0, interval=0.01)

    assert dataset == DATASET_PAYLOAD
    assert http.check_calls == 1, "should not poll when the dataset is already visible"


def test_polls_until_visible():
    # Not visible on the first two checks, then appears — simulates async Sidekiq lag.
    http = _FakeHTTPClient(exists_after=2)
    client = _FakeServerClient(http)

    dataset = find_dataset_by_hash(client, "abcd", timeout=5.0, interval=0.01)

    assert dataset == DATASET_PAYLOAD
    assert http.check_calls == 3, "should keep polling until the dataset becomes visible"


def test_returns_none_after_timeout():
    # Never becomes visible within the timeout window.
    http = _FakeHTTPClient(exists_after=10_000)
    client = _FakeServerClient(http)

    dataset = find_dataset_by_hash(client, "abcd", timeout=0.1, interval=0.01)

    assert dataset is None
    assert http.check_calls > 1, "should poll multiple times before giving up, not check just once"
