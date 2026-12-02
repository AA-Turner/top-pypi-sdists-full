"""`cmpnd providers models` and `Client.list_models` read a provider's model listing.

The route is `GET /api/v1/org/credentials/{name}/models`. The CLI tests use a mocked
transport, and the client tests read the request httpx puts on a loopback server.
"""

from __future__ import annotations

import argparse
import http.server
import json
import threading
import typing
from unittest import mock

import pytest

import cmpnd
from cmpnd import configuration
from cmpnd.cli import api_client
from cmpnd.cli.commands import providers

ROUTE = "/api/v1/org/credentials/openrouter/models"

COMPLETE: dict[str, typing.Any] = {
    "credential": "openrouter",
    "outcome": "complete",
    "truncated": False,
    "model_list_protocol": "openrouter",
    "listed_at": "2026-11-17T10:00:00Z",
    "models": [
        {
            "id": "openai/gpt-5",
            "kind": "chat",
            "context_window": 400000,
            "dated": {"at": "2026-08-07T00:00:00Z", "means": "released"},
            "callable": "yes",
        },
        {"id": "acme/bare", "callable": "unknown"},
    ],
}

NOT_LISTED: dict[str, typing.Any] = {
    "credential": "azure",
    "outcome": "not_listed",
    "truncated": False,
    "model_list_protocol": "none",
    "listed_at": "2026-11-17T10:00:00Z",
    "message": "azure does not list its models",
    "models": [],
}


@pytest.fixture
def mock_client():
    return mock.create_autospec(api_client.ApiClient, instance=True)


def _args(*argv: str) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    providers.register(parser.add_subparsers())
    return parser.parse_args(["providers", *argv])


def test_providers_models_prints_the_json(mock_client):
    mock_client.get.return_value = COMPLETE
    assert providers.handle_models(mock_client, _args("models", "openrouter")) == COMPLETE
    mock_client.get.assert_called_once_with(ROUTE)


def test_providers_models_text_prints_one_line_per_model(mock_client, capsys):
    mock_client.get.return_value = COMPLETE
    assert providers.handle_models(mock_client, _args("models", "openrouter", "--text")) is None
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 2
    assert lines[0].split() == ["openai/gpt-5", "chat", "400000", "2026-08-07", "(released)"]
    assert lines[1].split() == ["acme/bare", "-", "-", "-"]


def test_providers_models_text_states_the_outcome(mock_client, capsys):
    mock_client.get.return_value = {**COMPLETE, "outcome": "truncated", "truncated": True}
    providers.handle_models(mock_client, _args("models", "openrouter", "--text"))
    first = capsys.readouterr().out.splitlines()[0]
    assert first == "outcome: truncated"

    mock_client.get.return_value = NOT_LISTED
    providers.handle_models(mock_client, _args("models", "azure", "--text"))
    out = capsys.readouterr().out.splitlines()
    assert out == ["outcome: not_listed. azure does not list its models"]


def test_unknown_provider_names_the_ones_held(mock_client):
    mock_client.get.side_effect = [
        api_client.ApiError("no provider named 'openrotter'", status_code=404),
        {"credentials": [{"name": "openrouter", "kind": "lm"}]},
    ]
    with pytest.raises(api_client.CliError, match="Did you mean 'openrouter'"):
        providers.handle_models(mock_client, _args("models", "openrotter"))


def test_a_404_for_a_held_provider_is_not_rewritten(mock_client):
    mock_client.get.side_effect = [
        api_client.ApiError("egress has no listing route", status_code=404),
        {"credentials": [{"name": "openrouter", "kind": "lm"}]},
    ]
    with pytest.raises(api_client.ApiError, match="no listing route"):
        providers.handle_models(mock_client, _args("models", "openrouter"))


@pytest.fixture
def served(monkeypatch):
    monkeypatch.delenv("CMPND_API_KEY", raising=False)
    monkeypatch.delenv("CMPND_ENDPOINT", raising=False)
    monkeypatch.delenv("CMPND_SANDBOX", raising=False)
    saved = configuration.get_config()
    configuration._config = None
    paths: list[str] = []

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            paths.append(self.path)
            data = json.dumps(COMPLETE).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, format: str, *args: typing.Any) -> None:
            return

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}", paths
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
        configuration._config = saved


def test_client_list_models_accepts_a_provider_or_a_name(served):
    endpoint, paths = served
    client = cmpnd.Client(api_key="ct_member", endpoint=endpoint)
    provider = cmpnd.Provider.for_testing("openrouter")
    assert client.list_models("openrouter") == COMPLETE
    assert client.list_models(provider) == COMPLETE
    assert paths == [ROUTE, ROUTE]


def test_client_list_models_encodes_the_name(served):
    endpoint, paths = served
    cmpnd.Client(api_key="ct_member", endpoint=endpoint).list_models("a b/c")
    assert paths == ["/api/v1/org/credentials/a%20b%2Fc/models"]


@pytest.mark.parametrize("bad", ["", "  ", None, 3])
def test_client_list_models_refuses_a_bad_name(bad):
    with pytest.raises(TypeError, match="provider"):
        cmpnd.Client(api_key="ct_member", endpoint="http://127.0.0.1:9").list_models(bad)
