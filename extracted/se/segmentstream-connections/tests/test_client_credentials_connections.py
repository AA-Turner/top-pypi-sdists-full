import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from segmentstream_connections import (
    AirwallexConnection,
    ClientCredentialsConnection,
    MicrosoftTeamsBotConnection,
    Secret,
    XeroConnection,
    secret_ref,
)
from segmentstream_connections._inspection import connections_manifest, inspect_connections

TOKEN_URL = "https://auth.example.com/oauth/token"
API = "https://api.example.com/v1/"


def example(**overrides: object) -> ClientCredentialsConnection:
    values: dict[str, object] = {
        "key": "example",
        "name": "Example",
        "provider": "example",
        "token_url": TOKEN_URL,
        "apis": {"v1": API},
    }
    return ClientCredentialsConnection(**(values | overrides))


def test_client_values_become_owned_fields_bound_to_the_key() -> None:
    connection = example()
    other = example(key="example_two")

    assert (connection.client_id.type, connection.client_id.label) == ("owned_secret", "Client ID")
    assert (connection.client_secret.type, connection.client_secret.label) == (
        "owned_secret",
        "Client secret",
    )
    assert connection.client_id.name.endswith("-client-id")
    assert connection.client_secret.name.endswith("-client-secret")
    assert connection.client_id.name != other.client_id.name
    assert connection.scopes == ()
    assert connection.client_authentication == "client_secret_basic"


def test_shared_workspace_secrets_remain_supported() -> None:
    connection = example(client_secret=secret_ref("example-secret"))

    assert connection.client_secret.model_dump(exclude_none=True) == {
        "type": "secret",
        "name": "example-secret",
    }


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"token_url": "http://auth.example.com/token"}, "absolute HTTPS URL"),
        ({"token_url": "https://auth.example.com/token?tenant=1"}, "absolute HTTPS URL"),
        ({"token_url": "https://auth.example.com:8443/token"}, "absolute HTTPS URL"),
        ({"token_url": "https://203.0.113.10/token"}, "not an IP address"),
        ({"token_url": "https://[2001:db8::1]/token"}, "not an IP address"),
        ({"token_url": "https://auth.internal/token"}, "public host"),
        ({"token_url": "https://auth.local/token"}, "public host"),
        ({"token_url": "https://localhost/token"}, "public host"),
        ({"token_url": "https://auth.example.com/a/../token"}, "without dot segments"),
        ({"scopes": ["read", "read"]}, "declared more than once"),
        ({"scopes": "read"}, "collection of scope strings"),
        ({"apis": {}}, "at least one HTTP API"),
        ({"default_api": "missing"}, "default_api must name a declared HTTP API"),
        (
            {"client_id": secret_ref("shared"), "client_secret": secret_ref("shared")},
            "different secret references",
        ),
        ({"client_authentication": "private_key_jwt"}, "client_authentication"),
        ({"client_id_header": "x-client-id"}, "require client_authentication"),
        (
            {"client_authentication": "client_secret_post", "client_secret_header": "x-api-key"},
            "require client_authentication",
        ),
        (
            {"client_authentication": "client_secret_headers", "client_id_header": "x-client-id"},
            "needs client_id_header and client_secret_header",
        ),
        (
            {
                "client_authentication": "client_secret_headers",
                "client_id_header": "X-Key",
                "client_secret_header": "x-key",
            },
            "must differ",
        ),
        (
            {
                "client_authentication": "client_secret_headers",
                "client_id_header": "x-client-id",
                "client_secret_header": "x-api-key",
                "scopes": ["read"],
            },
            "cannot request scopes",
        ),
    ],
)
def test_invalid_declarations_are_rejected(overrides: dict[str, object], message: str) -> None:
    with pytest.raises(ValidationError, match=message):
        example(**overrides)


def test_client_values_may_be_sent_as_declared_headers() -> None:
    connection = example(
        client_authentication="client_secret_headers",
        client_id_header="X-Client-Id",
        client_secret_header="x-api-key",
    )
    [declaration] = connections_manifest((connection,))["connections"]

    assert (declaration["clientIdHeader"], declaration["clientSecretHeader"]) == (
        "X-Client-Id",
        "x-api-key",
    )
    assert declaration["clientAuthentication"] == "client_secret_headers"
    assert declaration["scopes"] == []


@pytest.mark.parametrize("authentication", ["client_secret_basic", "client_secret_post"])
def test_other_styles_publish_no_header_names(authentication: str) -> None:
    [declaration] = connections_manifest((example(client_authentication=authentication),))[
        "connections"
    ]

    assert "clientIdHeader" not in declaration
    assert "clientSecretHeader" not in declaration


@pytest.mark.parametrize(
    "name",
    [
        "Host",
        "content-length",
        "Accept",
        "Content-Type",
        "Proxy-Key",
        "X-Forwarded-Key",
        "X-SegmentStream-Key",
        "x key",
        "x-key:",
        "",
    ],
)
def test_token_request_headers_must_be_free_to_carry_a_value(name: str) -> None:
    with pytest.raises(ValidationError, match="cannot carry a client value"):
        example(
            client_authentication="client_secret_headers",
            client_id_header=name,
            client_secret_header="x-api-key",
        )


def test_xero_connection_needs_only_a_key_per_organisation() -> None:
    uk = XeroConnection(key="xero_uk")
    us = XeroConnection(key="xero_us", name="Xero US")

    assert isinstance(uk, ClientCredentialsConnection)
    assert (uk.name, uk.provider, us.name) == ("Xero", "xero", "Xero US")
    assert uk.token_url == "https://identity.xero.com/connect/token"
    assert uk.apis == {
        "accounting": "https://api.xero.com/api.xro/2.0/",
        "api": "https://api.xero.com/",
    }
    assert uk.default_api == "accounting"
    assert (uk.client_id.label, uk.client_secret.label) == ("Client ID", "Client secret")
    assert uk.client_id.name != us.client_id.name


@pytest.mark.parametrize(
    "override",
    [{"scopes": ["accounting.invoices.read"]}, {"client_secret": Secret()}, {"apis": {}}],
)
def test_xero_connection_fixes_its_endpoint_values_and_apis(override: dict[str, object]) -> None:
    with pytest.raises(ValidationError, match="XeroConnection accepts only key and name"):
        XeroConnection(key="xero", **override)


def test_inspection_writes_client_credentials_without_values(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    (tmp_path / "connections.py").write_text(
        "from segmentstream_connections import XeroConnection\n\n"
        'connections = (XeroConnection(key="xero_uk"),)\n',
        encoding="utf-8",
    )
    output_path = tmp_path / "manifest.json"
    monkeypatch.chdir(tmp_path)

    inspect_connections(output_path)

    manifest = json.loads(output_path.read_text(encoding="utf-8"))
    [declaration] = manifest["connections"]
    assert manifest["schemaVersion"] == 27
    assert declaration == {
        "type": "client_credentials",
        "key": "xero_uk",
        "name": "Xero",
        "provider": "xero",
        "tokenUrl": "https://identity.xero.com/connect/token",
        "clientIdSecret": {
            "type": "owned_secret",
            "name": declaration["clientIdSecret"]["name"],
            "label": "Client ID",
            "description": "From the custom connection at developer.xero.com.",
        },
        "clientSecretSecret": {
            "type": "owned_secret",
            "name": declaration["clientSecretSecret"]["name"],
            "label": "Client secret",
            "description": "Shown once in Xero.",
        },
        "scopes": [],
        "clientAuthentication": "client_secret_basic",
        "apis": {
            "accounting": "https://api.xero.com/api.xro/2.0/",
            "api": "https://api.xero.com/",
        },
        "defaultApi": "accounting",
    }


def test_airwallex_connection_logs_in_with_header_values() -> None:
    connection = AirwallexConnection(key="airwallex")
    other = AirwallexConnection(key="airwallex_eu", name="Airwallex EU", read_only=True)

    assert isinstance(connection, ClientCredentialsConnection)
    assert (connection.name, connection.provider, other.name) == (
        "Airwallex",
        "airwallex",
        "Airwallex EU",
    )
    assert connection.read_only is False
    assert other.read_only is True
    assert connection.token_url == "https://api.airwallex.com/api/v1/authentication/login"
    assert connection.client_authentication == "client_secret_headers"
    assert (connection.client_id_header, connection.client_secret_header) == (
        "x-client-id",
        "x-api-key",
    )
    assert connection.scopes == ()
    assert connection.apis == {"api": "https://api.airwallex.com/api/v1/"}
    assert connection.default_api is None
    assert (connection.client_id.label, connection.client_secret.label) == ("Client ID", "API key")
    assert "Settings > Developer > API keys" in (connection.client_secret.description or "")
    assert connection.client_id.name != other.client_id.name


@pytest.mark.parametrize(
    "override",
    [
        {"token_url": "https://api.sandbox.airwallex.com/api/v1/authentication/login"},
        {"client_secret_header": "x-secret"},
        {"client_authentication": "client_secret_post"},
        {"apis": {"api": "https://api.sandbox.airwallex.com/api/v1/"}},
    ],
)
def test_airwallex_connection_fixes_its_endpoint_headers_and_apis(
    override: dict[str, object],
) -> None:
    with pytest.raises(ValidationError, match="AirwallexConnection accepts only key and name"):
        AirwallexConnection(key="airwallex", **override)


def test_airwallex_sandbox_is_a_client_credentials_declaration() -> None:
    sandbox = ClientCredentialsConnection(
        key="airwallex_sandbox",
        name="Airwallex sandbox",
        provider="airwallex",
        token_url="https://api.sandbox.airwallex.com/api/v1/authentication/login",
        client_secret=Secret(label="API key"),
        client_authentication="client_secret_headers",
        client_id_header="x-client-id",
        client_secret_header="x-api-key",
        apis={"api": "https://api.sandbox.airwallex.com/api/v1/"},
    )

    assert sandbox.client_secret.label == "API key"


def test_inspection_writes_the_airwallex_login_without_values(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    (tmp_path / "connections.py").write_text(
        "from segmentstream_connections import AirwallexConnection\n\n"
        'connections = (AirwallexConnection(key="airwallex", read_only=True),)\n',
        encoding="utf-8",
    )
    output_path = tmp_path / "manifest.json"
    monkeypatch.chdir(tmp_path)

    inspect_connections(output_path)

    manifest = json.loads(output_path.read_text(encoding="utf-8"))
    [declaration] = manifest["connections"]
    assert manifest["schemaVersion"] == 27
    assert declaration == {
        "type": "client_credentials",
        "readOnly": True,
        "key": "airwallex",
        "name": "Airwallex",
        "provider": "airwallex",
        "tokenUrl": "https://api.airwallex.com/api/v1/authentication/login",
        "clientIdSecret": {
            "type": "owned_secret",
            "name": declaration["clientIdSecret"]["name"],
            "label": "Client ID",
            "description": "From the Airwallex web app > Settings > Developer > API keys.",
        },
        "clientSecretSecret": {
            "type": "owned_secret",
            "name": declaration["clientSecretSecret"]["name"],
            "label": "API key",
            "description": (
                "From the Airwallex web app > Settings > Developer > API keys; a scoped API "
                "key with Read permissions only is safest."
            ),
        },
        "scopes": [],
        "clientAuthentication": "client_secret_headers",
        "clientIdHeader": "x-client-id",
        "clientSecretHeader": "x-api-key",
        "apis": {"api": "https://api.airwallex.com/api/v1/"},
        "defaultApi": None,
    }


def test_the_token_may_be_sent_on_a_declared_header() -> None:
    connection = example(token_header="X-Example-Token")
    [declaration] = connections_manifest((connection,))["connections"]

    assert connection.token_header == "X-Example-Token"
    assert declaration["tokenHeader"] == "X-Example-Token"
    assert "tokenHeader" not in connections_manifest((example(),))["connections"][0]


@pytest.mark.parametrize(
    "name",
    [
        "Authorization",
        "authorization",
        "Host",
        "Cookie",
        "Proxy-Token",
        "X-Forwarded-Token",
        "X-SegmentStream-Token",
        "X-HTTP-Method-Override",
        "bad header",
        "",
    ],
)
def test_the_token_header_must_be_free_to_carry_the_token(name: str) -> None:
    with pytest.raises(ValidationError):
        example(token_header=name)


TENANT = "72f988bf-86f1-41af-91ab-2d7cd011db47"


def test_microsoft_teams_bot_connection_gets_bot_tokens_from_its_tenant() -> None:
    bot = MicrosoftTeamsBotConnection(key="teams_bot", tenant=TENANT.upper())
    other = MicrosoftTeamsBotConnection(key="support_bot", name="Support bot", tenant=TENANT)

    assert isinstance(bot, ClientCredentialsConnection)
    assert (bot.name, bot.provider, other.name) == (
        "Microsoft Teams bot",
        "microsoft-teams-bot",
        "Support bot",
    )
    assert bot.tenant == TENANT
    assert bot.token_url == f"https://login.microsoftonline.com/{TENANT}/oauth2/v2.0/token"
    assert bot.scopes == ("https://api.botframework.com/.default",)
    assert bot.client_authentication == "client_secret_post"
    assert bot.apis == {"connector": "https://smba.trafficmanager.net/"}
    assert bot.default_api == "connector"
    assert (bot.client_id.label, bot.client_secret.label) == ("Application ID", "Client secret")
    assert bot.client_id.name != other.client_id.name


@pytest.mark.parametrize("tenant", ["contoso.onmicrosoft.com", "Contoso.com", "botframework.com"])
def test_microsoft_teams_bot_connection_accepts_a_verified_domain(tenant: str) -> None:
    bot = MicrosoftTeamsBotConnection(key="teams_bot", tenant=tenant)

    assert bot.token_url == (
        f"https://login.microsoftonline.com/{tenant.lower()}/oauth2/v2.0/token"
    )


@pytest.mark.parametrize(
    "tenant",
    ["", "common", "organizations", "consumers", "72f988bf", "contoso/../common", "a b.com", 7],
)
def test_microsoft_teams_bot_connection_needs_one_tenant(tenant: object) -> None:
    with pytest.raises(ValidationError, match="tenant must be the Microsoft Entra tenant ID"):
        MicrosoftTeamsBotConnection(key="teams_bot", tenant=tenant)


@pytest.mark.parametrize(
    "override",
    [
        {"scopes": ["https://graph.microsoft.com/.default"]},
        {"token_url": TOKEN_URL},
        {"apis": {"v1": API}},
        {"client_secret": Secret()},
    ],
)
def test_microsoft_teams_bot_connection_fixes_its_endpoints(override: dict[str, object]) -> None:
    with pytest.raises(
        ValidationError, match="MicrosoftTeamsBotConnection accepts only key, name and tenant"
    ):
        MicrosoftTeamsBotConnection(key="teams_bot", tenant=TENANT, **override)


def test_microsoft_teams_bot_manifest_is_a_client_credentials_declaration() -> None:
    manifest = connections_manifest((MicrosoftTeamsBotConnection(key="teams_bot", tenant=TENANT),))

    [declaration] = manifest["connections"]  # type: ignore[index]
    assert manifest["schemaVersion"] == 27
    assert declaration == {
        "type": "client_credentials",
        "key": "teams_bot",
        "name": "Microsoft Teams bot",
        "provider": "microsoft-teams-bot",
        "tokenUrl": f"https://login.microsoftonline.com/{TENANT}/oauth2/v2.0/token",
        "clientIdSecret": {
            "type": "owned_secret",
            "name": declaration["clientIdSecret"]["name"],
            "label": "Application ID",
            "description": (
                "The Microsoft App ID of the Azure Bot: the Application (client) ID of its "
                "Entra application."
            ),
        },
        "clientSecretSecret": {
            "type": "owned_secret",
            "name": declaration["clientSecretSecret"]["name"],
            "label": "Client secret",
            "description": (
                "The Value of a client secret of the bot's Entra application, shown once in the "
                "Microsoft Entra admin center."
            ),
        },
        "scopes": ["https://api.botframework.com/.default"],
        "clientAuthentication": "client_secret_post",
        "apis": {"connector": "https://smba.trafficmanager.net/"},
        "defaultApi": "connector",
    }
