"""Custom OAuth transport declarations; no provider authorization or credentials."""

import json
import os
from pathlib import Path

import pytest
from pydantic import ValidationError

from segmentstream_connections import OAuth2Connection, Secret
from segmentstream_connections._inspection import connections_manifest

FIXTURE = Path(__file__).resolve().parents[3] / "tests/fixtures/custom-oauth2-transport.json"
DECLARATION = {
    "key": "crm",
    "name": "CRM EU",
    "provider": "example-crm",
    "authorization_url": "https://accounts.example.eu/oauth/v2/auth",
    "token_url": "https://accounts.example.eu/oauth/v2/token",
    "client_id": Secret(label="Client ID"),
    "client_secret": Secret(label="Client secret"),
    "scopes": ("CRM.modules.contacts.READ", "CRM.settings.fields.READ"),
    "authorization_parameters": {"access_type": "offline"},
    "apis": {"crm": "https://api.example.eu/crm/v8/"},
    "default_api": "crm",
    "read_only": True,
}


def test_transport_defaults_are_optional_in_the_manifest():
    original = OAuth2Connection(**DECLARATION)
    explicit = OAuth2Connection(
        **DECLARATION,
        scope_separator=" ",
        resource_authorization_scheme="Bearer",
        access_token_type="bearer",
    )
    assert original.scope_separator == " "
    assert original.resource_authorization_scheme == "Bearer"
    assert original.access_token_type == "Bearer"
    assert connections_manifest((original,)) == connections_manifest((explicit,))
    item = connections_manifest((original,))["connections"][0]
    assert "scopeSeparator" not in item
    assert "resourceAuthorizationScheme" not in item
    assert "accessTokenType" not in item


@pytest.mark.parametrize(
    "field", ["scope_separator", "resource_authorization_scheme", "access_token_type"]
)
@pytest.mark.parametrize("value", [None, True, 1, [], {}])
def test_transport_settings_require_strings(field, value):
    with pytest.raises(ValidationError):
        OAuth2Connection(**DECLARATION, **{field: value})


@pytest.mark.parametrize(
    "value", ["", "bot ", "bot\r\nX-Evil: yes", "Bearer:", "1bot", "bót", "X" * 33]
)
def test_access_token_type_is_one_token_type_value(value):
    with pytest.raises(ValidationError, match="access_token_type"):
        OAuth2Connection(**DECLARATION, access_token_type=value)


def test_access_token_type_is_published_only_when_it_is_not_bearer():
    item = connections_manifest((OAuth2Connection(**DECLARATION, access_token_type="bot"),))[
        "connections"
    ][0]
    assert item["accessTokenType"] == "bot"
    assert "resourceAuthorizationScheme" not in item


def test_comma_delimited_scopes_cannot_embed_the_delimiter():
    declaration = {**DECLARATION, "scopes": ("read,write",)}
    assert OAuth2Connection(**declaration).scopes == ("read,write",)
    with pytest.raises(ValidationError, match="scope_separator"):
        OAuth2Connection(**declaration, scope_separator=",")


def test_shared_custom_oauth2_transport_manifest():
    connection = OAuth2Connection(
        **DECLARATION, scope_separator=",", resource_authorization_scheme="Example-oauthtoken"
    )
    assert OAuth2Connection.model_validate(connection.model_dump()) == connection
    manifest = {**connections_manifest((connection,)), "sdkVersion": "0.0.0"}
    rendered = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    if os.environ.get("SEGMENTSTREAM_UPDATE_FIXTURES") == "1":
        FIXTURE.write_text(rendered)
    assert FIXTURE.read_text() == rendered
