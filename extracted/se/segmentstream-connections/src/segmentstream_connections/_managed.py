"""Discoverable declarations for SegmentStream-owned OAuth applications."""

import re
from collections.abc import Mapping
from typing import ClassVar, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from ._cloudflare_scopes import CLOUDFLARE_DEFAULT_SCOPES, CLOUDFLARE_OAUTH_SCOPES
from ._mcp import McpApi, McpTool
from ._oauth2 import Secret, SecretReference

TIKTOK_MCP_URL = "https://business-api.tiktok.com/open_mcp/tt-ads-mcp-flat"
# TikTok names each MCP tool for its endpoint; only these verbs read.
_TIKTOK_READ_TOOL = re.compile(r"_(?:get|search|check)$")


class _ManagedConnection(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    type: ClassVar[Literal["managed"]] = "managed"
    provider: ClassVar[str]
    # Whether the provider admits the workspace's own OAuth application. Providers whose
    # requests carry SegmentStream's developer token or application secret do not.
    own_application_supported: ClassVar[bool] = False
    # Whether SegmentStream operates an OAuth application for the provider. Without one,
    # declarations default to and admit only the workspace's own application.
    segmentstream_application_supported: ClassVar[bool] = True
    available_scopes: ClassVar[tuple[str, ...]] = ()
    own_available_scopes: ClassVar[tuple[str, ...] | None] = None
    # The permissions requested when ``scopes`` is not given, for a provider that offers more than
    # one authorization may request (Cloudflare offers several hundred); otherwise all available.
    default_scopes_selection: ClassVar[tuple[str, ...] | None] = None
    # Permissions admitted with either application only when ``scopes`` names them, never by
    # default, so a release that adds one leaves existing authorizations unchanged.
    optional_scopes: ClassVar[tuple[str, ...]] = ()
    # The permissions an owned declaration (``owner="user"``) may request, for a preset whose
    # operations SegmentStream reviewed for per-person use; ``None`` for a preset that cannot be
    # owned. Its default leaves out every other permission.
    owned_scopes: ClassVar[tuple[str, ...] | None] = None
    key: str
    name: str
    read_only: bool = Field(default=False, strict=True)
    owner: Literal["user"] | None = None
    """``"user"`` makes the connection owned: each user of the workspace app connects their own
    account, and code running as that user uses that user's credential. Only presets that support
    it accept it."""
    application: Literal["segmentstream", "own"] = "segmentstream"
    """Whose OAuth application authorizes the connection.

    ``"segmentstream"`` uses SegmentStream's application. ``"own"`` uses yours: after
    deployment, enter its client ID and secret on the connection, add the redirect URI shown
    there to your application, then authorize. Requests stay limited to the same provider
    operations either way.
    """
    scopes: tuple[str, ...] = ()
    """Requested permissions, defaulting to all available in this SDK release, or, for a provider
    that offers more than one authorization may request, such as Cloudflare, to its read-only
    defaults.

    Pin a subset to keep it across SDK upgrades. TikTok and X use application-controlled
    permissions and accept only an empty tuple. Selecting scopes never expands the proxy's
    admitted operations, except that a write permission a preset never requests by default,
    such as LinkedIn Community's ``w_organization_social``, admits that preset's writes.
    """

    @model_validator(mode="before")
    @classmethod
    def default_scopes(cls, value: object) -> object:
        if isinstance(value, dict) and value.get("scopes") is None:
            available = (
                cls.own_available_scopes
                if value.get("application") == "own" and cls.own_available_scopes is not None
                else cls.available_scopes
            )
            selected = (
                available if cls.default_scopes_selection is None else cls.default_scopes_selection
            )
            if value.get("owner") is not None and cls.owned_scopes is not None:
                # An owned declaration requests by default only what an owned key may request.
                selected = tuple(scope for scope in selected if scope in cls.owned_scopes)
            return {**value, "scopes": selected}
        return value

    @field_validator("key")
    @classmethod
    def validate_key(cls, value: str) -> str:
        key = value.strip()
        if re.fullmatch(r"[a-z][a-z0-9_]{0,63}", key) is None:
            raise ValueError("connection key must be a lowercase identifier")
        return key

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        name = " ".join(value.split())
        if not 2 <= len(name) <= 80:
            raise ValueError("connection name must contain 2 to 80 characters")
        return name

    @model_validator(mode="after")
    def validate_owner(self) -> Self:
        if self.owner is None:
            return self
        if self.owned_scopes is None:
            raise ValueError(f"{type(self).__name__} does not support owner")
        refused = [scope for scope in self.scopes if scope not in self.owned_scopes]
        if refused:
            raise ValueError(
                f"an owned {type(self).__name__} may not request {', '.join(refused)}: "
                "SegmentStream refuses every operation it serves to a user's own credential"
            )
        return self

    @model_validator(mode="after")
    def validate_application(self) -> Self:
        if self.application == "own" and not self.own_application_supported:
            raise ValueError(
                f"{type(self).__name__} authorizes only through SegmentStream's application"
            )
        if self.application == "segmentstream" and not self.segmentstream_application_supported:
            raise ValueError(
                f"{type(self).__name__} authorizes only through your own OAuth application"
            )
        available = (
            self.own_available_scopes
            if self.application == "own" and self.own_available_scopes is not None
            else self.available_scopes
        ) + self.optional_scopes
        if len(self.scopes) > 64 or len(set(self.scopes)) != len(self.scopes):
            raise ValueError("scopes must name at most 64 permissions, each once")
        # A workspace may register either a GitHub App (no scopes) or an OAuth App.
        if available and not self.scopes and self.provider != "github":
            raise ValueError("scopes must name at least one permission")
        if any(scope not in available for scope in self.scopes):
            raise ValueError(f"scopes must be a subset of {available!r}")
        return self

    def requested_scopes(self) -> tuple[str, ...]:
        """The exact permissions published in the connections manifest."""
        return self.scopes


class ClaudeCodeRoutineConnection(_ManagedConnection):
    """Start the user's bound Claude Code cloud routine with POST /fire.

    The user connects its trigger ID and bearer token together in the workspace app.
    Connecting never fires the routine. Each call starts a new Claude Code session.
    """

    provider: ClassVar[str] = "claude_code_routine"
    owned_scopes: ClassVar[tuple[str, ...]] = ()
    owner: Literal["user"] = "user"
    name: str = "Claude Code routine"


class _PersonalTelegramBotConnection(_ManagedConnection):
    """The per-user grant published by TelegramBotConnection(owner="user")."""

    provider: ClassVar[str] = "telegram_bot"
    owned_scopes: ClassVar[tuple[str, ...]] = ()
    owner: Literal["user"] = "user"
    name: str = "Telegram Bot"


class TelegramAccountConnection(_ManagedConnection):
    """Connect a Telegram user account to read conversations and send messages as that account.

    A shared declaration connects one team account. Set ``owner="user"`` for each workspace
    member to connect their own account. The Telegram session is held by the platform.
    """

    provider: ClassVar[str] = "telegram_account"
    own_application_supported: ClassVar[bool] = True
    owned_scopes: ClassVar[tuple[str, ...]] = ()
    name: str = "Telegram Account"


class GoogleAdsConnection(_ManagedConnection):
    """Google Ads account discovery and GAQL reporting, managed by SegmentStream.

    Declare a stable key, deploy, then authorize through the UI or CLI. Use
    ``get_connection(key).get_http_client()`` during execution. OAuth credentials,
    developer-token injection and refresh are owned by the backend.
    """

    provider: ClassVar[str] = "google_ads"
    available_scopes: ClassVar[tuple[str, ...]] = ("https://www.googleapis.com/auth/adwords",)
    name: str = "Google Ads"


class MetaAdsConnection(_ManagedConnection):
    """Meta Marketing API account discovery and reporting, managed by SegmentStream.

    Declare a stable key, deploy, then authorize through the UI or CLI. Use
    ``get_connection(key).get_http_client()`` during execution. Provider tokens
    and application-secret proofs remain in the backend.

    Set ``application="own"`` to authorize through your own Meta app: enter its App ID and
    App secret on the connection and add the redirect URI shown there to the app's Facebook
    Login settings. The backend proves your app's secret on every request.
    """

    own_application_supported: ClassVar[bool] = True
    provider: ClassVar[str] = "meta_ads"
    available_scopes: ClassVar[tuple[str, ...]] = ("ads_read",)
    name: str = "Meta Ads"


class MicrosoftAdsConnection(_ManagedConnection):
    """Microsoft Advertising account discovery and reporting, managed by SegmentStream."""

    provider: ClassVar[str] = "microsoft_ads"
    available_scopes: ClassVar[tuple[str, ...]] = ("https://ads.microsoft.com/msads.manage",)
    name: str = "Microsoft Advertising"


class MicrosoftTeamsConnection(_ManagedConnection):
    """Microsoft Teams through Microsoft Graph, on the signed-in member's behalf.

    Declare a stable key, deploy, then authorize: the member signs in with their work or
    school Microsoft account on Microsoft's consent page, through SegmentStream's Microsoft
    Entra application. Reading channel messages and team members needs a tenant administrator's
    consent, which Microsoft asks for on that page; pin ``scopes`` to fewer permissions where
    an administrator will not grant them. Access tokens are refreshed by the backend.

    The client reaches ``https://graph.microsoft.com/v1.0/``: the member's profile
    (``/me``) and other users' basic profiles, joined teams with their channels and members,
    channel messages with replies, hosted images and reactions, the member's chats with their
    members, messages and reactions, and files in a channel's folder (``filesFolder``), read
    through the item's ``@microsoft.graph.downloadUrl`` and uploaded by name or through an
    upload session. Nothing is deleted, and no team, channel or chat is created or changed. Each
    request needs the permission named for it in Microsoft Graph's reference among the
    connection's ``scopes``. Channel and chat IDs such as ``19:abc@thread.tacv2`` go into paths
    unencoded; upload file names are limited to letters, digits, ``.``, ``_`` and ``-``.

    Set ``application="own"`` to authorize through your own Entra application instead: register
    it for accounts in any organizational directory (multi-tenant), add the redirect URI shown
    on the connection as a Web redirect URI and the delegated Microsoft Graph permissions you
    request, then enter its application (client) ID and a client secret value on the connection.
    """

    provider: ClassVar[str] = "microsoft_teams"
    available_scopes: ClassVar[tuple[str, ...]] = (
        "User.Read",
        "User.ReadBasic.All",
        "Team.ReadBasic.All",
        "Channel.ReadBasic.All",
        "TeamMember.Read.All",
        "ChannelMessage.Read.All",
        "ChannelMessage.Send",
        "Chat.ReadWrite",
        "Files.ReadWrite.All",
    )
    own_application_supported: ClassVar[bool] = True
    name: str = "Microsoft Teams"


class PinterestAdsConnection(_ManagedConnection):
    """Pinterest Ads account discovery and reporting, managed by SegmentStream.

    Declare a stable key, deploy, then authorize on Pinterest's consent page. The preset requests
    ``ads:read`` and ``user_accounts:read``; access tokens are refreshed by the backend.

    The client reaches the Pinterest API v5 at ``https://api.pinterest.com/v5/``: the member's
    account and ad accounts, an account's campaigns, ad groups and ads, and the analytics of an
    account or any of those entities. Lists page with ``page_size`` and ``bookmark``. Nothing is
    created or changed.

    Set ``application="own"`` to authorize through a Pinterest app of your own, created in the
    Pinterest developer portal with the redirect URI shown on the connection, then enter its app
    ID and secret.
    """

    provider: ClassVar[str] = "pinterest_ads"
    available_scopes: ClassVar[tuple[str, ...]] = ("ads:read", "user_accounts:read")
    own_application_supported: ClassVar[bool] = True
    name: str = "Pinterest Ads"


class RedditAdsConnection(_ManagedConnection):
    """Reddit Ads account discovery and reporting, managed by SegmentStream.

    Declare a stable key, deploy, then authorize on Reddit's consent page. The preset requests a
    permanent ``adsread`` grant; access tokens are refreshed by the backend.

    The client reaches the Reddit Ads API v3 at ``https://ads-api.reddit.com/api/v3/``: the
    member's businesses and their ad accounts, an account's campaigns, ad groups and ads, and
    ``POST /ad_accounts/{id}/reports``. Lists page with ``page.size`` and ``page.token``. Nothing
    is created or changed.

    Set ``application="own"`` to authorize through a Reddit developer application of your own,
    created under Developer Applications in your Reddit Ads business with the redirect URI shown
    on the connection, then enter its client ID and secret.
    """

    provider: ClassVar[str] = "reddit_ads"
    available_scopes: ClassVar[tuple[str, ...]] = ("adsread",)
    own_application_supported: ClassVar[bool] = True
    name: str = "Reddit Ads"


class SnapchatAdsConnection(_ManagedConnection):
    """Snapchat Ads account discovery and reporting, managed by SegmentStream.

    Declare a stable key, deploy, then authorize on Snapchat's consent page. The preset requests
    ``snapchat-marketing-api``; access tokens are refreshed by the backend.

    The client reaches the Snapchat Marketing API at ``https://adsapi.snapchat.com/v1/``: the
    member's organizations and their ad accounts, an account's campaigns, ad squads and ads, and
    the stats of an account or any of those entities. Lists page with ``limit`` and ``cursor``.
    Nothing is created or changed.

    Set ``application="own"`` to authorize through a Snapchat OAuth app of your own, created in
    Business Manager with the redirect URI shown on the connection, then enter its client ID and
    secret.
    """

    provider: ClassVar[str] = "snapchat_ads"
    available_scopes: ClassVar[tuple[str, ...]] = ("snapchat-marketing-api",)
    own_application_supported: ClassVar[bool] = True
    name: str = "Snapchat Ads"


class TikTokAdsConnection(_ManagedConnection):
    """TikTok Ads account discovery and reporting, managed by SegmentStream.

    Set ``mcp_tools`` to add ``mcp``, the TikTok for Business MCP Server, reached with the
    connection's existing authorization: no new consent. Name each tool as TikTok's tool list
    does. Declare a tool ``McpTool.read()`` only if its name ends in ``_get``, ``_search`` or
    ``_check``; declare every other tool, such as ``campaign_create``, ``McpTool.write()``.
    Without ``mcp_tools`` the connection admits only the read operations of its ``ads`` API.
    """

    provider: ClassVar[str] = "tiktok_ads"
    name: str = "TikTok Ads"
    mcp_tools: dict[str, McpTool] | None = None
    """Tools of the TikTok for Business MCP Server to expose as the connection's ``mcp`` API."""

    @model_validator(mode="after")
    def validate_mcp_tools(self) -> Self:
        if self.mcp_tools is None:
            return self
        McpApi(TIKTOK_MCP_URL, tools=self.mcp_tools)
        for name, tool in self.mcp_tools.items():
            if tool.access == "read" and _TIKTOK_READ_TOOL.search(name) is None:
                raise ValueError(
                    f"TikTok MCP tool {name} may change something: declare it McpTool.write()"
                )
        return self


class LinkedInAdsConnection(_ManagedConnection):
    """LinkedIn Ads discovery, reporting and conversions, managed by SegmentStream.

    Set ``application="own"`` to authorize through your own LinkedIn application with the
    Advertising and Conversions API products. Pin ``scopes=("r_ads", "r_ads_reporting")``
    for reporting access without conversion permissions.
    """

    provider: ClassVar[str] = "linkedin_ads"
    available_scopes: ClassVar[tuple[str, ...]] = ("r_ads", "r_ads_reporting", "rw_conversions")
    own_application_supported: ClassVar[bool] = True
    name: str = "LinkedIn Ads"


LinkedInCommunityScope = Literal[
    "r_basicprofile",
    "r_member_postAnalytics",
    "r_member_profileAnalytics",
    "r_organization_social",
    "r_organization_social_feed",
    "rw_organization_admin",
    "w_organization_social",
]


class LinkedInCommunityConnection(_ManagedConnection):
    """LinkedIn member and page analytics, and page posts, through the Community Management API.

    One declaration authorizes one LinkedIn member. The client reads the member's profile,
    post and follower analytics, and the pages the member administers with their posts and
    statistics. LinkedIn requires the Community Management API to be the only product of
    its application, so it uses a different application from ``LinkedInAdsConnection``.

    By default it requests ``r_basicprofile``, ``r_member_postAnalytics``,
    ``r_organization_social``, ``r_organization_social_feed`` and ``rw_organization_admin``,
    and requests stay read-only. Add ``w_organization_social`` to ``scopes`` to also create
    and delete posts of the pages the member administers and upload their images and videos
    through the ``uploads`` API; it is never requested by default. LinkedIn refuses an authorization
    requesting a permission the application lacks, so set ``scopes`` to exactly the
    permissions it has. ``read_only=True`` refuses every write whichever scopes are granted.
    """

    provider: ClassVar[str] = "linkedin_community"
    own_application_supported: ClassVar[bool] = True
    name: str = "LinkedIn Community"
    scopes: tuple[LinkedInCommunityScope, ...] = ()
    available_scopes: ClassVar[tuple[str, ...]] = (
        "r_basicprofile",
        "r_member_postAnalytics",
        "r_organization_social",
        "r_organization_social_feed",
        "rw_organization_admin",
    )
    own_available_scopes: ClassVar[tuple[str, ...] | None] = (
        "r_basicprofile",
        "r_member_postAnalytics",
        "r_member_profileAnalytics",
        "r_organization_social",
        "r_organization_social_feed",
        "rw_organization_admin",
    )
    optional_scopes: ClassVar[tuple[str, ...]] = ("w_organization_social",)


class XAdsConnection(_ManagedConnection):
    """X Ads account discovery and reporting, managed by SegmentStream."""

    provider: ClassVar[str] = "x_ads"
    name: str = "X Ads"


class HubSpotConnection(_ManagedConnection):
    """HubSpot CRM read access, managed by SegmentStream.

    One declaration authorizes one HubSpot account. The client reads contacts,
    companies and deals with their properties, pipelines, owners and associations.
    Short-lived access tokens are refreshed by the backend. Set ``application="own"`` to
    authorize through your own HubSpot app, which must request the same scopes.
    """

    provider: ClassVar[str] = "hubspot"
    available_scopes: ClassVar[tuple[str, ...]] = ("crm.objects.contacts.read", "crm.export")
    own_application_supported: ClassVar[bool] = True
    name: str = "HubSpot"


class GoogleSheetsConnection(_ManagedConnection):
    """Google Sheets read access, managed by SegmentStream.

    One declaration authorizes one Google account. The client reads spreadsheet metadata
    and cell values of spreadsheets that account can open, by spreadsheet ID. Pass A1
    ranges as the ``ranges`` query parameter. Access tokens are refreshed by the backend.
    Set ``application="own"`` to authorize through your own Google OAuth client.
    """

    provider: ClassVar[str] = "google_sheets"
    available_scopes: ClassVar[tuple[str, ...]] = (
        "https://www.googleapis.com/auth/spreadsheets.readonly",
    )
    own_application_supported: ClassVar[bool] = True
    name: str = "Google Sheets"


class GoogleAnalyticsConnection(_ManagedConnection):
    """Google Analytics 4 reports and property discovery, managed by SegmentStream.

    One declaration authorizes one Google account, with read access to the GA4 accounts and
    properties it can open. The default ``data`` API runs reports by property ID: POST
    ``/properties/{id}:runReport``, ``:runPivotReport``, their batch forms,
    ``:runRealtimeReport`` and ``:checkCompatibility``, and GET ``/properties/{id}/metadata``.
    ``api="admin"`` lists account summaries, accounts and properties, and reads a property's
    data streams, custom dimensions and metrics, key events and Google Ads links. Access
    tokens are refreshed by the backend. Set ``application="own"`` to authorize through your
    own Google OAuth client.
    """

    provider: ClassVar[str] = "google_analytics"
    available_scopes: ClassVar[tuple[str, ...]] = (
        "https://www.googleapis.com/auth/analytics.readonly",
    )
    own_application_supported: ClassVar[bool] = True
    name: str = "Google Analytics"


class CampaignManager360Connection(_ManagedConnection):
    """Campaign Manager 360 reports and trafficking reads, managed by SegmentStream.

    One declaration authorizes one Google account, with the Campaign Manager 360 user profiles
    it holds. The client reaches the Campaign Manager 360 API at
    ``https://dfareporting.googleapis.com/dfareporting/v5/``: list ``/userprofiles``, create,
    run and read a profile's reports and their files, query report dimension values, and read
    the accounts, advertisers, campaigns, placements, ads, creatives and sites a report names.
    Download a report file with GET ``/reports/{reportId}/files/{fileId}?alt=media``. Nothing
    trafficked is created, changed or deleted. Access tokens are refreshed by the backend. Set
    ``application="own"`` to authorize through your own Google OAuth client.
    """

    provider: ClassVar[str] = "campaign_manager_360"
    available_scopes: ClassVar[tuple[str, ...]] = (
        "https://www.googleapis.com/auth/dfareporting",
        "https://www.googleapis.com/auth/dfatrafficking",
    )
    own_application_supported: ClassVar[bool] = True
    name: str = "Campaign Manager 360"


class DisplayVideo360Connection(_ManagedConnection):
    """Display & Video 360 entities and Bid Manager reports, managed by SegmentStream.

    One declaration authorizes one Google account, with the partners and advertisers it can
    open. The default ``api`` reaches the Display & Video 360 API at
    ``https://displayvideo.googleapis.com/v4/``: partners, advertisers and an advertiser's
    campaigns, insertion orders, line items and creatives. ``api="reports"`` reaches the Bid
    Manager API at ``https://doubleclickbidmanager.googleapis.com/v2/``: create, run and read
    queries and their reports. A report's file is at its ``googleCloudStoragePath``, a signed
    URL to fetch without the connection. Nothing in Display & Video 360 is created, changed or
    deleted. Access tokens are refreshed by the backend. Set ``application="own"`` to authorize
    through your own Google OAuth client.
    """

    provider: ClassVar[str] = "display_video_360"
    available_scopes: ClassVar[tuple[str, ...]] = (
        "https://www.googleapis.com/auth/display-video",
        "https://www.googleapis.com/auth/doubleclickbidmanager",
    )
    own_application_supported: ClassVar[bool] = True
    name: str = "Display & Video 360"


class GmailConnection(_ManagedConnection):
    """Gmail access to one Google account's mailbox, through your own Google OAuth client.

    Google admits Gmail's restricted scopes only on internal or verified applications, so
    the declaration always uses ``application="own"``: after deployment, enter the client
    ID and secret of a Web application OAuth client and add the redirect URI shown on the
    connection to it. The client reaches the Gmail API on ``users/me``: messages, threads,
    attachments, history, labels, drafts, sending and settings. Permanent deletion is not
    admitted; trash messages instead. By default it requests every scope below, except
    full mail access; pin ``scopes`` to the ones you use. Access tokens are refreshed by
    the backend.

    With ``owner="user"`` each user of the workspace app connects their own mailbox. Such a
    connection cannot request ``gmail.settings.sharing`` and its default leaves it out: it
    cannot set up forwarding, delegates, filters, send-as identities, IMAP or POP access, a
    vacation responder or client-side encryption, which would outlive the user's consent.
    """

    provider: ClassVar[str] = "gmail"
    available_scopes: ClassVar[tuple[str, ...]] = (
        "https://www.googleapis.com/auth/gmail.readonly",
        "https://www.googleapis.com/auth/gmail.labels",
        "https://www.googleapis.com/auth/gmail.send",
        "https://www.googleapis.com/auth/gmail.compose",
        "https://www.googleapis.com/auth/gmail.insert",
        "https://www.googleapis.com/auth/gmail.modify",
        "https://www.googleapis.com/auth/gmail.settings.basic",
        "https://www.googleapis.com/auth/gmail.settings.sharing",
    )
    owned_scopes: ClassVar[tuple[str, ...] | None] = tuple(
        scope
        for scope in available_scopes
        if scope != "https://www.googleapis.com/auth/gmail.settings.sharing"
    )
    own_application_supported: ClassVar[bool] = True
    segmentstream_application_supported: ClassVar[bool] = False
    name: str = "Gmail"
    application: Literal["segmentstream", "own"] = "own"


class WhatsAppConnection(_ManagedConnection):
    """A WhatsApp Business number, connected through SegmentStream's Meta app.

    Declare a stable key, deploy, then authorize in either way Meta offers: the member finishes
    Meta's Embedded Signup and connects a number, or, for a number in the business portfolio
    that owns the app, which Embedded Signup does not offer, enters a system user token of the
    app with both WhatsApp permissions and the ID of the WhatsApp Business account it reaches
    (``segmentstream connection authorize KEY --token-file - --account ID``). A number already
    used in the WhatsApp Business app stays there (Coexistence). The client reaches the Cloud API
    through aliases for the connected number and account, so code never handles their IDs:
    ``POST /phone/messages``, ``GET /phone``, ``GET /media/{id}``, ``DELETE /media/{id}`` and
    ``/account/message_templates``. Eligible Cloud API numbers can list and create invitation-only
    groups with ``GET /phone/groups`` and ``POST /phone/groups``. Messages send media by ``link``.
    Download media through ``api="media"`` after checking the returned URL's origin is exactly
    ``https://lookaside.fbsbx.com``. SegmentStream relays inbound messages, echoes, history and
    statuses to the workspace's ontology webhook named like the connection key, declared
    without a signature.

    Set ``history=True`` to request the contacts and up to six months of chat history of a
    Coexistence number when it connects; Meta allows this once, within 24 hours.

    Set ``coexistence=False`` to onboard through Meta's standard Embedded Signup instead, for a
    number used only through the Cloud API: a new number, or one removed from the WhatsApp apps
    first.

    Set ``application="own"`` to connect through your own Meta app instead: enter its App ID,
    App secret and a webhook verify token of your choice on the connection, then authorize with
    a system user token of the app, or, for an app admitted to Embedded Signup as a Tech
    Provider, enter its Embedded Signup configuration ID, add the redirect URI shown there to
    the app and authorize through Embedded Signup. Then enter the webhook URL the connection
    shows, with that verify token, in the app's WhatsApp webhook settings: messages reach the
    workspace as with SegmentStream's app.
    """

    own_application_supported: ClassVar[bool] = True
    provider: ClassVar[str] = "whatsapp"
    available_scopes: ClassVar[tuple[str, ...]] = (
        "whatsapp_business_management",
        "whatsapp_business_messaging",
    )
    name: str = "WhatsApp Business Platform"
    history: bool = Field(default=False, strict=True)
    """Request a Coexistence number's contacts and chat history when it connects."""
    coexistence: bool = Field(default=True, strict=True)
    """Offer Coexistence, keeping a WhatsApp Business app number working in the app.

    ``False`` onboards through Meta's standard Embedded Signup, for the Cloud API only.
    """

    @model_validator(mode="after")
    def validate_history(self) -> Self:
        if self.history and not self.coexistence:
            raise ValueError("history requires coexistence")
        return self


class GitHubConnection(_ManagedConnection):
    """GitHub API through the SegmentStream GitHub App, your own OAuth client or a token.

    Set repository="owner/name" for the bot, or explicitly opt into the authorizing
    user's access with as_user=True. In user mode use paths such as
    ``repos/owner/name/pulls`` or ``graphql``. GitHub App permissions come from GitHub,
    not OAuth scopes. A shared connection can use the member's granted repositories.

    With your own GitHub OAuth App, set ``application="own", scopes=("repo",)`` for
    private repositories. This broad GitHub OAuth scope covers all private repositories
    the member can reach. Leave scopes empty for a GitHub App.

    Set ``repository="owner/name"`` for repository-relative REST paths such as
    ``pulls``, ``issues`` or ``contents/README.md``. Choose Connect GitHub and
    authorize as a repository administrator. This exchanges
    consent for a renewable single-repository installation token and routes repository
    events to the connection's webhook. A supplied token or ``application="own"``
    uses the same REST paths with its own permissions and no platform event delivery.
    Set ``read_only=True`` to refuse writes, including all GraphQL POST requests.
    """

    provider: ClassVar[str] = "github"
    own_application_supported: ClassVar[bool] = True
    default_scopes_selection: ClassVar[tuple[str, ...]] = ()
    own_available_scopes: ClassVar[tuple[str, ...]] = (
        "repo",
        "public_repo",
        "repo:status",
        "repo_deployment",
        "repo:invite",
        "security_events",
        "workflow",
        "read:org",
        "read:user",
        "user:email",
        "notifications",
        "read:discussion",
        "write:discussion",
        "read:project",
        "project",
        "read:packages",
    )
    name: str = "GitHub"
    include_billing: bool = Field(default=False, strict=True)
    """Add the repository owner's read-only billing usage API alongside repository and MCP.
    The managed App checks organization ownership during authorization."""
    billing_only: bool = Field(default=False, strict=True)
    """Read the repository owner's organization billing usage only. Requires read_only=True
    and organization owner consent for App access. No repository calls or webhook deliveries."""
    mcp_tools: dict[str, McpTool] | None = None
    """Tools to expose through GitHub's hosted MCP API for a single installed repository."""
    repository: str | None = None
    as_user: bool = Field(default=False, strict=True)
    """Allow the shared workspace connection to act as the authorizing GitHub user."""

    @model_validator(mode="after")
    def validate_identity(self) -> Self:
        if self.include_billing or self.billing_only or self.mcp_tools is not None:
            if not self.repository:
                raise ValueError("GitHub billing and MCP need a repository")
            if self.billing_only and (
                self.include_billing or not self.read_only or self.mcp_tools is not None
            ):
                raise ValueError(
                    "billing_only requires read_only=True without MCP or include_billing"
                )
            if self.mcp_tools is not None:
                owner, repo = self.repository.split("/")
                McpApi("https://api.githubcopilot.com/mcp/", tools=self.mcp_tools)
                for name, tool in self.mcp_tools.items():
                    if name not in {
                        "search_code",
                        "get_file_contents",
                        "list_commits",
                        "get_commit",
                        "list_branches",
                        "list_tags",
                        "list_releases",
                        "list_pull_requests",
                        "pull_request_read",
                        "search_pull_requests",
                        "list_issues",
                        "search_issues",
                        "issue_read",
                        "issue_write",
                    } or tool.access != ("write" if name == "issue_write" else "read"):
                        raise ValueError(f"Unsupported GitHub MCP tool or access level: {name}")
                    if name != "search_code" and (
                        tool.fixed.get("owner") != owner or tool.fixed.get("repo") != repo
                    ):
                        raise ValueError(
                            f"Fix owner and repo to the installed repository for {name}"
                        )
        if self.as_user and (self.repository or self.application == "own"):
            raise ValueError("as_user=True requires the managed GitHub app without a repository")
        if self.application == "segmentstream" and not self.repository and not self.as_user:
            raise ValueError(
                "Set repository='owner/name' for the GitHub App bot, or explicitly set "
                "as_user=True to share the authorizing user's access"
            )
        return self

    @field_validator("repository")
    @classmethod
    def validate_repository(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not re.fullmatch(
            r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,37}[a-zA-Z0-9])?/[a-zA-Z0-9_.-]{1,100}",
            value,
        ) or value.split("/")[1] in (".", ".."):
            raise ValueError("repository must be owner/name")
        return value.lower()


class VercelConnection(_ManagedConnection):
    """Vercel's REST API, through Sign in with Vercel or an access token.

    Declare a stable key, deploy, then authorize in either way Vercel offers: through
    SegmentStream's Vercel app, on Vercel's consent page, granting the app's permissions to a
    team; or with an access token you supply, created in Vercel > Account Settings > Tokens and
    scoped to the team, or to one project, which then reaches only that project's endpoints
    (``segmentstream connection authorize KEY --token-file -``). The
    connection acts as the member who authorized it, so it can do what that member may: a team's
    invoices need its Owner or Billing role. The backend refreshes consent tokens; a supplied
    token is used until it expires or is revoked in Vercel.

    The client reaches ``https://api.vercel.com/``, reads and writes, with each endpoint's
    version in its path, and team resources take the team as ``teamId``: projects and their
    environment variables, deployments, domains, a team's invoices (``/v1/invoices``,
    ``/v1/invoices/{id}``, ``/v1/invoices/upcoming``) and the rest of Vercel's API, with the
    query parameters and body fields its API reference names. Operations that would hand out a
    raw credential or delete the user or a team are never admitted. Set ``read_only=True`` to
    refuse every write. An invoice's ``pdfDownloadUrl`` is a signed link on another host: fetch
    it without the connection.

    Set ``application="own"`` to authorize through your own Vercel app instead: enter its
    client ID and secret on the connection and add the redirect URI shown there to the app.
    Only the consent flow reads them; a token you supply needs neither.
    """

    provider: ClassVar[str] = "vercel"
    available_scopes: ClassVar[tuple[str, ...]] = ("openid", "offline_access")
    own_application_supported: ClassVar[bool] = True
    name: str = "Vercel"


class CloudflareConnection(_ManagedConnection):
    """Cloudflare's API, through Cloudflare's consent page or an API token.

    Declare a stable key, deploy, then authorize in either way Cloudflare offers: through
    SegmentStream's Cloudflare OAuth client, on Cloudflare's consent page, where the member
    chooses the accounts it may reach; or with an API token you supply, a user API token
    created under My Profile > API Tokens, or an account API token created under Manage
    Account > Account API Tokens, with the ID of its account
    (``segmentstream connection authorize KEY --token-file - --account ACCOUNT-ID``). The
    backend refreshes consent tokens; a supplied token is used until it expires or is revoked
    in Cloudflare.

    The consent flow grants the permissions ``scopes`` names, the permissions of API tokens
    in Cloudflare's names, such as ``dns.read`` or ``workers-scripts.write``: by default
    ``offline_access``, which keeps the authorization renewing, and the member's details, their
    accounts and zones, read-only. Name every permission the workspace needs, at most 64,
    keeping ``offline_access``. Cloudflare grants no billing permission through its consent
    page, so an account's billing history and invoices need an API token with Billing Read.

    The client reaches ``https://api.cloudflare.com/client/v4/``, reads and writes: accounts,
    zones, DNS records, Workers, R2, Access and the rest of Cloudflare's API that an API token
    may call, with the query parameters and body fields its API reference names, and an
    account's invoice and receipt PDFs (``/accounts/{account_id}/billing/history``, then
    ``/accounts/{account_id}/billing/receipts/{id}/pdf?doctype=invoice``). Operations that
    would hand out a raw credential, pay, or delete the account are never admitted, and
    credentials in responses, such as Access applications' client secrets, are removed. Set
    ``read_only=True`` to refuse every write.

    Set ``application="own"`` to authorize through your own Cloudflare OAuth client instead,
    created with the client secret sent in the Authorization header (``client_secret_basic``),
    the redirect URI shown on the connection and the scopes the declaration names: enter its
    client ID and secret on the connection. Only the consent flow reads them; a token you supply
    needs neither.
    """

    provider: ClassVar[str] = "cloudflare"
    available_scopes: ClassVar[tuple[str, ...]] = CLOUDFLARE_OAUTH_SCOPES
    default_scopes_selection: ClassVar[tuple[str, ...] | None] = CLOUDFLARE_DEFAULT_SCOPES
    own_application_supported: ClassVar[bool] = True
    name: str = "Cloudflare"


class MailchimpConnection(_ManagedConnection):
    """Mailchimp's Marketing API, through Mailchimp's consent page or an API key.

    Declare a stable key, deploy, then authorize in either way Mailchimp offers: through
    SegmentStream's Mailchimp app, on Mailchimp's consent page, where the member signs in to the
    account the connection reaches; or with an API key you supply, created under Profile >
    Extras > API keys (``segmentstream connection authorize KEY --token-file -``). Neither
    expires: the authorization lasts until the member revokes the app or deletes the key.

    The client reaches ``https://api.mailchimp.com/3.0/``, reads and writes: audiences and
    their members with status, merge fields, interests, tags and marketing permissions,
    segments, campaigns and their reports, automations, e-commerce stores, webhooks and the rest
    of the Marketing API, with the query parameters and body fields its API reference names.
    ``POST /batches``, which carries other operations in its body, is not admitted. Mailchimp's
    consent flow has no scopes: the connection can do what the member's Mailchimp user may. Set
    ``read_only=True`` to refuse every write. Mailchimp allows 10 simultaneous connections per
    user and answers ``429`` above it; the proxy does not retry.

    A webhook that names this connection checks Mailchimp's signatures against
    ``webhook_signing_secret``: create the audience's webhook with signing on, in Mailchimp's
    audience settings, and paste the secret it shows once. Reading the API never needs it.

    Set ``application="own"`` to authorize through your own Mailchimp app instead, registered
    under Profile > Extras > Registered apps with the redirect URI shown on the connection:
    enter its client ID and secret on the connection. Only the consent flow reads them; an API
    key you supply needs neither.
    """

    provider: ClassVar[str] = "mailchimp"
    own_application_supported: ClassVar[bool] = True
    name: str = "Mailchimp"
    verification: Mapping[str, SecretReference] = Field(
        default_factory=lambda: {
            "webhook_signing_secret": Secret(
                label="Webhook signing secret",
                description=(
                    "Shown once when you create an audience webhook with signing on in "
                    "Mailchimp. Only a webhook that names this connection reads it."
                ),
            )
        }
    )

    @field_validator("verification")
    @classmethod
    def validate_verification_values(
        cls, value: Mapping[str, SecretReference]
    ) -> dict[str, SecretReference]:
        from ._verification import check_verification_fields, validate_verification

        checked = validate_verification(value)
        # Named apart from the values an own application is configured with.
        check_verification_fields(checked, {"client_id", "client_secret"}, set())
        return checked  # type: ignore[return-value]
