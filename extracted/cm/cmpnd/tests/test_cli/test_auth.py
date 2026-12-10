"""Tests for cmpnd.cli.commands.auth."""

from __future__ import annotations

import argparse
import json

import pytest

from cmpnd.cli import api_client, credentials
from cmpnd.cli.commands import auth

EP = "https://example.com"


@pytest.fixture
def config_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("CMPND_CONFIG_DIR", str(tmp_path))
    return tmp_path


class TestAuthMe:
    def test_calls_correct_endpoint(self, mock_client, config_dir):
        mock_client._api_key = "cmpnd_x"
        mock_client._endpoint = EP
        mock_client.get.return_value = {
            "user": {"id": 1, "email": "test@example.com"},
            "organization": {"id": "o_1", "name": "Test Org"},
        }
        result = auth.handle_me(mock_client, None)
        mock_client.get.assert_called_once_with("/api/v1/auth/me")
        assert result["user"]["email"] == "test@example.com"
        # The bound org's id and name are what `auth me` prints.
        assert result["organization"] == {"id": "o_1", "name": "Test Org"}

    def test_learns_the_org_of_a_legacy_stored_key(self, mock_client, config_dir):
        path = credentials.credentials_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"endpoints": {EP: {"api_key": "cmpnd_legacy"}}}))
        mock_client._api_key = "cmpnd_legacy"
        mock_client._endpoint = EP
        mock_client.get.return_value = {"organization": {"id": "o_own", "name": "Own", "slug": "own"}}

        auth.handle_me(mock_client, None)

        assert credentials.unresolved_key(EP) is None
        assert credentials.active_org(EP) == "o_own"
        [key] = credentials.stored_keys(EP)
        assert (key.api_key, key.org_slug) == ("cmpnd_legacy", "own")


class TestAuthNotifications:
    def test_lists_the_settings(self, mock_client):
        mock_client.get.return_value = {
            "settings": [{"topic": "optimizations", "label": "Optimization runs", "description": "d", "email": True}]
        }
        result = auth.handle_notifications(mock_client, None)
        mock_client.get.assert_called_once_with("/api/v1/auth/notification-settings")
        assert result["settings"][0]["topic"] == "optimizations"

    @pytest.mark.parametrize("topic", ["optimizations", "evaluations"])
    @pytest.mark.parametrize(("state", "email"), [("off", False), ("on", True)])
    def test_turns_a_topic_on_or_off(self, mock_client, state, email, topic):
        mock_client.put.return_value = {"topic": topic, "email": email}
        args = auth.argparse.Namespace(email=state, topic=topic)
        result = auth.handle_notifications_update(mock_client, args)
        mock_client.put.assert_called_once_with(f"/api/v1/auth/notification-settings/{topic}", json={"email": email})
        assert result == {"topic": topic, "email": email}

    def test_quotes_the_topic_in_the_path(self, mock_client):
        mock_client.put.return_value = {}
        auth.handle_notifications_update(mock_client, auth.argparse.Namespace(email="off", topic="a/b"))
        assert mock_client.put.call_args.args[0] == "/api/v1/auth/notification-settings/a%2Fb"

    def test_parses_the_commands(self):
        import argparse

        parser = argparse.ArgumentParser()
        auth.register(parser.add_subparsers())
        assert parser.parse_args(["auth", "notifications"]).func is auth.handle_notifications
        assert parser.parse_args(["auth", "notifications", "list"]).func is auth.handle_notifications
        off = parser.parse_args(["auth", "notifications", "update", "optimizations", "--email", "off"])
        assert (off.func, off.email, off.topic) == (auth.handle_notifications_update, "off", "optimizations")
        for bad in (["update", "optimizations", "--email", "maybe"], ["update", "optimizations"]):
            with pytest.raises(SystemExit):
                parser.parse_args(["auth", "notifications", *bad])
        shown = parser.parse_args(["auth", "notifications", "email"])
        assert (shown.func, shown.address) == (auth.handle_notifications_email, None)
        chosen = parser.parse_args(["auth", "notifications", "email", "mike@acme.com"])
        assert (chosen.func, chosen.address) == (auth.handle_notifications_email, "mike@acme.com")

    def test_shows_where_notification_email_goes(self, mock_client):
        mock_client.get.return_value = {
            "address": "mike@gmail.com",
            "account_email": "mike@gmail.com",
            "choices": ["mike@gmail.com", "mike@acme.com"],
        }
        result = auth.handle_notifications_email(mock_client, auth.argparse.Namespace(address=None))
        mock_client.get.assert_called_once_with("/api/v1/auth/notification-email")
        mock_client.put.assert_not_called()
        assert result["choices"] == ["mike@gmail.com", "mike@acme.com"]

    def test_sends_notification_email_to_another_address(self, mock_client):
        mock_client.put.return_value = {"address": "mike@acme.com", "account_email": "mike@gmail.com", "choices": []}
        result = auth.handle_notifications_email(mock_client, auth.argparse.Namespace(address="mike@acme.com"))
        mock_client.put.assert_called_once_with("/api/v1/auth/notification-email", json={"address": "mike@acme.com"})
        mock_client.get.assert_not_called()
        assert result["address"] == "mike@acme.com"


class TestAuthTerms:
    TERMS = {
        "version": "1",
        "path": "/legal/terms",
        "accepted": False,
        "accepted_version": None,
    }

    def test_show_reads_the_terms(self, mock_client):
        mock_client.get.return_value = self.TERMS
        assert auth.handle_terms(mock_client, None) == self.TERMS
        mock_client.get.assert_called_once_with("/api/v1/auth/terms")

    def test_accept_with_yes_posts_the_version_shown(self, mock_client):
        mock_client._endpoint = EP
        mock_client.get.return_value = self.TERMS
        mock_client.post.return_value = {**self.TERMS, "accepted": True, "accepted_version": "1"}

        auth.handle_terms_accept(mock_client, argparse.Namespace(yes=True))

        mock_client.post.assert_called_once_with("/api/v1/auth/terms", json={"accepted": True, "version": "1"})

    def test_accept_off_a_terminal_without_yes_refuses_and_names_the_terms(self, mock_client, monkeypatch):
        mock_client._endpoint = EP
        mock_client.get.return_value = self.TERMS
        monkeypatch.setattr("sys.stdin.isatty", lambda: False)

        with pytest.raises(api_client.CliError) as err:
            auth.handle_terms_accept(mock_client, argparse.Namespace(yes=False))

        assert f"{EP}/legal/terms" in str(err.value)
        mock_client.post.assert_not_called()

    def test_accept_needs_an_explicit_yes(self, mock_client, monkeypatch):
        mock_client._endpoint = EP
        mock_client.get.return_value = self.TERMS
        monkeypatch.setattr("sys.stdin.isatty", lambda: True)
        monkeypatch.setattr("builtins.input", lambda _prompt: "y")

        with pytest.raises(api_client.CliError):
            auth.handle_terms_accept(mock_client, argparse.Namespace(yes=False))
        mock_client.post.assert_not_called()
