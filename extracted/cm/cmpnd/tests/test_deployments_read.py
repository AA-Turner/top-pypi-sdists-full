from __future__ import annotations

import httpx
import pytest

from cmpnd import _deployments, _http
from tests._deployment_signature_helpers import available_signature


class _RecordingClient:
    def __init__(self, answer):
        self.answer = answer
        self.paths: list[str] = []

    def get(self, path: str):
        self.paths.append(path)
        return self.answer


def test_read_signature_uses_the_deployment_scoped_route_and_typed_decoder():
    client = _RecordingClient(available_signature("d_exact"))

    response = _deployments.read_signature(client, "d_exact")

    assert client.paths == ["/api/v1/deployments/d_exact/signature"]
    assert response.deployment_id == "d_exact"
    assert response.metadata is not None
    assert response.metadata.interface.status == "known"


def test_get_signature_uses_caller_credentials(monkeypatch):
    seen = {}

    class FakeApiClient(_RecordingClient):
        def __init__(self, api_key: str, endpoint: str):
            seen.update(api_key=api_key, endpoint=endpoint)
            super().__init__(available_signature("d_exact"))

    monkeypatch.setattr(_deployments._http, "ApiClient", FakeApiClient)

    response = _deployments.get_signature("d_exact", api_key="key", endpoint="https://platform.test")

    assert response.deployment_id == "d_exact"
    assert seen == {"api_key": "key", "endpoint": "https://platform.test"}


class _WireApiClient:
    """A real `_http.ApiClient` whose requests go to a recording transport."""

    def __init__(self, monkeypatch, answer):
        self.requests: list[httpx.Request] = []
        real_client = httpx.Client

        def handler(request: httpx.Request) -> httpx.Response:
            self.requests.append(request)
            return answer(request)

        monkeypatch.setattr(
            _deployments._http.httpx,
            "Client",
            lambda **kwargs: real_client(transport=httpx.MockTransport(handler), **kwargs),
        )


def test_list_deployments_pages_by_limit_and_filters(monkeypatch):
    wire = _WireApiClient(monkeypatch, lambda request: httpx.Response(200, json={"deployments": [], "has_more": False}))

    page = _deployments.list_deployments(
        status="ready",
        since="2026-10-01T00:00:00Z",
        limit=20,
        cursor="2026-10-02T00:00:00Z~d_abc",
        api_key="key",
        endpoint="https://platform.test",
    )

    assert page == {"deployments": [], "has_more": False}
    (request,) = wire.requests
    assert request.url.path == "/api/v1/deployments"
    assert dict(request.url.params) == {
        "per_page": "20",
        "cursor": "2026-10-02T00:00:00Z~d_abc",
        "status": "ready",
        "since": "2026-10-01T00:00:00Z",
    }
    assert request.headers["x-api-key"] == "key"


def test_list_deployments_sends_no_page_without_an_offset(monkeypatch):
    wire = _WireApiClient(monkeypatch, lambda request: httpx.Response(200, json={"deployments": [], "has_more": False}))

    _deployments.list_deployments(limit=20, api_key="key", endpoint="https://platform.test")

    (request,) = wire.requests
    assert dict(request.url.params) == {"per_page": "20"}


def test_list_deployments_offset_is_deprecated_toward_the_cursor(monkeypatch):
    wire = _WireApiClient(monkeypatch, lambda request: httpx.Response(200, json={"deployments": [], "has_more": False}))

    with pytest.warns(DeprecationWarning, match="offset is deprecated"):
        _deployments.list_deployments(limit=20, offset=40, api_key="key", endpoint="https://platform.test")

    (request,) = wire.requests
    assert dict(request.url.params) == {"per_page": "20", "page": "3"}


def test_list_deployments_refuses_a_cursor_beside_an_offset(monkeypatch):
    wire = _WireApiClient(monkeypatch, lambda request: httpx.Response(200, json={"deployments": [], "has_more": False}))

    with pytest.raises(ValueError, match="cursor or offset"):
        _deployments.list_deployments(limit=20, offset=40, cursor="c", api_key="key", endpoint="https://platform.test")

    assert wire.requests == []


def test_list_deployments_refuses_an_offset_off_the_page_grid():
    with pytest.raises(_http.ApiError, match="offset must be a multiple of limit"), pytest.warns(DeprecationWarning):
        _deployments.list_deployments(limit=20, offset=30, api_key="key", endpoint="https://platform.test")


def test_list_deployments_accepts_the_largest_page_the_route_serves(monkeypatch):
    wire = _WireApiClient(monkeypatch, lambda request: httpx.Response(200, json={"deployments": [], "has_more": False}))

    _deployments.list_deployments(limit=500, api_key="key", endpoint="https://platform.test")

    (request,) = wire.requests
    assert request.url.params["per_page"] == "500"


def test_list_deployments_refuses_a_page_larger_than_the_route_serves(monkeypatch):
    wire = _WireApiClient(monkeypatch, lambda request: httpx.Response(200, json={"deployments": [], "has_more": False}))

    with pytest.raises(_http.ApiError, match="must not exceed 500"):
        _deployments.list_deployments(limit=501, api_key="key", endpoint="https://platform.test")

    assert wire.requests == []


def test_get_deployment_reads_the_record(monkeypatch):
    wire = _WireApiClient(monkeypatch, lambda request: httpx.Response(200, json={"deployment_id": "d_exact"}))

    record = _deployments.get_deployment("d_exact", api_key="key", endpoint="https://platform.test")

    assert record == {"deployment_id": "d_exact"}
    assert [request.url.path for request in wire.requests] == ["/api/v1/deployments/d_exact"]


def test_get_source_reads_the_program_file_the_listing_names(monkeypatch):
    def answer(request: httpx.Request) -> httpx.Response:
        if "path" not in request.url.params:
            listing = {"deployment_id": "d_exact", "program": "qa.py", "members": ["manifest.json", "qa.py"]}
            return httpx.Response(200, json=listing)
        return httpx.Response(200, content="import dspy\n".encode())

    wire = _WireApiClient(monkeypatch, answer)

    source = _deployments.get_source("d_exact", api_key="key", endpoint="https://platform.test")

    assert source == "import dspy\n"
    assert [(r.url.path, dict(r.url.params)) for r in wire.requests] == [
        ("/api/v1/deployments/d_exact/source", {}),
        ("/api/v1/deployments/d_exact/source", {"path": "qa.py"}),
    ]


def test_get_source_reads_a_named_member_without_the_listing(monkeypatch):
    wire = _WireApiClient(monkeypatch, lambda request: httpx.Response(200, content=b"helper = 1\n"))

    source = _deployments.get_source("d_exact", path="lib/helper.py", api_key="key", endpoint="https://platform.test")

    assert source == "helper = 1\n"
    assert [dict(r.url.params) for r in wire.requests] == [{"path": "lib/helper.py"}]


def test_get_source_raises_the_servers_refusal(monkeypatch):
    _WireApiClient(monkeypatch, lambda request: httpx.Response(404, json={"error": "deployment source not found"}))

    with pytest.raises(_http.ApiError, match="deployment source not found"):
        _deployments.get_source("d_exact", api_key="key", endpoint="https://platform.test")


def test_get_source_decodes_with_the_files_declared_encoding(monkeypatch):
    text = "# -*- coding: latin-1 -*-\nname = 'caf\u00e9'\n"
    _WireApiClient(monkeypatch, lambda request: httpx.Response(200, content=text.encode("latin-1")))

    source = _deployments.get_source("d_exact", path="qa.py", api_key="key", endpoint="https://platform.test")

    assert source == text


def test_get_lineage_reads_the_deployment_scoped_route(monkeypatch):
    answer = {
        "deployment_id": "d_result",
        "lineage": [
            {
                "deployment_id": "d_result",
                "made_by": "optimization",
                "parent_deployment_id": "d_upload",
                "optimization_run_id": "op_run",
                "candidate_id": "ca_best",
                "candidate_index": 2,
                "candidate_score": 0.9,
            },
            {"deployment_id": "d_upload", "made_by": "upload", "parent_deployment_id": None},
        ],
    }
    wire = _WireApiClient(monkeypatch, lambda request: httpx.Response(200, json=answer))

    assert _deployments.get_lineage("d_result", api_key="key", endpoint="https://platform.test") == answer
    (request,) = wire.requests
    assert (request.method, request.url.path) == ("GET", "/api/v1/deployments/d_result/lineage")
    assert request.headers["X-API-Key"] == "key"
