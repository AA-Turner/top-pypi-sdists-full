"""Tests for `cmpnd providers`: add, list, default, rotate and remove.

`add` asks for a provider type and the fields that type needs, and posts the body that
`cmpnd credentials create` posts. The key comes from the terminal or stdin and never
from argv, and no confirmation repeats it. `cmpnd credentials` keeps its own tests in
`test_provider_credentials.py`, which hold the older spelling unchanged.
"""

from __future__ import annotations

import argparse
import io

import pytest

from cmpnd import _provider_types
from cmpnd.cli import api_client
from cmpnd.cli.commands import providers

ROOT = "/api/v1/org/credentials"


def _args(*argv: str) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    providers.register(parser.add_subparsers())
    return parser.parse_args(["providers", *argv])


def _stdin(monkeypatch: pytest.MonkeyPatch, text: str = "sk-pipe") -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO(text))


def _never_prompt(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    prompted: list[str] = []

    def _read(prompt: str) -> str:
        prompted.append(prompt)
        return "sk-x"

    monkeypatch.setattr(providers.provider_credentials, "_read_secret", _read)
    return prompted


LABELED = [t.name for t in _provider_types.TYPES if not t.needs]


class TestAddEachType:
    def test_existing_name_needs_force_before_reading_the_key(self, mock_client, monkeypatch):
        mock_client.get.return_value = {"credentials": [{"name": "openai", "kind": "lm"}]}
        prompted = _never_prompt(monkeypatch)
        with pytest.raises(api_client.CliError, match="--force"):
            providers.handle_add(mock_client, _args("add", "openai"))
        assert prompted == []
        mock_client.post.assert_not_called()

    def test_default_suggests_the_nearest_provider(self, mock_client):
        mock_client.get.return_value = {"credentials": [{"name": "fireworks_ai"}]}
        with pytest.raises(api_client.CliError, match="Did you mean 'fireworks_ai'"):
            providers.handle_default(mock_client, _args("default", "fireworkz"))
        mock_client.put.assert_not_called()

    def test_force_replaces_an_existing_name(self, mock_client, monkeypatch):
        mock_client.get.return_value = {"credentials": [{"name": "openai", "kind": "lm"}]}
        _stdin(monkeypatch)
        providers.handle_add(mock_client, _args("add", "openai", "--force"))
        mock_client.post.assert_called_once()
        assert "create_only" not in mock_client.post.call_args.kwargs["json"]

    def test_unknown_type_is_refused_before_reading_the_key(self, mock_client, monkeypatch):
        prompted = _never_prompt(monkeypatch)
        with pytest.raises(api_client.CliError, match="--type"):
            providers.handle_add(mock_client, _args("add", "mine", "--type", "opena"))
        assert prompted == []
        mock_client.post.assert_not_called()

    @pytest.mark.parametrize("name", LABELED)
    def test_a_provider_named_for_its_type_needs_only_the_key(self, mock_client, monkeypatch, name):
        _stdin(monkeypatch)
        mock_client.post.return_value = {"name": name, "target": name, "api_base": "https://x.test/v1"}
        providers.handle_add(mock_client, _args("add", name))
        mock_client.post.assert_called_once_with(
            ROOT, json={"name": name, "preset": name, "create_only": True, "api_key": "sk-pipe"}
        )

    def test_a_type_under_another_name(self, mock_client, monkeypatch):
        _stdin(monkeypatch)
        providers.handle_add(mock_client, _args("add", "work-openai", "--type", "openai"))
        assert mock_client.post.call_args.kwargs["json"] == {
            "name": "work-openai",
            "preset": "openai",
            "create_only": True,
            "api_key": "sk-pipe",
        }

    def test_a_base_url_wins_over_the_type_endpoint(self, mock_client, monkeypatch):
        _stdin(monkeypatch)
        providers.handle_add(mock_client, _args("add", "openai", "--base-url", "https://proxy.example.com/v1"))
        body = mock_client.post.call_args.kwargs["json"]
        assert body["preset"] == "openai"
        assert body["api_base"] == "https://proxy.example.com/v1"

    def test_a_recognized_base_url_keeps_the_name_and_says_what_it_recognized(self, mock_client, monkeypatch, capsys):
        _stdin(monkeypatch)
        url = "https://gw.lunaroute.com/v1"
        mock_client.post.return_value = {"name": "openai", "api_base": url}
        summary = providers.handle_add(mock_client, _args("add", "openai", "--base-url", url))
        assert mock_client.post.call_args.kwargs["json"]["name"] == "openai"
        assert summary["added"] == "openai"
        err = capsys.readouterr().err
        assert "gw.lunaroute.com is LunaRoute's endpoint" in err
        assert "keeps the name openai" in err

    def test_a_base_url_at_the_types_own_host_says_nothing_more(self, mock_client, monkeypatch, capsys):
        _stdin(monkeypatch)
        url = "https://gw.lunaroute.com/v1"
        providers.handle_add(mock_client, _args("add", "luna", "--type", "lunaroute", "--base-url", url))
        assert "endpoint" not in capsys.readouterr().err

    @pytest.mark.parametrize(
        ("host", "label"),
        [("acme.openai.azure.com", "Azure OpenAI"), ("bedrock-runtime.us-east-1.amazonaws.com", "Amazon Bedrock")],
    )
    def test_a_cloud_endpoint_is_recognized_by_its_host_pattern(self, mock_client, monkeypatch, capsys, host, label):
        _stdin(monkeypatch)
        providers.handle_add(mock_client, _args("add", "openai", "--base-url", f"https://{host}/v1"))
        assert f"{host} is {label}'s endpoint. The provider keeps the name openai" in capsys.readouterr().err

    def test_an_azure_type_at_an_azure_host_says_nothing_more(self, mock_client, monkeypatch, capsys):
        _stdin(monkeypatch)
        url = "https://acme.openai.azure.com/openai/v1"
        providers.handle_add(mock_client, _args("add", "work-azure", "--type", "azure", "--base-url", url))
        assert "endpoint" not in capsys.readouterr().err

    def test_openai_compatible_sends_its_base_url_and_the_openai_list_and_no_preset(self, mock_client, monkeypatch):
        _stdin(monkeypatch)
        url = "https://inference.example.com/v1"
        providers.handle_add(mock_client, _args("add", "my-vllm", "--type", "openai-compatible", "--base-url", url))
        assert mock_client.post.call_args.kwargs["json"] == {
            "name": "my-vllm",
            "api_base": url,
            "model_list_protocol": "openai",
            "create_only": True,
            "api_key": "sk-pipe",
        }

    def test_the_confirmation_names_an_endpoint_whose_host_implies_its_protocols(self, mock_client, monkeypatch):
        """The platform answers no protocols when the host implies them, and the label still names the API."""
        _stdin(monkeypatch)
        url = "https://inference.example.com/v1"
        mock_client.post.return_value = {"name": "my-vllm", "target": "my-vllm", "api_base": url}
        result = providers.handle_add(
            mock_client, _args("add", "my-vllm", "--type", "openai-compatible", "--base-url", url)
        )
        assert result == {"added": "my-vllm", "provider": "OpenAI-compatible", "api_base": url}

    @pytest.mark.parametrize("alias", _provider_types.OPENAI_COMPATIBLE_ALIASES)
    def test_the_self_hosted_presets_are_openai_compatible(self, mock_client, monkeypatch, alias):
        _stdin(monkeypatch)
        providers.handle_add(mock_client, _args("add", alias, "--base-url", "http://localhost:11434/v1"))
        assert "preset" not in mock_client.post.call_args.kwargs["json"]

    @pytest.mark.parametrize("type_name", ["openai-compatible", "azure", "ollama"])
    def test_a_type_with_no_endpoint_needs_a_base_url_before_the_prompt(self, mock_client, monkeypatch, type_name):
        prompted = _never_prompt(monkeypatch)
        with pytest.raises(api_client.CliError) as excinfo:
            providers.handle_add(mock_client, _args("add", "mine", "--type", type_name))
        assert "--base-url" in str(excinfo.value)
        assert prompted == []
        mock_client.post.assert_not_called()

    def test_azure_sends_its_endpoint(self, mock_client, monkeypatch):
        _stdin(monkeypatch)
        url = "https://acme.openai.azure.com/openai/v1"
        providers.handle_add(mock_client, _args("add", "azure", "--base-url", url))
        assert mock_client.post.call_args.kwargs["json"] == {
            "name": "azure",
            "preset": "azure",
            "api_base": url,
            "create_only": True,
            "api_key": "sk-pipe",
        }

    def test_bedrock_builds_its_base_url_from_the_region(self, mock_client, monkeypatch):
        _stdin(monkeypatch)
        providers.handle_add(mock_client, _args("add", "bedrock-east", "--type", "bedrock", "--region", "us-east-1"))
        assert mock_client.post.call_args.kwargs["json"] == {
            "name": "bedrock-east",
            "preset": "bedrock",
            "api_base": "https://bedrock-runtime.us-east-1.amazonaws.com",
            "create_only": True,
            "api_key": "sk-pipe",
        }

    def test_bedrock_takes_a_base_url_instead_of_a_region(self, mock_client, monkeypatch):
        _stdin(monkeypatch)
        url = "https://bedrock-runtime.us-west-2.amazonaws.com/openai/v1"
        providers.handle_add(mock_client, _args("add", "bedrock", "--base-url", url))
        assert mock_client.post.call_args.kwargs["json"]["api_base"] == url

    @pytest.mark.parametrize(
        ("argv", "named"),
        [
            (("add", "bedrock"), "--region"),
            (("add", "bedrock", "--region", "Mars"), "AWS region"),
            (("add", "openai", "--region", "us-east-1"), "--region"),
            (("add", "bedrock", "--region", "us-east-1", "--base-url", "https://b.test"), "not both"),
            (("add", "my-endpoint"), "--type"),
        ],
    )
    def test_a_refusal_names_what_to_give_before_the_prompt(self, mock_client, monkeypatch, argv, named):
        prompted = _never_prompt(monkeypatch)
        with pytest.raises(api_client.CliError) as excinfo:
            providers.handle_add(mock_client, _args(*argv))
        assert named in str(excinfo.value)
        assert prompted == []
        mock_client.post.assert_not_called()

    def test_a_name_that_is_no_type_lists_the_types(self, mock_client, monkeypatch):
        _never_prompt(monkeypatch)
        with pytest.raises(api_client.CliError) as excinfo:
            providers.handle_add(mock_client, _args("add", "my-endpoint"))
        assert "openai-compatible" in str(excinfo.value)
        assert "bedrock" in str(excinfo.value)

    def test_a_type_this_cli_does_not_know_is_refused(self, mock_client, monkeypatch):
        prompted = _never_prompt(monkeypatch)
        with pytest.raises(api_client.CliError, match="unknown --type"):
            providers.handle_add(mock_client, _args("add", "newco", "--type", "newco"))
        assert prompted == []
        mock_client.post.assert_not_called()

    def test_the_hidden_protocol_flag_states_protocols(self, mock_client, monkeypatch):
        _stdin(monkeypatch)
        providers.handle_add(
            mock_client,
            _args(
                "add",
                "gateway",
                "--type",
                "openai-compatible",
                "--base-url",
                "https://gw.example.com/v1",
                "--protocol",
                "chat_completions",
                "--protocol",
                "system_one",
            ),
        )
        assert mock_client.post.call_args.kwargs["json"]["protocols"] == ["chat_completions", "system_one"]

    def test_the_confirmation_names_the_provider_and_not_the_key(self, mock_client, monkeypatch):
        _stdin(monkeypatch, "sk-nonecho")
        mock_client.post.return_value = {"name": "openai", "target": "openai", "api_base": "https://api.openai.com/v1"}
        result = providers.handle_add(mock_client, _args("add", "openai"))
        assert result == {"added": "openai", "provider": "OpenAI", "api_base": "https://api.openai.com/v1"}
        assert "sk-nonecho" not in repr(result)

    def test_an_owner_refusal_reaches_the_user(self, mock_client, monkeypatch):
        _stdin(monkeypatch)
        mock_client.post.side_effect = api_client.ApiError(
            "Request failed (403): only an organization owner may change its credentials", status_code=403
        )
        with pytest.raises(api_client.CliError) as excinfo:
            providers.handle_add(mock_client, _args("add", "openai"))
        assert "403" in str(excinfo.value)
        assert "sk-pipe" not in str(excinfo.value)


class TestTheKey:
    def test_there_is_no_flag_that_puts_the_key_in_argv(self):
        for flag in ("--api-key", "--key", "--secret"):
            with pytest.raises(SystemExit):
                _args("add", "openai", flag, "sk-x")

    def test_a_terminal_is_prompted_without_echo(self, mock_client, monkeypatch):
        asked: list[str] = []

        class _Tty(io.StringIO):
            def isatty(self) -> bool:
                return True

        monkeypatch.setattr("sys.stdin", _Tty(""))

        def _getpass(prompt: str = "") -> str:
            asked.append(prompt)
            return "sk-typed"

        monkeypatch.setattr(providers.provider_credentials.getpass, "getpass", _getpass)
        providers.handle_add(mock_client, _args("add", "openai"))
        assert asked
        assert mock_client.post.call_args.kwargs["json"]["api_key"] == "sk-typed"

    def test_an_empty_stdin_is_refused_before_the_request(self, mock_client, monkeypatch):
        _stdin(monkeypatch, "  \n")
        with pytest.raises(api_client.CliError) as excinfo:
            providers.handle_add(mock_client, _args("add", "openai"))
        assert "cmpnd providers add" in str(excinfo.value)
        mock_client.post.assert_not_called()


class TestHelp:
    def test_add_help_hides_the_protocol_flag(self, capsys):
        with pytest.raises(SystemExit):
            _args("add", "--help")
        out = capsys.readouterr().out
        assert "--protocol" not in out
        assert "--type" in out and "--base-url" in out and "--region" in out


LISTING = {
    "credentials": [
        {
            "name": "luna-exec",
            "kind": "lm",
            "target": "luna-exec",
            "protocols": ["chat_completions", "system_one"],
            "protocols_source": "stated",
            "api_base": "https://gw.lunaroute.com/v1",
            "created_at": "2026-10-24T09:00:00Z",
        },
        {
            "name": "my-vllm",
            "kind": "lm",
            "target": "my-vllm",
            "protocols": ["chat_completions"],
            "protocols_source": "derived",
            "api_base": "https://inference.example.com/v1",
            "created_at": "2026-11-01T09:00:00Z",
        },
        {"name": "exa-prod", "kind": "mcp", "target": "https://mcp.exa.ai|exa-prod", "api_base": ""},
    ],
    "default": "luna-exec",
}


class TestList:
    def test_prints_the_providers_as_json_by_default(self, mock_client):
        mock_client.get.return_value = LISTING
        result = providers.handle_list(mock_client, _args("list"))
        assert [p["name"] for p in result["providers"]] == ["luna-exec", "my-vllm"]
        assert result["default"] == "luna-exec"
        assert result["providers"][0] == LISTING["credentials"][0]

    def test_json_is_still_accepted(self, mock_client):
        mock_client.get.return_value = LISTING
        assert "providers" in providers.handle_list(mock_client, _args("list", "--json"))

    def test_text_shows_name_provider_base_url_added_and_the_default(self, mock_client, capsys):
        mock_client.get.return_value = LISTING
        assert providers.handle_list(mock_client, _args("list", "--text")) is None
        lines = capsys.readouterr().out.splitlines()
        assert lines[0].split() == ["NAME", "PROVIDER", "BASE", "URL", "ADDED", "DEFAULT"]
        assert lines[1].split() == ["luna-exec", "LunaRoute", "https://gw.lunaroute.com/v1", "2026-10-24", "yes"]
        assert lines[2].split() == ["my-vllm", "OpenAI-compatible", "https://inference.example.com/v1", "2026-11-01"]
        assert len(lines) == 3
        assert "chat_completions" not in "\n".join(lines)

    def test_text_says_when_there_is_no_default(self, mock_client, capsys):
        mock_client.get.return_value = {**LISTING, "default": None}
        providers.handle_list(mock_client, _args("list", "--text"))
        assert "cmpnd providers default NAME" in capsys.readouterr().out

    def test_text_says_how_to_add_the_first(self, mock_client, capsys):
        mock_client.get.return_value = {"credentials": [], "default": None}
        providers.handle_list(mock_client, _args("list", "--text"))
        assert "cmpnd providers add" in capsys.readouterr().out


class TestDefault:
    def test_sets_the_default(self, mock_client):
        mock_client.get.return_value = {"credentials": [{"name": "openai"}]}
        assert providers.handle_default(mock_client, _args("default", "openai")) == {"default": "openai"}
        mock_client.put.assert_called_once_with(f"{ROOT}/default", json={"name": "openai"})

    def test_clears_the_default(self, mock_client):
        assert providers.handle_default(mock_client, _args("default", "--clear")) == {"default": None}
        mock_client.delete.assert_called_once_with(f"{ROOT}/default")

    def test_shows_the_default(self, mock_client):
        mock_client.get.return_value = LISTING
        assert providers.handle_default(mock_client, _args("default")) == {"default": "luna-exec"}

    def test_clear_takes_no_name(self, mock_client):
        with pytest.raises(api_client.CliError):
            providers.handle_default(mock_client, _args("default", "openai", "--clear"))


class TestRotate:
    def test_sends_only_the_name_and_the_key(self, mock_client, monkeypatch):
        """Serve keeps the stored address and the stated protocols, so the body carries neither."""
        mock_client.get.return_value = LISTING
        _stdin(monkeypatch, "sk-new")
        result = providers.handle_rotate(mock_client, _args("rotate", "luna-exec"))
        mock_client.post.assert_called_once_with(ROOT, json={"kind": "lm", "name": "luna-exec", "api_key": "sk-new"})
        assert result["rotated"] == "luna-exec"
        assert "sk-new" not in repr(result)

    def test_reports_the_address_serve_kept(self, mock_client, monkeypatch):
        mock_client.get.return_value = LISTING
        mock_client.post.return_value = {"name": "my-vllm", "api_base": "https://inference.example.com/v1"}
        _stdin(monkeypatch, "sk-new")
        result = providers.handle_rotate(mock_client, _args("rotate", "my-vllm"))
        assert result["api_base"] == "https://inference.example.com/v1"

    def test_labels_the_provider_from_the_protocols_it_holds(self, mock_client, monkeypatch):
        """The answer names no protocols, so a System One endpoint is labeled from the listing."""
        system_one = {
            **LISTING["credentials"][1],
            "name": "jev-proxy",
            "target": "jev-proxy",
            "protocols": ["system_one"],
            "protocols_source": "stated",
        }
        mock_client.get.return_value = {"credentials": [system_one], "default": None}
        mock_client.post.return_value = {"name": "jev-proxy", "api_base": "https://inference.example.com/v1"}
        _stdin(monkeypatch, "sk-new")
        result = providers.handle_rotate(mock_client, _args("rotate", "jev-proxy"))
        assert result["provider"] == "System One endpoint"
        assert result["protocols"] == ["system_one"]
        assert mock_client.post.call_args.kwargs["json"] == {"kind": "lm", "name": "jev-proxy", "api_key": "sk-new"}

    def test_an_address_listed_without_its_path_is_never_sent_back(self, mock_client, monkeypatch):
        """A caller who reads only the scheme and host rotates the key without moving it."""
        mock_client.get.return_value = {
            "credentials": [{**LISTING["credentials"][1], "api_base": "https://inference.example.com"}],
            "default": None,
        }
        _stdin(monkeypatch, "sk-new")
        providers.handle_rotate(mock_client, _args("rotate", "my-vllm"))
        assert mock_client.post.call_args.kwargs["json"] == {"kind": "lm", "name": "my-vllm", "api_key": "sk-new"}

    def test_an_unknown_name_is_refused_before_the_prompt(self, mock_client, monkeypatch):
        mock_client.get.return_value = LISTING
        prompted = _never_prompt(monkeypatch)
        with pytest.raises(api_client.CliError) as excinfo:
            providers.handle_rotate(mock_client, _args("rotate", "exa-prod"))
        assert "luna-exec, my-vllm" in str(excinfo.value)
        assert prompted == []
        mock_client.post.assert_not_called()


class TestRemove:
    def test_off_a_terminal_it_needs_force(self, mock_client, monkeypatch):
        _stdin(monkeypatch, "")
        with pytest.raises(api_client.CliError) as excinfo:
            providers.handle_remove(mock_client, _args("remove", "openai"))
        assert "--force" in str(excinfo.value)
        assert "in progress" in str(excinfo.value)
        mock_client.delete.assert_not_called()

    def test_force_removes_the_provider(self, mock_client):
        result = providers.handle_remove(mock_client, _args("remove", "openai", "--force"))
        mock_client.delete.assert_called_once_with(ROOT, json={"kind": "lm", "name": "openai", "target": "openai"})
        assert result["removed"] == "openai"

    def test_a_person_at_a_terminal_confirms(self, mock_client, monkeypatch):
        class _Tty(io.StringIO):
            def isatty(self) -> bool:
                return True

        monkeypatch.setattr("sys.stdin", _Tty(""))
        monkeypatch.setattr("builtins.input", lambda prompt="": "no")
        with pytest.raises(api_client.CliError):
            providers.handle_remove(mock_client, _args("remove", "openai"))
        mock_client.delete.assert_not_called()
