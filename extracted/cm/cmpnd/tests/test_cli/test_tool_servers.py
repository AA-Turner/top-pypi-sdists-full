"""Tests for cmpnd.cli.commands.tool_servers (`cmpnd tool-servers`).

Two things this group must get right, and both are about a person reading it:

* the tool listing has to be readable — which tool, allow-listed or not, and what it
  does — because deciding an allow-list is the whole reason the surface exists;
* the destructive verb has to say WHICH destruction it performs. Deleting a server
  refuses new dispatches AND fails calls from runs already in flight, and an operator
  reaching for it under pressure should not have to remember that.
"""

from __future__ import annotations

import io
from argparse import ArgumentParser, Namespace

import pytest

from cmpnd.cli import api_client
from cmpnd.cli.commands import tool_servers

# The envelope the platform actually sends, field for field.
#
# THE SERVER AND ITS TOOLS ARE TWO KEYS, NOT ONE NESTED OBJECT, because they come from
# two places: serve's registry holds the server, the allow-list and the pinned
# descriptions, and `mcp-tools` holds the reduced schemas. `allow_listed` and
# `input_schema` are the wire names — an earlier draft of this fixture guessed `allowed`
# and `schema`, which is exactly the kind of fixture that goes green while the rendering
# shows a blank against a real platform.
_SERVER = {
    "server": {
        "id": "ts_abc123",
        "name": "exa",
        "url": "https://mcp.exa.ai/mcp",
        "credential_name": "exa-prod",
    },
    "tools": [
        {
            "name": "web_search",
            "allow_listed": True,
            "description": "Search the web.\nA second paragraph nobody needs in a listing.",
            "input_schema": {"type": "object", "properties": {"q": {"type": "string"}}},
        },
        {"name": "crawling_exa", "allow_listed": False, "description": "Crawl a page.", "input_schema": {}},
    ],
}

# What `list` sends: the servers alone, with no tools on them. A rendering that computed
# an allow-list count from this row would report a confident zero on every server.
_LISTING = {"tool_servers": [_SERVER["server"]], "total": 1}


def _args(*argv: str) -> Namespace:
    parser = ArgumentParser()
    tool_servers.register(parser.add_subparsers())
    return parser.parse_args(["tool-servers", *argv])


class TestCreate:
    def test_posts_the_url_and_the_credential_name(self, mock_client, capsys):
        mock_client.post.return_value = _SERVER
        tool_servers.handle_create(
            mock_client, _args("create", "--url", "https://mcp.exa.ai/mcp", "--credential", "exa-prod")
        )
        mock_client.post.assert_called_once_with(
            "/api/v1/org/tool-servers",
            json={"url": "https://mcp.exa.ai/mcp", "credential_name": "exa-prod"},
        )
        assert "web_search" in capsys.readouterr().out

    def test_an_omitted_credential_is_absent_rather_than_empty(self, mock_client):
        """A server that wants no credential is a real case, and `""` is not a name."""
        mock_client.post.return_value = _SERVER
        tool_servers.handle_create(mock_client, _args("create", "--url", "https://mcp.example.test/mcp"))
        assert mock_client.post.call_args.kwargs["json"] == {"url": "https://mcp.example.test/mcp"}

    def test_json_returns_the_payload_untouched(self, mock_client):
        mock_client.post.return_value = _SERVER
        result = tool_servers.handle_create(mock_client, _args("create", "--url", "https://u/mcp", "--json"))
        assert result == _SERVER


class TestReadsPrintJSON:
    """`list` and `show` print the platform's JSON unless `--text` asks for the rendering,
    as every namespaced read does. `--json` stays accepted, so a script that passes it
    keeps working."""

    def test_list_returns_the_projection(self, mock_client, capsys):
        mock_client.get.return_value = _LISTING
        assert tool_servers.handle_list(mock_client, _args("list")) == _LISTING
        assert capsys.readouterr().out == ""

    def test_show_returns_the_server(self, mock_client, capsys):
        mock_client.get.return_value = _SERVER
        assert tool_servers.handle_show(mock_client, _args("show", "ts_abc123")) == _SERVER
        assert capsys.readouterr().out == ""

    def test_json_is_still_accepted(self, mock_client):
        mock_client.get.return_value = _LISTING
        assert tool_servers.handle_list(mock_client, _args("list", "--json")) == _LISTING
        mock_client.get.return_value = _SERVER
        assert tool_servers.handle_show(mock_client, _args("show", "ts_abc123", "--json")) == _SERVER


class TestListing:
    def test_reads_the_projection(self, mock_client, capsys):
        mock_client.get.return_value = _LISTING
        tool_servers.handle_list(mock_client, _args("list", "--text"))
        mock_client.get.assert_called_once_with("/api/v1/org/tool-servers")
        out = capsys.readouterr().out
        assert "https://mcp.exa.ai/mcp" in out
        assert "ts_abc123" in out
        assert "exa-prod" in out
        # The listing carries no tools, so it claims no allow-list state and points at
        # the verb that has one.
        assert "allow-listed" not in out
        assert "tool-servers show" in out

    def test_an_empty_org_is_told_how_to_register_one(self, mock_client, capsys):
        mock_client.get.return_value = {"tool_servers": [], "total": 0}
        tool_servers.handle_list(mock_client, _args("list", "--text"))
        assert "tool-servers create" in capsys.readouterr().out


class TestShow:
    def test_the_listing_names_each_tool_its_allow_list_state_and_one_line(self, mock_client, capsys):
        mock_client.get.return_value = _SERVER
        tool_servers.handle_show(mock_client, _args("show", "ts_abc123", "--text"))
        mock_client.get.assert_called_once_with("/api/v1/org/tool-servers/ts_abc123")
        out = capsys.readouterr().out
        assert "allowed" in out
        assert "web_search" in out and "crawling_exa" in out
        assert "Search the web." in out
        assert "A second paragraph" not in out, "a listing shows one line, not the whole description"

    def test_the_reduced_schema_is_available_but_not_the_default(self, mock_client, capsys):
        mock_client.get.return_value = _SERVER
        tool_servers.handle_show(mock_client, _args("show", "ts_abc123", "--text"))
        assert "properties" not in capsys.readouterr().out
        mock_client.get.return_value = _SERVER
        tool_servers.handle_show(mock_client, _args("show", "ts_abc123", "--text", "--schemas"))
        assert "properties" in capsys.readouterr().out

    def test_the_credential_line_names_the_variable_a_local_run_reads(self, mock_client, capsys):
        mock_client.get.return_value = _SERVER
        tool_servers.handle_show(mock_client, _args("show", "ts_abc123", "--text"))
        credential_line = next(line for line in capsys.readouterr().out.splitlines() if "credential" in line)
        assert "exa-prod" in credential_line
        assert "EXA_PROD" in credential_line

    def test_a_server_with_no_credential_names_no_variable(self, mock_client, capsys):
        mock_client.get.return_value = {"server": {**_SERVER["server"], "credential_name": ""}, "tools": []}
        tool_servers.handle_show(mock_client, _args("show", "ts_abc123", "--text"))
        credential_line = next(line for line in capsys.readouterr().out.splitlines() if "credential" in line)
        assert "(none)" in credential_line
        assert "$" not in credential_line


class TestAllowAndDeny:
    """The verbs a person grants with — the only thing that makes a tool callable.

    Registering a server records what it offers; nothing on that path grants anything, so
    every test here starts from a server whose tools are listed and refused.
    """

    def test_allow_sends_the_names_it_was_given(self, mock_client, capsys):
        mock_client.post.return_value = _SERVER
        tool_servers.handle_allow(mock_client, _args("allow", "ts_abc123", "web_search", "crawling_exa"))
        mock_client.post.assert_called_once_with(
            "/api/v1/org/tool-servers/ts_abc123/allow",
            json={"tools": ["web_search", "crawling_exa"]},
        )
        assert "web_search" in capsys.readouterr().out

    def test_deny_is_the_same_command_pointed_the_other_way(self, mock_client):
        mock_client.post.return_value = _SERVER
        tool_servers.handle_deny(mock_client, _args("deny", "ts_abc123", "web_search"))
        mock_client.post.assert_called_once_with(
            "/api/v1/org/tool-servers/ts_abc123/deny", json={"tools": ["web_search"]}
        )

    def test_the_wildcard_is_a_flag_and_not_a_literal_star(self, mock_client):
        """`--all`, never `*`.

        An unquoted `*` globs against the working directory, so a caller in a directory
        with three files would send three filenames as tool names. A flag cannot be
        expanded by anything.
        """
        mock_client.post.return_value = _SERVER
        tool_servers.handle_allow(mock_client, _args("allow", "ts_abc123", "--all"))
        mock_client.post.assert_called_once_with("/api/v1/org/tool-servers/ts_abc123/allow", json={"all": True})

    def test_names_and_all_together_are_refused_without_a_round_trip(self, mock_client):
        with pytest.raises(SystemExit) as excinfo:
            tool_servers.handle_allow(mock_client, _args("allow", "ts_abc123", "web_search", "--all"))
        assert "not both" in str(excinfo.value)
        mock_client.post.assert_not_called()

    def test_neither_names_nor_all_is_refused_and_says_where_to_look(self, mock_client):
        with pytest.raises(SystemExit) as excinfo:
            tool_servers.handle_deny(mock_client, _args("deny", "ts_abc123"))
        assert "tool-servers show ts_abc123" in str(excinfo.value)
        mock_client.post.assert_not_called()


class TestShowSaysWhyEachToolIsPermitted:
    """An owner needs to see WHY a tool may be called, not only that it may.

    A wildcard and a tool-by-tool grant send identical `allow_listed: true` rows and are
    revoked completely differently — one `deny --all` against every name — so rendering
    them the same way tells a reader something false about their own configuration.
    """

    def test_a_wildcard_server_is_announced_as_one(self, mock_client, capsys):
        # UNDER A WILDCARD EVERY ROW COMES BACK `allow_listed: true`, because the platform
        # folds the standing grant into that column in SQL. So the tools carry no evidence
        # of which kind of grant this is, and the rendering has to read the server.
        mock_client.get.return_value = {
            "server": {**_SERVER["server"], "all_tools_allowed": True},
            "tools": [{**tool, "allow_listed": True} for tool in _SERVER["tools"]],
        }
        tool_servers.handle_show(mock_client, _args("show", "ts_abc123", "--text"))
        out = capsys.readouterr().out
        assert "standing grant" in out, "a wildcard rendered as ordinary grants hides how to revoke it"
        assert "deny --all" in out

    def test_individually_granted_tools_are_counted_not_called_a_wildcard(self, mock_client, capsys):
        mock_client.get.return_value = _SERVER
        tool_servers.handle_show(mock_client, _args("show", "ts_abc123", "--text"))
        out = capsys.readouterr().out
        assert "1 of 2 allow-listed" in out
        assert "standing grant" not in out


class TestRefresh:
    def test_re_reads_the_servers_own_listing(self, mock_client, capsys):
        mock_client.post.return_value = _SERVER
        tool_servers.handle_refresh(mock_client, _args("refresh", "ts_abc123"))
        mock_client.post.assert_called_once_with("/api/v1/org/tool-servers/ts_abc123/refresh")
        assert "web_search" in capsys.readouterr().out


class TestDelete:
    def test_it_deletes_with_force(self, mock_client):
        result = tool_servers.handle_delete(mock_client, _args("delete", "ts_abc123", "--force"))
        mock_client.delete.assert_called_once_with("/api/v1/org/tool-servers/ts_abc123")
        assert result["deleted"] == "ts_abc123"

    def test_it_reports_what_the_platform_says_it_stopped(self, mock_client):
        """A count, not a reassurance.

        An operator deleting a server during an incident needs to see that something
        actually stopped: how many sealed credential rows the revocation shadowed, and
        how many pinned tools went. A zero is the sentence they must not have to infer
        from silence.
        """
        mock_client.delete.return_value = {
            "deleted": True,
            "revoked_credentials": [{"target": "https://mcp.exa.ai/mcp|exa-prod", "revoked_rows": 2}],
            "tools_forgotten": 5,
        }
        result = tool_servers.handle_delete(mock_client, _args("delete", "ts_abc123", "--force"))
        assert result["revoked_credentials"][0]["revoked_rows"] == 2
        assert result["tools_forgotten"] == 5

    def test_without_force_it_refuses_and_says_it_does_BOTH_things(self, mock_client, monkeypatch, capsys):
        monkeypatch.setattr("sys.stdin", io.StringIO(""))
        with pytest.raises(api_client.CliError) as excinfo:
            tool_servers.handle_delete(mock_client, _args("delete", "ts_abc123"))
        message = str(excinfo.value)
        assert "--force" in message
        assert "BOTH" in message
        assert "already in flight" in message
        assert "next dispatch" in message, "the gentler lever has to be named, or the two are not told apart"
        mock_client.delete.assert_not_called()


class TestHelpSaysWhichLeverEachVerbIs:
    """The help text is where an operator looks first, so the distinction lives there too."""

    def test_delete_help_names_both_effects(self):
        parser = ArgumentParser()
        tool_servers.register(parser.add_subparsers())
        help_text = parser.format_help() + _subparser(parser, "tool-servers").format_help()
        assert "already in flight" in help_text


def _subparser(parser: ArgumentParser, name: str) -> ArgumentParser:
    import argparse

    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return action.choices[name]
    raise AssertionError(f"no {name} subparser")
