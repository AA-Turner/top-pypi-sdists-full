"""ShopifyConnection, and the OAuth 2.0 authorization methods and token header it declares."""

import json
import os
from pathlib import Path

import pytest
from pydantic import ValidationError

from segmentstream_connections import OAuth2Connection, Secret, ShopifyConnection
from segmentstream_connections._inspection import connections_manifest

FIXTURE = Path(__file__).resolve().parents[3] / "tests/fixtures/shopify-connection.json"
SCOPES = ("read_orders", "read_products")


def oauth(**overrides: object) -> OAuth2Connection:
    values: dict[str, object] = {
        "key": "example",
        "name": "Example",
        "provider": "example",
        "authorization_url": "https://auth.example.com/authorize",
        "token_url": "https://auth.example.com/token",
        "client_id": Secret(),
        "client_secret": Secret(),
        "scopes": ("read",),
        "apis": {"api": "https://api.example.com/"},
    }
    return OAuth2Connection(**(values | overrides))


def test_oauth_declarations_publish_further_methods_only_when_declared() -> None:
    [plain] = connections_manifest((oauth(),))["connections"]
    [methods] = connections_manifest(
        (
            oauth(
                token_authorization=True,
                client_credentials=True,
                token_header="X-Example-Token",
                require_refresh_token=False,
            ),
        )
    )["connections"]

    assert not {"tokenAuthorization", "clientCredentials", "tokenHeader"} & set(plain)
    assert methods["tokenAuthorization"] is True
    assert methods["clientCredentials"] is True
    assert methods["tokenHeader"] == "X-Example-Token"
    assert {key: value for key, value in methods.items() if key not in plain} == {
        "tokenAuthorization": True,
        "clientCredentials": True,
        "tokenHeader": "X-Example-Token",
    }


@pytest.mark.parametrize("method", ["token_authorization", "client_credentials"])
def test_methods_without_refresh_tokens_cannot_require_one(method: str) -> None:
    with pytest.raises(ValidationError, match="require_refresh_token=False"):
        oauth(**{method: True})
    assert getattr(oauth(**{method: True, "require_refresh_token": False}), method) is True


@pytest.mark.parametrize("value", [None, "true", 1, 0])
def test_methods_take_actual_booleans(value: object) -> None:
    with pytest.raises(ValidationError):
        oauth(token_authorization=value, require_refresh_token=False)


@pytest.mark.parametrize(
    "name",
    [
        "Authorization",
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
        oauth(token_header=name)


def test_a_token_header_replaces_the_authorization_scheme() -> None:
    with pytest.raises(ValidationError, match="omit resource_authorization_scheme"):
        oauth(token_header="X-Example-Token", resource_authorization_scheme="Token")


def test_shopify_connection_offers_every_method_on_the_store() -> None:
    connection = ShopifyConnection(key="shopify", shop="my-store", scopes=SCOPES)
    other = ShopifyConnection(
        key="shopify_eu",
        name="Shopify EU",
        shop=" My-Store-EU.myshopify.com ",
        scopes=("read_orders",),
        read_only=True,
    )

    assert isinstance(connection, OAuth2Connection)
    assert (connection.name, connection.provider, other.name) == (
        "Shopify",
        "shopify",
        "Shopify EU",
    )
    assert (connection.shop, other.shop) == ("my-store", "my-store-eu")
    assert other.read_only is True
    assert connection.authorization_url == "https://my-store.myshopify.com/admin/oauth/authorize"
    assert connection.token_url == "https://my-store.myshopify.com/admin/oauth/access_token"
    assert other.token_url == "https://my-store-eu.myshopify.com/admin/oauth/access_token"
    assert connection.scopes == SCOPES
    assert connection.scope_separator == ","
    assert connection.pkce is False
    assert [(item.name, item.value) for item in connection.token_parameters] == [("expiring", "1")]
    assert connection.require_refresh_token is False
    assert connection.token_authorization is True
    assert connection.client_credentials is True
    assert connection.token_header == "X-Shopify-Access-Token"
    assert connection.apis == {"admin": "https://my-store.myshopify.com/admin/api/"}
    assert connection.default_api == "admin"
    assert "Dev Dashboard" in (connection.client_id.description or "")
    assert "API secret key" in (connection.client_secret.description or "")
    assert connection.client_id.name != other.client_id.name


@pytest.mark.parametrize(
    "shop",
    [
        None,
        "",
        "-store",
        "store-",
        "my_store",
        "my.store",
        "https://my-store.myshopify.com",
        "my-store.myshopify.com/admin",
        "a" * 64,
    ],
)
def test_shopify_connection_needs_a_store_handle(shop: object) -> None:
    with pytest.raises(ValidationError, match="shop must be the store's handle"):
        ShopifyConnection(key="shopify", shop=shop, scopes=SCOPES)


def test_shopify_connection_needs_its_scopes() -> None:
    with pytest.raises(ValidationError):
        ShopifyConnection(key="shopify", shop="my-store")


@pytest.mark.parametrize(
    "override",
    [
        {"token_url": "https://example.com/token"},
        {"authorization_url": "https://example.com/authorize"},
        {"token_header": "Authorization"},
        {"client_credentials": False},
        {"token_authorization": False},
        {"apis": {"admin": "https://example.com/"}},
        {"client_id": Secret()},
    ],
)
def test_shopify_connection_fixes_its_endpoints_and_methods(override: dict[str, object]) -> None:
    with pytest.raises(ValidationError, match="ShopifyConnection accepts only key, name, shop"):
        ShopifyConnection(key="shopify", shop="my-store", scopes=SCOPES, **override)


def test_shared_shopify_connection_manifest() -> None:
    manifest = {
        **connections_manifest((ShopifyConnection(key="shopify", shop="my-store", scopes=SCOPES),)),
        "sdkVersion": "0.0.0",
    }
    [item] = manifest["connections"]
    assert manifest["schemaVersion"] == 27
    assert item["type"] == "oauth2"
    assert item["tokenAuthorization"] is True
    assert item["clientCredentials"] is True
    assert item["tokenHeader"] == "X-Shopify-Access-Token"
    assert item["requireRefreshToken"] is False
    rendered = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    if os.environ.get("SEGMENTSTREAM_UPDATE_FIXTURES") == "1":
        FIXTURE.write_text(rendered)
    assert FIXTURE.read_text() == rendered
