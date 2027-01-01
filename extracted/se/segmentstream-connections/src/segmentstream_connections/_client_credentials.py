"""Client-credentials declarations; the backend exchanges the client values for tokens."""

import hashlib
import ipaddress
import re
from collections.abc import Iterable, Mapping
from typing import Any, ClassVar, Literal, Self
from urllib.parse import urlsplit

from pydantic import ConfigDict, Field, field_validator, model_validator

from segmentstream_connections._api_key import (
    _HEADER_NAME,
    _RESERVED_HEADER_PREFIXES,
    _RESERVED_HEADERS,
    token_header_name,
)
from segmentstream_connections._mcp import HttpApis
from segmentstream_connections._oauth2 import (
    _CONNECTION_KEY,
    _MAX_SCOPES,
    _OAUTH2_SCOPE,
    _PROVIDER_KEY,
    Secret,
    SecretReference,
)
from segmentstream_connections._verification import (
    VerificationValue,
    check_verification_fields,
    validate_verification,
)

# Headers the token request itself sets, besides the transport headers SegmentStream controls.
_TOKEN_REQUEST_HEADERS = {"accept", "content-type"}


class ClientCredentialsConnection(HttpApis):
    """HTTP access with a client ID and secret and no user authorization.

    Configure the client ID and secret after deployment. The backend exchanges them at
    `token_url` for short-lived access tokens, renews them before they expire, and sends
    them as ``Authorization: Bearer <token>``. Neither the values nor the tokens reach
    pipeline code. By default the exchange is an OAuth 2.0 client-credentials grant that sends
    the values with HTTP Basic authentication, or in the form body with
    ``client_authentication="client_secret_post"``. Omit `scopes` to receive the scopes granted
    to the client.

    ``client_authentication="client_secret_headers"`` serves token endpoints that take the two
    values as request headers instead: the backend posts no body, sends the client ID on
    `client_id_header` and the secret on `client_secret_header`, and reads the token from the
    response's ``token`` (or ``access_token``) and its expiry from ``expires_at``, an ISO 8601
    time (or ``expires_in`` seconds). Such an endpoint is sent no scopes.

    `token_header` names the header an API takes the token on instead, sent as the bare token,
    such as Shopify's ``X-Shopify-Access-Token``; the token is then sent on no other header.

    A value of `apis` may be an `McpApi`: a remote MCP server reached with the same tokens.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    type: ClassVar[Literal["client_credentials"]] = "client_credentials"
    key: str
    name: str
    provider: str
    read_only: bool = Field(default=False, strict=True)
    token_url: str
    client_id: SecretReference = Field(default_factory=lambda: Secret(label="Client ID"))
    client_secret: SecretReference = Field(default_factory=lambda: Secret(label="Client secret"))
    scopes: tuple[str, ...] = ()
    client_authentication: Literal[
        "client_secret_basic", "client_secret_post", "client_secret_headers"
    ] = "client_secret_basic"
    client_id_header: str | None = None
    client_secret_header: str | None = None
    token_header: str | None = None
    """The header requests carry the bare access token on; omitted, ``Authorization: Bearer``."""
    apis: dict[str, str]
    default_api: str | None = None
    # Values for checking what the provider sends, such as `uses("client_secret")`.
    verification: Mapping[str, VerificationValue] = Field(default_factory=dict)

    @field_validator("verification")
    @classmethod
    def validate_verification(
        cls, value: Mapping[str, VerificationValue]
    ) -> dict[str, VerificationValue]:
        return validate_verification(value)

    @model_validator(mode="after")
    def validate_verification_fields(self) -> Self:
        check_verification_fields(
            self.verification, {"client_id", "client_secret"}, {"client_secret"}
        )
        return self

    @model_validator(mode="after")
    def validate_token_request_headers(self) -> Self:
        id_header, secret_header = self.client_id_header, self.client_secret_header
        if self.client_authentication != "client_secret_headers":
            if id_header is not None or secret_header is not None:
                raise ValueError(
                    "client_id_header and client_secret_header require "
                    'client_authentication="client_secret_headers"'
                )
            return self
        if id_header is None or secret_header is None:
            raise ValueError(
                'client_authentication="client_secret_headers" needs client_id_header '
                "and client_secret_header"
            )
        for name in (id_header, secret_header):
            lower = name.lower()
            if (
                _HEADER_NAME.fullmatch(name) is None
                or lower in _RESERVED_HEADERS
                or lower in _TOKEN_REQUEST_HEADERS
                or lower.startswith(_RESERVED_HEADER_PREFIXES)
            ):
                raise ValueError(f"header {name!r} cannot carry a client value")
        if id_header.lower() == secret_header.lower():
            raise ValueError("client_id_header and client_secret_header must differ")
        if self.scopes:
            raise ValueError(
                'client_authentication="client_secret_headers" sends no request body, '
                "so it cannot request scopes"
            )
        return self

    @field_validator("token_header")
    @classmethod
    def validate_token_header(cls, value: str | None) -> str | None:
        return None if value is None else token_header_name(value)

    @model_validator(mode="after")
    def bind_owned_secrets(self) -> Self:
        identity = hashlib.sha256(self.key.encode()).hexdigest()[:32]
        for field in ("client_id", "client_secret"):
            declaration = getattr(self, field)
            if isinstance(declaration, Secret):
                owned = SecretReference(
                    type="owned_secret",
                    name=f"connection-{identity}-{field.replace('_', '-')}",
                    label=declaration.label or field.replace("_", " ").capitalize(),
                    description=declaration.description,
                )
                object.__setattr__(self, field, owned)
        if (self.client_id.type, self.client_id.name) == (
            self.client_secret.type,
            self.client_secret.name,
        ):
            raise ValueError("client ID and client secret must use different secret references")
        if self.default_api is not None and self.default_api not in self.apis:
            raise ValueError("default_api must name a declared HTTP API")
        return self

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
                "provider must be a lowercase identifier containing only "
                "letters, numbers, and hyphens"
            )
        return provider

    @field_validator("token_url")
    @classmethod
    def validate_token_url(cls, value: str) -> str:
        endpoint = value.strip()
        parsed = urlsplit(endpoint)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.port is not None
            or parsed.query
            or parsed.fragment
            or len(endpoint) > 2_048
        ):
            raise ValueError(
                "token_url must be an absolute HTTPS URL without credentials, port or query"
            )
        from segmentstream_connections._http_configuration import has_unsafe_path, host_problem

        if has_unsafe_path(endpoint):
            raise ValueError("token_url must be printable ASCII without dot segments")
        try:
            ipaddress.ip_address(parsed.hostname)
        except ValueError:
            pass
        else:
            # The backend resolves the token host name and pins a verified public address.
            raise ValueError("token_url must name its host, not an IP address")
        if host_problem(parsed.hostname) is not None:
            raise ValueError("token_url must address a public host")
        return endpoint

    @field_validator("scopes", mode="before")
    @classmethod
    def validate_scopes(cls, value: object) -> tuple[str, ...]:
        if isinstance(value, (str, bytes)) or not isinstance(value, Iterable):
            raise ValueError("scopes must be a collection of scope strings")
        scopes: list[str] = []
        for item in value:
            if not isinstance(item, str) or _OAUTH2_SCOPE.fullmatch(item.strip()) is None:
                raise ValueError("scopes must be RFC 6749 scope tokens of at most 256 characters")
            if item.strip() in scopes:
                raise ValueError(f"scope {item.strip()!r} is declared more than once")
            scopes.append(item.strip())
        if len(scopes) > _MAX_SCOPES:
            raise ValueError(f"client-credentials connections may request at most {_MAX_SCOPES}")
        return tuple(scopes)

    @field_validator("apis")
    @classmethod
    def validate_apis(cls, value: dict[str, str]) -> dict[str, str]:
        from segmentstream_connections._http_configuration import validate_http_apis

        if not value:
            raise ValueError("client-credentials connections must declare at least one HTTP API")
        return validate_http_apis(value)


XERO_TOKEN_URL = "https://identity.xero.com/connect/token"
AIRWALLEX_LOGIN_URL = "https://api.airwallex.com/api/v1/authentication/login"
AIRWALLEX_API = "https://api.airwallex.com/api/v1/"
MICROSOFT_TEAMS_BOT_SCOPE = "https://api.botframework.com/.default"
# The Bot Connector service of Microsoft's commercial cloud; each activity's `serviceUrl` is a path
# under it, such as `https://smba.trafficmanager.net/emea/`.
MICROSOFT_TEAMS_BOT_CONNECTOR = "https://smba.trafficmanager.net/"
_ENTRA_TENANT_ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_ENTRA_TENANT_DOMAIN = re.compile(
    r"(?=.{4,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}"
)


class _ClientCredentialsPreset(ClientCredentialsConnection):
    @model_validator(mode="before")
    @classmethod
    def accept_only_key_and_name(cls, data: Any) -> Any:
        if isinstance(data, Mapping):
            fixed = sorted(set(data) - {"key", "name", "read_only"})
            if fixed:
                raise ValueError(
                    f"{cls.__name__} accepts only key and name, plus read_only; use "
                    f"ClientCredentialsConnection to change {', '.join(fixed)}"
                )
        return data


class XeroConnection(_ClientCredentialsPreset):
    """Xero API access through a Xero custom connection.

    A custom connection belongs to one Xero organisation; declare one key per
    organisation. Deploy, then paste the custom connection's client ID and client secret
    from developer.xero.com > My Apps. The backend exchanges them for 30-minute tokens.
    The default `accounting` API is ``https://api.xero.com/api.xro/2.0/``; `api` reaches
    the other Xero APIs under ``https://api.xero.com/``.
    """

    name: str = "Xero"
    provider: str = "xero"
    token_url: str = XERO_TOKEN_URL
    client_id: SecretReference = Field(
        default_factory=lambda: Secret(
            label="Client ID", description="From the custom connection at developer.xero.com."
        )
    )
    client_secret: SecretReference = Field(
        default_factory=lambda: Secret(label="Client secret", description="Shown once in Xero.")
    )
    apis: dict[str, str] = Field(
        default_factory=lambda: {
            "accounting": "https://api.xero.com/api.xro/2.0/",
            "api": "https://api.xero.com/",
        }
    )
    default_api: str | None = "accounting"


class AirwallexConnection(_ClientCredentialsPreset):
    """Airwallex API access with a client ID and API key.

    Declare a stable key, deploy, then paste the client ID and an API key from the Airwallex
    web app > Settings > Developer > API keys; prefer a scoped API key with Read permissions
    only. The backend logs in at ``/api/v1/authentication/login`` with the two values on the
    ``x-client-id`` and ``x-api-key`` headers, renews the 30-minute token before it expires and
    sends it as ``Authorization: Bearer <token>``; neither the values nor the token reach
    pipeline code. Use ``get_connection(key).get_http_client()`` with paths relative to
    ``https://api.airwallex.com/api/v1/``, such as ``balances/current``. Airwallex's sandbox
    needs a `ClientCredentialsConnection` declaring its own hosts; see docs/connections.md.
    """

    name: str = "Airwallex"
    provider: str = "airwallex"
    token_url: str = AIRWALLEX_LOGIN_URL
    client_id: SecretReference = Field(
        default_factory=lambda: Secret(
            label="Client ID",
            description="From the Airwallex web app > Settings > Developer > API keys.",
        )
    )
    client_secret: SecretReference = Field(
        default_factory=lambda: Secret(
            label="API key",
            description=(
                "From the Airwallex web app > Settings > Developer > API keys; a scoped API "
                "key with Read permissions only is safest."
            ),
        )
    )
    client_authentication: Literal[
        "client_secret_basic", "client_secret_post", "client_secret_headers"
    ] = "client_secret_headers"
    client_id_header: str | None = "x-client-id"
    client_secret_header: str | None = "x-api-key"
    apis: dict[str, str] = Field(default_factory=lambda: {"api": AIRWALLEX_API})


class CriteoConnection(_ClientCredentialsPreset):
    """Criteo's Marketing Solutions API with an app's client credentials.

    Create an app in the Criteo Developer Portal, grant it access to the advertisers the
    workspace reads, then declare a stable key, deploy and paste the app's client ID and client
    secret into the connection. The backend exchanges them at ``/oauth2/token`` for 15-minute
    tokens, sent as ``Authorization: Bearer <token>``. Use ``get_connection(key)
    .get_http_client()`` with versioned paths relative to ``https://api.criteo.com/``, such as
    ``/2025-10/advertisers/me`` or ``/2025-10/statistics/report``. ``read_only=True`` refuses
    every POST, report requests included.
    """

    name: str = "Criteo"
    provider: str = "criteo"
    token_url: str = "https://api.criteo.com/oauth2/token"
    client_id: SecretReference = Field(
        default_factory=lambda: Secret(
            label="Client ID", description="From the app in the Criteo Developer Portal."
        )
    )
    client_secret: SecretReference = Field(
        default_factory=lambda: Secret(
            label="Client secret", description="Generated with the app's credentials."
        )
    )
    client_authentication: Literal[
        "client_secret_basic", "client_secret_post", "client_secret_headers"
    ] = "client_secret_post"
    apis: dict[str, str] = Field(default_factory=lambda: {"api": "https://api.criteo.com/"})


class TwilioConnection(ClientCredentialsConnection):
    """Read one Twilio account's numbers, WhatsApp senders, balance and usage.

    Set ``account_sid`` to the account identifier from Twilio Console. After deploying, choose
    a pair of credentials from that account in Connections. Enter an API Key SID (SK) and
    Secret, the Account SID (AC) and Auth Token, or an account OAuth app's Client ID and
    Client Secret. Replace both values to switch methods without redeploying. The backend
    uses Basic authentication for SIDs and renews OAuth tokens for app credentials.
    Prefer a dedicated credential with only the read permissions you need.

    Use ``get_http_client()`` for account paths such as ``/IncomingPhoneNumbers.json`` or
    ``get_http_client(api="messaging")`` for ``/Senders?Channel=whatsapp``. Both APIs are
    read-only. A credential may lack permission to read individual resources.
    """

    name: str = "Twilio"
    provider: str = "twilio"
    account_sid: str
    read_only: bool = True
    default_api: str | None = "api"
    token_url: str = "https://oauth.twilio.com/v2/token"
    client_authentication: Literal[
        "client_secret_basic", "client_secret_post", "client_secret_headers"
    ] = "client_secret_post"
    client_id: SecretReference = Field(
        default_factory=lambda: Secret(
            label="API Key SID, Account SID or OAuth Client ID",
            description=(
                "Choose a dedicated API key (SK), this account (AC) or its OAuth app. "
                "Replace both values to switch methods."
            ),
        )
    )
    client_secret: SecretReference = Field(
        default_factory=lambda: Secret(
            label="API Key Secret, Auth Token or OAuth Client Secret",
            description="Enter the secret or token paired with the identifier above.",
        )
    )

    @model_validator(mode="before")
    @classmethod
    def derive_twilio_apis(cls, data: Any) -> Any:
        if not isinstance(data, Mapping):
            return data
        if (
            set(data) - {"key", "name", "account_sid", "read_only"}
            or data.get("read_only", True) is not True
        ):
            raise ValueError(
                "TwilioConnection is read-only and accepts only key, name and account_sid"
            )
        sid = data.get("account_sid")
        if not isinstance(sid, str) or not re.fullmatch(r"AC[0-9a-fA-F]{32}", sid):
            raise ValueError("account_sid must be a Twilio Account SID (AC and 32 hex digits)")
        return {
            **data,
            "apis": {
                "api": f"https://api.twilio.com/2010-04-01/Accounts/{sid}/",
                "messaging": "https://messaging.twilio.com/v2/Channels/",
            },
        }


class MicrosoftTeamsBotConnection(ClientCredentialsConnection):
    """Microsoft Teams access as a bot: the agent's own account in Teams, not a member's.

    Declare a stable key and the Microsoft Entra tenant the bot is registered in: its tenant ID,
    or a domain verified in it such as ``contoso.onmicrosoft.com``. Register the bot in that
    tenant as an Azure Bot with a single-tenant Entra application, deploy, then enter the
    application's ID and a client secret's value. The backend exchanges them at the tenant's
    token endpoint for Bot Framework tokens, renews them before they expire, and sends them as
    ``Authorization: Bearer <token>``; neither the values nor the tokens reach workspace code.

    Requests reach the Bot Connector service of Microsoft's commercial cloud at
    ``https://smba.trafficmanager.net/``; each path starts where an activity's ``serviceUrl``
    ends, such as ``emea/v3/conversations/{conversation}/activities``. A bot registered as
    multi-tenant before Microsoft stopped creating them names the tenant ``botframework.com``.
    To act in Teams as a member instead, declare a `MicrosoftTeamsConnection`.
    """

    name: str = "Microsoft Teams bot"
    provider: str = "microsoft-teams-bot"
    tenant: str
    client_authentication: Literal[
        "client_secret_basic", "client_secret_post", "client_secret_headers"
    ] = "client_secret_post"
    default_api: str | None = "connector"

    @model_validator(mode="before")
    @classmethod
    def derive_tenant_endpoint(cls, data: Any) -> Any:
        if not isinstance(data, Mapping):
            return data
        fixed = sorted(set(data) - {"key", "name", "tenant", "read_only"})
        if fixed:
            raise ValueError(
                "MicrosoftTeamsBotConnection accepts only key, name and tenant, plus read_only; "
                f"use ClientCredentialsConnection to change {', '.join(fixed)}"
            )
        tenant = data.get("tenant")
        tenant = tenant.strip().lower() if isinstance(tenant, str) else ""
        if (
            _ENTRA_TENANT_ID.fullmatch(tenant) is None
            and _ENTRA_TENANT_DOMAIN.fullmatch(tenant) is None
        ):
            # `common`, `organizations` and `consumers` are not tenants: a bot's token is issued
            # by the one tenant it is registered in.
            raise ValueError(
                "tenant must be the Microsoft Entra tenant ID the bot is registered in, or a "
                "domain verified in that tenant"
            )
        # Owned inputs bind to the connection key only when the declaration supplies them.
        return {
            **data,
            "tenant": tenant,
            "token_url": f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token",
            "scopes": (MICROSOFT_TEAMS_BOT_SCOPE,),
            "client_id": Secret(
                label="Application ID",
                description=(
                    "The Microsoft App ID of the Azure Bot: the Application (client) ID of its "
                    "Entra application."
                ),
            ),
            "client_secret": Secret(
                label="Client secret",
                description=(
                    "The Value of a client secret of the bot's Entra application, shown once "
                    "in the Microsoft Entra admin center."
                ),
            ),
            "apis": {"connector": MICROSOFT_TEAMS_BOT_CONNECTOR},
        }
