"""The API key rides an upload PUT only to the configured endpoint's origin.

Serve advertises an absolute ``upload_url`` and authenticates its upload routes
with the API key. The SDK sends the URL as given, so the origin check
is the only thing standing between the key and a URL that names another host.
"""

from __future__ import annotations

import pytest

from cmpnd._http import upload_auth_headers

_ENDPOINT = "https://app.cmpnd.ai"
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
    assert upload_auth_headers(upload_url, endpoint, _KEY) == {"X-API-Key": _KEY}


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
    assert upload_auth_headers(upload_url, _ENDPOINT, _KEY) == {}


def test_withholds_the_key_when_none_is_configured() -> None:
    assert upload_auth_headers("https://app.cmpnd.ai/api/v1/deployments/d_abc/source", _ENDPOINT, "") == {}
