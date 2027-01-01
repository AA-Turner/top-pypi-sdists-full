import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from segmentstream_connections import (
    ApifyConnection,
    ApiKeyConnection,
    ApolloConnection,
    Bearer,
    BinancePayConnection,
    BtcPayConnection,
    ClientCredentialsConnection,
    CoinbaseBusinessConnection,
    CoinGateConnection,
    CRMChatConnection,
    DeelConnection,
    FolkConnection,
    MercuryConnection,
    NowPaymentsConnection,
    OAuth2Connection,
    ResendConnection,
    Scheme,
    Secret,
    StarlingConnection,
    StripeConnection,
    SupabaseConnection,
    TelegramBotConnection,
    TurnstileConnection,
    Value,
    WhatsAppBusinessConnection,
    WiseConnection,
    secret_ref,
    uses,
)
from segmentstream_connections._inspection import inspect_connections
from segmentstream_connections._verification import verification_manifest

SELLER_API = "https://api-seller.example.com/"


def ozon(**overrides: object) -> ApiKeyConnection:
    values: dict[str, object] = {
        "key": "ozon",
        "name": "Ozon Seller",
        "provider": "ozon",
        "headers": {
            "Client-Id": Secret(label="Client ID"),
            "Api-Key": Secret(label="API key", description="Seller API key."),
        },
        "apis": {"seller": SELLER_API},
    }
    return ApiKeyConnection(**(values | overrides))


def test_headers_and_query_values_become_owned_fields() -> None:
    connection = ozon(query={"lang": Secret()})

    assert [
        (item.field, item.location, item.name, item.secret.type) for item in connection.credentials
    ] == [
        ("client_id", "header", "Client-Id", "owned_secret"),
        ("api_key", "header", "Api-Key", "owned_secret"),
        ("lang", "query", "lang", "owned_secret"),
    ]
    assert connection.credentials[0].secret.label == "Client ID"
    assert connection.credentials[1].secret.description == "Seller API key."
    assert connection.credentials[2].secret.label == "lang"


def test_owned_values_bind_to_the_connection_key_and_field() -> None:
    first = ozon().credentials
    renamed = ozon(name="Ozon").credentials
    other = ozon(key="ozon_second").credentials

    assert [item.secret.name for item in first] == [item.secret.name for item in renamed]
    assert first[0].secret.name.endswith("-client-id")
    assert first[1].secret.name.endswith("-api-key")
    assert {item.secret.name for item in first}.isdisjoint(item.secret.name for item in other)


def test_shared_workspace_secrets_remain_supported() -> None:
    connection = ApiKeyConnection(
        key="wildberries",
        name="Wildberries",
        provider="wildberries",
        headers={"Authorization": secret_ref("wb-token")},
        apis={"statistics": "https://statistics-api.example.com"},
    )

    assert connection.credentials[0].secret.model_dump(exclude_none=True) == {
        "type": "secret",
        "name": "wb-token",
    }
    assert connection.apis == {"statistics": "https://statistics-api.example.com/"}


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"headers": {}}, "at least one header, query or path value"),
        ({"path": {"bot": Secret(), "key": Secret()}}, "at most one path value"),
        ({"path": {"bot/": Secret()}}, "path prefix 'bot/' is invalid"),
        ({"apis": {}}, "at least one HTTP API"),
        ({"headers": {"Host": Secret()}}, "cannot carry an API credential"),
        ({"headers": {"X-Forwarded-For": Secret()}}, "cannot carry an API credential"),
        ({"headers": {"Api-Key": Secret(), "api-key": Secret()}}, "unique regardless of case"),
        ({"query": {"api_key": Secret()}}, "distinct field keys: api_key"),
        ({"query": {"1key": Secret()}}, "query parameter '1key' is invalid"),
        ({"headers": {"--": Secret()}}, "does not form a valid field key"),
        ({"headers": {f"X-{'a' * 40}": Secret()}}, "does not form a valid field key"),
        ({"default_api": "missing"}, "default_api must name a declared HTTP API"),
        ({"apis": {"seller": "http://api-seller.example.com"}}, "absolute HTTPS URLs"),
        (
            {"headers": {"A": secret_ref("shared"), "B": secret_ref("shared")}},
            "different secret references",
        ),
        ({"headers": {f"H{index}": Secret() for index in range(9)}}, "at most 8 values"),
        ({"headers": {"Authorization": Value()}}, "must be a Secret"),
        ({"headers": {"Authorization": Bearer(Value())}}, "must be a Secret"),
        ({"path": {"bot": Value()}}, "must be a Secret"),
    ],
)
def test_invalid_declarations_are_rejected(overrides: dict[str, object], message: str) -> None:
    with pytest.raises(ValidationError, match=message):
        ozon(**overrides)


def test_values_are_configured_like_secrets_but_marked_not_sensitive() -> None:
    connection = ozon(
        headers={"Client-Id": Value(label="Client ID"), "Api-Key": Secret(label="API key")},
        query={"lang": Value()},
    )

    assert [
        (item.field, item.secret.type, item.secret.label, item.sensitive)
        for item in connection.credentials
    ] == [
        ("client_id", "owned_secret", "Client ID", False),
        ("api_key", "owned_secret", "API key", True),
        ("lang", "owned_secret", "lang", False),
    ]
    assert connection.credentials[0].secret.name == ozon().credentials[0].secret.name


def test_inspection_marks_values_that_are_not_sensitive(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    (tmp_path / "connections.py").write_text(
        """
from segmentstream_connections import ApiKeyConnection, Secret, Value

connections = (ApiKeyConnection(
    key="ozon",
    name="Ozon Seller",
    provider="ozon",
    headers={"Client-Id": Value(label="Client ID"), "Api-Key": Secret(label="API key")},
    apis={"seller": "https://api-seller.example.com"},
),)
""".lstrip(),
        encoding="utf-8",
    )
    output_path = tmp_path / "manifest.json"
    monkeypatch.chdir(tmp_path)

    inspect_connections(output_path)

    [declaration] = json.loads(output_path.read_text(encoding="utf-8"))["connections"]
    assert [credential.get("sensitive") for credential in declaration["credentials"]] == [
        False,
        None,
    ]


def test_authorization_header_can_carry_a_credential() -> None:
    connection = ozon(headers={"Authorization": Secret(label="API token")})

    assert connection.credentials[0].field == "authorization"


def test_inspection_writes_api_key_declarations_without_values(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    (tmp_path / "connections.py").write_text(
        """
from segmentstream_connections import ApiKeyConnection, Secret

connections = (ApiKeyConnection(
    key="ozon",
    name="Ozon Seller",
    provider="ozon",
    headers={"Client-Id": Secret(label="Client ID")},
    query={"api_key": Secret(label="API key")},
    apis={"seller": "https://api-seller.example.com"},
    default_api="seller",
),)
""".lstrip(),
        encoding="utf-8",
    )
    output_path = tmp_path / "manifest.json"
    monkeypatch.chdir(tmp_path)

    inspect_connections(output_path)

    manifest = json.loads(output_path.read_text(encoding="utf-8"))
    [declaration] = manifest["connections"]
    assert manifest["schemaVersion"] == 27
    assert declaration == {
        "type": "api_key",
        "key": "ozon",
        "name": "Ozon Seller",
        "provider": "ozon",
        "credentials": [
            {
                "field": "client_id",
                "location": "header",
                "name": "Client-Id",
                "secret": {
                    "type": "owned_secret",
                    "name": declaration["credentials"][0]["secret"]["name"],
                    "label": "Client ID",
                },
            },
            {
                "field": "api_key",
                "location": "query",
                "name": "api_key",
                "secret": {
                    "type": "owned_secret",
                    "name": declaration["credentials"][1]["secret"]["name"],
                    "label": "API key",
                },
            },
        ],
        "apis": {"seller": SELLER_API},
        "defaultApi": "seller",
    }


def test_apify_connection_needs_only_a_key() -> None:
    connection = ApifyConnection(key="apify")

    assert isinstance(connection, ApiKeyConnection)
    assert (connection.name, connection.provider) == ("Apify", "apify")
    assert connection.apis == {"v2": "https://api.apify.com/v2/"}
    [credential] = connection.credentials
    assert (credential.field, credential.location, credential.name) == ("token", "query", "token")
    assert credential.secret.type == "owned_secret"
    assert credential.secret.label == "API token"
    assert ApifyConnection(key="apify_eu", name="Apify EU").name == "Apify EU"


@pytest.mark.parametrize(
    "override",
    [
        {"provider": "other"},
        {"headers": {"Authorization": Secret()}},
        {"query": {"token": secret_ref("apify-token")}},
        {"apis": {"v2": "https://example.com/"}},
        {"default_api": "v2"},
    ],
)
def test_apify_connection_fixes_its_provider_values_and_api(override: dict[str, object]) -> None:
    with pytest.raises(ValidationError, match="accepts only key and name"):
        ApifyConnection(key="apify", **override)


def test_inspection_writes_apify_as_an_api_key_declaration(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    (tmp_path / "connections.py").write_text(
        "from segmentstream_connections import ApifyConnection\n\n"
        'connections = (ApifyConnection(key="apify"),)\n',
        encoding="utf-8",
    )
    output_path = tmp_path / "manifest.json"
    monkeypatch.chdir(tmp_path)

    inspect_connections(output_path)

    manifest = json.loads(output_path.read_text(encoding="utf-8"))
    [declaration] = manifest["connections"]
    assert manifest["schemaVersion"] == 27
    assert declaration == {
        "type": "api_key",
        "key": "apify",
        "name": "Apify",
        "provider": "apify",
        "credentials": [
            {
                "field": "token",
                "location": "query",
                "name": "token",
                "secret": {
                    "type": "owned_secret",
                    "name": declaration["credentials"][0]["secret"]["name"],
                    "label": "API token",
                    "description": "From Apify Console > Settings > API & Integrations.",
                },
            }
        ],
        "apis": {"v2": "https://api.apify.com/v2/"},
        "defaultApi": None,
    }


def test_bearer_headers_carry_their_scheme_and_keep_the_header_field_key() -> None:
    connection = ozon(headers={"Authorization": Bearer(Secret(label="API key"))})

    [credential] = connection.credentials
    assert (credential.field, credential.location, credential.name, credential.scheme) == (
        "authorization",
        "header",
        "Authorization",
        "Bearer",
    )
    assert credential.secret.type == "owned_secret"
    assert credential.secret.label == "API key"
    assert ozon(headers={"Authorization": Bearer(secret_ref("token"))}).credentials[
        0
    ].secret.model_dump(exclude_none=True) == {"type": "secret", "name": "token"}


def test_resend_connection_sends_its_key_as_a_bearer_token() -> None:
    connection = ResendConnection(key="resend")

    assert (connection.name, connection.provider) == ("Resend", "resend")
    assert connection.apis == {"api": "https://api.resend.com/"}
    [credential] = connection.credentials
    assert (credential.field, credential.name, credential.scheme) == (
        "authorization",
        "Authorization",
        "Bearer",
    )
    assert credential.secret.label == "API key"
    # The webhook signing secret only checks what Resend sends: it is no request value.
    assert list(connection.verification) == ["webhook_signing_secret"]
    assert connection.verification["webhook_signing_secret"].label == "Webhook signing secret"
    with pytest.raises(ValidationError, match="ResendConnection accepts only key and name"):
        ResendConnection(key="resend", apis={"api": "https://example.com/"})


def test_stripe_connection_sends_its_key_as_a_bearer_token() -> None:
    connection = StripeConnection(key="stripe")

    assert (connection.name, connection.provider) == ("Stripe", "stripe")
    assert connection.apis == {"v1": "https://api.stripe.com/v1/"}
    [credential] = connection.credentials
    assert (credential.field, credential.name, credential.scheme) == (
        "authorization",
        "Authorization",
        "Bearer",
    )
    assert credential.secret.label == "API key"
    # The webhook signing secret only checks what Stripe sends: it is no request value.
    assert list(connection.verification) == ["webhook_signing_secret"]
    assert connection.verification["webhook_signing_secret"].label == "Webhook signing secret"
    assert StripeConnection(key="stripe_eu", name="Stripe EU").name == "Stripe EU"
    with pytest.raises(ValidationError, match="StripeConnection accepts only key and name"):
        StripeConnection(key="stripe", provider="other")


def test_supabase_connection_sends_its_secret_key_on_the_apikey_header() -> None:
    connection = SupabaseConnection(key="supabase", project=" abcdefghijklmnopqrst ")

    assert (connection.name, connection.provider) == ("Supabase", "supabase")
    assert connection.project == "abcdefghijklmnopqrst"
    assert connection.apis == {"rest": "https://abcdefghijklmnopqrst.supabase.co/rest/v1/"}
    [credential] = connection.credentials
    # Supabase's secret keys are not JWTs, so they go on `apikey`, not `Authorization`.
    assert (credential.field, credential.name, credential.scheme) == ("apikey", "apikey", None)
    assert credential.secret.label == "Secret key"


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        ({}, "project must be the 20-character Supabase project ref"),
        ({"project": "https://abcdefghijklmnopqrst.supabase.co"}, "project ref"),
        ({"project": "abc"}, "20-character Supabase project ref"),
        ({"project": "Abcdefghijklmnopqrst"}, "project ref"),
        ({"project": "abc", "apis": {"rest": "https://example.com/"}}, "accepts only key"),
    ],
)
def test_supabase_connection_requires_only_a_project_ref(arguments, message) -> None:
    with pytest.raises(ValidationError, match=message):
        SupabaseConnection(key="supabase", **arguments)


def test_apollo_connection_sends_its_key_on_the_x_api_key_header() -> None:
    connection = ApolloConnection(key="apollo")

    assert (connection.name, connection.provider) == ("Apollo", "apollo")
    assert connection.apis == {"v1": "https://api.apollo.io/api/v1/"}
    [credential] = connection.credentials
    assert (credential.field, credential.name, credential.scheme) == (
        "x_api_key",
        "x-api-key",
        None,
    )
    assert credential.secret.label == "API key"
    with pytest.raises(ValidationError, match="ApolloConnection accepts only key and name"):
        ApolloConnection(key="apollo", query={"api_key": secret_ref("apollo")})


def test_whatsapp_connection_has_only_a_manual_bearer_token() -> None:
    connection = WhatsAppBusinessConnection(key="whatsapp")

    assert (connection.name, connection.provider) == ("WhatsApp Business", "whatsapp")
    assert connection.apis == {
        "graph": "https://graph.facebook.com/v26.0/",
        "media": "https://lookaside.fbsbx.com/",
    }
    assert connection.default_api == "graph"
    [credential] = connection.credentials
    assert (credential.field, credential.location, credential.name, credential.scheme) == (
        "authorization",
        "header",
        "Authorization",
        "Bearer",
    )
    assert credential.secret.type == "owned_secret"
    assert credential.secret.label == "System user access token"
    assert connection.query == {}
    assert connection.path == {}
    assert WhatsAppBusinessConnection(key="support", name="Support").name == "Support"


@pytest.mark.parametrize(
    "overrides",
    [
        {"provider": "meta"},
        {"apis": {"graph": "https://example.com/"}},
        {"default_api": "media"},
        {"headers": {"Authorization": secret_ref("other")}},
        {"query": {"app_secret": Secret()}},
        {"path": {"token": Secret()}},
        {"app_secret": secret_ref("meta-app-secret")},
        {"token": "a-raw-token"},
    ],
)
def test_whatsapp_rejects_host_auth_and_app_secret_overrides(overrides: dict) -> None:
    with pytest.raises(ValidationError, match="WhatsAppBusinessConnection accepts only"):
        WhatsAppBusinessConnection(key="whatsapp", **overrides)


def test_telegram_bot_connection_sends_its_token_in_the_path() -> None:
    connection = TelegramBotConnection(key="telegram")

    assert (connection.name, connection.provider) == ("Telegram Bot", "telegram")
    assert connection.apis == {
        "bot": "https://api.telegram.org/",
        "file": "https://api.telegram.org/file/",
    }
    assert connection.default_api == "bot"
    assert "token" not in connection.model_dump()
    [credential] = connection.credentials
    assert (credential.field, credential.location, credential.name, credential.scheme) == (
        "bot",
        "path",
        "bot",
        None,
    )
    assert credential.secret.type == "owned_secret"
    assert credential.secret.label == "Bot token"
    assert TelegramBotConnection(key="ops_bot", name="Ops bot").name == "Ops bot"
    with pytest.raises(
        ValidationError, match="TelegramBotConnection accepts only key, name and token"
    ):
        TelegramBotConnection(key="telegram", path={"bot": secret_ref("telegram")})


def test_inspection_writes_the_agent_init_workspace_secret_reference(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    (tmp_path / "connections.py").write_text(
        "from segmentstream_connections import TelegramBotConnection, secret_ref\n"
        "connections = ()\n"
        'connections = (*connections, TelegramBotConnection(key="telegram",\n'
        '    token=secret_ref("agent-telegram-token")))\n',
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    output = tmp_path / "manifest.json"
    inspect_connections(output)
    manifest = json.loads(output.read_text())
    [declaration] = manifest["connections"]
    assert manifest["schemaVersion"] == 27
    assert declaration["credentials"][0]["secret"] == {
        "type": "secret",
        "name": "agent-telegram-token",
    }


def test_telegram_accepts_a_workspace_secret_reference_without_changing_provider_apis() -> None:
    connection = TelegramBotConnection(key="telegram", token=secret_ref("agent-telegram-token"))
    [credential] = connection.credentials
    assert credential.secret.type == "secret"
    assert credential.secret.name == "agent-telegram-token"
    assert (credential.field, credential.location, credential.name) == ("bot", "path", "bot")
    assert connection.apis == {
        "bot": "https://api.telegram.org/",
        "file": "https://api.telegram.org/file/",
    }
    assert connection.default_api == "bot"
    assert connection.token is not None and connection.token.name == "agent-telegram-token"
    assert "token" not in connection.model_dump()


@pytest.mark.parametrize("token", ["123:secret", Secret(label="Bot token"), None, {}])
def test_telegram_rejects_token_values_and_owned_inputs_as_references(token: object) -> None:
    with pytest.raises(ValidationError, match="token must be a workspace secret_ref"):
        TelegramBotConnection(key="telegram", token=token)


def test_inspection_writes_a_path_value_from_schema_14(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    (tmp_path / "connections.py").write_text(
        "from segmentstream_connections import TelegramBotConnection\n\n"
        'connections = (TelegramBotConnection(key="telegram"),)\n',
        encoding="utf-8",
    )
    output_path = tmp_path / "manifest.json"
    monkeypatch.chdir(tmp_path)

    inspect_connections(output_path)

    manifest = json.loads(output_path.read_text(encoding="utf-8"))
    [declaration] = manifest["connections"]
    assert manifest["schemaVersion"] == 27
    assert declaration == {
        "type": "api_key",
        "key": "telegram",
        "name": "Telegram Bot",
        "provider": "telegram",
        "credentials": [
            {
                "field": "bot",
                "location": "path",
                "name": "bot",
                "secret": {
                    "type": "owned_secret",
                    "name": declaration["credentials"][0]["secret"]["name"],
                    "label": "Bot token",
                    "description": "From @BotFather; looks like 123456789:AA...",
                },
            }
        ],
        "apis": {"bot": "https://api.telegram.org/", "file": "https://api.telegram.org/file/"},
        "defaultApi": "bot",
    }


def test_inspection_writes_a_header_scheme_only_when_declared(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    (tmp_path / "connections.py").write_text(
        "from segmentstream_connections import ApifyConnection, ResendConnection\n\n"
        'connections = (ResendConnection(key="resend"), ApifyConnection(key="apify"))\n',
        encoding="utf-8",
    )
    output_path = tmp_path / "manifest.json"
    monkeypatch.chdir(tmp_path)

    inspect_connections(output_path)

    resend, apify = json.loads(output_path.read_text(encoding="utf-8"))["connections"]
    assert resend["credentials"] == [
        {
            "field": "authorization",
            "location": "header",
            "name": "Authorization",
            "scheme": "Bearer",
            "secret": {
                "type": "owned_secret",
                "name": resend["credentials"][0]["secret"]["name"],
                "label": "API key",
                "description": "From Resend > API Keys; starts with re_.",
            },
        },
    ]
    assert resend["verification"] == [
        {
            "field": "webhook_signing_secret",
            "secret": {
                "type": "owned_secret",
                "name": resend["verification"][0]["secret"]["name"],
                "label": "Webhook signing secret",
                "description": (
                    "From Resend > Webhooks > your endpoint; starts with whsec_. Only a webhook "
                    "that names this connection reads it."
                ),
            },
        }
    ]
    assert "scheme" not in apify["credentials"][0]
    assert "verification" not in apify


@pytest.mark.parametrize(
    ("preset", "name", "provider", "apis", "label"),
    [
        (
            DeelConnection,
            "Deel",
            "deel",
            {"rest": "https://api.letsdeel.com/rest/"},
            "Organization API token",
        ),
        (
            MercuryConnection,
            "Mercury",
            "mercury",
            {"v1": "https://api.mercury.com/api/v1/"},
            "API token",
        ),
        (
            StarlingConnection,
            "Starling",
            "starling",
            {"v2": "https://api.starlingbank.com/api/v2/"},
            "Personal access token",
        ),
        (
            WiseConnection,
            "Wise",
            "wise",
            {"api": "https://api.wise.com/"},
            "Personal API token",
        ),
    ],
)
def test_finance_connections_send_bearer_tokens(preset, name, provider, apis, label) -> None:
    connection = preset(key=provider)

    assert (connection.name, connection.provider) == (name, provider)
    assert connection.apis == apis
    [credential] = connection.credentials
    assert (credential.field, credential.location, credential.name, credential.scheme) == (
        "authorization",
        "header",
        "Authorization",
        "Bearer",
    )
    assert credential.secret.type == "owned_secret"
    assert credential.secret.label == label
    assert preset(key=provider, name="Finance account").name == "Finance account"
    with pytest.raises(ValidationError, match=f"{preset.__name__} accepts only key and name"):
        preset(key=provider, apis={"api": "https://example.com/"})


@pytest.mark.parametrize(
    "override",
    [
        {"provider": "other"},
        {"headers": {"Authorization": Secret()}},
        {"query": {"token": secret_ref("deel-token")}},
        {"apis": {"rest": "https://api-staging.letsdeel.com/rest/"}},
        {"default_api": "rest"},
    ],
)
def test_deel_connection_fixes_its_provider_credentials_and_api(override) -> None:
    with pytest.raises(ValidationError, match="accepts only key and name"):
        DeelConnection(key="deel", **override)


def test_inspection_writes_deel_as_a_bearer_api_key_declaration(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    (tmp_path / "connections.py").write_text(
        "from segmentstream_connections import DeelConnection\n\n"
        'connections = (DeelConnection(key="deel"),)\n',
        encoding="utf-8",
    )
    output_path = tmp_path / "manifest.json"
    monkeypatch.chdir(tmp_path)

    inspect_connections(output_path)

    manifest = json.loads(output_path.read_text(encoding="utf-8"))
    [declaration] = manifest["connections"]
    assert manifest["schemaVersion"] == 27
    assert declaration == {
        "type": "api_key",
        "key": "deel",
        "name": "Deel",
        "provider": "deel",
        "credentials": [
            {
                "field": "authorization",
                "location": "header",
                "name": "Authorization",
                "scheme": "Bearer",
                "secret": {
                    "type": "owned_secret",
                    "name": declaration["credentials"][0]["secret"]["name"],
                    "label": "Organization API token",
                    "description": (
                        "A Deel organization admin creates an Organization token in Developer "
                        "Center (More > Developer > Access Tokens). Recommended read-only scopes: "
                        "accounting:read, invoice-adjustments:read and contracts:read."
                    ),
                },
            }
        ],
        "apis": {"rest": "https://api.letsdeel.com/rest/"},
        "defaultApi": None,
    }


def test_scheme_headers_carry_any_authentication_scheme() -> None:
    connection = ozon(headers={"Authorization": Scheme("Token", Secret(label="API token"))})

    [credential] = connection.credentials
    assert (credential.field, credential.location, credential.name, credential.scheme) == (
        "authorization",
        "header",
        "Authorization",
        "Token",
    )
    assert credential.secret.label == "API token"


@pytest.mark.parametrize("scheme", ["", "Token value", "Token:", "1Token", "T" * 33])
def test_scheme_must_be_one_authentication_scheme_token(scheme: str) -> None:
    with pytest.raises(ValidationError, match="one HTTP authentication scheme"):
        Scheme(scheme, Secret())


def test_scheme_headers_refuse_values() -> None:
    with pytest.raises(ValidationError, match="must be a Secret"):
        ozon(headers={"X-Key": Scheme("Token", Value())})


def test_inspection_writes_a_declared_scheme(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    (tmp_path / "connections.py").write_text(
        "from segmentstream_connections import ApiKeyConnection, Scheme, Secret\n\n"
        "connections = (\n"
        "    ApiKeyConnection(\n"
        '        key="coingate",\n'
        '        name="CoinGate",\n'
        '        provider="coingate",\n'
        '        headers={"Authorization": Scheme("Token", Secret(label="API token"))},\n'
        '        apis={"v2": "https://api.coingate.com/v2/"},\n'
        "    ),\n"
        ")\n",
        encoding="utf-8",
    )
    output_path = tmp_path / "manifest.json"
    monkeypatch.chdir(tmp_path)

    inspect_connections(output_path)

    [coingate] = json.loads(output_path.read_text(encoding="utf-8"))["connections"]
    assert coingate["credentials"][0] == {
        "field": "authorization",
        "location": "header",
        "name": "Authorization",
        "scheme": "Token",
        "secret": coingate["credentials"][0]["secret"],
    }


@pytest.mark.parametrize(
    ("sandbox", "api"),
    [(False, "https://api.nowpayments.io/v1/"), (True, "https://api-sandbox.nowpayments.io/v1/")],
)
def test_nowpayments_connection_sends_its_key_on_the_x_api_key_header(sandbox, api) -> None:
    connection = NowPaymentsConnection(key="nowpayments", sandbox=sandbox)

    assert (connection.name, connection.provider, connection.sandbox) == (
        "NOWPayments",
        "nowpayments",
        sandbox,
    )
    assert connection.apis == {"v1": api}
    [credential] = connection.credentials
    assert (credential.field, credential.name, credential.scheme) == (
        "x_api_key",
        "x-api-key",
        None,
    )
    assert credential.secret.label == "API key"
    assert list(connection.verification) == ["ipn_secret"]
    assert connection.verification["ipn_secret"].label == "IPN secret key"


@pytest.mark.parametrize(
    ("sandbox", "api"),
    [(False, "https://api.coingate.com/v2/"), (True, "https://api-sandbox.coingate.com/v2/")],
)
def test_coingate_connection_sends_its_token_with_the_token_scheme(sandbox, api) -> None:
    connection = CoinGateConnection(key="coingate", sandbox=sandbox)

    assert (connection.name, connection.provider) == ("CoinGate", "coingate")
    assert connection.apis == {"v2": api}
    [credential] = connection.credentials
    assert (credential.field, credential.name, credential.scheme) == (
        "authorization",
        "Authorization",
        "Token",
    )
    assert credential.secret.label == "API token"


@pytest.mark.parametrize("preset", [NowPaymentsConnection, CoinGateConnection])
@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        ({"apis": {"v1": "https://example.com/"}}, "accepts only key, name and sandbox"),
        ({"provider": "other"}, "accepts only key, name and sandbox"),
        ({"sandbox": "yes"}, "sandbox must be True or False"),
    ],
)
def test_gateway_presets_accept_only_a_key_a_name_and_sandbox(preset, arguments, message) -> None:
    with pytest.raises(ValidationError, match=message):
        preset(key="gateway", **arguments)


def test_btcpay_connection_reaches_the_greenfield_api_of_its_server() -> None:
    connection = BtcPayConnection(key="btcpay", server=" https://pay.example.com/ ")

    assert (connection.name, connection.provider) == ("BTCPay Server", "btcpay")
    assert connection.server == "https://pay.example.com"
    assert connection.apis == {"api": "https://pay.example.com/api/v1/"}
    [credential] = connection.credentials
    assert (credential.field, credential.name, credential.scheme) == (
        "authorization",
        "Authorization",
        "token",
    )
    assert credential.secret.label == "API key"
    # A server served under a path keeps it.
    assert BtcPayConnection(key="btcpay", server="https://example.com/btcpay").apis == {
        "api": "https://example.com/btcpay/api/v1/"
    }


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        ({}, "server must be the BTCPay Server's public HTTPS address"),
        ({"server": "http://pay.example.com"}, "public HTTPS address"),
        ({"server": "pay.example.com"}, "public HTTPS address"),
        ({"server": "https://pay.example.com/?store=1"}, "without a query"),
        ({"server": "https://user:secret@pay.example.com"}, "without a query or credentials"),
        (
            {"server": "https://pay.example.com", "apis": {"api": "https://example.com/"}},
            "accepts only key, name and server",
        ),
    ],
)
def test_btcpay_connection_requires_only_a_public_https_server(arguments, message) -> None:
    with pytest.raises(ValidationError, match=message):
        BtcPayConnection(key="btcpay", **arguments)


def _timestamp_only() -> object:
    from segmentstream_connections.signing import Signing, Timestamp

    return Signing(headers={"X-Timestamp": Timestamp()})


def _signed_connection(**overrides: object) -> ApiKeyConnection:
    from segmentstream_connections.signing import (
        Body,
        Concat,
        Credential,
        Encode,
        Hmac,
        Signing,
        Timestamp,
    )

    arguments: dict[str, object] = {
        "key": "exchange",
        "name": "Exchange",
        "provider": "exchange",
        "apis": {"api": "https://api.exchange.example/"},
        "headers": {"X-Api-Key": Secret(label="API key")},
        "signing": Signing(
            secrets={"api_secret": Secret(label="API secret")},
            headers={"X-Timestamp": Timestamp()},
            query={
                "signature": Encode(
                    "hex",
                    Hmac(
                        "sha256",
                        Credential("api_secret"),
                        Concat(Timestamp(), Credential("X-Api-Key"), Body()),
                    ),
                )
            },
        ),
    }
    arguments.update(overrides)
    return ApiKeyConnection(**arguments)  # type: ignore[arg-type]


def test_read_only_connection_signs_http_date_and_request_target() -> None:
    from segmentstream_connections._inspection import connections_manifest
    from segmentstream_connections.signing import (
        Concat,
        Credential,
        Encode,
        Hmac,
        Method,
        RequestTarget,
        Signing,
        Timestamp,
    )

    date = Timestamp("http-date")
    request_line = Concat("date: ", date, "\n", Method(), " ", RequestTarget(), " HTTP/1.1")
    connection = ApiKeyConnection(
        key="supplier",
        name="Supplier orders",
        provider="supplier",
        apis={"orders": "https://api.example.com/orders/"},
        read_only=True,
        signing=Signing(
            secrets={"key": Secret(label="Signing key")},
            headers={
                "Date": date,
                "Authorization": Encode("base64", Hmac("sha256", Credential("key"), request_line)),
            },
        ),
    )
    [manifest] = connections_manifest((connection,))["connections"]
    headers = manifest["signing"]["headers"]
    assert headers["Date"] == {"op": "timestamp", "unit": "http-date"}
    assert headers["Authorization"]["value"]["value"]["parts"] == [
        "date: ",
        headers["Date"],
        "\n",
        {"op": "method"},
        " ",
        {"op": "request_target"},
        " HTTP/1.1",
    ]


def test_signing_declares_values_computed_for_each_request() -> None:
    from segmentstream_connections._inspection import connections_manifest

    connection = _signed_connection()

    assert [(item.field, item.location, item.name) for item in connection.credentials] == [
        ("x_api_key", "header", "X-Api-Key"),
        ("api_secret", "signing", "api_secret"),
    ]
    manifest = json.loads(json.dumps(connections_manifest((connection,))))

    assert manifest["schemaVersion"] == 27
    [declared] = manifest["connections"]
    assert declared["credentials"][1] == {
        "field": "api_secret",
        "location": "signing",
        "name": "api_secret",
        "secret": {
            "type": "owned_secret",
            "name": declared["credentials"][1]["secret"]["name"],
            "label": "API secret",
        },
    }
    assert declared["signing"] == {
        "headers": {"X-Timestamp": {"op": "timestamp", "unit": "seconds"}},
        "query": {
            "signature": {
                "op": "encode",
                "encoding": "hex",
                "value": {
                    "op": "hmac",
                    "algorithm": "sha256",
                    "key": {"op": "credential", "field": "api_secret"},
                    "value": {
                        "op": "concat",
                        "parts": [
                            {"op": "timestamp", "unit": "seconds"},
                            {"op": "credential", "field": "x_api_key"},
                            {"op": "body"},
                        ],
                    },
                },
            }
        },
    }
    # A connection without signing writes nothing new.
    unsigned = connections_manifest((_signed_connection(signing=None),))
    assert "signing" not in unsigned["connections"][0]  # type: ignore[index]


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        (
            {"public": True, "headers": {}, "signing": _timestamp_only()},
            "public connections cannot sign requests",
        ),
        (
            {"headers": {"X-Api-Key": Secret(), "x-timestamp": Secret()}},
            "already carries a configured value",
        ),
        ({"query": {"signature": Secret()}}, "already carries a configured value"),
        ({"headers": {}}, "does not declare: x_api_key"),
    ],
)
def test_signing_places_values_only_where_nothing_else_does(overrides, message) -> None:
    with pytest.raises(ValidationError, match=message):
        _signed_connection(**overrides)


def test_signing_refuses_bytes_placements_and_unbounded_expressions() -> None:
    from segmentstream_connections.signing import (
        Body,
        Concat,
        Credential,
        Hmac,
        Nonce,
        Signing,
        Timestamp,
    )

    with pytest.raises(ValidationError, match="gives bytes"):
        Signing(headers={"X-Sig": Hmac("sha256", Credential("k"), Body())})
    with pytest.raises(ValidationError, match="at least one"):
        Signing()
    with pytest.raises(ValidationError, match="at most 8"):
        Signing(query={f"p{index}": "x" for index in range(9)})
    nested: object = "x"
    for _ in range(8):
        nested = Concat(nested)  # type: ignore[arg-type]
    with pytest.raises(ValidationError, match="nested more than 8"):
        Signing(headers={"X-Deep": nested})  # type: ignore[dict-item]
    for name in ("Secret-Key", "api__secret", "api_secret_"):
        with pytest.raises(ValidationError, match="lowercase with underscores"):
            Signing(secrets={name: Secret()}, headers={"X-Time": Timestamp()})
    with pytest.raises(ValueError, match="from 8 to 64"):
        Nonce(4)
    with pytest.raises(ValueError, match="md5, sha1, sha256 or sha512"):
        Hmac("md4", "k", "v")  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="signing expression"):
        Concat(42)  # type: ignore[arg-type]


def test_signing_over_values_declares_md5_query_values_and_replace() -> None:
    from segmentstream_connections._inspection import connections_manifest
    from segmentstream_connections.signing import (
        Concat,
        Credential,
        Encode,
        Expression,
        Hash,
        Path,
        QueryValues,
        Replace,
        Signing,
    )

    def md5(value: Expression) -> Encode:
        return Encode("hex", Hash("md5", value))

    connection = ApiKeyConnection(
        key="alta_report",
        name="Alta report",
        provider="alta-report",
        apis={"api": "https://report.alta.ru/api/"},
        query={"apikey": Secret(label="API key")},
        signing=Signing(
            secrets={"secret": Secret(label="Secret")},
            query={
                "hash": md5(
                    Concat(
                        Replace(Replace(Path(), "/api/v", ""), "/", ""),
                        QueryValues(exclude=["apikey"]),
                        md5(Credential("apikey")),
                        md5(Credential("secret")),
                    )
                )
            },
        ),
    )

    assert [(item.field, item.location) for item in connection.credentials] == [
        ("apikey", "query"),
        ("secret", "signing"),
    ]
    [declared] = json.loads(json.dumps(connections_manifest((connection,))))["connections"]

    def hex_md5(value: object) -> object:
        return {
            "op": "encode",
            "encoding": "hex",
            "value": {"op": "hash", "algorithm": "md5", "value": value},
        }

    assert declared["signing"] == {
        "query": {
            "hash": hex_md5(
                {
                    "op": "concat",
                    "parts": [
                        {
                            "op": "replace",
                            "value": {
                                "op": "replace",
                                "value": {"op": "path"},
                                "old": "/api/v",
                                "new": "",
                            },
                            "old": "/",
                            "new": "",
                        },
                        {"op": "query_values", "exclude": ["apikey"]},
                        hex_md5({"op": "credential", "field": "apikey"}),
                        hex_md5({"op": "credential", "field": "secret"}),
                    ],
                }
            )
        }
    }
    assert QueryValues().manifest() == {"op": "query_values"}


@pytest.mark.parametrize(
    ("build", "message"),
    [
        (lambda s: s.QueryValues(exclude="apikey"), "not one name"),
        (lambda s: s.QueryValues(exclude=[""]), "up to 128 characters"),
        (lambda s: s.QueryValues(exclude=["x" * 129]), "up to 128 characters"),
        (lambda s: s.QueryValues(exclude=[f"p{i}" for i in range(17)]), "at most 16"),
        (lambda s: s.Replace(s.Path(), "", "x"), "1 to 256 characters"),
        (lambda s: s.Replace(s.Path(), "/", "x" * 257), "at most 256 characters"),
        (lambda s: s.Replace(s.Body(), "a", "b"), "Replace takes text"),
    ],
)
def test_values_signing_refuses_what_the_backend_refuses(build, message) -> None:
    from segmentstream_connections import signing

    with pytest.raises(ValueError, match=message):
        build(signing)


def test_binance_pay_connection_signs_each_request() -> None:
    connection = BinancePayConnection(key="binance_pay")

    assert (connection.name, connection.provider) == ("Binance Pay", "binance-pay")
    assert connection.apis == {"api": "https://bpay.binanceapi.com/"}
    assert [(item.field, item.location) for item in connection.credentials] == [
        ("binancepay_certificate_sn", "header"),
        ("secret_key", "signing"),
    ]
    assert connection.signing is not None
    manifest = connection.signing.manifest()
    assert list(manifest["headers"]) == [  # type: ignore[call-overload]
        "BinancePay-Timestamp",
        "BinancePay-Nonce",
        "BinancePay-Signature",
    ]
    with pytest.raises(ValidationError, match="accepts only key and name"):
        BinancePayConnection(key="binance_pay", signing=None)


def test_jwt_signs_with_numbers_and_offsets() -> None:
    from segmentstream_connections.signing import (
        Concat,
        Credential,
        Jwt,
        Method,
        Nonce,
        Number,
        Path,
        Timestamp,
    )

    token = Jwt(
        "ES256",
        Credential("private_key"),
        header={"kid": Credential("key_name"), "nonce": Nonce(32, "hex")},
        claims={
            "sub": Credential("key_name"),
            "exp": Number(Timestamp(offset=120)),
            "uri": Concat(Method(), " ", Path()),
        },
    )

    assert token.manifest() == {
        "op": "jwt",
        "algorithm": "ES256",
        "key": {"op": "credential", "field": "private_key"},
        "header": {
            "kid": {"op": "credential", "field": "key_name"},
            "nonce": {"op": "nonce", "length": 32, "alphabet": "hex"},
        },
        "claims": {
            "sub": {"op": "credential", "field": "key_name"},
            "exp": {"op": "number", "value": {"op": "timestamp", "unit": "seconds", "offset": 120}},
            "uri": {"op": "concat", "parts": [{"op": "method"}, " ", {"op": "path"}]},
        },
    }
    assert Timestamp().manifest() == {"op": "timestamp", "unit": "seconds"}


@pytest.mark.parametrize(
    ("build", "message"),
    [
        (lambda s: s.Jwt("RS256", "k", claims={"a": "b"}), "ES256 or EdDSA"),  # type: ignore[arg-type]
        (lambda s: s.Jwt("ES256", "k", claims={}), "at least one claim"),
        (lambda s: s.Jwt("ES256", "k", header={"alg": "none"}, claims={"a": "b"}), "alg and typ"),
        (lambda s: s.Jwt("ES256", "k", claims={"bad name": "x"}), "is invalid"),
        (lambda s: s.Jwt("ES256", s.Body(), claims={"a": "b"}), "key is text"),
        (lambda s: s.Number(s.Body()), "Number takes text"),
        (lambda s: s.Timestamp(offset=86_401), "within a day"),
    ],
)
def test_jwt_refuses_what_the_backend_refuses(build, message) -> None:
    from segmentstream_connections import signing

    with pytest.raises(ValueError, match=message):
        build(signing)


def test_coinbase_business_connection_signs_each_request_with_a_jwt() -> None:
    connection = CoinbaseBusinessConnection(key="coinbase_business")

    assert (connection.name, connection.provider) == ("Coinbase Business", "coinbase-business")
    assert connection.apis == {"api": "https://api.coinbase.com/"}
    assert [(item.field, item.location) for item in connection.credentials] == [
        ("key_name", "signing"),
        ("private_key", "signing"),
    ]
    assert connection.signing is not None
    [authorization] = connection.signing.manifest()["headers"].items()  # type: ignore[union-attr]
    assert authorization[0] == "Authorization"
    assert authorization[1]["parts"][1]["algorithm"] == "ES256"  # type: ignore[index]
    with pytest.raises(ValidationError, match="accepts only key and name"):
        CoinbaseBusinessConnection(key="coinbase_business", apis={"api": "https://example.com/"})


def test_verification_values_check_what_the_provider_sends_and_are_never_sent() -> None:
    connection = ApiKeyConnection(
        key="acme",
        name="Acme",
        provider="acme",
        headers={"Authorization": Bearer(Secret(label="API key"))},
        apis={"api": "https://api.acme.example/"},
        verification={"webhook_signing_secret": Secret(label="Webhook signing secret")},
    )

    assert [credential.field for credential in connection.credentials] == ["authorization"]
    [entry] = verification_manifest(connection.key, connection.verification)
    assert entry["field"] == "webhook_signing_secret"
    assert entry["secret"]["type"] == "owned_secret"
    assert entry["secret"]["name"].endswith("-webhook-signing-secret")


@pytest.mark.parametrize("name", ["Webhook", "webhook__secret", "webhook_secret_", "1secret"])
def test_verification_values_are_named_by_their_field_key(name: str) -> None:
    with pytest.raises(ValidationError, match="lowercase with underscores"):
        ApiKeyConnection(
            key="acme",
            name="Acme",
            provider="acme",
            headers={"Authorization": Bearer(Secret())},
            apis={"api": "https://api.acme.example/"},
            verification={name: Secret()},
        )


def test_a_connection_with_verification_values_alone_cannot_be_called() -> None:
    turnstile = TurnstileConnection(key="turnstile")

    assert (turnstile.credentials, turnstile.apis) == ((), {})
    assert list(turnstile.verification) == ["secret_key"]
    with pytest.raises(ValidationError, match="has no apis: it cannot be called"):
        ApiKeyConnection(
            key="acme",
            name="Acme",
            provider="acme",
            apis={"api": "https://api.acme.example/"},
            verification={"webhook_signing_secret": Secret()},
        )
    with pytest.raises(ValidationError, match="at least one header, query or path value"):
        ApiKeyConnection(key="acme", name="Acme", provider="acme", apis={})
    with pytest.raises(ValidationError, match="at least one HTTP API"):
        ApiKeyConnection(
            key="acme", name="Acme", provider="acme", headers={"X-Key": Secret()}, apis={}
        )


def test_a_verification_value_is_a_secret_named_apart_or_one_the_connection_holds() -> None:
    def declare(verification: dict[str, object]) -> ApiKeyConnection:
        return ApiKeyConnection(
            key="acme",
            name="Acme",
            provider="acme",
            headers={"X-Api-Secret": Secret(), "X-Account": Value()},
            apis={"api": "https://api.acme.example/"},
            verification=verification,  # type: ignore[arg-type]
        )

    with pytest.raises(ValidationError, match="must be a Secret"):
        declare({"account": Value()})
    with pytest.raises(ValidationError, match="named apart"):
        declare({"x_api_secret": Secret()})
    with pytest.raises(ValidationError, match="not a secret of this connection"):
        declare({"webhook_secret": uses("x_account")})
    assert verification_manifest(
        "acme", declare({"webhook": uses("x_api_secret")}).verification
    ) == [{"field": "webhook", "uses": "x_api_secret"}]


def test_oauth_and_client_credentials_connections_use_their_client_secret() -> None:
    oauth = OAuth2Connection(
        key="hubspot_own",
        name="HubSpot",
        provider="hubspot",
        authorization_url="https://app.hubspot.com/oauth/authorize",
        token_url="https://api.hubapi.com/oauth/v1/token",
        client_id=Secret(),
        client_secret=Secret(),
        scopes=["crm.objects.contacts.read"],
        verification={"webhook_secret": uses("client_secret")},
    )

    assert verification_manifest(oauth.key, oauth.verification) == [
        {"field": "webhook_secret", "uses": "client_secret"}
    ]
    with pytest.raises(ValidationError, match="not a secret of this connection"):
        ClientCredentialsConnection(
            key="acme",
            name="Acme",
            provider="acme",
            token_url="https://auth.acme.example/token",
            apis={"api": "https://api.acme.example/"},
            verification={"webhook_secret": uses("client_id")},
        )


@pytest.mark.parametrize(
    ("preset", "provider", "base_url"),
    [
        (FolkConnection, "folk", "https://api.folk.app/v1/"),
        (CRMChatConnection, "crmchat", "https://api.crmchat.ai/v1/"),
    ],
)
def test_crm_presets_use_a_bearer_key_on_the_provider_api(preset, provider, base_url):
    connection = preset(key="migration", read_only=True)
    assert connection.provider == provider
    assert connection.apis == {"v1": base_url}
    assert connection.read_only
    (credential,) = connection.credentials
    assert (credential.location, credential.name, credential.scheme) == (
        "header",
        "Authorization",
        "Bearer",
    )
    assert credential.sensitive
    with pytest.raises(ValidationError, match="accepts only key and name"):
        preset(key="migration", apis={"v1": "https://example.com/"})


def test_personal_telegram_bot_uses_owner_grants():
    from segmentstream_connections._inspection import connections_manifest

    bot = TelegramBotConnection(key="my_bot", owner="user", read_only=True)
    declaration = connections_manifest((bot,))["connections"][0]
    assert declaration == {
        "type": "managed",
        "owner": "user",
        "provider": "telegram_bot",
        "scopes": [],
        "name": "Telegram Bot",
        "application": "segmentstream",
        "key": "my_bot",
        "readOnly": True,
    }
    with pytest.raises(ValueError, match="own bot token"):
        TelegramBotConnection(key="my_bot", owner="user", token=secret_ref("team"))
