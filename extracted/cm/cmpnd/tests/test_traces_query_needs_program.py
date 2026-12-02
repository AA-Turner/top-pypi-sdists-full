"""A trace search with a query names one program.

Serve runs ``q`` only inside one program and refuses a search with ``q`` and no
program filter. The SDK refuses the same search before it sends anything, with a
message that says what to add or drop. Each test drives a real ``httpx.Client``
over an ``httpx.MockTransport`` and asserts on the requests it captured.
``tests/test_cli/test_traces_query_needs_program.py`` holds the CLI's half.
"""

from __future__ import annotations

import json
from unittest import mock

import httpx
import pytest

import cmpnd
from cmpnd import _exporter_pool, _traces


@pytest.fixture
def sent(monkeypatch: pytest.MonkeyPatch) -> list[httpx.Request]:
    """Every request a client builds goes to a mock transport that answers an empty page."""
    seen: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"traces": [], "total": 0})

    original = httpx.Client
    monkeypatch.setattr(
        httpx,
        "Client",
        lambda *args, **kwargs: original(*args, transport=httpx.MockTransport(answer), **kwargs),
    )
    return seen


def _bodies(sent: list[httpx.Request]) -> list[dict[str, object]]:
    assert all(r.method == "POST" and r.url.path == _traces.SEARCH_PATH for r in sent), sent
    return [json.loads(r.content) for r in sent]


class TestTheSDK:
    def test_a_query_without_a_program_raises_before_any_request(self, sent):
        with pytest.raises(ValueError, match=r"query searches inside one program.*program="):
            _traces.list(query="charged twice", api_key="k", endpoint="https://example.test")
        assert sent == []

    def test_a_query_inside_a_program_is_sent(self, sent):
        _traces.list(query="charged twice", program="support-triage", api_key="k", endpoint="https://example.test")
        _traces.list(query="charged twice", program="p_0123456789Ab", api_key="k", endpoint="https://example.test")
        by_name, by_id = _bodies(sent)
        assert by_name["q"] == "charged twice" and by_name["program_name"] == "support-triage"
        assert by_id["q"] == "charged twice" and by_id["program_id"] == "p_0123456789Ab"

    def test_a_search_without_a_query_needs_no_program(self, sent):
        _traces.list(status="error", api_key="k", endpoint="https://example.test")
        (body,) = _bodies(sent)
        assert body["status"] == "error" and "q" not in body and "program_name" not in body

    def test_the_client_raises_before_it_flushes_or_searches(self, monkeypatch, sent):
        monkeypatch.delenv("CMPND_API_KEY", raising=False)
        sdk = cmpnd.Client(api_key="k", endpoint="https://example.test")
        try:
            with mock.patch.object(_exporter_pool, "flush", autospec=True) as flush:
                with pytest.raises(ValueError, match="query searches inside one program"):
                    sdk.list_traces(query="charged twice")
            flush.assert_not_called()
            assert sent == []
        finally:
            sdk.close()
