"""The Slack preset: a custom OAuth2 declaration with Slack's fixed values."""

import json
import os
from pathlib import Path

import pytest
from pydantic import ValidationError

from segmentstream_connections import OAuth2Connection, Secret, SlackConnection
from segmentstream_connections._inspection import connections_manifest

FIXTURE = Path(__file__).resolve().parents[3] / "tests/fixtures/slack-connection.json"


def test_slack_connection_needs_only_a_key() -> None:
    connection = SlackConnection(key="slack")

    assert isinstance(connection, OAuth2Connection)
    assert (connection.name, connection.provider) == ("Slack", "slack")
    assert connection.authorization_url == "https://slack.com/oauth/v2/authorize"
    assert connection.token_url == "https://slack.com/api/oauth.v2.access"
    assert connection.scopes == (
        "app_mentions:read",
        "channels:history",
        "channels:read",
        "chat:write",
        "files:read",
        "files:write",
        "groups:history",
        "groups:read",
        "im:history",
        "mpim:history",
        "reactions:read",
    )
    assert connection.scope_separator == ","
    assert connection.resource_authorization_scheme == "Bearer"
    assert connection.access_token_type == "bot"
    assert connection.client_authentication == "client_secret_basic"
    assert connection.pkce is False
    assert connection.require_refresh_token is False
    assert connection.authorization_parameters == ()
    assert connection.apis == {
        "web": "https://slack.com/api/",
        "files": "https://files.slack.com/",
    }
    assert connection.default_api == "web"
    assert (connection.client_id.type, connection.client_secret.type) == (
        "owned_secret",
        "owned_secret",
    )
    assert (connection.client_id.label, connection.client_secret.label) == (
        "Client ID",
        "Client secret",
    )


def test_each_slack_declaration_owns_its_app_credentials() -> None:
    support = SlackConnection(key="slack_support", name="Support bot")
    sales = SlackConnection(key="slack_sales", name="Sales bot")

    assert (support.name, sales.name) == ("Support bot", "Sales bot")
    assert support.client_id.name != sales.client_id.name
    assert support.client_secret.name != sales.client_secret.name
    assert support.client_id.name != support.client_secret.name


def test_slack_connection_narrows_scopes_and_restricts_methods() -> None:
    connection = SlackConnection(key="slack", scopes=["chat:write"], read_only=True)

    assert connection.scopes == ("chat:write",)
    assert connection.read_only is True


@pytest.mark.parametrize(
    "override",
    [
        {"pkce": True},
        {"token_url": "https://example.com/token"},
        {"access_token_type": "Bearer"},
        {"client_id": Secret()},
        {"apis": {"web": "https://example.com/api/"}},
        {"authorization_parameters": {"user_scope": "chat:write"}},
    ],
)
def test_slack_connection_fixes_slack_values(override: dict[str, object]) -> None:
    with pytest.raises(ValidationError, match="SlackConnection accepts only key, name and scopes"):
        SlackConnection(key="slack", **override)


@pytest.mark.parametrize("scopes", [[], ["chat:write,files:read"], ["chat:write", "chat:write"]])
def test_slack_scopes_are_validated_like_any_oauth2_scopes(scopes: list[str]) -> None:
    with pytest.raises(ValidationError):
        SlackConnection(key="slack", scopes=scopes)


def test_shared_slack_connection_manifest() -> None:
    manifest = {
        **connections_manifest((SlackConnection(key="slack"),)),
        "sdkVersion": "0.0.0",
    }
    [item] = manifest["connections"]
    assert manifest["schemaVersion"] == 27
    assert item["type"] == "oauth2"
    assert item["accessTokenType"] == "bot"
    assert item["scopeSeparator"] == ","
    assert "resourceAuthorizationScheme" not in item
    rendered = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    if os.environ.get("SEGMENTSTREAM_UPDATE_FIXTURES") == "1":
        FIXTURE.write_text(rendered)
    assert FIXTURE.read_text() == rendered
