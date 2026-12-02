"""A provider's model list protocol: what `create`, `providers add` and the Client send and say.

A model list protocol names the shape of a provider's model list, such as ``openai`` or
``anthropic``, or ``none`` for a provider whose list the platform does not read. Serve
resolves it when a credential is sealed and answers it with its source. The CLI states
it in one confirmation line, and `cmpnd credentials model-list-protocol` sets it later
without the key.
"""

from __future__ import annotations

import argparse
import io
import json
from unittest import mock

import httpx
import pytest

import cmpnd
from cmpnd import _http, _provider_types, _provider_writes
from cmpnd.cli import api_client
from cmpnd.cli.commands import provider_credentials, providers

ROOT = "/api/v1/org/credentials"
UNKNOWN_FIELD = api_client.ApiError(
    'Request failed (400): the request body names an unknown field "model_list_protocol"', status_code=400
)


@pytest.fixture
def client():
    return mock.create_autospec(api_client.ApiClient, instance=True)


def _providers(*argv: str) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    providers.register(parser.add_subparsers())
    return parser.parse_args(["providers", *argv])


def _credentials(*argv: str) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    provider_credentials.register(parser.add_subparsers())
    return parser.parse_args(["credentials", *argv])


def _stdin(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO("sk-pipe"))


class TestTheSealBody:
    def test_openai_compatible_states_the_openai_list(self):
        body = _provider_types.seal_body(
            "my-vllm",
            type_name="openai-compatible",
            base_url="http://localhost:8000/v1",
            spelling=_provider_types.CLI_SPELLING,
        )
        assert body["model_list_protocol"] == "openai"

    def test_a_stated_protocol_wins_over_the_type(self):
        body = _provider_types.seal_body(
            "my-gw",
            type_name="openai-compatible",
            base_url="https://gw.example.com/v1",
            model_list_protocol="none",
            spelling=_provider_types.CLI_SPELLING,
        )
        assert body["model_list_protocol"] == "none"

    def test_a_preset_type_leaves_the_protocol_to_its_preset(self):
        body = _provider_types.seal_body("openai", spelling=_provider_types.CLI_SPELLING)
        assert "model_list_protocol" not in body

    def test_an_unknown_protocol_names_the_set(self):
        with pytest.raises(_provider_types.ProviderTypeError) as excinfo:
            _provider_types.seal_body("openai", model_list_protocol="cohere", spelling=_provider_types.CLI_SPELLING)
        assert "--model-list-protocol" in str(excinfo.value)
        assert "anthropic" in str(excinfo.value)


class TestTheConfirmation:
    def test_names_the_protocols_and_the_model_list_protocol_with_its_source(self):
        line = _provider_types.confirmation(
            "Added provider openai",
            {
                "protocols": ["chat_completions"],
                "model_list_protocol": "openai",
                "model_list_protocol_source": "preset",
            },
            {},
        )
        assert (
            line
            == "Added provider openai with protocols chat_completions and model list protocol openai, from its preset."
        )

    def test_says_no_model_list_for_none(self):
        line = _provider_types.confirmation(
            "Added provider azure",
            {"model_list_protocol": "none", "model_list_protocol_source": "preset"},
            {},
        )
        assert line == "Added provider azure with the protocols its host implies and no model list."

    def test_a_guess_that_found_nothing_names_the_command_that_sets_one(self):
        line = _provider_types.confirmation(
            "Created credential mine",
            {"model_list_protocol": "none", "model_list_protocol_source": "none"},
            {"name": "mine"},
        )
        assert line is not None
        assert line.startswith("Created credential mine with the protocols its host implies and no model list.")
        assert "cmpnd credentials model-list-protocol mine --set openai" in line

    def test_says_the_platform_could_not_save_an_unsupported_protocol(self):
        line = _provider_types.confirmation(
            "Added provider anthropic",
            {"model_list_protocol": "", "model_list_protocol_source": "unsupported"},
            {"model_list_protocol": "anthropic"},
        )
        assert line == (
            "Added provider anthropic with the protocols its host implies. The platform cannot save "
            "a model list protocol yet, so it does not list this provider's models."
        )

    def test_an_older_server_gets_no_line(self):
        assert _provider_types.confirmation("Added provider openai", {"api_base": "x"}, {}) is None


class TestProvidersAdd:
    def test_prints_one_confirmation_line_and_returns_the_protocol(self, client, monkeypatch, capsys):
        _stdin(monkeypatch)
        client.post.return_value = {
            "name": "my-vllm",
            "api_base": "http://localhost:8000/v1",
            "model_list_protocol": "openai",
            "model_list_protocol_source": "stated",
        }
        result = providers.handle_add(
            client,
            _providers("add", "my-vllm", "--type", "openai-compatible", "--base-url", "http://localhost:8000/v1"),
        )
        assert client.post.call_args.kwargs["json"]["model_list_protocol"] == "openai"
        assert result["model_list_protocol"] == "openai"
        assert capsys.readouterr().err.splitlines() == [
            "Added provider my-vllm with the protocols its host implies and model list protocol openai."
        ]

    def test_the_flag_states_the_protocol(self, client, monkeypatch):
        _stdin(monkeypatch)
        providers.handle_add(client, _providers("add", "openai", "--model-list-protocol", "none"))
        assert client.post.call_args.kwargs["json"]["model_list_protocol"] == "none"

    def test_an_older_server_gets_the_implied_protocol_left_out(self, client, monkeypatch):
        _stdin(monkeypatch)
        client.get.return_value = {"credentials": []}
        client.post.side_effect = [UNKNOWN_FIELD, {"name": "my-vllm"}]
        providers.handle_add(
            client, _providers("add", "my-vllm", "--type", "openai-compatible", "--base-url", "http://h:8000/v1")
        )
        assert client.post.call_count == 2
        assert "model_list_protocol" not in client.post.call_args_list[1].kwargs["json"]

    def test_an_older_server_refusing_a_stated_protocol_says_so(self, client, monkeypatch):
        _stdin(monkeypatch)
        client.post.side_effect = UNKNOWN_FIELD
        with pytest.raises(api_client.CliError, match="model list protocol"):
            providers.handle_add(client, _providers("add", "openai", "--model-list-protocol", "openai"))
        assert client.post.call_count == 1


class TestCredentialsCreate:
    def test_the_flag_reaches_the_body_and_the_confirmation(self, client, monkeypatch, capsys):
        _stdin(monkeypatch)
        client.post.return_value = {
            "name": "gw",
            "api_base": "https://gw.example.com/v1",
            "protocols": ["chat_completions"],
            "model_list_protocol": "openai",
            "model_list_protocol_source": "stated",
        }
        result = provider_credentials.handle_create(
            client,
            _credentials(
                "create", "--name", "gw", "--api-base", "https://gw.example.com/v1", "--model-list-protocol", "openai"
            ),
        )
        assert client.post.call_args.kwargs["json"]["model_list_protocol"] == "openai"
        assert result["model_list_protocol"] == "openai"
        assert capsys.readouterr().err.splitlines() == [
            "Created credential gw with protocols chat_completions and model list protocol openai."
        ]

    def test_an_unknown_protocol_is_refused_by_the_parser(self):
        with pytest.raises(SystemExit):
            _credentials("create", "--name", "gw", "--model-list-protocol", "cohere")

    def test_the_flag_is_refused_on_an_mcp_credential(self, client):
        args = _credentials(
            "create",
            "--kind",
            "mcp",
            "--server",
            "https://s/mcp",
            "--placement",
            "bearer",
            "--model-list-protocol",
            "openai",
        )
        with pytest.raises(api_client.CliError, match="--model-list-protocol"):
            provider_credentials.handle_create(client, args)


class TestSetTheModelListProtocol:
    def test_set_puts_the_protocol_without_the_key(self, client):
        client.put.return_value = {"name": "my-vllm", "model_list_protocol": "openai"}
        result = provider_credentials.handle_model_list_protocol(
            client, _credentials("model-list-protocol", "my-vllm", "--set", "openai")
        )
        client.put.assert_called_once_with(
            f"{ROOT}/my-vllm/model-list-protocol", json={"model_list_protocol": "openai"}
        )
        assert result == {"name": "my-vllm", "model_list_protocol": "openai"}

    def test_no_flag_shows_the_protocol(self, client):
        client.get.return_value = {"credentials": [{"name": "gw", "kind": "lm", "model_list_protocol": ""}]}
        result = provider_credentials.handle_model_list_protocol(client, _credentials("model-list-protocol", "gw"))
        assert result == {"name": "gw", "model_list_protocol": ""}
        client.put.assert_not_called()

    def test_an_older_server_names_the_release(self, client):
        client.put.side_effect = api_client.ApiError("Request failed (404): 404 page not found", status_code=404)
        with pytest.raises(api_client.CliError, match="no route to set a credential's model list protocol"):
            provider_credentials.handle_model_list_protocol(
                client, _credentials("model-list-protocol", "gw", "--set", "openai")
            )


def _wire(monkeypatch: pytest.MonkeyPatch, answer) -> list[httpx.Request]:
    """Every request the SDK sends goes over a real ``httpx.Client`` to ``answer``."""
    sent: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        sent.append(request)
        return answer(request)

    real = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle)))
    return sent


def _credentials_answer(request: httpx.Request) -> httpx.Response:
    if request.method == "GET":
        return httpx.Response(200, json={"credentials": [{"name": "gw", "kind": "lm"}]})
    if request.method == "PUT":
        return httpx.Response(200, json={"name": "gw", "model_list_protocol": "openai"})
    return httpx.Response(200, json={"name": "gw", "model_list_protocol": "none"})


def _sent_json(request: httpx.Request) -> dict:
    return json.loads(request.content)


class TestTheClient:
    def test_add_provider_sends_a_stated_protocol(self, monkeypatch):
        sent = _wire(monkeypatch, _credentials_answer)
        cmpnd.Client(api_key="k", endpoint="http://x").add_provider(
            "gw",
            type="openai-compatible",
            base_url="https://gw.example.com/v1",
            api_key="sk",
            model_list_protocol="none",
            force=True,
        )
        posts = [r for r in sent if r.method == "POST"]
        assert len(posts) == 1
        assert _sent_json(posts[0])["model_list_protocol"] == "none"

    def test_set_provider_model_list_protocol_puts_it(self, monkeypatch):
        sent = _wire(monkeypatch, _credentials_answer)
        cmpnd.Client(api_key="k", endpoint="http://x").set_provider_model_list_protocol("gw", "openai")
        puts = [r for r in sent if r.method == "PUT"]
        assert len(puts) == 1
        assert puts[0].url.path == f"{ROOT}/gw/model-list-protocol"
        assert _sent_json(puts[0]) == {"model_list_protocol": "openai"}

    def test_an_unknown_protocol_is_refused_before_any_request(self, monkeypatch):
        sent = _wire(monkeypatch, _credentials_answer)
        with pytest.raises(ValueError, match="model list protocol"):
            cmpnd.Client(api_key="k", endpoint="http://x").set_provider_model_list_protocol("gw", "cohere")
        assert [r for r in sent if r.method == "PUT"] == []

    def test_the_seal_post_resends_without_an_implied_protocol_for_an_older_server(self, monkeypatch):
        def older_server(request: httpx.Request) -> httpx.Response:
            if "model_list_protocol" in _sent_json(request):
                return httpx.Response(
                    400, json={"error": 'the request body names an unknown field "model_list_protocol"'}
                )
            return httpx.Response(200, json={"name": "gw"})

        sent = _wire(monkeypatch, older_server)
        _provider_writes.post_seal(
            _http.ApiClient("k", "http://x"), {"name": "gw", "model_list_protocol": "openai"}, implied=True
        )
        assert [_sent_json(r) for r in sent] == [{"name": "gw", "model_list_protocol": "openai"}, {"name": "gw"}]


def test_models_text_names_the_set_command_when_the_answer_has_no_message(client, capsys):
    client.get.return_value = {"credential": "gw", "outcome": "not_listed", "model_list_protocol": "", "models": []}
    providers.handle_models(client, _providers("models", "gw", "--text"))
    assert "cmpnd credentials model-list-protocol gw --set openai" in capsys.readouterr().out


def test_models_text_words_the_set_command_through_the_hint_helper(client, capsys, monkeypatch):
    from cmpnd.cli.commands import top

    assert top.hint_credentials("model-list-protocol", "gw", "--set", "openai") == (
        "cmpnd credentials model-list-protocol gw --set openai"
    )
    monkeypatch.setattr(top, "hint_credentials", lambda *args: "HINT " + " ".join(args))
    client.get.return_value = {"credential": "gw", "outcome": "not_listed", "model_list_protocol": "", "models": []}
    providers.handle_models(client, _providers("models", "gw", "--text"))
    assert "`HINT model-list-protocol gw --set openai`" in capsys.readouterr().out
