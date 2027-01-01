"""Owned connections (docs/private-connections-spec.md): ``owner="user"``, manifest schema 27.

The shared fixture ``tests/fixtures/owned-connections.json`` is what this SDK emits for owned
declarations and what backend-next accepts; its refused cases are refused here at load wherever
the SDK can know them.
"""

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from segmentstream_connections import (
    ApiKeyConnection,
    BigQueryConnection,
    ClientCredentialsConnection,
    EvaluationConnection,
    GmailConnection,
    GoogleSheetsConnection,
    LinkedInAdsConnection,
    OAuth2Connection,
    Secret,
    SlackConnection,
    secret_ref,
)
from segmentstream_connections._inspection import connections_manifest

FIXTURE = json.loads(
    (Path(__file__).resolve().parents[3] / "tests/fixtures/owned-connections.json").read_text()
)
SHARING = "https://www.googleapis.com/auth/gmail.settings.sharing"
READONLY = "https://www.googleapis.com/auth/gmail.readonly"


def crm(**changes: object) -> OAuth2Connection:
    return OAuth2Connection.model_validate(
        {
            "key": "crm",
            "name": "CRM EU",
            "provider": "example-crm",
            "owner": "user",
            "authorization_url": "https://accounts.example.eu/oauth/v2/auth",
            "token_url": "https://accounts.example.eu/oauth/v2/token",
            "scopes": ("CRM.modules.contacts.READ",),
            "authorization_parameters": {"access_type": "offline"},
            "client_id": Secret(label="Client ID"),
            "client_secret": Secret(label="Client secret"),
            "apis": {"crm": "https://api.example.eu/crm/v8/"},
            "default_api": "crm",
            **changes,
        }
    )


def test_owned_declarations_match_the_shared_fixture() -> None:
    manifest = connections_manifest(
        (
            GmailConnection(key="gmail", owner="user", scopes=(READONLY,)),
            crm(),
            GoogleSheetsConnection(
                key="sheets",
                application="own",
                scopes=("https://www.googleapis.com/auth/spreadsheets.readonly",),
            ),
        )
    )
    expected = FIXTURE["manifest"]

    assert manifest["schemaVersion"] == expected["schemaVersion"] == 27
    assert {item["key"]: item for item in manifest["connections"]} == {
        item["key"]: item for item in expected["connections"]
    }
    assert (
        sorted(item["key"] for item in manifest["connections"] if item.get("owner") == "user")
        == FIXTURE["owned"]
    )
    assert [item["key"] for item in manifest["connections"] if "owner" not in item] == FIXTURE[
        "shared"
    ]


def test_owner_is_written_only_when_declared() -> None:
    manifest = connections_manifest(
        (GmailConnection(key="gmail"), crm(owner=None), SlackConnection(key="slack"))
    )

    assert all("owner" not in item for item in manifest["connections"])


def test_owner_accepts_only_user() -> None:
    with pytest.raises(ValidationError):
        GmailConnection(key="gmail", owner="client")  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        crm(owner="client")


def test_owner_is_refused_on_presets_that_do_not_opt_in() -> None:
    for preset in (GoogleSheetsConnection, LinkedInAdsConnection):
        with pytest.raises(ValidationError, match="does not support owner"):
            preset(key="source", owner="user")
    # Presets built on OAuth2Connection fix their parameters; owner is not one of them.
    with pytest.raises(ValidationError):
        SlackConnection(key="slack", owner="user")  # type: ignore[call-arg]


def test_owner_is_refused_with_the_client_credentials_grant() -> None:
    with pytest.raises(ValidationError, match="client_credentials"):
        crm(client_credentials=True, require_refresh_token=False)
    supplied = crm(token_authorization=True, require_refresh_token=False)
    assert supplied.owner == "user"


def test_connections_whose_secrets_are_configuration_have_no_owner() -> None:
    with pytest.raises(ValidationError):
        ApiKeyConnection(  # type: ignore[call-arg]
            key="example",
            name="Example",
            provider="example",
            owner="user",
            headers={"X-Api-Key": secret_ref("example-api-key")},
            apis={"api": "https://api.example.com/"},
        )
    with pytest.raises(ValidationError):
        ClientCredentialsConnection(  # type: ignore[call-arg]
            key="example",
            name="Example",
            provider="example",
            owner="user",
            token_url="https://auth.example.com/token",
            client_id=secret_ref("example-client-id"),
            client_secret=secret_ref("example-client-secret"),
            apis={"api": "https://api.example.com/"},
        )
    with pytest.raises(ValidationError):
        BigQueryConnection(key="warehouse", owner="user")  # type: ignore[call-arg]
    with pytest.raises(ValidationError):
        EvaluationConnection(key="judge", owner="user")  # type: ignore[call-arg]


def test_owned_gmail_leaves_out_the_sharing_settings_by_default() -> None:
    shared = GmailConnection(key="gmail")
    owned = GmailConnection(key="gmail", owner="user")

    assert SHARING in shared.scopes
    assert SHARING not in owned.scopes
    assert owned.scopes == tuple(scope for scope in shared.scopes if scope != SHARING)
    assert connections_manifest((owned,))["connections"][0]["scopes"] == list(owned.scopes)


def test_owned_gmail_refuses_the_sharing_settings_when_asked_for() -> None:
    with pytest.raises(ValidationError, match="gmail.settings.sharing"):
        GmailConnection(key="gmail", owner="user", scopes=(READONLY, SHARING))
