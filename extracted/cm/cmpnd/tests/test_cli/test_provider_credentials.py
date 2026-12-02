"""Tests for cmpnd.cli.commands.provider_credentials (`cmpnd credentials`).

The point of the command is that somebody watching a deploy report a missing credential
can fix it where they are, so these are mostly tests about the secret never reaching a
place it can be read back out of: not argv, not the echoed terminal, not the
confirmation the command prints.

The group covers two kinds of credential — a model provider (`--kind lm`, the default)
and an MCP tool server (`--kind mcp`) — and the tests that matter most are the ones
pinning that the second did not disturb the first. The CLI ships to users whose scripts
we cannot see.
"""

from __future__ import annotations

import io
import json
from argparse import ArgumentParser, Namespace

import httpx
import pytest

from cmpnd.cli import api_client
from cmpnd.cli.commands import provider_credentials


class TestAdd:
    def test_posts_the_target_and_the_key_read_from_stdin(self, mock_client, monkeypatch):
        monkeypatch.setattr("sys.stdin", io.StringIO("sk-from-a-pipe\n"))
        result = provider_credentials.handle_create(mock_client, Namespace(target="openai", api_base=""))
        mock_client.post.assert_called_once_with(
            "/api/v1/org/credentials",
            json={"target": "openai", "api_key": "sk-from-a-pipe"},
        )
        assert result["sealed"] == "openai"

    def test_an_omitted_destination_is_absent_rather_than_empty(self, mock_client, monkeypatch):
        """An empty api_base is not a default — it is a malformed URL the server refuses.

        The platform fills in the provider's own endpoint for a field that is ABSENT, so
        sending `"api_base": ""` would turn "I don't know the URL" into a refusal.
        """
        monkeypatch.setattr("sys.stdin", io.StringIO("sk-x"))
        provider_credentials.handle_create(mock_client, Namespace(target="anthropic", api_base=""))
        body = mock_client.post.call_args.kwargs["json"]
        assert "api_base" not in body

    def test_a_supplied_destination_is_forwarded(self, mock_client, monkeypatch):
        monkeypatch.setattr("sys.stdin", io.StringIO("sk-y"))
        provider_credentials.handle_create(
            mock_client,
            Namespace(target="openai", api_base="https://openrouter.ai/api/v1"),
        )
        body = mock_client.post.call_args.kwargs["json"]
        assert body["api_base"] == "https://openrouter.ai/api/v1"

    def test_a_terminal_is_prompted_without_echo(self, mock_client, monkeypatch):
        """A key typed at a terminal goes through getpass, so it is not echoed.

        Asserted because the alternative — `input()` — leaves the key on the screen and,
        in some shells, in the scrollback of a shared session.
        """
        asked: list[str] = []

        class _Tty(io.StringIO):
            def isatty(self) -> bool:
                return True

        monkeypatch.setattr("sys.stdin", _Tty(""))

        def _getpass(prompt: str = "") -> str:
            asked.append(prompt)
            return "sk-typed"

        monkeypatch.setattr(provider_credentials.getpass, "getpass", _getpass)
        provider_credentials.handle_create(mock_client, Namespace(target="openai", api_base=""))
        assert asked, "a terminal was not prompted"
        body = mock_client.post.call_args.kwargs["json"]
        assert body["api_key"] == "sk-typed"

    def test_an_empty_stdin_is_refused_before_the_request(self, mock_client, monkeypatch):
        monkeypatch.setattr("sys.stdin", io.StringIO("   \n"))
        with pytest.raises(api_client.CliError):
            provider_credentials.handle_create(mock_client, Namespace(target="openai", api_base=""))
        mock_client.post.assert_not_called()

    def test_the_confirmation_carries_no_key(self, mock_client, monkeypatch):
        # Short on purpose: the sdist that publishes these tests is audited for
        # secret-shaped strings, and a long `sk-` fixture reads as one.
        monkeypatch.setattr("sys.stdin", io.StringIO("sk-nonecho"))
        result = provider_credentials.handle_create(mock_client, Namespace(target="openai", api_base=""))
        assert "sk-nonecho" not in repr(result)


def _list_args(*argv: str) -> Namespace:
    parser = ArgumentParser()
    provider_credentials.register(parser.add_subparsers())
    return parser.parse_args(["credentials", "list", *argv])


class TestList:
    def test_prints_the_projection_by_default(self, mock_client, capsys):
        mock_client.get.return_value = {"credentials": [], "default": None}
        result = provider_credentials.handle_list(mock_client, _list_args())
        mock_client.get.assert_called_once_with("/api/v1/org/credentials")
        assert result == {"credentials": [], "default": None}
        assert capsys.readouterr().out == ""

    def test_json_is_still_accepted(self, mock_client):
        mock_client.get.return_value = {"credentials": [], "default": None}
        assert provider_credentials.handle_list(mock_client, _list_args("--json")) == {
            "credentials": [],
            "default": None,
        }

    def test_renders_protocols_their_source_and_the_default(self, mock_client, capsys):
        mock_client.get.return_value = {
            "credentials": [
                {
                    "name": "luna-exec",
                    "kind": "lm",
                    "target": "luna-exec",
                    "protocols": ["chat_completions", "system_one"],
                    "protocols_source": "stated",
                    "api_base": "https://gw.lunaroute.com",
                },
                {
                    "name": "openai",
                    "kind": "lm",
                    "target": "openai",
                    "protocols": ["chat_completions"],
                    "protocols_source": "derived",
                    "api_base": "https://api.openai.com",
                },
            ],
            "default": "luna-exec",
        }
        assert provider_credentials.handle_list(mock_client, _list_args("--text")) is None
        out = capsys.readouterr().out
        lines = out.splitlines()
        assert lines[0].startswith("*luna-exec") and "chat_completions, system_one" in lines[0]
        assert "https://gw.lunaroute.com" in lines[0]
        assert lines[1].startswith(" openai") and "chat_completions (implied by the host)" in lines[1]
        assert "luna-exec is the default" in out

    def test_says_when_there_is_no_default(self, mock_client, capsys):
        mock_client.get.return_value = {
            "credentials": [{"name": "openai", "kind": "lm", "target": "openai", "api_base": "https://api.openai.com"}],
            "default": None,
        }
        provider_credentials.handle_list(mock_client, _list_args("--text"))
        assert "cmpnd credentials default NAME" in capsys.readouterr().out

    def test_an_older_server_renders_without_protocols_or_a_default(self, mock_client, capsys):
        """An older server lists `target` and `sealed_at`, and no name, protocols or default."""
        mock_client.get.return_value = {
            "credentials": [{"kind": "lm", "target": "openai", "api_base": "https://api.openai.com/v1"}]
        }
        provider_credentials.handle_list(mock_client, _list_args("--text"))
        out = capsys.readouterr().out
        assert "openai" in out and "default" not in out


class TestParser:
    def test_there_is_no_flag_that_puts_the_key_in_argv(self):
        """No `--api-key`, and this is the test that keeps it that way.

        A flag is the obvious thing for the next person to add, and it would put the
        secret into shell history, `ps` output, and CI logs — none of which the person
        typing it can clean up afterwards.
        """
        parser = ArgumentParser()
        provider_credentials.register(parser.add_subparsers())
        with pytest.raises(SystemExit):
            parser.parse_args(["credentials", "add", "--target", "openai", "--api-key", "sk-x"])

    def test_no_flag_puts_an_mcp_secret_in_argv_either(self):
        parser = ArgumentParser()
        provider_credentials.register(parser.add_subparsers())
        for flag in ("--api-key", "--client-secret", "--secret", "--token", "--query-param-value"):
            with pytest.raises(SystemExit):
                parser.parse_args(["credentials", "create", "--kind", "mcp", "--server", "https://s/mcp", flag, "x"])

    def test_a_target_is_required_and_the_refusal_names_the_flag(self, mock_client):
        """`--target` is checked in the handler, not by argparse, because argparse cannot
        express "required for this value of --kind" and `--kind mcp` has no target."""
        parser = ArgumentParser()
        provider_credentials.register(parser.add_subparsers())
        args = parser.parse_args(["credentials", "create"])
        with pytest.raises(api_client.CliError) as excinfo:
            provider_credentials.handle_create(mock_client, args)
        assert "--target" in str(excinfo.value)
        mock_client.post.assert_not_called()

    def test_the_default_kind_is_lm(self):
        parser = ArgumentParser()
        provider_credentials.register(parser.add_subparsers())
        assert parser.parse_args(["credentials", "create", "--target", "openai"]).kind == "lm"


class TestTheMcpKindDidNotDisturbTheLmOne:
    """A released client's invocation must post exactly the body it always posted."""

    def test_an_absent_kind_posts_todays_exact_lm_body(self, mock_client, monkeypatch):
        parser = ArgumentParser()
        provider_credentials.register(parser.add_subparsers())
        args = parser.parse_args(["credentials", "create", "--target", "openai"])
        monkeypatch.setattr("sys.stdin", io.StringIO("sk-from-a-pipe"))
        provider_credentials.handle_create(mock_client, args)
        mock_client.post.assert_called_once_with(
            "/api/v1/org/credentials",
            json={"target": "openai", "api_key": "sk-from-a-pipe"},
        )

    def test_an_explicit_lm_kind_posts_the_same_body_with_no_kind_field(self, mock_client, monkeypatch):
        """`kind` is absent rather than `"lm"`, because absent is what the platform reads
        as lm and what every client older than this flag will keep sending."""
        parser = ArgumentParser()
        provider_credentials.register(parser.add_subparsers())
        args = parser.parse_args(["credentials", "create", "--kind", "lm", "--target", "openai"])
        monkeypatch.setattr("sys.stdin", io.StringIO("sk-x"))
        provider_credentials.handle_create(mock_client, args)
        assert mock_client.post.call_args.kwargs["json"] == {"target": "openai", "api_key": "sk-x"}


class TestCreateAnMcpCredential:
    def _args(self, *argv: str) -> Namespace:
        parser = ArgumentParser()
        provider_credentials.register(parser.add_subparsers())
        return parser.parse_args(["credentials", "create", "--kind", "mcp", *argv])

    def test_a_query_parameter_key_posts_the_parameter_name_and_the_secret(self, mock_client, monkeypatch):
        monkeypatch.setattr("sys.stdin", io.StringIO("notarealkey"))
        args = self._args(
            "--server",
            "https://mcp.exa.ai/mcp",
            "--name",
            "exa-prod",
            "--placement",
            "query_param",
            "--query-param-name",
            "exaApiKey",
        )
        result = provider_credentials.handle_create(mock_client, args)
        assert mock_client.post.call_args.kwargs["json"] == {
            "kind": "mcp",
            "server": "https://mcp.exa.ai/mcp",
            "name": "exa-prod",
            "placement": "query_param",
            "query_param_name": "exaApiKey",
            "api_key": "notarealkey",
        }
        assert "notarealkey" not in repr(result)

    def test_a_bearer_key_needs_nothing_but_the_placement(self, mock_client, monkeypatch):
        monkeypatch.setattr("sys.stdin", io.StringIO("notarealkey"))
        args = self._args("--server", "https://s/mcp", "--name", "n", "--placement", "bearer")
        provider_credentials.handle_create(mock_client, args)
        assert mock_client.post.call_args.kwargs["json"] == {
            "kind": "mcp",
            "server": "https://s/mcp",
            "name": "n",
            "placement": "bearer",
            "api_key": "notarealkey",
        }

    def test_oauth_posts_its_non_secret_fields_and_the_client_secret(self, mock_client, monkeypatch):
        monkeypatch.setattr("sys.stdin", io.StringIO("notarealkey"))
        args = self._args(
            "--server",
            "https://s/mcp",
            "--name",
            "n",
            "--placement",
            "oauth_client_credentials",
            "--oauth-token-url",
            "https://auth/token",
            "--oauth-client-id",
            "cid",
            "--oauth-scope",
            "tools",
        )
        provider_credentials.handle_create(mock_client, args)
        body = mock_client.post.call_args.kwargs["json"]
        assert body["oauth_token_url"] == "https://auth/token"
        assert body["oauth_client_id"] == "cid"
        assert body["oauth_scope"] == "tools"
        assert body["api_key"] == "notarealkey"

    def test_a_name_is_optional_because_one_credential_needs_no_name(self, mock_client, monkeypatch):
        monkeypatch.setattr("sys.stdin", io.StringIO("notarealkey"))
        args = self._args("--server", "https://s/mcp", "--placement", "bearer")
        provider_credentials.handle_create(mock_client, args)
        assert "name" not in mock_client.post.call_args.kwargs["json"]

    def test_a_missing_placement_is_refused_before_the_prompt(self, mock_client, monkeypatch):
        """Everything decidable from the flags is decided before anyone types a secret."""
        prompted: list[str] = []
        monkeypatch.setattr(provider_credentials.getpass, "getpass", lambda p="": prompted.append(p) or "x")
        args = self._args("--server", "https://s/mcp", "--name", "n")
        with pytest.raises(api_client.CliError) as excinfo:
            provider_credentials.handle_create(mock_client, args)
        assert "--placement" in str(excinfo.value)
        assert prompted == []
        mock_client.post.assert_not_called()

    def test_a_placement_missing_its_own_field_is_refused(self, mock_client):
        args = self._args("--server", "https://s/mcp", "--name", "n", "--placement", "query_param")
        with pytest.raises(api_client.CliError) as excinfo:
            provider_credentials.handle_create(mock_client, args)
        assert "--query-param-name" in str(excinfo.value)

    def test_a_field_belonging_to_another_placement_is_refused_not_dropped(self, mock_client):
        args = self._args(
            "--server", "https://s/mcp", "--name", "n", "--placement", "bearer", "--query-param-name", "k"
        )
        with pytest.raises(api_client.CliError) as excinfo:
            provider_credentials.handle_create(mock_client, args)
        assert "--query-param-name" in str(excinfo.value)

    def test_a_flag_from_the_other_kind_is_refused(self, mock_client):
        args = self._args("--server", "https://s/mcp", "--placement", "bearer", "--target", "openai")
        with pytest.raises(api_client.CliError) as excinfo:
            provider_credentials.handle_create(mock_client, args)
        assert "--target" in str(excinfo.value)
        mock_client.post.assert_not_called()


class TestDelete:
    """The revoke lever. It bites at the NEXT CALL, mid-run, so it asks first."""

    def _args(self, *argv: str) -> Namespace:
        parser = ArgumentParser()
        provider_credentials.register(parser.add_subparsers())
        return parser.parse_args(["credentials", "delete", *argv])

    def test_a_provider_credential_deletes_by_kind_and_target(self, mock_client):
        result = provider_credentials.handle_delete(mock_client, self._args("--target", "openai", "--force"))
        mock_client.delete.assert_called_once_with("/api/v1/org/credentials", json={"kind": "lm", "target": "openai"})
        assert "openai" in result["deleted"]

    def test_an_mcp_credential_deletes_by_server_and_name(self, mock_client):
        args = self._args("--kind", "mcp", "--server", "https://s/mcp", "--name", "exa-prod", "--force")
        provider_credentials.handle_delete(mock_client, args)
        mock_client.delete.assert_called_once_with(
            "/api/v1/org/credentials",
            json={"kind": "mcp", "server": "https://s/mcp", "name": "exa-prod"},
        )

    def test_an_mcp_delete_without_a_name_is_refused(self, mock_client):
        """A server can hold more than one credential, and deleting the wrong one stops
        calls immediately — so this is the one place a name is not optional."""
        args = self._args("--kind", "mcp", "--server", "https://s/mcp", "--force")
        with pytest.raises(api_client.CliError) as excinfo:
            provider_credentials.handle_delete(mock_client, args)
        assert "--name" in str(excinfo.value)
        mock_client.delete.assert_not_called()

    def test_without_force_and_without_a_terminal_it_refuses_and_says_what_breaks(self, mock_client, monkeypatch):
        monkeypatch.setattr("sys.stdin", io.StringIO(""))
        with pytest.raises(api_client.CliError) as excinfo:
            provider_credentials.handle_delete(mock_client, self._args("--target", "openai"))
        message = str(excinfo.value)
        assert "--force" in message
        assert "IMMEDIATELY" in message, "the confirmation must say WHICH of the two levers this is"
        assert "next dispatch" in message, "and name the other one, so they are told apart"
        mock_client.delete.assert_not_called()

    def test_a_terminal_that_does_not_type_yes_cancels(self, mock_client, monkeypatch):
        class _Tty(io.StringIO):
            def isatty(self) -> bool:
                return True

        monkeypatch.setattr("sys.stdin", _Tty(""))
        monkeypatch.setattr("builtins.input", lambda *_: "no")
        with pytest.raises(api_client.CliError):
            provider_credentials.handle_delete(mock_client, self._args("--target", "openai"))
        mock_client.delete.assert_not_called()

    def test_the_confirmation_says_what_it_did(self, mock_client):
        result = provider_credentials.handle_delete(mock_client, self._args("--target", "openai", "--force"))
        assert "already in flight" in result["effect"]


def _parse(*argv: str) -> Namespace:
    parser = ArgumentParser()
    provider_credentials.register(parser.add_subparsers())
    return parser.parse_args(["credentials", *argv])


class TestCreateANamedCredential:
    def test_name_preset_protocols_and_address_reach_the_body(self, mock_client, monkeypatch):
        monkeypatch.setattr("sys.stdin", io.StringIO("sk-x"))
        mock_client.post.return_value = {
            "name": "luna-exec",
            "target": "luna-exec",
            "api_base": "https://gw.lunaroute.com/v1",
            "protocols": ["chat_completions", "system_one"],
        }
        args = _parse(
            "create",
            "--name",
            "luna-exec",
            "--preset",
            "lunaroute",
            "--protocol",
            "chat_completions",
            "--protocol",
            "system_one",
        )
        result = provider_credentials.handle_create(mock_client, args)
        mock_client.post.assert_called_once_with(
            "/api/v1/org/credentials",
            json={
                "name": "luna-exec",
                "preset": "lunaroute",
                "protocols": ["chat_completions", "system_one"],
                "api_key": "sk-x",
            },
        )
        assert result == {
            "sealed": "luna-exec",
            "api_base": "https://gw.lunaroute.com/v1",
            "protocols": ["chat_completions", "system_one"],
        }

    def test_a_protocol_outside_the_closed_set_is_refused_by_the_parser(self):
        with pytest.raises(SystemExit):
            _parse("create", "--name", "luna", "--protocol", "messages")

    def test_two_names_that_disagree_are_refused_before_the_prompt(self, mock_client, monkeypatch):
        prompted: list[str] = []
        monkeypatch.setattr(provider_credentials.getpass, "getpass", lambda p="": prompted.append(p) or "x")
        with pytest.raises(api_client.CliError) as excinfo:
            provider_credentials.handle_create(mock_client, _parse("create", "--name", "a", "--target", "b"))
        assert "--name" in str(excinfo.value)
        assert prompted == []
        mock_client.post.assert_not_called()

    def test_lm_only_flags_are_refused_on_an_mcp_credential(self, mock_client):
        args = _parse(
            "create", "--kind", "mcp", "--server", "https://s/mcp", "--placement", "bearer", "--preset", "openai"
        )
        with pytest.raises(api_client.CliError) as excinfo:
            provider_credentials.handle_create(mock_client, args)
        assert "--preset" in str(excinfo.value)

    def test_help_carries_the_api_base_notice(self, capsys):
        with pytest.raises(SystemExit):
            _parse("create", "--help")
        out = " ".join(capsys.readouterr().out.split())
        assert "Every member of your organization sees the scheme and host" in out
        assert "the key belongs in the key prompt" in out
        assert "moves every deployment and run that recorded the name" in out

    def test_an_older_server_refusing_a_name_names_the_release_that_accepts_it(self, mock_client, monkeypatch):
        """A server that predates names refuses the unknown field; the CLI says which serve
        release accepts it, because upgrading is the fix."""
        monkeypatch.setattr("sys.stdin", io.StringIO("sk-x"))
        mock_client.post.side_effect = api_client.ApiError(
            'Request failed (400): the request body names an unknown field "preset" — the fields are kind, '
            "target, api_base, server, name, placement, query_param_name, oauth_token_url, oauth_client_id, "
            "oauth_scope and api_key",
            status_code=400,
        )
        with pytest.raises(api_client.CliError) as excinfo:
            provider_credentials.handle_create(mock_client, _parse("create", "--name", "luna", "--preset", "lunaroute"))
        message = str(excinfo.value)
        assert "`preset`" in message and "accepts credential names and protocols" in message and "--target" in message

    def test_any_other_refusal_reaches_the_caller_unchanged(self, mock_client, monkeypatch):
        monkeypatch.setattr("sys.stdin", io.StringIO("sk-x"))
        refusal = api_client.ApiError("Request failed (400): The bedrock preset names its AWS region", status_code=400)
        mock_client.post.side_effect = refusal
        with pytest.raises(api_client.CliError) as excinfo:
            provider_credentials.handle_create(mock_client, _parse("create", "--name", "aws", "--preset", "bedrock"))
        assert excinfo.value is refusal


class TestProtocols:
    _LISTING = {
        "credentials": [
            {
                "name": "openai",
                "kind": "lm",
                "target": "openai",
                "protocols": ["chat_completions"],
                "protocols_source": "derived",
            },
            {"name": "exa-prod", "kind": "mcp", "target": "https://s/mcp|exa-prod"},
        ],
        "default": None,
    }

    def test_no_flag_shows_the_protocols_and_their_source(self, mock_client):
        mock_client.get.return_value = self._LISTING
        result = provider_credentials.handle_protocols(mock_client, _parse("protocols", "openai"))
        assert result == {"name": "openai", "protocols": ["chat_completions"], "protocols_source": "derived"}
        mock_client.put.assert_not_called()

    def test_an_unknown_name_lists_the_org_s_model_credentials(self, mock_client):
        mock_client.get.return_value = self._LISTING
        with pytest.raises(api_client.CliError) as excinfo:
            provider_credentials.handle_protocols(mock_client, _parse("protocols", "exa-prod"))
        assert "openai" in str(excinfo.value)

    def test_add_and_remove_send_the_change_for_the_server_to_apply(self, mock_client):
        """The server starts from the current protocols, stated or derived, so the CLI
        sends only the change."""
        provider_credentials.handle_protocols(
            mock_client, _parse("protocols", "openai", "--add", "system_one", "--remove", "chat_completions")
        )
        mock_client.put.assert_called_once_with(
            "/api/v1/org/credentials/openai/protocols",
            json={"add": ["system_one"], "remove": ["chat_completions"]},
        )

    def test_add_responses_sends_it(self, mock_client):
        """A gateway reached through `openai/` on DSPy 3.5 needs the Responses protocol."""
        provider_credentials.handle_protocols(mock_client, _parse("protocols", "luna", "--add", "responses"))
        mock_client.put.assert_called_once_with("/api/v1/org/credentials/luna/protocols", json={"add": ["responses"]})

    def test_set_sends_the_whole_set(self, mock_client):
        provider_credentials.handle_protocols(
            mock_client, _parse("protocols", "luna", "--set", "chat_completions", "system_one")
        )
        mock_client.put.assert_called_once_with(
            "/api/v1/org/credentials/luna/protocols", json={"set": ["chat_completions", "system_one"]}
        )

    def test_set_with_add_is_refused(self, mock_client):
        with pytest.raises(api_client.CliError):
            provider_credentials.handle_protocols(
                mock_client, _parse("protocols", "luna", "--set", "system_one", "--add", "converse")
            )
        mock_client.put.assert_not_called()

    def test_an_older_server_without_the_route_names_the_release(self, mock_client):
        mock_client.put.side_effect = api_client.ApiError("404 page not found", status_code=404)
        with pytest.raises(api_client.CliError) as excinfo:
            provider_credentials.handle_protocols(mock_client, _parse("protocols", "openai", "--add", "system_one"))
        assert "accepts credential names and protocols" in str(excinfo.value)

    def test_a_missing_name_on_a_current_server_keeps_its_own_words(self, mock_client):
        refusal = api_client.ApiError("the organization holds no credential named gone", status_code=404)
        mock_client.put.side_effect = refusal
        with pytest.raises(api_client.CliError) as excinfo:
            provider_credentials.handle_protocols(mock_client, _parse("protocols", "gone", "--add", "system_one"))
        assert excinfo.value is refusal


class TestDefault:
    def test_a_name_sets_the_default(self, mock_client):
        provider_credentials.handle_default(mock_client, _parse("default", "luna-exec"))
        mock_client.put.assert_called_once_with("/api/v1/org/credentials/default", json={"name": "luna-exec"})

    def test_clear_removes_it(self, mock_client):
        provider_credentials.handle_default(mock_client, _parse("default", "--clear"))
        mock_client.delete.assert_called_once_with("/api/v1/org/credentials/default")

    def test_no_name_shows_it(self, mock_client):
        mock_client.get.return_value = {"credentials": [], "default": "openai"}
        assert provider_credentials.handle_default(mock_client, _parse("default")) == {"default": "openai"}

    def test_an_older_server_names_the_release(self, mock_client):
        mock_client.get.return_value = {"credentials": []}
        with pytest.raises(api_client.CliError) as excinfo:
            provider_credentials.handle_default(mock_client, _parse("default"))
        assert "accepts credential names and protocols" in str(excinfo.value)


class TestDeleteByName:
    def test_a_name_deletes_and_also_names_the_target_an_older_server_reads(self, mock_client):
        provider_credentials.handle_delete(mock_client, _parse("delete", "--name", "luna-exec", "--force"))
        mock_client.delete.assert_called_once_with(
            "/api/v1/org/credentials", json={"kind": "lm", "name": "luna-exec", "target": "luna-exec"}
        )

    def test_a_target_still_posts_today_s_exact_body(self, mock_client):
        provider_credentials.handle_delete(mock_client, _parse("delete", "--target", "openai", "--force"))
        mock_client.delete.assert_called_once_with("/api/v1/org/credentials", json={"kind": "lm", "target": "openai"})


class TestTheRequestsOnTheWire:
    """Each request the named-credential commands send, through a real ``httpx.Client``.

    The tests above check what a command hands its client. These check what reaches serve:
    the method, the path, the key header and the encoded body. ``httpx.Client.delete`` has
    no ``json`` parameter, so a body on a DELETE is the kind of thing only the wire shows.
    """

    @pytest.fixture
    def wire(self, monkeypatch):
        sent: list[httpx.Request] = []
        answers = {
            ("POST", "/api/v1/org/credentials"): {"name": "luna-exec", "api_base": "https://gw.lunaroute.com/v1"},
            ("PUT", "/api/v1/org/credentials/luna-exec/protocols"): {
                "name": "luna-exec",
                "protocols": ["chat_completions", "system_one"],
            },
            ("PUT", "/api/v1/org/credentials/default"): {"default": "luna-exec"},
            ("DELETE", "/api/v1/org/credentials/default"): {"default": None},
            ("DELETE", "/api/v1/org/credentials"): {"revoked": 1},
        }

        def handle(request: httpx.Request) -> httpx.Response:
            sent.append(request)
            return httpx.Response(200, json=answers[(request.method, request.url.path)])

        real = httpx.Client
        monkeypatch.setattr("httpx.Client", lambda **kwargs: real(**kwargs, transport=httpx.MockTransport(handle)))
        return sent

    @staticmethod
    def _client() -> api_client.ApiClient:
        return api_client.ApiClient("ct_wire_key", "http://serve.test")

    @staticmethod
    def _one(sent: list[httpx.Request]) -> tuple[str, str, str | None, object]:
        [request] = sent
        body = json.loads(request.content) if request.content else None
        return request.method, request.url.path, request.headers.get("X-API-Key"), body

    def test_create_posts_the_name_preset_protocols_and_key(self, wire, monkeypatch):
        monkeypatch.setattr("sys.stdin", io.StringIO("sk-x"))
        args = _parse("create", "--name", "luna-exec", "--preset", "lunaroute", "--protocol", "system_one")
        provider_credentials.handle_create(self._client(), args)
        assert self._one(wire) == (
            "POST",
            "/api/v1/org/credentials",
            "ct_wire_key",
            {"name": "luna-exec", "preset": "lunaroute", "protocols": ["system_one"], "api_key": "sk-x"},
        )

    def test_protocols_add_and_remove_put_the_change(self, wire):
        args = _parse("protocols", "luna-exec", "--add", "system_one", "--remove", "converse")
        provider_credentials.handle_protocols(self._client(), args)
        assert self._one(wire) == (
            "PUT",
            "/api/v1/org/credentials/luna-exec/protocols",
            "ct_wire_key",
            {"add": ["system_one"], "remove": ["converse"]},
        )

    def test_protocols_set_puts_the_whole_set(self, wire):
        args = _parse("protocols", "luna-exec", "--set", "chat_completions", "system_one")
        provider_credentials.handle_protocols(self._client(), args)
        assert self._one(wire) == (
            "PUT",
            "/api/v1/org/credentials/luna-exec/protocols",
            "ct_wire_key",
            {"set": ["chat_completions", "system_one"]},
        )

    def test_default_puts_the_name(self, wire):
        provider_credentials.handle_default(self._client(), _parse("default", "luna-exec"))
        assert self._one(wire) == ("PUT", "/api/v1/org/credentials/default", "ct_wire_key", {"name": "luna-exec"})

    def test_default_clear_deletes_with_no_body(self, wire):
        provider_credentials.handle_default(self._client(), _parse("default", "--clear"))
        assert self._one(wire) == ("DELETE", "/api/v1/org/credentials/default", "ct_wire_key", None)

    def test_delete_by_name_carries_the_name_and_the_target_in_its_body(self, wire):
        provider_credentials.handle_delete(self._client(), _parse("delete", "--name", "luna-exec", "--force"))
        assert self._one(wire) == (
            "DELETE",
            "/api/v1/org/credentials",
            "ct_wire_key",
            {"kind": "lm", "name": "luna-exec", "target": "luna-exec"},
        )


def test_no_message_names_an_internal_ticket():
    """The CLI ships to PyPI, so a refusal names the server release by what it does."""
    import re

    from cmpnd.cli.commands import provider_credentials

    assert not re.search(r"CMP-\d", provider_credentials._SERVE_RELEASE)
