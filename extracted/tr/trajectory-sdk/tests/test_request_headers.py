import importlib.metadata
import json
import os
from pathlib import Path
from typing import Any
from unittest.mock import patch
from uuid import UUID

import httpx2
import pytest

from trajectory import Client, omit
from trajectory._base_client import SyncPage
from trajectory._testing import client_for
from trajectory.lib.auth.device import DeviceAuth

HINT_HEADERS = ("Trajectory-Client", "Trajectory-Agent", "Trajectory-Agent-Source", "Trajectory-CI")
SDK_USER_AGENT = f"trajectory-sdk/{importlib.metadata.version('trajectory-sdk')}"


@pytest.mark.parametrize(
  ("environment", "agent", "source", "ci"),
  [
    ({}, None, None, "0"),
    ({"CI": "true"}, None, None, "1"),
    ({"CURSOR_TRACE_ID": "private", "CI": "false"}, None, None, "0"),
    ({"CURSOR_EXTENSION_HOST_ROLE": "agent-exec"}, "cursor", "environment", "0"),
    ({"CLAUDECODE": "1", "AGENT": "amp"}, "amp", "environment", "0"),
    ({"CODEX_THREAD_ID": "private", "CI": "1"}, "codex", "environment", "1"),
    ({"CODEX_SANDBOX": "seatbelt"}, "codex", "environment", "0"),
    ({"GEMINI_CLI": "1"}, "gemini-cli", "environment", "0"),
    ({"AI_AGENT": "1", "CODEX_THREAD_ID": "private"}, "codex", "environment", "0"),
    ({"AI_AGENT": "private", "AGENT": "amp"}, "amp", "environment", "0"),
    ({"CLAUDECODE": "1", "AI_AGENT": "windsurf"}, "windsurf", "declared", "0"),
    ({"CLAUDECODE": "1", "AI_AGENT": "Claude Code"}, "claude-code", "declared", "0"),
    ({"AI_AGENT": "private-name\r\nBad: injected"}, "unknown", "declared", "0"),
  ],
)
def test_sdk_sends_only_fixed_hints(
  environment: dict[str, str], agent: str | None, source: str | None, ci: str
) -> None:
  with patch.dict(os.environ, environment, clear=True), client_for({}, 200) as (client, requests):
    client.projects.with_raw_response.list()
  [request] = requests
  assert request.headers["User-Agent"] == SDK_USER_AGENT
  assert request.headers["Trajectory-Client"] == "python_sdk"
  assert request.headers.get("Trajectory-Agent") == agent
  assert request.headers.get("Trajectory-Agent-Source") == source
  assert request.headers["Trajectory-CI"] == ci


@pytest.mark.parametrize("opt_out", ["DO_NOT_TRACK", "TRAJECTORY_DISABLE_TELEMETRY"])
def test_opt_out_omits_all_hints_and_keeps_sdk_user_agent(opt_out: str) -> None:
  environment = {opt_out: "1", "AI_AGENT": "cursor", "CI": "1"}
  with patch.dict(os.environ, environment, clear=True), client_for({}, 200) as (client, requests):
    client.projects.with_raw_response.list()
  [request] = requests
  assert request.headers["User-Agent"] == SDK_USER_AGENT
  assert all(name not in request.headers for name in HINT_HEADERS)


def test_custom_user_agent_replaces_sdk_hints() -> None:
  environment = {"AI_AGENT": "codex", "CI": "1"}
  with patch.dict(os.environ, environment, clear=True), client_for({}, 200) as (client, requests):
    custom = {"user-agent": "trajectory-mcp/1"}
    client.copy(default_headers=custom).projects.with_raw_response.list()
    client.projects.with_raw_response.list(extra_headers=custom)
  for request in requests:
    assert request.headers["User-Agent"] == "trajectory-mcp/1"
    assert all(name not in request.headers for name in HINT_HEADERS)


def test_injected_user_agent_replaces_sdk_and_device_hints() -> None:
  requests: list[httpx2.Request] = []

  def handle(request: httpx2.Request) -> httpx2.Response:
    requests.append(request)
    return httpx2.Response(200, json={"organization_id": "org_a"})

  with (
    patch.dict(os.environ, {"CODEX_THREAD_ID": "private"}, clear=True),
    httpx2.Client(
      transport=httpx2.MockTransport(handle), headers={"user-agent": "custom/1"}
    ) as http,
    Client(api_key="test-key", http_client=http) as client,
  ):
    client.organizations.retrieve_current()
    DeviceAuth("https://api.trajectory.ai", http).whoami("test-key")
  for request in requests:
    assert request.headers["User-Agent"] == "custom/1"
    assert all(name not in request.headers for name in HINT_HEADERS)


def test_explicit_hints_override_sdk_defaults_case_insensitively() -> None:
  environment = {"CODEX_THREAD_ID": "private", "CI": "1"}
  with patch.dict(os.environ, environment, clear=True), client_for({}, 200) as (client, requests):
    client.copy(default_headers={"trajectory-client": "cli"}).projects.with_raw_response.list(
      extra_headers={
        "trajectory-agent": "cursor",
        "trajectory-agent-source": "declared",
        "trajectory-ci": "0",
      }
    )
    client.projects.with_raw_response.list(extra_headers={"trajectory-agent": omit})
  request, omitted = requests
  assert [request.headers[name] for name in HINT_HEADERS] == ["cli", "cursor", "declared", "0"]
  assert "Trajectory-Agent" not in omitted.headers
  assert "Trajectory-Agent-Source" not in omitted.headers


def test_generic_get_preserves_query_in_path() -> None:
  with client_for({"items": []}, 200) as (client, requests):
    client.get("/api/v1/train/run/steps/0/trajectories?mode=eval&label=a%20b", cast_to=dict)

  assert requests[0].url.query == b"mode=eval&label=a%20b"


def test_explicit_query_overrides_preserve_other_repeated_values() -> None:
  with client_for({"items": []}, 200) as (client, requests):
    client.get(
      "/api/v1/train/run/trajectories?mode=eval&tag=a&tag=b",
      cast_to=dict,
      options={"params": {"mode": "training"}},
    )

  assert requests[0].url.params["mode"] == "training"
  assert requests[0].url.params.get_list("tag") == ["a", "b"]


def test_paginated_get_preserves_query_in_path() -> None:
  with client_for({"items": [{"id": "one"}], "next_cursor": "next", "has_more": True}, 200) as (
    client,
    requests,
  ):
    page = client.get("/api/v1/train/run/trajectories?mode=eval", cast_to=SyncPage[dict])
    page.get_next_page()

  assert [dict(request.url.params) for request in requests] == [
    {"mode": "eval"},
    {"mode": "eval", "cursor": "next"},
  ]


def test_api_version_is_sent_by_original_and_copied_clients_with_overrides() -> None:
  with client_for({}, 200) as (client, requests):
    # Spotless writes the API contract version into the client; read it so contract bumps don't
    # break this test.
    api_version = client.default_headers["Trajectory-API-Version"]
    assert api_version
    client.projects.with_raw_response.list()
    client.copy().projects.with_raw_response.list()
    overridden = client.copy(default_headers={"trajectory-api-version": "test-version"})
    overridden.projects.with_raw_response.list()
    overridden.copy().projects.with_raw_response.list()
    overridden.projects.with_raw_response.list(
      extra_headers={"Trajectory-API-Version": "request-version"}
    )
    client.projects.with_raw_response.list()

  assert [request.headers.get_list("Trajectory-API-Version") for request in requests] == [
    [api_version],
    [api_version],
    ["test-version"],
    ["test-version"],
    ["request-version"],
    [api_version],
  ]


@pytest.mark.parametrize("resource", ["chat", "responses"])
@pytest.mark.parametrize("key_options", [{}, {"idempotency_key": omit}])
def test_inference_retries_reuse_a_key_and_separate_calls_get_new_keys(
  resource: str, key_options: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
  requests: list[httpx2.Request] = []

  def handle(request: httpx2.Request) -> httpx2.Response:
    requests.append(request)
    return httpx2.Response(503 if len(requests) % 2 else 200, json={})

  monkeypatch.setattr("trajectory._base_client.time.sleep", lambda _: None)
  with Client(
    api_key="test-api-key",
    base_url="https://api.example.com",
    max_retries=1,
    http_client=httpx2.Client(transport=httpx2.MockTransport(handle)),
  ) as client:
    if resource == "chat":
      create = client.chat.completions.with_raw_response.create
      body = {"model": "model", "messages": [{"role": "user", "content": "hello"}]}
      expected_path = "/v1/chat/completions"
    else:
      create = client.responses.with_raw_response.create
      body = {"model": "model", "input": "hello"}
      expected_path = "/v1/responses"
    create(**body, **key_options)
    create(**body, **key_options)

  assert [request.url.path for request in requests] == [expected_path] * 4
  keys = [request.headers["Idempotency-Key"] for request in requests]
  assert keys[0] == keys[1]
  assert keys[2] == keys[3]
  assert keys[0] != keys[2]
  assert UUID(keys[0]).version == UUID(keys[2]).version == 4


@pytest.mark.parametrize("resource", ["chat", "responses"])
@pytest.mark.parametrize("key", [None, "caller-key"])
def test_inference_respects_explicit_idempotency_key_or_opt_out(
  resource: str, key: str | None
) -> None:
  with client_for({}, 200) as (client, requests):
    if resource == "chat":
      client.chat.completions.with_raw_response.create(
        model="model", messages=[{"role": "user", "content": "hello"}], idempotency_key=key
      )
    else:
      client.responses.with_raw_response.create(model="model", input="hello", idempotency_key=key)
  assert len(requests) == 1
  assert requests[0].headers.get("Idempotency-Key") == key


def test_client_and_device_login_send_the_published_api_version() -> None:
  spec = json.loads((Path(__file__).parent / "fixtures/openapi.public.json").read_text())
  published = spec["info"]["x-trajectory-api-version"]
  sent: list[str] = []

  def handle(request: httpx2.Request) -> httpx2.Response:
    sent.append(request.headers["Trajectory-API-Version"])
    return httpx2.Response(200, json={"organization_id": "org_a"})

  with httpx2.Client(transport=httpx2.MockTransport(handle)) as http:
    DeviceAuth("https://api.trajectory.ai", http).whoami("tj_test")
  with client_for({}, 200) as (client, requests):
    client.projects.with_raw_response.list()

  assert sent == [published]
  assert requests[0].headers["Trajectory-API-Version"] == published
