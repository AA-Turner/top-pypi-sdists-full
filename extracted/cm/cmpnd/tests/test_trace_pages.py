"""The trace read walks GET /api/v1/traces/{id}'s pages (schema_version 3).

Serve answers one page at a time, with bodies as stored, a ``next_cursor``
until the last page and a ``changes_token`` on it. A walk that crosses a new
read model gets 409 ``trace_read_restart`` and starts again once.
"""

from __future__ import annotations

from typing import Any

import httpx
import pytest

from cmpnd import _http, _traces

TRACE_ID = "0b6c5d2e-1111-4c5b-8d7e-9f0a1b2c3d4e"
PATH = f"/api/v1/traces/{TRACE_ID}"


def _page(spans: list[str], *, next_cursor: str | None = None, token: str | None = None) -> dict[str, Any]:
    return {
        "schema_version": 3,
        "trace": {"trace_id": TRACE_ID, "status": "ok"},
        "spans": [{"span_id": s, "inputs": {"_same_as": {"span_id": "b"}}} for s in spans],
        "next_cursor": next_cursor,
        "changes_token": token,
    }


def _restart() -> httpx.Response:
    return httpx.Response(
        409,
        json={
            "error": "the trace changed since this read began; read it again from its first page",
            "error_code": "trace_read_restart",
            "trace_id": TRACE_ID,
        },
    )


@pytest.fixture
def serve(monkeypatch: pytest.MonkeyPatch):
    """A real ApiClient whose requests reach ``handler`` instead of the network."""

    def make(handler) -> tuple[_http.ApiClient, list[httpx.Request]]:
        sent: list[httpx.Request] = []

        def record(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            return handler(request)

        original = httpx.Client

        def client(*args: Any, **kwargs: Any) -> httpx.Client:
            return original(*args, **{**kwargs, "transport": httpx.MockTransport(record)})

        monkeypatch.setattr(httpx, "Client", client)
        return _http.ApiClient("ct_test", "https://example.test"), sent

    return make


def _serve_two_pages(request: httpx.Request) -> httpx.Response:
    assert request.url.path == PATH
    if request.url.params.get("cursor") == "c1":
        return httpx.Response(200, json=_page(["s2"], token="tok"))
    assert "cursor" not in request.url.params
    return httpx.Response(200, json=_page(["s1"], next_cursor="c1"))


class TestIterPages:
    def test_follows_next_cursor_to_the_last_page(self, serve):
        client, sent = serve(_serve_two_pages)
        pages = list(_traces.iter_pages(client, TRACE_ID))
        assert [[s["span_id"] for s in p.document["spans"]] for p in pages] == [["s1"], ["s2"]]
        assert [r.url.params.get("cursor") for r in sent] == [None, "c1"]
        assert not any(p.restarted for p in pages)

    def test_reads_changes_after_a_token(self, serve):
        def handler(request: httpx.Request) -> httpx.Response:
            assert request.url.params.get("changes_after") == "tok"
            return httpx.Response(200, json=_page(["s3"], token="tok2"))

        client, _ = serve(handler)
        pages = list(_traces.iter_pages(client, TRACE_ID, changes_after="tok"))
        assert pages[-1].document["changes_token"] == "tok2"

    def test_restarts_once_from_the_first_page_on_trace_read_restart(self, serve):
        calls = {"n": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            calls["n"] += 1
            if calls["n"] == 2:
                return _restart()
            return _serve_two_pages(request)

        client, sent = serve(handler)
        pages = list(_traces.iter_pages(client, TRACE_ID))
        assert [r.url.params.get("cursor") for r in sent] == [None, "c1", None, "c1"]
        assert [p.restarted for p in pages] == [False, True, False]

    def test_a_second_restart_raises(self, serve):
        def handler(request: httpx.Request) -> httpx.Response:
            if "cursor" in request.url.params:
                return _restart()
            return httpx.Response(200, json=_page(["s1"], next_cursor="c1"))

        client, _ = serve(handler)
        with pytest.raises(_http.ApiError) as raised:
            list(_traces.iter_pages(client, TRACE_ID))
        assert raised.value.error_code == "trace_read_restart"


class TestReadDocument:
    def test_merges_every_page_and_drops_the_cursor(self, serve):
        client, _ = serve(_serve_two_pages)
        doc = _traces.read_document(client, TRACE_ID)
        assert [s["span_id"] for s in doc["spans"]] == ["s1", "s2"]
        assert "next_cursor" not in doc
        assert doc["changes_token"] == "tok"
        assert doc["spans"][0]["inputs"] == {"_same_as": {"span_id": "b"}}, "bodies stay as stored"

    def test_a_restart_drops_the_spans_the_first_walk_gave(self, serve):
        calls = {"n": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            calls["n"] += 1
            if calls["n"] == 2:
                return _restart()
            return _serve_two_pages(request)

        client, _ = serve(handler)
        assert [s["span_id"] for s in _traces.read_document(client, TRACE_ID)["spans"]] == ["s1", "s2"]


class TestExpand:
    BASE = "0b1f3c9e-5d2a-4c61-9e7f-1a2b3c4d5e01"

    def _serve(self, request: httpx.Request) -> httpx.Response:
        page = _page([], token="tok")
        page["spans"] = [
            {"span_id": self.BASE, "outputs": {"result": "the prompt"}},
            {
                "span_id": "s2",
                "inputs": {"m": {"_same_as": {"span_id": self.BASE, "field": "outputs", "path": ["result"]}}},
            },
        ]
        return httpx.Response(200, json=page)

    def test_show_returns_stored_bodies_by_default(self, serve, monkeypatch):
        client, _ = serve(self._serve)
        monkeypatch.setattr(_traces, "_client", lambda api_key, endpoint: client)
        assert "_same_as" in _traces.show(TRACE_ID)["spans"][1]["inputs"]["m"]

    def test_show_expand_resolves_every_reference(self, serve, monkeypatch):
        client, _ = serve(self._serve)
        monkeypatch.setattr(_traces, "_client", lambda api_key, endpoint: client)
        assert _traces.show(TRACE_ID, expand=True)["spans"][1]["inputs"]["m"] == "the prompt"

    def test_the_deprecated_shim_and_the_client_take_expand(self):
        import inspect

        import cmpnd

        assert "expand" in inspect.signature(cmpnd.traces.show).parameters
        assert "expand" in inspect.signature(cmpnd.Client.get_trace).parameters
