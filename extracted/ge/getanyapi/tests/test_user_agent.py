"""Every request names the SDK in its User-Agent unless the caller set one."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import httpx
import pytest
from conftest import Recorder, json_response

from getanyapi import AnyAPI, AsyncAnyAPI, agent_signup

_PYPROJECT = (Path(__file__).parent.parent / "pyproject.toml").read_text()
_VERSION = re.search(r'^version\s*=\s*"([^"]+)"', _PYPROJECT, re.M)
assert _VERSION is not None
EXPECTED = f"getanyapi-py/{_VERSION.group(1)}"


def _ok(_: httpx.Request) -> httpx.Response:
    return json_response(200, {})


def _user_agents(recorder: Recorder) -> list[list[str]]:
    return [r.headers.get_list("user-agent") for r in recorder.requests]


def _sync_calls(client: AnyAPI) -> None:
    calls: list[Any] = [
        lambda: client.run("a.b", {}),
        lambda: client.start("a.b", {}),
        lambda: client.requests.get("req_1"),
        lambda: client.catalog(),
        lambda: client.search(query="x"),
        lambda: client.describe("a.b"),
        lambda: client.me(),
        lambda: client.balance(),
    ]
    for call in calls:
        try:
            call()
        except Exception:
            pass


async def _async_calls(client: AsyncAnyAPI) -> None:
    calls: list[Any] = [
        lambda: client.run("a.b", {}),
        lambda: client.start("a.b", {}),
        lambda: client.requests.get("req_1"),
        lambda: client.catalog(),
        lambda: client.search(query="x"),
        lambda: client.describe("a.b"),
        lambda: client.me(),
        lambda: client.balance(),
    ]
    for call in calls:
        try:
            await call()
        except Exception:
            pass


def test_sync_default_user_agent_on_every_request() -> None:
    recorder = Recorder(_ok)
    http = httpx.Client(transport=httpx.MockTransport(recorder))
    _sync_calls(AnyAPI(api_key="k", max_retries=0, http_client=http))
    assert len(recorder.requests) >= 8
    assert _user_agents(recorder) == [[EXPECTED]] * len(recorder.requests)


async def test_async_default_user_agent_on_every_request() -> None:
    recorder = Recorder(_ok)
    http = httpx.AsyncClient(transport=httpx.MockTransport(recorder))
    await _async_calls(AsyncAnyAPI(api_key="k", max_retries=0, http_client=http))
    assert len(recorder.requests) >= 8
    assert _user_agents(recorder) == [[EXPECTED]] * len(recorder.requests)


def test_sync_caller_user_agent_wins_under_any_casing() -> None:
    recorder = Recorder(_ok)
    http = httpx.Client(
        transport=httpx.MockTransport(recorder), headers={"USER-AGENT": "custom/1"}
    )
    _sync_calls(AnyAPI(api_key="k", max_retries=0, http_client=http))
    assert _user_agents(recorder) == [["custom/1"]] * len(recorder.requests)


async def test_async_caller_user_agent_wins_under_any_casing() -> None:
    recorder = Recorder(_ok)
    http = httpx.AsyncClient(
        transport=httpx.MockTransport(recorder), headers={"user-agent": "custom/1"}
    )
    await _async_calls(AsyncAnyAPI(api_key="k", max_retries=0, http_client=http))
    assert _user_agents(recorder) == [["custom/1"]] * len(recorder.requests)


def test_agent_signup_sends_default_user_agent(monkeypatch: pytest.MonkeyPatch) -> None:
    recorder = Recorder(
        lambda _: json_response(200, {"secret": "sk_live_x", "capUsd": 0.15})
    )
    real_client = httpx.Client

    def fake_client(**_: Any) -> httpx.Client:
        return real_client(transport=httpx.MockTransport(recorder))

    import getanyapi._client as client_mod

    monkeypatch.setattr(client_mod.httpx, "Client", fake_client)
    agent_signup()
    assert _user_agents(recorder) == [[EXPECTED]]
