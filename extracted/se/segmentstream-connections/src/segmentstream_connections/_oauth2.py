import hashlib
import json
import re
from collections.abc import Iterable, Mapping
from typing import Any, Literal, Self
from urllib.parse import urlsplit

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SerializerFunctionWrapHandler,
    field_validator,
    model_serializer,
    model_validator,
)

from segmentstream_connections._mcp import HttpApis

_CONNECTION_KEY = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
_PROVIDER_KEY = re.compile(r"^[a-z][a-z0-9-]{0,63}$")
_SECRET_NAME = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
_OAUTH2_SCOPE = re.compile(r"^[\x21\x23-\x5B\x5D-\x7E]{1,256}$")
_PARAMETER_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9._~-]{0,127}$")
_MAX_SCOPES = 64
_AUTHORIZATION_RESERVED_PARAMETERS = {
    "client_id",
    "code_challenge",
    "code_challenge_method",
    "redirect_uri",
    "response_type",
    "scope",
    "state",
}
_TOKEN_RESERVED_PARAMETERS = {
    "client_id",
    "client_secret",
    "code",
    "code_verifier",
    "grant_type",
    "redirect_uri",
    "refresh_token",
    "scope",
}
_MAXIMUM_CREDENTIAL_BYTES = 65_536
# Credential storage reserves 4 KiB for the versioned envelope identifiers and
# metadata around this exact JSON material.
_MAXIMUM_TOKEN_MATERIAL_BYTES = 60 * 1_024
_MAXIMUM_EXPIRES_IN_SECONDS = 2_147_483_647


class SecretReference(BaseModel):
    """A symbolic reference resolved only by the connections backend."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    type: Literal["secret", "owned_secret"] = "secret"
    name: str
    label: str | None = Field(default=None, min_length=1, max_length=80)
    description: str | None = Field(default=None, max_length=500)

    @model_serializer(mode="wrap")
    def serialize_reference(self, handler: SerializerFunctionWrapHandler) -> dict[str, object]:
        return {key: value for key, value in handler(self).items() if value is not None}

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        name = value.strip().lower()
        if not 2 <= len(name) <= 80 or _SECRET_NAME.fullmatch(name) is None:
            raise ValueError(
                "secret name must contain 2 to 80 lowercase letters, numbers, "
                "or hyphen-separated words"
            )
        return name


class Secret(SecretReference):
    """A write-only input owned by the containing connection and field."""

    type: Literal["secret", "owned_secret"] = "owned_secret"
    name: str = ""


# @legacy connections.secret-ref
def secret_ref(name: str) -> SecretReference:
    """Read a value from the workspace secret `name`: the older form of `Secret(...)`.

    Deprecated: declare the connection's own ``Secret(...)``. Deploying that change takes over a
    workspace secret only this value named, so nobody enters it again.
    """

    return SecretReference(name=name)


class OAuth2Parameter(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    value: str

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        if _PARAMETER_NAME.fullmatch(value) is None:
            raise ValueError("OAuth parameter name is invalid")
        return value

    @field_validator("value")
    @classmethod
    def validate_value(cls, value: str) -> str:
        if len(value) > 2_048:
            raise ValueError("OAuth parameter value is too long")
        return value


class OAuth2TokenSet(BaseModel):
    """Normalized credential result returned by OAuth token operations."""

    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)

    access_token: str = Field(repr=False)
    refresh_token: str | None = Field(default=None, repr=False)
    token_type: str = "Bearer"
    expires_in: int | None = None
    scopes: tuple[str, ...] = ()

    @field_validator("access_token")
    @classmethod
    def validate_access_token(cls, value: str) -> str:
        if not value.strip() or len(value.encode("utf-8")) > _MAXIMUM_CREDENTIAL_BYTES:
            raise ValueError("OAuth token response contains an invalid access token")
        return value

    @field_validator("token_type")
    @classmethod
    def validate_token_type(cls, value: str) -> str:
        if (
            not value
            or len(value.encode("utf-8")) > 64
            or value != value.strip()
            or any(ord(character) < 0x20 or ord(character) == 0x7F for character in value)
        ):
            raise ValueError("OAuth token type must contain 1 to 64 valid UTF-8 bytes")
        return value

    @field_validator("scopes")
    @classmethod
    def validate_token_scopes(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if len(value) > _MAX_SCOPES:
            raise ValueError(f"OAuth token response may contain at most {_MAX_SCOPES} scopes")
        if any(_OAUTH2_SCOPE.fullmatch(scope) is None for scope in value):
            raise ValueError("OAuth token response contains an invalid scope")
        if len(value) != len(set(value)):
            raise ValueError("OAuth token response contains duplicate scopes")
        return value

    @field_validator("expires_in")
    @classmethod
    def validate_expires_in(cls, value: int | None) -> int | None:
        if value is not None and not 1 <= value <= _MAXIMUM_EXPIRES_IN_SECONDS:
            raise ValueError("OAuth token expiry must fit the supported credential-storage range")
        return value

    @field_validator("refresh_token")
    @classmethod
    def validate_refresh_token(cls, value: str | None) -> str | None:
        if value is not None and (
            not value.strip() or len(value.encode("utf-8")) > _MAXIMUM_CREDENTIAL_BYTES
        ):
            raise ValueError("OAuth token response contains an invalid refresh token")
        return value

    @model_validator(mode="after")
    def validate_token_material_size(self) -> Self:
        encoded = json.dumps(
            {
                "accessToken": self.access_token,
                "refreshToken": self.refresh_token,
                "tokenType": self.token_type,
                "scopes": list(self.scopes),
            },
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")
        if len(encoded) > _MAXIMUM_TOKEN_MATERIAL_BYTES:
            raise ValueError("OAuth token response contains too much credential material")
        return self


class OAuth2Connection(HttpApis):
    """A declarative OAuth 2.0 authorization-code connection.

    Scope transport defaults to spaces; comma mode also normalizes token response
    scopes. The resource authorization scheme defaults to Bearer and is independent
    of the token endpoint's token_type. `access_token_type` names the token_type the
    token endpoint reports for its bearer access tokens, such as Slack's ``bot``; any other
    reported type is still refused. These options do not configure managed providers.
    A value of `apis` may be an `McpApi`: a remote MCP server reached with the same tokens.

    A provider that offers more ways to obtain the application's token admits them too, and the
    member chooses one when authorizing. `token_authorization=True` admits an access token of the
    application that the member supplies, stored as supplied. `client_credentials=True` admits
    the application's OAuth client credentials grant at `token_url`, with no consent; its tokens
    are renewed by repeating the grant. Neither yields a refresh token, so both need
    ``require_refresh_token=False``. `token_header` names a header the API takes the bare token
    on instead of ``Authorization``.

    `owner="user"` makes the connection owned: each user of the workspace app connects their own
    account, and code running as that user uses that user's credential. An owned connection
    admits consent and supplied tokens, never `client_credentials`. It has no operation
    allowlist: your code may call any path of its APIs with each user's credential.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    type: Literal["oauth2"] = "oauth2"
    key: str
    name: str
    provider: str
    read_only: bool = Field(default=False, strict=True)
    authorization_url: str
    token_url: str
    client_id: SecretReference
    client_secret: SecretReference
    scopes: tuple[str, ...]
    scope_separator: Literal[" ", ","] = " "
    resource_authorization_scheme: str = "Bearer"
    access_token_type: str = "Bearer"
    authorization_parameters: tuple[OAuth2Parameter, ...] = Field(default=())
    token_parameters: tuple[OAuth2Parameter, ...] = Field(default=())
    client_authentication: Literal["client_secret_basic", "client_secret_post"] = (
        "client_secret_post"
    )
    pkce: bool = True
    require_refresh_token: bool = True
    token_authorization: bool = Field(default=False, strict=True)
    """Whether a member may authorize with an access token of the application they supply."""
    client_credentials: bool = Field(default=False, strict=True)
    """Whether a member may authorize with the application's OAuth client credentials grant."""
    owner: Literal["user"] | None = None
    """``"user"``: each user of the workspace app connects their own account."""
    token_header: str | None = None
    """The header requests carry the bare token on; omitted, ``Authorization`` with the scheme."""
    apis: dict[str, str] = Field(default_factory=dict)
    default_api: str | None = None
    # Values for checking what the provider sends, such as `uses("client_secret")` for a
    # provider that signs its webhooks with the application's client secret.
    verification: Mapping[str, Any] = Field(default_factory=dict)

    @field_validator("verification")
    @classmethod
    def validate_verification(cls, value: Mapping[str, Any]) -> dict[str, Any]:
        from segmentstream_connections._verification import validate_verification

        return validate_verification(value)

    @field_validator("resource_authorization_scheme")
    @classmethod
    def validate_resource_authorization_scheme(cls, value: str) -> str:
        if re.fullmatch(r"[A-Za-z][A-Za-z0-9!#$%&'*+.^_`|~-]{0,31}", value) is None:
            raise ValueError("resource_authorization_scheme must be an HTTP authentication scheme")
        return value

    @field_validator("token_header")
    @classmethod
    def validate_token_header(cls, value: str | None) -> str | None:
        from segmentstream_connections._api_key import token_header_name

        return None if value is None else token_header_name(value)

    @model_validator(mode="after")
    def validate_authorization_methods(self) -> Self:
        if (self.token_authorization or self.client_credentials) and self.require_refresh_token:
            raise ValueError(
                "token_authorization and client_credentials yield no refresh token; set "
                "require_refresh_token=False"
            )
        if self.owner is not None and self.client_credentials:
            raise ValueError(
                "an owned connection is authorized by each user; it cannot admit "
                "client_credentials, which authorizes the application itself"
            )
        if self.token_header is not None and self.resource_authorization_scheme != "Bearer":
            raise ValueError(
                "token_header sends the bare token; omit resource_authorization_scheme"
            )
        return self

    @field_validator("access_token_type")
    @classmethod
    def validate_access_token_type(cls, value: str) -> str:
        if re.fullmatch(r"[A-Za-z][A-Za-z0-9!#$%&'*+.^_`|~-]{0,31}", value) is None:
            raise ValueError("access_token_type must be one token_type value, such as Bearer")
        return value

    @field_validator("apis")
    @classmethod
    def validate_apis(cls, value: dict[str, str]) -> dict[str, str]:
        from segmentstream_connections._http_configuration import validate_http_apis

        return validate_http_apis(value)

    @model_validator(mode="after")
    def validate_default_api(self) -> Self:
        from segmentstream_connections._verification import check_verification_fields

        if self.default_api is not None and self.default_api not in self.apis:
            raise ValueError("default_api must name a declared HTTP API")
        check_verification_fields(
            self.verification, {"client_id", "client_secret"}, {"client_secret"}
        )
        return self

    @model_validator(mode="before")
    @classmethod
    def bind_owned_secrets(cls, value: object) -> object:
        if not isinstance(value, dict) or not isinstance(value.get("key"), str):
            return value
        result = dict(value)
        identity = hashlib.sha256(value["key"].strip().encode()).hexdigest()[:32]
        for field in ("client_id", "client_secret"):
            declaration = value.get(field)
            if isinstance(declaration, Secret):
                result[field] = SecretReference(
                    type="owned_secret",
                    name=f"connection-{identity}-{field.replace('_', '-')}",
                    label=declaration.label or field.replace("_", " ").capitalize(),
                    description=declaration.description,
                )
        return result

    @field_validator("key")
    @classmethod
    def validate_key(cls, value: str) -> str:
        key = value.strip()
        if _CONNECTION_KEY.fullmatch(key) is None:
            raise ValueError(
                "connection key must be a lowercase identifier containing only "
                "letters, numbers, and underscores"
            )
        return key

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        name = " ".join(value.split())
        if not 2 <= len(name) <= 80:
            raise ValueError("connection name must contain 2 to 80 characters")
        return name

    @field_validator("provider")
    @classmethod
    def validate_provider(cls, value: str) -> str:
        provider = value.strip()
        if _PROVIDER_KEY.fullmatch(provider) is None:
            raise ValueError(
                "OAuth provider must be a lowercase identifier containing only "
                "letters, numbers, and hyphens"
            )
        return provider

    @field_validator("authorization_url", "token_url")
    @classmethod
    def validate_endpoint(cls, value: str) -> str:
        endpoint = value.strip()
        parsed = urlsplit(endpoint)
        if (
            parsed.scheme != "https"
            or not parsed.netloc
            or parsed.username is not None
            or parsed.password is not None
            or parsed.fragment
            or len(endpoint) > 2_048
        ):
            raise ValueError("OAuth endpoints must be absolute HTTPS URLs without credentials")
        return endpoint

    @field_validator("scopes", mode="before")
    @classmethod
    def validate_scopes(cls, value: object) -> tuple[str, ...]:
        if isinstance(value, (str, bytes)) or not isinstance(value, Iterable):
            raise ValueError("OAuth scopes must be a collection of scope strings")
        scopes: list[str] = []
        seen: set[str] = set()
        for item in value:
            if not isinstance(item, str):
                raise ValueError("OAuth scopes must contain only strings")
            scope = item.strip()
            if _OAUTH2_SCOPE.fullmatch(scope) is None:
                raise ValueError(
                    "OAuth scopes must be non-empty RFC 6749 scope tokens of at most 256 characters"
                )
            if scope in seen:
                raise ValueError(f"OAuth scope {scope!r} is declared more than once")
            scopes.append(scope)
            seen.add(scope)
        if not scopes:
            raise ValueError("OAuth connections must request at least one scope")
        if len(scopes) > _MAX_SCOPES:
            raise ValueError(f"OAuth connections may request at most {_MAX_SCOPES} scopes")
        return tuple(scopes)

    @field_validator("authorization_parameters", "token_parameters", mode="before")
    @classmethod
    def normalize_parameters(cls, value: object) -> object:
        if isinstance(value, Mapping):
            return tuple(
                OAuth2Parameter(name=str(name), value=str(parameter_value))
                for name, parameter_value in value.items()
            )
        return value

    @model_validator(mode="after")
    def validate_connection(self) -> Self:
        if self.scope_separator == "," and any("," in scope for scope in self.scopes):
            raise ValueError("OAuth scope tokens cannot contain the configured scope_separator")
        if (self.client_id.type, self.client_id.name) == (
            self.client_secret.type,
            self.client_secret.name,
        ):
            raise ValueError(
                "OAuth client ID and client secret must use different secret references"
            )
        self._validate_parameter_names(
            self.authorization_parameters,
            reserved=_AUTHORIZATION_RESERVED_PARAMETERS,
            description="authorization",
        )
        self._validate_parameter_names(
            self.token_parameters,
            reserved=_TOKEN_RESERVED_PARAMETERS,
            description="token",
        )
        return self

    @staticmethod
    def _validate_parameter_names(
        parameters: tuple[OAuth2Parameter, ...],
        *,
        reserved: set[str],
        description: str,
    ) -> None:
        names = [parameter.name for parameter in parameters]
        duplicates = sorted({name for name in names if names.count(name) > 1})
        if duplicates:
            raise ValueError(
                f"OAuth {description} parameters are duplicated: " + ", ".join(duplicates)
            )
        overridden = sorted(set(names) & reserved)
        if overridden:
            raise ValueError(
                f"OAuth {description} parameters cannot override runtime fields: "
                + ", ".join(overridden)
            )


SLACK_AUTHORIZATION_URL = "https://slack.com/oauth/v2/authorize"
SLACK_TOKEN_URL = "https://slack.com/api/oauth.v2.access"
SLACK_WEB_API = "https://slack.com/api/"
SLACK_FILES_API = "https://files.slack.com/"
# The bot scopes the workspace agent's Slack channel uses: mentions, messages in public and
# private channels, direct and group messages, and files in both directions.
SLACK_BOT_SCOPES = (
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


class SlackConnection(OAuth2Connection):
    """Slack Web API access as the bot of your own Slack app.

    Create the app in the Slack workspace it serves at api.slack.com/apps, add the redirect
    URI the connection shows under OAuth & Permissions, and give the app the bot scopes the
    declaration requests. Declare a stable key, deploy, enter the client ID and client secret
    from the app's Basic Information page, then authorize: that installs the app in its Slack
    workspace, and the backend keeps the bot token. One declaration is one app installation.

    `scopes` defaults to the bot scopes the workspace agent's Slack channel uses; request only
    those you call, such as ``["chat:write"]``, when the bot only posts. User scopes are not
    requested. Call Web API methods by name, such as ``/chat.postMessage``; ``api="files"``
    downloads a file's ``url_private`` from ``https://files.slack.com/``.
    """

    name: str = "Slack"
    provider: str = "slack"
    authorization_url: str = SLACK_AUTHORIZATION_URL
    token_url: str = SLACK_TOKEN_URL
    scopes: tuple[str, ...] = SLACK_BOT_SCOPES
    scope_separator: Literal[" ", ","] = ","
    access_token_type: str = "bot"
    client_authentication: Literal["client_secret_basic", "client_secret_post"] = (
        "client_secret_basic"
    )
    # Slack's PKCE makes the app a public client, which may not request bot scopes.
    pkce: bool = False
    # Bot tokens do not expire unless the app turns on token rotation.
    require_refresh_token: bool = False
    apis: dict[str, str] = Field(
        default_factory=lambda: {"web": SLACK_WEB_API, "files": SLACK_FILES_API}
    )
    default_api: str | None = "web"

    @model_validator(mode="before")
    @classmethod
    def accept_only_key_name_and_scopes(cls, data: Any) -> Any:
        if not isinstance(data, Mapping):
            return data
        fixed = sorted(set(data) - {"key", "name", "scopes", "read_only"})
        if fixed:
            raise ValueError(
                "SlackConnection accepts only key, name and scopes, plus read_only; use "
                f"OAuth2Connection to change {', '.join(fixed)}"
            )
        # Owned inputs bind to the connection key only when the declaration supplies them.
        return {
            **data,
            "client_id": Secret(
                label="Client ID",
                description="From the Slack app's Basic Information > App Credentials.",
            ),
            "client_secret": Secret(
                label="Client secret",
                description="From the Slack app's Basic Information > App Credentials.",
            ),
        }


# A store's handle, the subdomain of its permanent address ``<handle>.myshopify.com``.
_SHOPIFY_SHOP = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")


class ShopifyConnection(OAuth2Connection):
    """Shopify Admin API access to one store, through an app of yours.

    Declare a stable key, the store's handle (the subdomain of its permanent address
    ``<handle>.myshopify.com``) and the Admin API scopes the connection needs, such as
    ``("read_orders", "read_products")``; the app must hold them. Deploy, enter the app's client
    ID and secret, then authorize in one of the ways Shopify offers:

    - Shopify's consent flow, for an app installed on the store with Shopify's authorization:
      add the redirect URI the connection shows to the app first. Its offline tokens expire and
      are refreshed by the backend.
    - The client credentials grant, for an app of the store's own Shopify organization: no
      consent; the backend renews its 24-hour tokens by repeating the grant.
    - An Admin API access token you supply, such as a custom app's that was created in the
      store's admin; such an app names its client values API key and API secret key.

    Requests carry the token on ``X-Shopify-Access-Token``. Use
    ``get_connection(key).get_http_client()`` with paths relative to
    ``https://<handle>.myshopify.com/admin/api/``, starting with the API version, such as
    ``2026-10/graphql.json``.
    """

    name: str = "Shopify"
    provider: str = "shopify"
    shop: str
    scope_separator: Literal[" ", ","] = ","
    client_authentication: Literal["client_secret_basic", "client_secret_post"] = (
        "client_secret_post"
    )
    # Shopify's authorization takes no PKCE; `expiring=1` asks for offline tokens it refreshes.
    pkce: bool = False
    token_parameters: tuple[OAuth2Parameter, ...] = Field(
        default_factory=lambda: (OAuth2Parameter(name="expiring", value="1"),)
    )
    # A supplied token or a client credentials token has no refresh token.
    require_refresh_token: bool = False
    token_authorization: bool = Field(default=True, strict=True)
    client_credentials: bool = Field(default=True, strict=True)
    token_header: str | None = "X-Shopify-Access-Token"
    default_api: str | None = "admin"

    @model_validator(mode="before")
    @classmethod
    def derive_store_endpoints(cls, data: Any) -> Any:
        if not isinstance(data, Mapping):
            return data
        fixed = sorted(set(data) - {"key", "name", "shop", "scopes", "read_only"})
        if fixed:
            raise ValueError(
                "ShopifyConnection accepts only key, name, shop and scopes, plus read_only; use "
                f"OAuth2Connection to change {', '.join(fixed)}"
            )
        shop = data.get("shop")
        handle = (
            shop.strip().lower().removesuffix(".myshopify.com") if isinstance(shop, str) else ""
        )
        if _SHOPIFY_SHOP.fullmatch(handle) is None:
            raise ValueError(
                "shop must be the store's handle, the subdomain of its permanent address "
                "<handle>.myshopify.com"
            )
        store = f"https://{handle}.myshopify.com/admin/"
        # Owned inputs bind to the connection key only when the declaration supplies them.
        return {
            **data,
            "shop": handle,
            "authorization_url": f"{store}oauth/authorize",
            "token_url": f"{store}oauth/access_token",
            "client_id": Secret(
                label="Client ID",
                description=(
                    "From the app's settings in the Shopify Dev Dashboard; a custom app created "
                    "in the store's admin calls it the API key."
                ),
            ),
            "client_secret": Secret(
                label="Client secret",
                description=(
                    "From the app's settings in the Shopify Dev Dashboard; a custom app created "
                    "in the store's admin calls it the API secret key."
                ),
            ),
            "apis": {"admin": f"{store}api/"},
        }
