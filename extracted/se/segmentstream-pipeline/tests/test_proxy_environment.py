import asyncio

import httpx
import pytest

from segmentstream import _proxy_http
from segmentstream._proxy_stream import STREAM_MEDIA_TYPE
from segmentstream._runtime_context import RuntimeContextError, RuntimeContextUnavailableError

URL = "https://cloud.example.org/api/v1/connections/proxy"
_VARIABLES = ("HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY", "NO_PROXY")


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in _VARIABLES:
        monkeypatch.delenv(name, raising=False)
        monkeypatch.delenv(name.lower(), raising=False)


@pytest.mark.parametrize(
    ("environment", "expected"),
    [
        ({}, None),
        ({"HTTPS_PROXY": "http://proxy.corp:3128"}, "http://proxy.corp:3128"),
        # Lowercase wins, as in urllib, curl and pip.
        (
            {"HTTPS_PROXY": "http://upper:3128", "https_proxy": "http://lower:3128"},
            "http://lower:3128",
        ),
        ({"ALL_PROXY": "http://all.corp:8080"}, "http://all.corp:8080"),
        ({"HTTPS_PROXY": "proxy.corp:3128"}, "http://proxy.corp:3128"),
        # HTTP_PROXY applies to http:// URLs only.
        ({"HTTP_PROXY": "http://plain.corp:3128"}, None),
        ({"HTTPS_PROXY": "http://proxy.corp:3128", "NO_PROXY": "cloud.example.org"}, None),
        ({"HTTPS_PROXY": "http://proxy.corp:3128", "NO_PROXY": ".example.org"}, None),
        ({"HTTPS_PROXY": "http://proxy.corp:3128", "NO_PROXY": "*"}, None),
        (
            {"HTTPS_PROXY": "http://proxy.corp:3128", "NO_PROXY": "other.example.org"},
            "http://proxy.corp:3128",
        ),
    ],
)
def test_the_environment_names_the_proxy_for_segmentstream(
    monkeypatch: pytest.MonkeyPatch, environment: dict[str, str], expected: str | None
) -> None:
    for name, value in environment.items():
        monkeypatch.setenv(name, value)
    assert _proxy_http._environment_proxy(URL) == expected


def test_unsupported_proxies_are_refused_with_the_fix(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HTTPS_PROXY", "ftp://user:secret@proxy.corp:21")
    with pytest.raises(RuntimeContextError, match=r"ftp:// proxy") as caught:
        _proxy_http._environment_proxy(URL)
    assert "secret" not in str(caught.value)

    monkeypatch.setenv("HTTPS_PROXY", "socks5://proxy.corp:1080")
    monkeypatch.setattr(_proxy_http.importlib.util, "find_spec", lambda _: None)
    with pytest.raises(RuntimeContextError, match=r"httpx\[socks\]"):
        _proxy_http._environment_proxy(URL)


def _capture_clients(
    monkeypatch: pytest.MonkeyPatch, asynchronous: bool, handle: object
) -> list[dict[str, object]]:
    """Record the client options and answer through a mock instead of the network."""
    name = "AsyncClient" if asynchronous else "Client"
    original = getattr(httpx, name)
    captured: list[dict[str, object]] = []

    def client(**options: object) -> object:
        captured.append(options)
        return original(**{**options, "proxy": None, "transport": httpx.MockTransport(handle)})

    monkeypatch.setattr(httpx, name, client)
    return captured


def _streamed(request: httpx.Request) -> httpx.Response:
    body = b'{"statusCode":200,"headers":[]}\n{"data":"b2s="}\n{"end":true}\n'
    return httpx.Response(200, headers={"Content-Type": STREAM_MEDIA_TYPE}, content=body)


@pytest.mark.parametrize("asynchronous", [False, True])
def test_the_request_to_segmentstream_uses_the_environment_proxy(
    monkeypatch: pytest.MonkeyPatch, asynchronous: bool
) -> None:
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.corp:3128")
    captured = _capture_clients(monkeypatch, asynchronous, _streamed)
    if asynchronous:

        async def read() -> bytes:
            response = await _proxy_http.open_async_proxy(URL, {}, {})
            try:
                return await response.aread()
            finally:
                await response.aclose()

        assert asyncio.run(read()) == b"ok"
    else:
        response = _proxy_http.open_proxy(URL, {}, {})
        assert response.read() == b"ok"
        response.close()
    assert captured[0]["proxy"] == "http://proxy.corp:3128"
    # Only the proxy comes from the environment; .netrc and the rest stay unread.
    assert captured[0]["trust_env"] is False


@pytest.mark.parametrize("asynchronous", [False, True])
def test_proxy_failures_name_the_proxy_without_its_credentials(
    monkeypatch: pytest.MonkeyPatch, asynchronous: bool
) -> None:
    monkeypatch.setenv("HTTPS_PROXY", "http://user:secret@proxy.corp:3128")

    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Connection refused", request=request)

    _capture_clients(monkeypatch, asynchronous, refuse)
    with pytest.raises(RuntimeContextUnavailableError) as caught:
        if asynchronous:
            asyncio.run(_proxy_http.open_async_proxy(URL, {}, {}))
        else:
            _proxy_http.open_proxy(URL, {}, {})
    assert str(caught.value) == (
        "Could not reach SegmentStream through the environment's proxy "
        "http://proxy.corp:3128; check that proxy, or exclude the host with NO_PROXY."
    )
