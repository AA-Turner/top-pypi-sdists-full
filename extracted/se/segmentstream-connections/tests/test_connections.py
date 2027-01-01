import pytest
from pydantic import ValidationError

from segmentstream_connections import (
    OAuth2Connection,
    OAuth2TokenSet,
    SecretReference,
    secret_ref,
)

GOOGLE_ADS_SCOPE = "https://www.googleapis.com/auth/adwords"
GOOGLE_ANALYTICS_SCOPE = "https://www.googleapis.com/auth/analytics.readonly"
GOOGLE_AUTHORIZATION_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_CLIENT_ID = secret_ref("google-oauth-client-id")
GOOGLE_CLIENT_SECRET = secret_ref("google-oauth-client-secret")


def test_oauth2_connection_is_an_immutable_declarative_requirement() -> None:
    connection = OAuth2Connection(
        key="google_ads",
        name=" Google   Ads ",
        provider="google",
        authorization_url=GOOGLE_AUTHORIZATION_URL,
        token_url=GOOGLE_TOKEN_URL,
        client_id=GOOGLE_CLIENT_ID,
        client_secret=GOOGLE_CLIENT_SECRET,
        scopes=[f" {GOOGLE_ADS_SCOPE} "],
    )

    assert connection.key == "google_ads"
    assert connection.name == "Google Ads"
    assert connection.provider == "google"
    assert connection.client_id == GOOGLE_CLIENT_ID
    assert connection.client_secret == GOOGLE_CLIENT_SECRET
    assert connection.scopes == (GOOGLE_ADS_SCOPE,)
    assert connection.model_dump(mode="json") == {
        "type": "oauth2",
        "key": "google_ads",
        "name": "Google Ads",
        "provider": "google",
        "read_only": False,
        "authorization_url": GOOGLE_AUTHORIZATION_URL,
        "token_url": GOOGLE_TOKEN_URL,
        "client_id": {
            "type": "secret",
            "name": "google-oauth-client-id",
        },
        "client_secret": {
            "type": "secret",
            "name": "google-oauth-client-secret",
        },
        "scopes": [GOOGLE_ADS_SCOPE],
        "scope_separator": " ",
        "resource_authorization_scheme": "Bearer",
        "access_token_type": "Bearer",
        "authorization_parameters": [],
        "token_parameters": [],
        "client_authentication": "client_secret_post",
        "pkce": True,
        "require_refresh_token": True,
        "token_authorization": False,
        "client_credentials": False,
        "owner": None,
        "token_header": None,
        "apis": {},
        "default_api": None,
        "verification": {},
    }

    with pytest.raises(ValidationError, match="frozen"):
        connection.provider = "other"  # type: ignore[misc]


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("key", "Google Ads", "connection key"),
        ("name", "x", "connection name"),
        ("provider", "Google", "OAuth provider"),
        ("resource_authorization_scheme", "", "HTTP authentication scheme"),
        ("resource_authorization_scheme", "Bearer ", "HTTP authentication scheme"),
        (
            "resource_authorization_scheme",
            "Bearer\r\nX-Injected: yes",
            "HTTP authentication scheme",
        ),
        ("resource_authorization_scheme", "Bearer\n", "HTTP authentication scheme"),
        ("resource_authorization_scheme", "B" * 33, "HTTP authentication scheme"),
        ("scope_separator", "", "Input should be"),
        ("scope_separator", ";", "Input should be"),
        ("scope_separator", "\r\n", "Input should be"),
        ("scopes", [], "at least one scope"),
        ("scopes", ["scope with spaces"], "RFC 6749"),
        ("scopes", [GOOGLE_ADS_SCOPE, GOOGLE_ADS_SCOPE], "more than once"),
    ],
)
def test_oauth2_connection_rejects_invalid_declarations(
    field: str,
    value: object,
    message: str,
) -> None:
    values: dict[str, object] = {
        "key": "google_ads",
        "name": "Google Ads",
        "provider": "google",
        "authorization_url": GOOGLE_AUTHORIZATION_URL,
        "token_url": GOOGLE_TOKEN_URL,
        "client_id": GOOGLE_CLIENT_ID,
        "client_secret": GOOGLE_CLIENT_SECRET,
        "scopes": [GOOGLE_ADS_SCOPE],
    }
    values[field] = value

    with pytest.raises(ValidationError, match=message):
        OAuth2Connection.model_validate(values)


def test_secret_ref_is_an_immutable_symbolic_reference() -> None:
    reference = secret_ref(" Google-OAuth-Client-Secret ")

    assert reference == SecretReference(name="google-oauth-client-secret")
    assert reference.model_dump(mode="json") == {
        "type": "secret",
        "name": "google-oauth-client-secret",
    }


def test_oauth2_connection_rejects_raw_secrets_and_callback_configuration() -> None:
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        OAuth2Connection.model_validate(
            {
                "key": "google_ads",
                "name": "Google Ads",
                "provider": "google",
                "authorization_url": GOOGLE_AUTHORIZATION_URL,
                "token_url": GOOGLE_TOKEN_URL,
                "client_id": GOOGLE_CLIENT_ID,
                "client_secret": GOOGLE_CLIENT_SECRET,
                "scopes": [GOOGLE_ADS_SCOPE],
                "callback_url": "https://example.com/callback",
            }
        )

    with pytest.raises(ValidationError, match="valid dictionary or instance"):
        OAuth2Connection.model_validate(
            {
                "key": "google_ads",
                "name": "Google Ads",
                "provider": "google",
                "authorization_url": GOOGLE_AUTHORIZATION_URL,
                "token_url": GOOGLE_TOKEN_URL,
                "client_id": "raw-client-id",
                "client_secret": "raw-client-secret",
                "scopes": [GOOGLE_ADS_SCOPE],
            }
        )


def test_connections_tuple_preserves_separate_scope_grants() -> None:
    connections = (
        OAuth2Connection(
            key="google_ads",
            name="Google Ads",
            provider="google",
            authorization_url=GOOGLE_AUTHORIZATION_URL,
            token_url=GOOGLE_TOKEN_URL,
            client_id=GOOGLE_CLIENT_ID,
            client_secret=GOOGLE_CLIENT_SECRET,
            scopes=[GOOGLE_ADS_SCOPE],
        ),
        OAuth2Connection(
            key="google_analytics",
            name="Google Analytics",
            provider="google",
            authorization_url=GOOGLE_AUTHORIZATION_URL,
            token_url=GOOGLE_TOKEN_URL,
            client_id=GOOGLE_CLIENT_ID,
            client_secret=GOOGLE_CLIENT_SECRET,
            scopes=[GOOGLE_ANALYTICS_SCOPE],
        ),
    )

    assert [connection.key for connection in connections] == [
        "google_ads",
        "google_analytics",
    ]
    assert connections[0].scopes == (GOOGLE_ADS_SCOPE,)
    assert connections[1].scopes == (GOOGLE_ANALYTICS_SCOPE,)


def test_oauth2_connection_requires_distinct_credential_references() -> None:
    with pytest.raises(ValidationError, match="must use different secret references"):
        OAuth2Connection(
            key="google_ads",
            name="Google Ads",
            provider="google",
            authorization_url=GOOGLE_AUTHORIZATION_URL,
            token_url=GOOGLE_TOKEN_URL,
            client_id=GOOGLE_CLIENT_ID,
            client_secret=GOOGLE_CLIENT_ID,
            scopes=[GOOGLE_ADS_SCOPE],
        )


@pytest.mark.parametrize(
    ("values", "message"),
    [
        ({"token_type": "x" * 65}, "token type"),
        ({"scopes": ("read:data", "read:data")}, "duplicate scopes"),
        ({"scopes": ("scope with spaces",)}, "invalid scope"),
        ({"scopes": tuple(f"scope:{index}" for index in range(65))}, "at most 64 scopes"),
        ({"expires_in": 2_147_483_648}, "credential-storage range"),
    ],
)
def test_oauth2_token_set_rejects_values_outside_runtime_response_contract(
    values: dict[str, object],
    message: str,
) -> None:
    with pytest.raises(ValidationError, match=message):
        OAuth2TokenSet.model_validate({"access_token": "access-token", **values})


def test_oauth2_token_set_hides_credentials_from_repr_and_validation_errors() -> None:
    tokens = OAuth2TokenSet(
        access_token="sensitive-access-token",
        refresh_token="sensitive-refresh-token",
    )

    assert "sensitive-access-token" not in repr(tokens)
    assert "sensitive-refresh-token" not in repr(tokens)

    with pytest.raises(ValidationError) as captured:
        OAuth2TokenSet.model_validate({"access_token": ["sensitive-invalid-token"]})

    assert "sensitive-invalid-token" not in str(captured.value)


def test_oauth2_token_set_rejects_oversized_opaque_credentials() -> None:
    with pytest.raises(ValidationError, match="invalid access token"):
        OAuth2TokenSet(access_token="x" * 65_537)
    with pytest.raises(ValidationError, match="invalid refresh token"):
        OAuth2TokenSet(access_token="access", refresh_token="x" * 65_537)


def test_oauth2_token_set_fits_the_credential_envelope_as_a_whole() -> None:
    accepted = OAuth2TokenSet(
        access_token="a" * 30_000,
        refresh_token="r" * 30_000,
    )

    assert len(accepted.access_token) == 30_000
    with pytest.raises(ValidationError, match="too much credential material"):
        OAuth2TokenSet(
            access_token="a" * 31_000,
            refresh_token="r" * 31_000,
        )


def _google_ads_connection() -> OAuth2Connection:
    return OAuth2Connection(
        key="google_ads",
        name="Google Ads",
        provider="google",
        authorization_url=GOOGLE_AUTHORIZATION_URL,
        token_url=GOOGLE_TOKEN_URL,
        client_id=GOOGLE_CLIENT_ID,
        client_secret=GOOGLE_CLIENT_SECRET,
        scopes=[GOOGLE_ADS_SCOPE],
    )
