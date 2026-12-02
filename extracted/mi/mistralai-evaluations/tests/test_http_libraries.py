"""The SDK runs on the HTTP library of the installed mistralai: httpx (2.x) or httpx2 (3.x).

Each test drives a real client of both libraries through a mock transport, so a check that only
matches one library's classes fails here instead of silently dropping retries.
"""

import importlib
import ssl
import subprocess
import sys
import textwrap
from importlib.metadata import version
from types import ModuleType
from typing import Any
from unittest.mock import AsyncMock, patch

import httpx
import httpx2
import pytest
from mistralai.client import Mistral

from mistralai.evaluations import _http
from mistralai.evaluations._agents_transport import agents_http_client, borrowed_transport
from mistralai.evaluations._api import ObservabilityUnknownOutcomeError, _ObservabilityAPI
from mistralai.evaluations._upload import _is_unknown_outcome

_MISTRALAI_MAJOR = int(version("mistralai").split(".")[0])
LIBRARIES = pytest.mark.parametrize("lib", [httpx, httpx2], ids=["httpx", "httpx2"])


def _client(lib: ModuleType, outcomes: list[Any]) -> tuple[Any, list[str]]:
    """A real client of ``lib`` that replays ``outcomes``: an exception to raise, or a status code."""
    seen: list[str] = []

    def handler(request: Any) -> Any:
        seen.append(request.method)
        outcome = outcomes[len(seen) - 1]
        if isinstance(outcome, Exception):
            raise outcome
        return lib.Response(outcome, json={"ok": True})

    return lib.AsyncClient(transport=lib.MockTransport(handler)), seen


def _api(client: Any) -> _ObservabilityAPI:
    return _ObservabilityAPI(base_url="https://api.test.ai", api_key="k", http_client=client)


@LIBRARIES
@pytest.mark.parametrize("error", ["ReadTimeout", "ConnectError"])
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_get_retries_a_network_error(_sleep: AsyncMock, lib: ModuleType, error: str) -> None:
    client, seen = _client(lib, [getattr(lib, error)("boom"), 200])
    async with client:
        assert await _api(client).get("/a") == {"ok": True}
    assert seen == ["GET", "GET"]


@LIBRARIES
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_post_does_not_retry_a_network_error(_sleep: AsyncMock, lib: ModuleType) -> None:
    client, seen = _client(lib, [lib.ReadTimeout("slow")])
    async with client:
        with pytest.raises(lib.ReadTimeout) as exc_info:
            await _api(client).post("/b", {"x": 1})
    assert seen == ["POST"]
    assert _is_unknown_outcome(exc_info.value)


@LIBRARIES
@patch("mistralai.evaluations._api.asyncio.sleep", new_callable=AsyncMock)
async def test_server_error_on_a_write_is_an_unknown_outcome(_sleep: AsyncMock, lib: ModuleType) -> None:
    client, seen = _client(lib, [504])
    async with client:
        with pytest.raises(ObservabilityUnknownOutcomeError) as exc_info:
            await _api(client).post("/b", {"x": 1}, retry_on_server_error=False)
    assert exc_info.value.status_code == 504
    assert seen == ["POST"]


@LIBRARIES
@pytest.mark.parametrize("error", ["ReadTimeout", "ConnectError", "RemoteProtocolError"])
def test_transport_errors_are_unknown_outcomes(lib: ModuleType, error: str) -> None:
    assert _is_unknown_outcome(getattr(lib, error)("boom"))


def test_other_errors_are_not_unknown_outcomes() -> None:
    assert not _is_unknown_outcome(ValueError("boom"))


async def test_an_httpx2_client_lends_no_transport_to_the_agents_api() -> None:
    async with httpx2.AsyncClient() as client:
        assert borrowed_transport(_api(client).http_client, "https://api.test.ai/v2/agents") is None


async def test_an_httpx2_client_lends_an_httpx_client_with_its_credentials_to_the_agents_sdk() -> None:
    async def set_token(request: Any) -> None:
        request.headers["Authorization"] = "Bearer sa-token"

    async with httpx2.AsyncClient(
        event_hooks={"request": [set_token]}, headers={"x-deployment": "d"}, timeout=7, follow_redirects=True
    ) as client:
        client.headers["Accept-Encoding"] = "zstd, gzip"
        lent = agents_http_client(client)
        assert isinstance(lent, httpx.AsyncClient)
        assert agents_http_client(client) is lent
        assert lent.timeout == httpx.Timeout(7)
        assert lent.follow_redirects
        seen: list[httpx.Request] = []

        def respond(request: httpx.Request) -> httpx.Response:
            seen.append(request)
            return httpx.Response(200)

        lent._transport = httpx.MockTransport(respond)
        await lent.get("https://api.test.ai/v2/agents/agents")
    assert seen[0].headers["Authorization"] == "Bearer sa-token"
    assert seen[0].headers["x-deployment"] == "d"
    # httpx's own: httpx2 may accept an encoding (zstd on Python 3.14) that httpx can't decode.
    assert "zstd" not in seen[0].headers["accept-encoding"]
    assert seen[0].headers["user-agent"].startswith("python-httpx/")


async def test_the_lent_httpx_client_keeps_the_tls_settings_of_the_httpx2_one() -> None:
    """The CA bundle and client certificate (mTLS) of a managed or on-prem worker."""
    context = ssl.create_default_context()
    async with httpx2.AsyncClient(verify=context) as client:
        lent = agents_http_client(client)
        assert lent._transport._pool._ssl_context is context  # type: ignore[attr-defined]
        assert lent.trust_env


@pytest.mark.parametrize("trust_env", [True, False])
async def test_the_lent_httpx_client_reads_the_environment_as_the_httpx2_one_does(trust_env: bool) -> None:
    """Proxy and CA variables (HTTPS_PROXY, SSL_CERT_FILE) apply only when the client reads them."""
    async with httpx2.AsyncClient(trust_env=trust_env) as client:
        assert agents_http_client(client).trust_env is trust_env


async def test_the_lent_httpx_client_does_not_verify_when_the_httpx2_one_does_not() -> None:
    """A local or private-cloud stack may turn TLS verification off: httpx2 keeps that as an SSL context."""
    async with httpx2.AsyncClient(verify=False) as client:
        context = agents_http_client(client)._transport._pool._ssl_context  # type: ignore[attr-defined]
        assert context.verify_mode == ssl.CERT_NONE
        assert not context.check_hostname


async def test_an_httpx_client_is_lent_to_the_agents_sdk_as_is() -> None:
    async with httpx.AsyncClient() as client:
        assert agents_http_client(client) is client


def test_the_client_of_a_mistralai_client_is_reused() -> None:
    mistral = Mistral(api_key="k")
    api = _ObservabilityAPI.from_client(mistral)
    assert api._http_client is mistral.sdk_configuration.async_client
    assert isinstance(api._http_client, httpx.AsyncClient | httpx2.AsyncClient)


@pytest.mark.parametrize(
    ("missing", "lib"),
    [("httpx2", httpx), ("httpx", httpx2)],
    ids=["mistralai-2-without-httpx2", "mistralai-3-without-httpx"],
)
def test_only_the_installed_library_is_used(monkeypatch: pytest.MonkeyPatch, missing: str, lib: ModuleType) -> None:
    """mistralai brings one library: the SDK needs neither the other one nor a declared dependency."""
    monkeypatch.setitem(sys.modules, missing, None)
    try:
        reloaded = importlib.reload(_http)
        assert (lib.TimeoutException, lib.NetworkError) == reloaded.RETRYABLE_ERRORS
        assert (lib.TransportError,) == reloaded.TRANSPORT_ERRORS
        assert isinstance(reloaded.new_async_client(), lib.AsyncClient)
    finally:
        monkeypatch.undo()
        importlib.reload(_http)


@pytest.mark.skipif(_MISTRALAI_MAJOR < 3, reason="mistralai 2.x itself runs on httpx")
def test_the_sdk_runs_without_httpx() -> None:
    """A mistralai 3 install without the Agents SDK has no httpx: importing and running must not need it."""
    script = textwrap.dedent(
        """
        import sys

        sys.modules["httpx"] = None

        from mistralai.evaluations import _http
        from mistralai.evaluations._api import _ObservabilityAPI

        api = _ObservabilityAPI(base_url="https://api.test.ai", api_key="k", http_client=_http.new_async_client())
        assert api.http_client is not None
        print(type(api._http_client).__module__.split(".")[0])
        """
    )
    result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "httpx2"
