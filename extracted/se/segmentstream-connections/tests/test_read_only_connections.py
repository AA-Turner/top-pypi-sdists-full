"""SDK-owned connection contract shared with the backend proxy tests."""

import json
import os
from pathlib import Path

import pytest
from pydantic import ValidationError

from segmentstream_connections import (
    AirwallexConnection,
    ApiKeyConnection,
    BinancePayConnection,
    BtcPayConnection,
    ClientCredentialsConnection,
    CoinbaseBusinessConnection,
    CoinGateConnection,
    CriteoConnection,
    ImpactConnection,
    JurnalConnection,
    LinkedInAdsConnection,
    LinkedInCommunityConnection,
    NowPaymentsConnection,
    OAuth2Connection,
    ResendConnection,
    Secret,
    ShopifyConnection,
    SupabaseConnection,
    TelegramBotConnection,
    TwilioConnection,
    WhatsAppBusinessConnection,
    XeroConnection,
)
from segmentstream_connections._inspection import connections_manifest

FIXTURE = Path(__file__).resolve().parents[3] / "tests/fixtures/read-only-connections.json"
OAUTH = {
    "key": "oauth",
    "name": "Custom OAuth",
    "provider": "example",
    "authorization_url": "https://auth.example.com/authorize",
    "token_url": "https://auth.example.com/token",
    "client_id": Secret(),
    "client_secret": Secret(),
    "scopes": ("read", "write"),
    "apis": {"main": "https://api.example.com/"},
}
API_KEY = {
    "key": "api_key",
    "name": "Custom API key",
    "provider": "example",
    "headers": {"X-Api-Key": Secret()},
    "apis": {"main": "https://api.example.com/"},
}
CLIENT_CREDENTIALS = {
    "key": "client_credentials",
    "name": "Client credentials",
    "provider": "example",
    "token_url": "https://auth.example.com/token",
    "apis": {"main": "https://api.example.com/"},
}
DECLARATIONS = [
    (OAuth2Connection, OAUTH),
    (ApiKeyConnection, API_KEY),
    (ClientCredentialsConnection, CLIENT_CREDENTIALS),
    (XeroConnection, {"key": "xero"}),
    (AirwallexConnection, {"key": "airwallex"}),
    (ShopifyConnection, {"key": "shopify", "shop": "my-store", "scopes": ("read_orders",)}),
    (LinkedInAdsConnection, {"key": "linkedin_ads"}),
    (LinkedInCommunityConnection, {"key": "linkedin_community"}),
    (ResendConnection, {"key": "resend"}),
    (TelegramBotConnection, {"key": "telegram"}),
    (WhatsAppBusinessConnection, {"key": "whatsapp"}),
    (SupabaseConnection, {"key": "supabase", "project": "abcdefghijklmnopqrst"}),
    (NowPaymentsConnection, {"key": "nowpayments", "sandbox": True}),
    (CoinGateConnection, {"key": "coingate"}),
    (BtcPayConnection, {"key": "btcpay", "server": "https://pay.example.com"}),
    (BinancePayConnection, {"key": "binance_pay"}),
    (CoinbaseBusinessConnection, {"key": "coinbase_business"}),
    (JurnalConnection, {"key": "jurnal"}),
    (ImpactConnection, {"key": "impact"}),
    (CriteoConnection, {"key": "criteo"}),
]


@pytest.mark.parametrize("declaration,arguments", DECLARATIONS)
def test_read_only_is_optional_and_serialized_for_every_http_connection(declaration, arguments):
    original = declaration(**arguments)
    assert original.read_only is False
    expected = connections_manifest((original,))["connections"][0]
    assert "readOnly" not in expected
    assert connections_manifest((declaration(**arguments, read_only=False),))["connections"] == [
        expected
    ]
    restricted = declaration(**arguments, read_only=True)
    assert restricted.read_only is True
    assert connections_manifest((restricted,))["connections"] == [{**expected, "readOnly": True}]


@pytest.mark.parametrize("declaration,arguments", DECLARATIONS)
@pytest.mark.parametrize("value", [None, "true", "false", 0, 1, [], {}])
def test_read_only_requires_an_actual_boolean(declaration, arguments, value):
    with pytest.raises(ValidationError):
        declaration(**arguments, read_only=value)


TWILIO_SID = "AC" + "1" * 32


@pytest.mark.parametrize("sid", ["", "SK" + "0" * 32, TWILIO_SID + "/..", "ACx", None])
def test_twilio_rejects_invalid_account_sid(sid):
    with pytest.raises(ValueError, match="account_sid"):
        TwilioConnection(key="twilio", account_sid=sid)


@pytest.mark.parametrize(
    "override",
    [
        {"read_only": False},
        {"read_only": 1},
        {"apis": {"api": "https://example.com/"}},
        {"signing": None},
    ],
)
def test_twilio_rejects_overrides(override):
    with pytest.raises(ValueError, match="read-only"):
        TwilioConnection(key="twilio", account_sid=TWILIO_SID, **override)


def test_twilio_authentication_and_api_bases():
    connection = TwilioConnection(key="twilio", account_sid=TWILIO_SID)
    assert connection.apis == {
        "api": f"https://api.twilio.com/2010-04-01/Accounts/{TWILIO_SID}/",
        "messaging": "https://messaging.twilio.com/v2/Channels/",
    }
    assert connection.default_api == "api"
    [app] = connections_manifest((connection,))["connections"]
    assert app["readOnly"] is True
    assert app["clientIdSecret"]["label"] == "API Key SID, Account SID or OAuth Client ID"
    assert app["clientSecretSecret"]["label"] == "API Key Secret, Auth Token or OAuth Client Secret"
    assert app["clientAuthentication"] == "client_secret_post"
    assert app["tokenUrl"] == "https://oauth.twilio.com/v2/token"


def test_shared_read_only_manifest_fixture():
    declarations = tuple(
        declaration(**arguments, read_only=True) for declaration, arguments in DECLARATIONS
    )
    declarations += (TwilioConnection(key="twilio", account_sid=TWILIO_SID),)
    manifest = {**connections_manifest(declarations), "sdkVersion": "0.0.0"}
    rendered = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    # Keep a clearly fictional account identifier in the checked-in provider URLs.
    rendered = rendered.replace(TWILIO_SID, "AC" + "x" * 32)
    if os.environ.get("SEGMENTSTREAM_UPDATE_FIXTURES") == "1":
        FIXTURE.write_text(rendered)
    assert FIXTURE.read_text() == rendered


def test_read_only_page_writer_keeps_its_permission_and_restriction():
    scopes = (*LinkedInCommunityConnection.available_scopes, "w_organization_social")
    connection = LinkedInCommunityConnection(key="linkedin", scopes=scopes, read_only=True)
    declared = connections_manifest((connection,))["connections"][0]
    assert declared["scopes"] == list(scopes)
    assert declared["readOnly"] is True
