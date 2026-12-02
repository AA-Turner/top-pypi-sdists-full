"""Every client the SDK builds names its release in ``User-Agent``, so the server can
count which releases are in use.

Driven over real ``httpx.Client`` instances with ``MockTransport``: the property is
what reaches the wire.
"""

from __future__ import annotations

import platform
from collections.abc import Iterator

import httpx
import pytest

import cmpnd
from cmpnd import _http
from cmpnd.configuration import Config
from cmpnd.exporter import BatchExporter
from cmpnd_ingest import user_agent


@pytest.fixture(autouse=True)
def _fresh_user_agent() -> Iterator[None]:
    user_agent.user_agent.cache_clear()
    yield
    user_agent.user_agent.cache_clear()


def _sent_user_agent(client: httpx.Client, requests: list[httpx.Request]) -> str:
    with client:
        client.get("https://app.cmpnd.ai/api/v1/deployments")
    assert len(requests) == 1
    return requests[0].headers["User-Agent"]


def _capturing(requests: list[httpx.Request]) -> httpx.MockTransport:
    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={})

    return httpx.MockTransport(handle)


def test_the_user_agent_names_the_release_python_and_libraries() -> None:
    products = user_agent.user_agent().split(" ")
    assert products[0] == f"cmpnd/{cmpnd.__version__}"
    assert products[1] == f"python/{platform.python_version()}"
    assert f"httpx/{httpx.__version__}" in products


def test_an_api_client_sends_the_release_user_agent() -> None:
    requests: list[httpx.Request] = []
    sent = _sent_user_agent(_http.new_client(transport=_capturing(requests)), requests)
    assert sent == user_agent.user_agent()
    assert sent.startswith(f"cmpnd/{cmpnd.__version__} ")


def test_a_callers_own_user_agent_wins() -> None:
    requests: list[httpx.Request] = []
    client = _http.new_client(transport=_capturing(requests), headers={"User-Agent": "mine/1"})
    assert _sent_user_agent(client, requests) == "mine/1"


@pytest.mark.parametrize("name", ["user-agent", "USER-AGENT"])
def test_a_callers_user_agent_wins_in_any_case(name: str) -> None:
    requests: list[httpx.Request] = []
    client = _http.new_client(transport=_capturing(requests), headers={name: "mine/1"})
    _sent_user_agent(client, requests)
    assert requests[0].headers.get_list("User-Agent") == ["mine/1"]


def test_a_callers_httpx_headers_win() -> None:
    requests: list[httpx.Request] = []
    client = _http.new_client(transport=_capturing(requests), headers=httpx.Headers({"User-Agent": "mine/1"}))
    _sent_user_agent(client, requests)
    assert requests[0].headers.get_list("User-Agent") == ["mine/1"]


def test_the_exporter_sends_the_release_user_agent() -> None:
    requests: list[httpx.Request] = []
    exporter = BatchExporter(Config(api_key="k", endpoint="http://localhost:9999"), transport=_capturing(requests))
    sent = _sent_user_agent(httpx.Client(**exporter._client_kwargs()), requests)
    assert sent == user_agent.user_agent()
    assert requests[0].headers["X-API-Key"] == "k"


def test_an_unreadable_release_still_sends_a_user_agent(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(user_agent, "_version", lambda _name: None)
    assert user_agent.user_agent() == f"cmpnd/unknown python/{platform.python_version()}"


def test_unreadable_metadata_still_builds_both_clients(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(_name: str) -> str:
        raise OSError("metadata unreadable")

    monkeypatch.setattr(user_agent.importlib.metadata, "version", broken)
    requests: list[httpx.Request] = []
    expected = f"cmpnd/unknown python/{platform.python_version()}"
    assert _sent_user_agent(_http.new_client(transport=_capturing(requests)), requests) == expected
    requests.clear()
    exporter = BatchExporter(Config(api_key="k", endpoint="http://localhost:9999"), transport=_capturing(requests))
    assert _sent_user_agent(httpx.Client(**exporter._client_kwargs()), requests) == expected
