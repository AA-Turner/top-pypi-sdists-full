"""The API key rides an upload PUT only to the API address's origin.

Serve advertises an absolute ``upload_url`` on the address the request arrived
on, the API address, and authenticates its upload routes with the API key. The
SDK sends the URL as given, so the origin check is the only thing standing
between the key and a URL that names another host.
"""

from __future__ import annotations

import pytest

from cmpnd._http import upload_auth_headers
from cmpnd_ingest import endpoints
from cmpnd_ingest.endpoints import Endpoints

_ENDPOINT = "https://app.cmpnd.ai"
_ENDPOINTS = Endpoints(_ENDPOINT)
_KEY = "ct_test_key"


@pytest.mark.parametrize(
    ("upload_url", "endpoint"),
    [
        ("https://app.cmpnd.ai/api/v1/deployments/d_abc/source", _ENDPOINT),
        # An endpoint with a trailing slash or a path names the same origin.
        ("https://app.cmpnd.ai/api/v1/deployments/d_abc/source", "https://app.cmpnd.ai/"),
        ("https://app.cmpnd.ai/api/v1/deployments/d_abc/source", "https://app.cmpnd.ai/some/prefix"),
        # A default port written out is the same origin as one left implicit.
        ("https://app.cmpnd.ai:443/api/v1/deployments/d_abc/source", _ENDPOINT),
        ("http://localhost/api/v1/optimizations/op_abc/bundle", "http://localhost:80"),
        # Scheme and host compare case-insensitively.
        ("HTTPS://App.Cmpnd.AI/api/v1/deployments/d_abc/source", _ENDPOINT),
        ("http://localhost:3000/api/v1/deployments/d_abc/source", "http://localhost:3000"),
    ],
)
def test_sends_the_key_to_the_endpoint_origin(upload_url: str, endpoint: str) -> None:
    assert upload_auth_headers(upload_url, Endpoints(endpoint), _KEY) == {"X-API-Key": _KEY}


@pytest.mark.parametrize(
    "upload_url",
    [
        # Another host, including one that merely starts with the endpoint's name.
        "https://uploads.example.invalid/slot/p_abc.zip",
        "https://app.cmpnd.ai.example.invalid/api/v1/deployments/d_abc/source",
        # The same host on another scheme or port is another origin.
        "http://app.cmpnd.ai/api/v1/deployments/d_abc/source",
        "https://app.cmpnd.ai:8443/api/v1/deployments/d_abc/source",
        # Credentials in the authority do not make it the endpoint.
        "https://app.cmpnd.ai@uploads.example.invalid/slot",
        # A URL that cannot be read as an origin gets no key.
        "https://app.cmpnd.ai:notaport/slot",
        "/api/v1/deployments/d_abc/source",
        "",
    ],
)
def test_withholds_the_key_from_any_other_origin(upload_url: str) -> None:
    assert upload_auth_headers(upload_url, _ENDPOINTS, _KEY) == {}


def test_withholds_the_key_when_none_is_configured() -> None:
    assert upload_auth_headers("https://app.cmpnd.ai/api/v1/deployments/d_abc/source", _ENDPOINTS, "") == {}


def test_the_hosted_platform_sends_the_key_to_the_api_host_only() -> None:
    hosted = Endpoints("https://platform.cmpnd.ai")
    assert upload_auth_headers("https://api.cmpnd.ai/api/v1/deployments/d_abc/source", hosted, _KEY) == {
        "X-API-Key": _KEY
    }
    for other in ("https://platform.cmpnd.ai", "https://ingest.cmpnd.ai"):
        assert upload_auth_headers(f"{other}/api/v1/deployments/d_abc/source", hosted, _KEY) == {}


def test_the_key_goes_to_the_api_origin_the_platform_states(monkeypatch: pytest.MonkeyPatch) -> None:
    stated = endpoints.Addresses(
        app="http://localhost:8081", api="http://localhost:9001", ingest="http://localhost:9002"
    )
    monkeypatch.setattr(endpoints, "_discover", lambda app, api_key: stated)
    split = Endpoints("http://localhost:8081")
    assert upload_auth_headers("http://localhost:9001/api/v1/optimizations/op_1/bundle", split, _KEY) == {
        "X-API-Key": _KEY
    }
    assert upload_auth_headers("http://localhost:8081/api/v1/optimizations/op_1/bundle", split, _KEY) == {}
