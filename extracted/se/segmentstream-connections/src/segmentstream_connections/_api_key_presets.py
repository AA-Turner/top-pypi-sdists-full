"""API-key declarations whose provider, credentials and APIs are fixed by SegmentStream."""

import re
from collections.abc import Mapping
from typing import Any, ClassVar, Literal
from urllib.parse import urlsplit

from pydantic import Field, model_validator

from segmentstream_connections._api_key import ApiKeyConnection, Bearer, Scheme
from segmentstream_connections._oauth2 import Secret, SecretReference
from segmentstream_connections.signing import (
    Body,
    Concat,
    Credential,
    Encode,
    Hash,
    Hmac,
    Host,
    Jwt,
    Method,
    Nonce,
    Number,
    Path,
    RequestTarget,
    Signing,
    Timestamp,
)

APIFY_API = "https://api.apify.com/v2/"
APOLLO_API = "https://api.apollo.io/api/v1/"
CRMCHAT_API = "https://api.crmchat.ai/v1/"
FOLK_API = "https://api.folk.app/v1/"
DEEL_API = "https://api.letsdeel.com/rest/"
JURNAL_API = "https://api.mekari.com/public/jurnal/api/v1/"
MERCURY_API = "https://api.mercury.com/api/v1/"
STARLING_API = "https://api.starlingbank.com/api/v2/"
WISE_API = "https://api.wise.com/"
RESEND_API = "https://api.resend.com/"
STRIPE_API = "https://api.stripe.com/v1/"
TELEGRAM_BOT_API = "https://api.telegram.org/"
TELEGRAM_FILE_API = "https://api.telegram.org/file/"
WHATSAPP_GRAPH_API = "https://graph.facebook.com/v26.0/"
WHATSAPP_MEDIA_API = "https://lookaside.fbsbx.com/"
FIXER_API = "https://data.fixer.io/api/"
PIPEDRIVE_API = "https://api.pipedrive.com/"
IMPACT_API = "https://api.impact.com/"
OPENAI_ADS_API = "https://api.ads.openai.com/v1/"
STACKADAPT_API = "https://api.stackadapt.com/"
APPLOVIN_API = "https://r.applovin.com/"
APPSFLYER_API = "https://hq1.appsflyer.com/api/"
AWIN_API = "https://api.awin.com/"
# Supabase assigns each project a 20-character reference, its project URL subdomain.
_SUPABASE_PROJECT = re.compile(r"[a-z0-9]{20}")


class _ApiKeyPreset(ApiKeyConnection):
    @model_validator(mode="before")
    @classmethod
    def accept_only_key_and_name(cls, data: Any) -> Any:
        if isinstance(data, Mapping):
            fixed = sorted(set(data) - {"key", "name", "read_only"})
            if fixed:
                raise ValueError(
                    f"{cls.__name__} accepts only key and name, plus read_only; "
                    f"use ApiKeyConnection to change {', '.join(fixed)}"
                )
        return data


class ApifyConnection(_ApiKeyPreset):
    """Apify platform API access with a personal API token.

    Declare a stable key, deploy, then paste the token from Apify Console >
    Settings > API & Integrations into the connection. The backend sends it as
    Apify's ``token`` query parameter; the token never reaches pipeline code or
    URLs outside the backend. Use ``get_connection(key).get_http_client()`` with
    paths relative to ``https://api.apify.com/v2/``, such as ``/actors/{actor}/runs``.
    """

    name: str = "Apify"
    provider: str = "apify"
    query: Mapping[str, SecretReference] = Field(
        default_factory=lambda: {
            "token": Secret(
                label="API token",
                description="From Apify Console > Settings > API & Integrations.",
            )
        }
    )
    apis: dict[str, str] = Field(default_factory=lambda: {"v2": APIFY_API})


class ApolloConnection(_ApiKeyPreset):
    """Apollo.io API access with an API key.

    Declare a stable key, deploy, then paste an API key from Apollo > Settings >
    Integrations > API into the connection. The backend sends it on Apollo's
    ``x-api-key`` header. Use ``get_connection(key).get_http_client()`` with paths
    relative to ``https://api.apollo.io/api/v1/``, such as ``/organizations/enrich``.
    """

    name: str = "Apollo"
    provider: str = "apollo"
    headers: Mapping[str, SecretReference | Bearer] = Field(
        default_factory=lambda: {
            "x-api-key": Secret(
                label="API key",
                description="From Apollo > Settings > Integrations > API.",
            )
        }
    )
    apis: dict[str, str] = Field(default_factory=lambda: {"v1": APOLLO_API})


class CRMChatConnection(_ApiKeyPreset):
    """CRM Chat contacts and campaigns through the CRMchat REST API.

    Configure a personal API key from CRM Chat settings. Select the source workspace
    and read /workspaces/{workspaceId}/contacts. Use read_only=True for an import.
    """

    name: str = "CRM Chat"
    provider: str = "crmchat"
    headers: Mapping[str, SecretReference | Bearer] = Field(
        default_factory=lambda: {
            "Authorization": Bearer(Secret(label="API key", description="From CRM Chat settings."))
        }
    )
    apis: dict[str, str] = Field(default_factory=lambda: {"v1": CRMCHAT_API})


class FolkConnection(_ApiKeyPreset):
    """People, companies and groups in a folk workspace through its REST API.

    Create an API key in the workspace under Settings > API, then configure it on
    the connection. GET /people returns a page of people. Use read_only=True for an import.
    """

    name: str = "folk"
    provider: str = "folk"
    headers: Mapping[str, SecretReference | Bearer] = Field(
        default_factory=lambda: {
            "Authorization": Bearer(
                Secret(label="API key", description="From the folk workspace under Settings > API.")
            )
        }
    )
    apis: dict[str, str] = Field(default_factory=lambda: {"v1": FOLK_API})


class DeelConnection(_ApiKeyPreset):
    """Deel API access with an Organization API token.

    Declare a stable key, deploy, then configure the token in the connection.
    A Deel organization admin creates an Organization token in Developer Center
    (More > Developer > Access Tokens). Recommended read-only scopes are
    accounting:read, invoice-adjustments:read and contracts:read. See
    https://developer.deel.com/api/stable/authentication.md.
    The backend sends it as ``Authorization: Bearer <token>``. Use
    ``get_connection(key).get_http_client()`` with paths relative to
    ``https://api.letsdeel.com/rest/``. Check connectivity with GET
    ``/invoices?limit=1``; this needs only accounting:read.
    """

    name: str = "Deel"
    provider: str = "deel"
    headers: Mapping[str, SecretReference | Bearer] = Field(
        default_factory=lambda: {
            "Authorization": Bearer(
                Secret(
                    label="Organization API token",
                    description=(
                        "A Deel organization admin creates an Organization token in Developer "
                        "Center (More > Developer > Access Tokens). Recommended read-only scopes: "
                        "accounting:read, invoice-adjustments:read and contracts:read."
                    ),
                )
            )
        }
    )
    apis: dict[str, str] = Field(default_factory=lambda: {"rest": DEEL_API})


def _jurnal_signing() -> Signing:
    # Mekari signs the date and request line; body validation uses a separate Digest header.
    date = Timestamp("http-date")
    signed = Concat("date: ", date, "\n", Method(), " ", RequestTarget(), " HTTP/1.1")
    signature = Encode("base64", Hmac("sha256", Credential("client_secret"), signed))
    return Signing(
        secrets={
            "client_id": Secret(
                label="Client ID",
                description="The Jurnal application's Client ID from https://developers.mekari.com/.",
            ),
            "client_secret": Secret(
                label="Client Secret",
                description=(
                    "The same Jurnal application's Client Secret from https://developers.mekari.com/."
                ),
            ),
        },
        headers={
            "Date": date,
            "Digest": Concat("SHA-256=", Encode("base64", Hash("sha256", Body()))),
            "Authorization": Concat(
                'hmac username="',
                Credential("client_id"),
                '", algorithm="hmac-sha256", headers="date request-line", signature="',
                signature,
                '"',
            ),
        },
    )


class JurnalConnection(_ApiKeyPreset):
    """Mekari Jurnal's public accounting API with an application's HMAC credentials.

    Declare a stable key, deploy, then configure Client ID and Client Secret from the Jurnal
    application in https://developers.mekari.com/. The application must select the Jurnal
    company and scopes the workspace uses. The backend signs the date and the exact request
    target with HMAC-SHA256 and sends the SHA-256 Digest of the request body (including an
    empty body). See https://developers.mekari.com/docs/kb/hmac-authentication.

    Use paths relative to ``https://api.mekari.com/public/jurnal/api/v1/``, such as
    ``/products?page=1&page_size=1``, on the ``accounting`` API. Configuring credentials does
    not test them with Mekari; check access with a read request. ``read_only=True`` prevents
    writes even when the application's scopes permit them.
    """

    name: str = "Mekari Jurnal"
    provider: str = "mekari-jurnal"
    apis: dict[str, str] = Field(default_factory=lambda: {"accounting": JURNAL_API})
    signing: Signing = Field(default_factory=_jurnal_signing)


class MercuryConnection(_ApiKeyPreset):
    """Mercury API access with an API token.

    Declare a stable key, deploy, then configure the token in the connection.
    From Mercury > All Settings > Tokens; create a Read Only API token.
    The backend sends it as ``Authorization: Bearer <token>``. Use
    ``get_connection(key).get_http_client()`` with paths relative to
    ``https://api.mercury.com/api/v1/``.
    """

    name: str = "Mercury"
    provider: str = "mercury"
    headers: Mapping[str, SecretReference | Bearer] = Field(
        default_factory=lambda: {
            "Authorization": Bearer(
                Secret(
                    label="API token",
                    description=(
                        "From Mercury > All Settings > Tokens; create a Read Only API token."
                    ),
                )
            )
        }
    )
    apis: dict[str, str] = Field(default_factory=lambda: {"v1": MERCURY_API})


class StarlingConnection(_ApiKeyPreset):
    """Starling API access with a personal access token.

    Declare a stable key, deploy, then configure the token in the connection.
    From Starling Developer Portal > Personal Access; select account:read,
    balance:read, transaction:read and account-list:read.
    The backend sends it as ``Authorization: Bearer <token>``. Use
    ``get_connection(key).get_http_client()`` with paths relative to
    ``https://api.starlingbank.com/api/v2/``.
    """

    name: str = "Starling"
    provider: str = "starling"
    headers: Mapping[str, SecretReference | Bearer] = Field(
        default_factory=lambda: {
            "Authorization": Bearer(
                Secret(
                    label="Personal access token",
                    description=(
                        "From Starling Developer Portal > Personal Access; select account:read, "
                        "balance:read, transaction:read and account-list:read."
                    ),
                )
            )
        }
    )
    apis: dict[str, str] = Field(default_factory=lambda: {"v2": STARLING_API})


class WiseConnection(_ApiKeyPreset):
    """Wise API access with a personal API token.

    Declare a stable key, deploy, then configure the token in the connection.
    From Wise > Your Account > Connect and manage apps > API tokens;
    create a read-only token.
    The backend sends it as ``Authorization: Bearer <token>``. Use
    ``get_connection(key).get_http_client()`` with paths relative to
    ``https://api.wise.com/``.
    """

    name: str = "Wise"
    provider: str = "wise"
    headers: Mapping[str, SecretReference | Bearer] = Field(
        default_factory=lambda: {
            "Authorization": Bearer(
                Secret(
                    label="Personal API token",
                    description=(
                        "From Wise > Your Account > Connect and manage apps > API tokens; "
                        "create a read-only token."
                    ),
                )
            )
        }
    )
    apis: dict[str, str] = Field(default_factory=lambda: {"api": WISE_API})


class ResendConnection(_ApiKeyPreset):
    """Resend email API access with an API key.

    Declare a stable key, deploy, then paste an API key from Resend > API Keys into
    the connection. The backend sends it as ``Authorization: Bearer <key>``. Use
    ``get_connection(key).get_http_client()`` with paths relative to
    ``https://api.resend.com/``, such as ``/emails``.

    Resend signs its webhooks with Svix. A webhook that names this connection checks them
    against ``webhook_signing_secret``, which members paste from the endpoint's page in Resend.
    """

    name: str = "Resend"
    provider: str = "resend"
    headers: Mapping[str, SecretReference | Bearer] = Field(
        default_factory=lambda: {
            "Authorization": Bearer(
                Secret(label="API key", description="From Resend > API Keys; starts with re_.")
            )
        }
    )
    apis: dict[str, str] = Field(default_factory=lambda: {"api": RESEND_API})
    verification: Mapping[str, SecretReference] = Field(
        default_factory=lambda: {
            "webhook_signing_secret": Secret(
                label="Webhook signing secret",
                description=(
                    "From Resend > Webhooks > your endpoint; starts with whsec_. Only a webhook "
                    "that names this connection reads it."
                ),
            )
        }
    )


class TurnstileConnection(_ApiKeyPreset):
    """The secret key of a Cloudflare Turnstile widget, for the guests' bot check.

    Create a widget for the website in Cloudflare > Turnstile, render it on the website with its
    site key, declare a stable key, deploy, and paste the widget's secret key into the
    connection. The ontology's guests check each new guest's challenge token with it:
    ``guest.botCheck = {"scheme": "turnstile", "connection": turnstile, "input": "secret_key"}``.
    The connection has nothing to call; SegmentStream sends the key only to Turnstile's
    verification endpoint.
    """

    name: str = "Turnstile"
    provider: str = "cloudflare-turnstile"
    apis: dict[str, str] = Field(default_factory=dict)
    verification: Mapping[str, SecretReference] = Field(
        default_factory=lambda: {
            "secret_key": Secret(
                label="Secret key",
                description="From Cloudflare > Turnstile > your widget's settings.",
            )
        }
    )


class StripeConnection(_ApiKeyPreset):
    """Stripe API access with a secret or restricted API key.

    Declare a stable key, deploy, then paste a key from Stripe Dashboard > Developers >
    API keys into the connection; prefer a restricted key with read access only. The
    backend sends it as ``Authorization: Bearer <key>``. Use
    ``get_connection(key).get_http_client()`` with paths relative to
    ``https://api.stripe.com/v1/``, such as ``/charges``.

    A webhook that names this connection checks Stripe's signatures against
    ``webhook_signing_secret``, which members paste from the endpoint's page in Stripe.
    """

    name: str = "Stripe"
    provider: str = "stripe"
    headers: Mapping[str, SecretReference | Bearer] = Field(
        default_factory=lambda: {
            "Authorization": Bearer(
                Secret(
                    label="API key",
                    description=(
                        "From Stripe Dashboard > Developers > API keys; a restricted key "
                        "(rk_live_) with read access is safest."
                    ),
                )
            )
        }
    )
    apis: dict[str, str] = Field(default_factory=lambda: {"v1": STRIPE_API})
    verification: Mapping[str, SecretReference] = Field(
        default_factory=lambda: {
            "webhook_signing_secret": Secret(
                label="Webhook signing secret",
                description=(
                    "From Stripe Dashboard > Developers > Webhooks > your endpoint; starts with "
                    "whsec_. Only a webhook that names this connection reads it."
                ),
            )
        }
    )


# @legacy connections.whatsapp-business-preset
class WhatsAppBusinessConnection(_ApiKeyPreset):
    """WhatsApp Cloud API access through a customer-owned Meta app.

    ``WhatsAppConnection(key=..., application="own")`` authorizes with the same system user
    token and also receives the number's messages and serves the agent's WhatsApp channel.

    Create an app with WhatsApp in the customer's business portfolio, assign a
    least-privilege system user to its WhatsApp assets, and generate a token with
    ``whatsapp_business_messaging`` and ``whatsapp_business_management``. Deploy,
    then paste that system-user access token into the connection. Check its actual
    expiry and rotate it before expiration or after revocation.
    The backend sends only ``Authorization: Bearer <token>`` to the fixed Graph
    and media APIs. Use ``api="media"`` for a download path after validating the
    returned URL's origin is exactly ``https://lookaside.fbsbx.com``.
    The Meta app secret is never part of this connection. See docs/connections.md
    for setup, account limits and Meta's AI-policy requirements.
    """

    name: str = "WhatsApp Business"
    provider: str = "whatsapp"
    headers: Mapping[str, SecretReference | Bearer] = Field(
        default_factory=lambda: {
            "Authorization": Bearer(
                Secret(
                    label="System user access token",
                    description="From the customer's Meta Business Settings > System users.",
                )
            )
        }
    )
    apis: dict[str, str] = Field(
        default_factory=lambda: {"graph": WHATSAPP_GRAPH_API, "media": WHATSAPP_MEDIA_API}
    )
    default_api: str | None = "graph"


class TelegramBotConnection(ApiKeyConnection):
    """Telegram Bot API access with a bot token.

    Declare a stable key, deploy, then paste the token @BotFather gave the bot into the
    connection. Telegram reads the token from the URL path, so the backend sends requests
    to ``https://api.telegram.org/bot<token>/`` and the token never reaches pipeline code
    or its request URLs. Use ``get_connection(key).get_http_client()`` with method paths
    such as ``/getUpdates``, and ``api="file"`` to download a file's ``file_path``.
    ``segmentstream connection authorize KEY`` creates the bot through SegmentStream instead,
    and stores its token in the connection. Set ``owner="user"`` to let each member supply a
    bot token in the workspace app. Personal bots can use /getMe and /sendMessage.
    """

    # @legacy connections.secret-ref: `token=secret_ref(...)`, a workspace secret holding it.
    token: SecretReference | None = Field(default=None, exclude=True)
    owner: Literal["user"] | None = None
    name: str = "Telegram Bot"
    provider: str = "telegram"
    path: Mapping[str, SecretReference] = Field(
        default_factory=lambda: {
            "bot": Secret(
                label="Bot token",
                description="From @BotFather; looks like 123456789:AA...",
            )
        }
    )
    apis: dict[str, str] = Field(
        default_factory=lambda: {"bot": TELEGRAM_BOT_API, "file": TELEGRAM_FILE_API}
    )
    default_api: str | None = "bot"

    @model_validator(mode="before")
    @classmethod
    def derive_token_reference(cls, data: Any) -> Any:
        if not isinstance(data, Mapping):
            return data
        if data.get("owner") == "user" and data.get("token") is not None:
            raise ValueError("Each owner supplies their own bot token in My connections")
        fixed = sorted(set(data) - {"key", "name", "token", "owner", "read_only"})
        if fixed:
            raise ValueError(
                "TelegramBotConnection accepts only key, name and token, plus read_only; use "
                f"ApiKeyConnection to change {', '.join(fixed)}"
            )
        if "token" not in data:
            return data
        token = data["token"]
        if not isinstance(token, SecretReference) or token.type != "secret":
            raise ValueError("token must be a workspace secret_ref, never a token value")
        return {**data, "path": {"bot": token}}


class SupabaseConnection(ApiKeyConnection):
    """Supabase REST API access to one project with a secret key.

    Declare a stable key and the project ref, the subdomain of the project URL
    ``https://<ref>.supabase.co``. Deploy, then paste a secret key from Supabase
    Dashboard > Project Settings > API Keys into the connection. The backend sends it
    on the ``apikey`` header, as Supabase requires for its non-JWT keys. Use
    ``get_connection(key).get_http_client()`` with paths relative to
    ``https://<ref>.supabase.co/rest/v1/``, such as ``/orders?select=*``.
    """

    name: str = "Supabase"
    provider: str = "supabase"
    project: str
    headers: Mapping[str, SecretReference | Bearer] = Field(
        default_factory=lambda: {
            "apikey": Secret(
                label="Secret key",
                description=(
                    "From Supabase Dashboard > Project Settings > API Keys; starts with sb_secret_."
                ),
            )
        }
    )

    @model_validator(mode="before")
    @classmethod
    def derive_project_api(cls, data: Any) -> Any:
        if not isinstance(data, Mapping):
            return data
        fixed = sorted(set(data) - {"key", "name", "project", "read_only"})
        if fixed:
            raise ValueError(
                "SupabaseConnection accepts only key, name and project, plus read_only; use "
                f"ApiKeyConnection to change {', '.join(fixed)}"
            )
        project = data.get("project")
        if not isinstance(project, str) or _SUPABASE_PROJECT.fullmatch(project.strip()) is None:
            raise ValueError(
                "project must be the 20-character Supabase project ref, the subdomain of "
                "https://<ref>.supabase.co"
            )
        ref = project.strip()
        return {**data, "project": ref, "apis": {"rest": f"https://{ref}.supabase.co/rest/v1/"}}


class _SandboxPreset(ApiKeyConnection):
    """A preset whose provider serves a separate sandbox host, chosen with ``sandbox=True``."""

    PRODUCTION_API: ClassVar[str]
    SANDBOX_API: ClassVar[str]
    API_NAME: ClassVar[str]

    sandbox: bool = False

    @model_validator(mode="before")
    @classmethod
    def derive_api(cls, data: Any) -> Any:
        if not isinstance(data, Mapping):
            return data
        fixed = sorted(set(data) - {"key", "name", "sandbox", "read_only"})
        if fixed:
            raise ValueError(
                f"{cls.__name__} accepts only key, name and sandbox, plus read_only; "
                f"use ApiKeyConnection to change {', '.join(fixed)}"
            )
        sandbox = data.get("sandbox", False)
        if not isinstance(sandbox, bool):
            raise ValueError("sandbox must be True or False")
        api = cls.SANDBOX_API if sandbox else cls.PRODUCTION_API
        return {**data, "apis": {cls.API_NAME: api}}


class NowPaymentsConnection(_SandboxPreset):
    """NOWPayments API access with an API key.

    Declare a stable key, deploy, then paste an API key from NOWPayments > Payment settings >
    API keys into the connection. The backend sends it on the ``x-api-key`` header. Use
    ``get_connection(key).get_http_client()`` with paths relative to
    ``https://api.nowpayments.io/v1/``, such as ``/payment``. ``sandbox=True`` reaches
    ``https://api-sandbox.nowpayments.io/v1/`` instead, which takes only sandbox keys.

    NOWPayments reports a payment's status by calling the URL passed as its
    ``ipn_callback_url``: pass the URL of an ontology webhook trigger that names this
    connection. NOWPayments signs each call with HMAC-SHA512 over the body's JSON with its keys
    sorted; a webhook that names this connection checks the signature against ``ipn_secret``,
    which members paste from NOWPayments > Settings > Payments > Instant payment notifications.
    Reading the payment back before acting on a delivery remains good practice.
    """

    PRODUCTION_API: ClassVar[str] = "https://api.nowpayments.io/v1/"
    SANDBOX_API: ClassVar[str] = "https://api-sandbox.nowpayments.io/v1/"
    API_NAME: ClassVar[str] = "v1"

    name: str = "NOWPayments"
    provider: str = "nowpayments"
    headers: Mapping[str, SecretReference | Bearer | Scheme] = Field(
        default_factory=lambda: {
            "x-api-key": Secret(
                label="API key", description="From NOWPayments > Payment settings > API keys."
            )
        }
    )
    verification: Mapping[str, SecretReference] = Field(
        default_factory=lambda: {
            "ipn_secret": Secret(
                label="IPN secret key",
                description=(
                    "From NOWPayments > Settings > Payments > Instant payment notifications. Only "
                    "a webhook that names this connection reads it."
                ),
            )
        }
    )


class CoinGateConnection(_SandboxPreset):
    """CoinGate API access with an API auth token.

    Declare a stable key, deploy, then paste the auth token of an API app created in the
    CoinGate account into the connection. The backend sends it as
    ``Authorization: Token <token>``. Use ``get_connection(key).get_http_client()`` with paths
    relative to ``https://api.coingate.com/v2/``, such as ``/orders``. ``sandbox=True``
    reaches ``https://api-sandbox.coingate.com/v2/`` instead, which takes only sandbox tokens.

    CoinGate reports an order's status by calling the order's ``callback_url``: pass the URL
    of an ontology webhook trigger that names this connection, and read the order back before
    acting on a delivery, since CoinGate signs nothing.
    """

    PRODUCTION_API: ClassVar[str] = "https://api.coingate.com/v2/"
    SANDBOX_API: ClassVar[str] = "https://api-sandbox.coingate.com/v2/"
    API_NAME: ClassVar[str] = "v2"

    name: str = "CoinGate"
    provider: str = "coingate"
    headers: Mapping[str, SecretReference | Bearer | Scheme] = Field(
        default_factory=lambda: {
            "Authorization": Scheme(
                "Token",
                Secret(label="API token", description="The auth token of a CoinGate API app."),
            )
        }
    )


class BtcPayConnection(ApiKeyConnection):
    """BTCPay Server Greenfield API access to one server with an API key.

    Declare a stable key and the server's public HTTPS address, such as
    ``https://pay.example.com``. Deploy, then paste an API key created on that server under
    Account > API keys into the connection; grant it only the store permissions the workspace
    uses, such as creating and viewing invoices. The backend sends it as
    ``Authorization: token <key>``. Use ``get_connection(key).get_http_client()`` with paths
    relative to ``<server>/api/v1/``, such as ``/stores/{store_id}/invoices``.
    """

    name: str = "BTCPay Server"
    provider: str = "btcpay"
    server: str
    headers: Mapping[str, SecretReference | Bearer | Scheme] = Field(
        default_factory=lambda: {
            "Authorization": Scheme(
                "token",
                Secret(
                    label="API key",
                    description="From the BTCPay Server's Account > API keys.",
                ),
            )
        }
    )

    @model_validator(mode="before")
    @classmethod
    def derive_server_api(cls, data: Any) -> Any:
        if not isinstance(data, Mapping):
            return data
        fixed = sorted(set(data) - {"key", "name", "server", "read_only"})
        if fixed:
            raise ValueError(
                "BtcPayConnection accepts only key, name and server, plus read_only; use "
                f"ApiKeyConnection to change {', '.join(fixed)}"
            )
        server = data.get("server")
        address = server.strip().rstrip("/") if isinstance(server, str) else ""
        parts = urlsplit(address)
        if (
            parts.scheme != "https"
            or not parts.hostname
            or parts.query
            or parts.fragment
            or parts.username
            or parts.password
        ):
            raise ValueError(
                "server must be the BTCPay Server's public HTTPS address, such as "
                "https://pay.example.com, without a query or credentials"
            )
        return {**data, "server": address, "apis": {"api": f"{address}/api/v1/"}}


BINANCE_PAY_API = "https://bpay.binanceapi.com/"


def _binance_pay_signing() -> Signing:
    # Binance Pay signs `timestamp\nnonce\nbody\n` with HMAC-SHA512, in uppercase hex.
    signed = Concat(Timestamp("milliseconds"), "\n", Nonce(32), "\n", Body(), "\n")
    return Signing(
        secrets={
            "secret_key": Secret(
                label="Secret key",
                description="The secret key of the Binance Pay merchant API key.",
            )
        },
        headers={
            "BinancePay-Timestamp": Timestamp("milliseconds"),
            "BinancePay-Nonce": Nonce(32),
            "BinancePay-Signature": Encode("HEX", Hmac("sha512", Credential("secret_key"), signed)),
        },
    )


class BinancePayConnection(_ApiKeyPreset):
    """Binance Pay merchant API access with an API key and its secret key.

    Declare a stable key, deploy, then paste the API key and secret key from the Binance
    Merchant Admin Portal > Developers > Settings > API keys into the connection. The backend
    sends the API key as ``BinancePay-Certificate-SN`` and signs each request: the
    ``BinancePay-Timestamp`` in milliseconds, a 32-character ``BinancePay-Nonce`` and the
    ``BinancePay-Signature``, the uppercase hex HMAC-SHA512 of the timestamp, nonce and body,
    each followed by a newline. Use ``get_connection(key).get_http_client()`` with paths
    relative to ``https://bpay.binanceapi.com/``, such as ``/binancepay/openapi/v3/order``,
    and send JSON bodies.

    Binance Pay reports an order's status by calling the order's ``webhookUrl`` with an RSA
    signature, which webhook triggers do not check: pass the URL of an ontology webhook
    trigger that names this connection, and query the order through the connection before
    acting on a delivery.
    """

    name: str = "Binance Pay"
    provider: str = "binance-pay"
    headers: Mapping[str, SecretReference | Bearer | Scheme] = Field(
        default_factory=lambda: {
            "BinancePay-Certificate-SN": Secret(
                label="API key", description="The Binance Pay merchant API key."
            )
        }
    )
    apis: dict[str, str] = Field(default_factory=lambda: {"api": BINANCE_PAY_API})
    signing: Signing | None = Field(default_factory=_binance_pay_signing)


COINBASE_API = "https://api.coinbase.com/"


def _coinbase_signing() -> Signing:
    # A CDP API key signs a two-minute ES256 token per request, bound to its method, host and path.
    return Signing(
        secrets={
            "key_name": Secret(
                label="API key name",
                description="The key's name, organizations/{org_id}/apiKeys/{key_id}.",
            ),
            "private_key": Secret(
                label="API private key",
                description="The ECDSA private key in PEM, from the key's download.",
            ),
        },
        headers={
            "Authorization": Concat(
                "Bearer ",
                Jwt(
                    "ES256",
                    Credential("private_key"),
                    header={"kid": Credential("key_name"), "nonce": Nonce(32, "hex")},
                    claims={
                        "iss": "cdp",
                        "sub": Credential("key_name"),
                        "nbf": Number(Timestamp()),
                        "exp": Number(Timestamp(offset=120)),
                        "uri": Concat(Method(), " ", Host(), Path()),
                    },
                ),
            )
        },
    )


class CoinbaseBusinessConnection(_ApiKeyPreset):
    """Coinbase Business API access with a CDP API key.

    Create an API key on the Coinbase Developer Platform with the ECDSA signature algorithm and
    the scopes the workspace uses, such as View for checkouts and invoices. Declare a stable key,
    deploy, then paste the key's name (``organizations/{org_id}/apiKeys/{key_id}``) and its
    private key in PEM into the connection. The backend sends each request with a new ES256 token
    as ``Authorization: Bearer <token>``, valid for two minutes and bound to the request's method,
    host and path. Use ``get_connection(key).get_http_client()`` with paths relative to
    ``https://api.coinbase.com/``.

    Read a payment back through the connection before acting on a webhook delivery about it.
    """

    name: str = "Coinbase Business"
    provider: str = "coinbase-business"
    apis: dict[str, str] = Field(default_factory=lambda: {"api": COINBASE_API})
    signing: Signing | None = Field(default_factory=_coinbase_signing)


class AwinConnection(_ApiKeyPreset):
    """Awin's API with a user's API token.

    Create a token in the Awin UI under your user > API Credentials, declare a stable key, deploy,
    then paste the token into the connection. The backend sends it as ``Authorization: Bearer
    <token>``. Use ``get_connection(key).get_http_client()`` with paths relative to
    ``https://api.awin.com/``, such as ``/accounts`` or
    ``/advertisers/{advertiserId}/transactions/``. The token reaches every account its user can
    see; ``read_only=True`` refuses writes.
    """

    name: str = "Awin"
    provider: str = "awin"
    headers: Mapping[str, SecretReference | Bearer] = Field(
        default_factory=lambda: {
            "Authorization": Bearer(
                Secret(label="API token", description="From the Awin UI > API Credentials.")
            )
        }
    )
    apis: dict[str, str] = Field(default_factory=lambda: {"api": AWIN_API})


class AppsFlyerConnection(_ApiKeyPreset):
    """AppsFlyer's reporting APIs with an API V2 token.

    Copy the API V2 token from the AppsFlyer dashboard under your account > Security center >
    API tokens, declare a stable key, deploy, then paste the token into the connection. The
    backend sends it as ``Authorization: Bearer <token>``. Use ``get_connection(key)
    .get_http_client()`` with paths relative to ``https://hq1.appsflyer.com/api/``, such as
    ``/agg-data/export/app/{app_id}/partners_by_date_report/v5`` or the raw-data and Master API
    reports. ``read_only=True`` refuses writes.
    """

    name: str = "AppsFlyer"
    provider: str = "appsflyer"
    headers: Mapping[str, SecretReference | Bearer] = Field(
        default_factory=lambda: {
            "Authorization": Bearer(
                Secret(
                    label="API V2 token",
                    description="From the AppsFlyer dashboard > Security center > API tokens.",
                )
            )
        }
    )
    apis: dict[str, str] = Field(default_factory=lambda: {"api": APPSFLYER_API})


class AppLovinConnection(_ApiKeyPreset):
    """AppLovin's reporting API with an account's report key.

    Copy the report key from the AppLovin dashboard under Account > Keys, declare a stable key,
    deploy, then paste it into the connection. The backend sends it as AppLovin's ``api_key``
    query parameter. Use ``get_connection(key).get_http_client()`` with paths relative to
    ``https://r.applovin.com/``, such as ``/report`` for advertiser spend or ``/maxReport`` for
    MAX revenue, with ``start``, ``end``, ``columns`` and ``format``. ``read_only=True`` refuses
    writes.
    """

    name: str = "AppLovin"
    provider: str = "applovin"
    query: Mapping[str, SecretReference] = Field(
        default_factory=lambda: {
            "api_key": Secret(
                label="Report key", description="From the AppLovin dashboard > Account > Keys."
            )
        }
    )
    apis: dict[str, str] = Field(default_factory=lambda: {"reporting": APPLOVIN_API})


class StackAdaptConnection(_ApiKeyPreset):
    """StackAdapt's GraphQL API with an API token.

    Request a GraphQL API token from StackAdapt, declare a stable key, deploy, then paste it into
    the connection. The backend sends it as ``Authorization: Bearer <token>``. Post queries to
    ``/graphql`` relative to ``https://api.stackadapt.com/`` with
    ``get_connection(key).get_http_client()``. ``read_only=True`` refuses every POST, GraphQL
    queries included, so leave it off to query.
    """

    name: str = "StackAdapt"
    provider: str = "stackadapt"
    headers: Mapping[str, SecretReference | Bearer] = Field(
        default_factory=lambda: {
            "Authorization": Bearer(
                Secret(label="API token", description="A GraphQL API token from StackAdapt.")
            )
        }
    )
    apis: dict[str, str] = Field(default_factory=lambda: {"api": STACKADAPT_API})


class OpenAIAdsConnection(_ApiKeyPreset):
    """OpenAI Ads with an ad account's API key.

    Create an API key for the ad account in OpenAI Ads Manager, declare a stable key, deploy,
    then paste it into the connection. The backend sends it as ``Authorization: Bearer <key>``.
    A key belongs to one ad account: ``GET /ad_account`` relative to
    ``https://api.ads.openai.com/v1/`` returns it. Declare one key per ad account.
    ``read_only=True`` refuses writes.
    """

    name: str = "OpenAI Ads"
    provider: str = "openai-ads"
    headers: Mapping[str, SecretReference | Bearer] = Field(
        default_factory=lambda: {
            "Authorization": Bearer(
                Secret(label="API key", description="The ad account's key from OpenAI Ads Manager.")
            )
        }
    )
    apis: dict[str, str] = Field(default_factory=lambda: {"v1": OPENAI_ADS_API})


def _impact_signing() -> Signing:
    # Impact takes the Account SID and Auth Token with HTTP Basic authentication.
    pair = Concat(Credential("account_sid"), ":", Credential("auth_token"))
    return Signing(
        secrets={
            "account_sid": Secret(
                label="Account SID", description="From Impact.com > Settings > API."
            ),
            "auth_token": Secret(
                label="Auth Token", description="The same API account's Auth Token."
            ),
        },
        headers={"Authorization": Concat("Basic ", Encode("base64", pair))},
    )


class ImpactConnection(_ApiKeyPreset):
    """Impact.com's API with an Account SID and Auth Token.

    Copy the Account SID and Auth Token from Impact.com under Settings > API, declare a stable
    key, deploy, then paste both into the connection. The backend sends them with HTTP Basic
    authentication. Use ``get_connection(key).get_http_client()`` with paths relative to
    ``https://api.impact.com/``, such as ``/Advertisers/{AccountSID}/Actions``; ask for JSON
    with ``Accept: application/json``. ``read_only=True`` refuses writes.
    """

    name: str = "Impact.com"
    provider: str = "impact"
    apis: dict[str, str] = Field(default_factory=lambda: {"api": IMPACT_API})
    signing: Signing | None = Field(default_factory=_impact_signing)


class PipedriveConnection(_ApiKeyPreset):
    """Pipedrive's API with a user's personal API token.

    Copy the token from Pipedrive under your profile > Personal preferences > API, declare a
    stable key, deploy, then paste it into the connection. The backend sends it as Pipedrive's
    ``api_token`` query parameter. Use ``get_connection(key).get_http_client()`` with paths
    relative to ``https://api.pipedrive.com/``: ``/api/v2/deals`` for API v2, ``/v1/users/me``
    for v1. The token acts as its user; ``read_only=True`` refuses writes.
    """

    name: str = "Pipedrive"
    provider: str = "pipedrive"
    query: Mapping[str, SecretReference] = Field(
        default_factory=lambda: {
            "api_token": Secret(
                label="API token",
                description="From Pipedrive > Personal preferences > API.",
            )
        }
    )
    apis: dict[str, str] = Field(default_factory=lambda: {"api": PIPEDRIVE_API})


class FixerConnection(_ApiKeyPreset):
    """Fixer's foreign exchange rates with an API access key.

    Copy the access key from the Fixer dashboard, declare a stable key, deploy, then paste it into
    the connection. The backend sends it as Fixer's ``access_key`` query parameter over HTTPS,
    which Fixer serves on its paid plans only. Use ``get_connection(key).get_http_client()`` with
    paths relative to ``https://data.fixer.io/api/``, such as ``/latest`` or ``/2026-11-30``
    with ``base`` and ``symbols``.
    """

    name: str = "Fixer"
    provider: str = "fixer"
    query: Mapping[str, SecretReference] = Field(
        default_factory=lambda: {
            "access_key": Secret(label="API access key", description="From the Fixer dashboard.")
        }
    )
    apis: dict[str, str] = Field(default_factory=lambda: {"api": FIXER_API})
