import json
from importlib.metadata import version
from pathlib import Path

import pytest

from segmentstream_connections._inspection import inspect_connections
from segmentstream_connections._loader import load_connections

CATALOG = json.loads(
    (
        Path(__file__).resolve().parents[3] / "tests/fixtures/managed-connection-scopes.json"
    ).read_text()
)


def test_connection_inspector_loads_workspace_connections_without_credentials(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    (tmp_path / "connections.py").write_text(
        """
from segmentstream_connections import OAuth2Connection, secret_ref

connections = (OAuth2Connection(
    key="example",
    name="Example",
    provider="example",
    authorization_url="https://accounts.example.com/oauth/authorize",
    token_url="https://accounts.example.com/oauth/token",
    client_id=secret_ref("example-client-id"),
    client_secret=secret_ref("example-client-secret"),
    scopes=["read:data"],
),)
""".lstrip(),
        encoding="utf-8",
    )
    output_path = tmp_path / "manifest.json"
    monkeypatch.chdir(tmp_path)

    inspect_connections(output_path)

    manifest = json.loads(output_path.read_text(encoding="utf-8"))
    assert manifest["schemaVersion"] == 27
    assert manifest["sdkVersion"] == version("segmentstream-connections")
    assert manifest["connectionsFile"] == "connections.py"
    assert manifest["connections"] == [
        {
            "authorizationParameters": {},
            "authorizationUrl": AUTHORIZATION_URL,
            "clientAuthentication": "client_secret_post",
            "clientIdSecret": {
                "name": "example-client-id",
                "type": "secret",
            },
            "clientSecretSecret": {
                "name": "example-client-secret",
                "type": "secret",
            },
            "key": "example",
            "name": "Example",
            "pkce": True,
            "provider": "example",
            "requireRefreshToken": True,
            "scopes": ["read:data"],
            "tokenUrl": TOKEN_URL,
            "tokenParameters": {},
            "type": "oauth2",
            "apis": {},
            "defaultApi": None,
        }
    ]


def test_connection_loader_requires_a_tuple_named_connections(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    (tmp_path / "connections.py").write_text("connections = []\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    with pytest.raises(TypeError, match="tuple of connection declarations named connections"):
        load_connections()


AUTHORIZATION_URL = "https://accounts.example.com/oauth/authorize"
TOKEN_URL = "https://accounts.example.com/oauth/token"


def test_managed_declarations_are_discoverable_and_serialize_without_credentials(
    tmp_path, monkeypatch
):
    from segmentstream_connections import GoogleAdsConnection, MetaAdsConnection

    assert GoogleAdsConnection(key="ads").name == "Google Ads"
    assert MetaAdsConnection(key="meta").name == "Meta Ads"
    (tmp_path / "connections.py").write_text("""
from segmentstream_connections import GoogleAdsConnection, MetaAdsConnection
connections = (
    GoogleAdsConnection(key="google_ads"),
    MetaAdsConnection(key="meta_ads"),
    GoogleAdsConnection(key="agency", name="Agency ads"),
)
""")
    monkeypatch.chdir(tmp_path)
    output = tmp_path / "manifest.json"
    inspect_connections(output)
    manifest = json.loads(output.read_text())
    assert manifest["schemaVersion"] == 27
    managed = {"application": "segmentstream"}
    assert manifest["connections"] == [
        {"type": "managed", "key": "google_ads", "name": "Google Ads", "provider": "google_ads"}
        | managed
        | {"scopes": CATALOG["google_ads"]["availableScopes"]},
        {"type": "managed", "key": "meta_ads", "name": "Meta Ads", "provider": "meta_ads"}
        | managed
        | {"scopes": CATALOG["meta_ads"]["availableScopes"]},
        {"type": "managed", "key": "agency", "name": "Agency ads", "provider": "google_ads"}
        | managed
        | {"scopes": CATALOG["google_ads"]["availableScopes"]},
    ]


@pytest.mark.parametrize(
    "override",
    [
        {"provider": "other"},
        {"client_secret": "private"},
        {"apis": {"ads": "https://evil.example/"}},
    ],
)
def test_managed_declarations_reject_provider_and_credential_overrides(override):
    from pydantic import ValidationError

    from segmentstream_connections import GoogleAdsConnection

    with pytest.raises(ValidationError):
        GoogleAdsConnection(key="ads", **override)


@pytest.mark.parametrize(
    "class_name,provider",
    [
        ("MicrosoftAdsConnection", "microsoft_ads"),
        ("TikTokAdsConnection", "tiktok_ads"),
        ("RedditAdsConnection", "reddit_ads"),
        ("PinterestAdsConnection", "pinterest_ads"),
        ("SnapchatAdsConnection", "snapchat_ads"),
        ("CampaignManager360Connection", "campaign_manager_360"),
        ("DisplayVideo360Connection", "display_video_360"),
        ("LinkedInAdsConnection", "linkedin_ads"),
        ("LinkedInCommunityConnection", "linkedin_community"),
        ("XAdsConnection", "x_ads"),
        ("HubSpotConnection", "hubspot"),
        ("GoogleSheetsConnection", "google_sheets"),
        ("GoogleAnalyticsConnection", "google_analytics"),
    ],
)
def test_additional_managed_declarations(class_name, provider, tmp_path, monkeypatch):
    import segmentstream_connections
    from segmentstream_connections._loader import load_connections

    declaration_class = getattr(segmentstream_connections, class_name)
    connection = declaration_class(key=provider)
    assert connection.provider == provider
    assert not hasattr(connection, "client_secret")
    (tmp_path / "connections.py").write_text(
        f"from segmentstream_connections import {class_name}\n"
        f"connections = ({class_name}(key={provider!r}),)\n"
    )
    monkeypatch.chdir(tmp_path)
    assert load_connections() == (connection,)
    from segmentstream_connections._inspection import connections_manifest

    assert connections_manifest((connection,))["connections"] == [
        {
            "type": "managed",
            "key": provider,
            "name": connection.name,
            "provider": provider,
            "application": "segmentstream",
            "scopes": CATALOG[provider]["availableScopes"],
        }
    ]


@pytest.mark.parametrize(
    "class_name,provider",
    [
        ("LinkedInAdsConnection", "linkedin_ads"),
        ("LinkedInCommunityConnection", "linkedin_community"),
        ("HubSpotConnection", "hubspot"),
        ("GoogleSheetsConnection", "google_sheets"),
        ("GoogleAnalyticsConnection", "google_analytics"),
        ("GmailConnection", "gmail"),
        ("MetaAdsConnection", "meta_ads"),
        ("WhatsAppConnection", "whatsapp"),
        ("RedditAdsConnection", "reddit_ads"),
        ("PinterestAdsConnection", "pinterest_ads"),
        ("SnapchatAdsConnection", "snapchat_ads"),
        ("CampaignManager360Connection", "campaign_manager_360"),
        ("DisplayVideo360Connection", "display_video_360"),
    ],
)
def test_managed_declarations_may_use_the_workspace_application(class_name, provider):
    import segmentstream_connections
    from segmentstream_connections._inspection import connections_manifest

    connection = getattr(segmentstream_connections, class_name)(key="own", application="own")

    assert connections_manifest((connection,))["connections"][0] == {
        "type": "managed",
        "key": "own",
        "name": connection.name,
        "provider": provider,
        "application": "own",
        "scopes": CATALOG[provider].get("ownAvailableScopes", CATALOG[provider]["availableScopes"]),
    }


@pytest.mark.parametrize(
    "class_name",
    [
        "GoogleAdsConnection",
        "MicrosoftAdsConnection",
        "TikTokAdsConnection",
        "XAdsConnection",
    ],
)
def test_managed_declarations_signed_by_segmentstream_refuse_the_workspace_application(
    class_name,
):
    from pydantic import ValidationError

    import segmentstream_connections

    declaration_class = getattr(segmentstream_connections, class_name)

    with pytest.raises(ValidationError, match="only through SegmentStream's application"):
        declaration_class(key="own", application="own")
    with pytest.raises(ValidationError):
        declaration_class(key="own", application="workspace")


def test_gmail_authorizes_only_through_the_workspace_application(tmp_path, monkeypatch):
    from pydantic import ValidationError

    import segmentstream_connections
    from segmentstream_connections._inspection import connections_manifest
    from segmentstream_connections._loader import load_connections

    connection = segmentstream_connections.GmailConnection(key="support_inbox")
    (tmp_path / "connections.py").write_text(
        "from segmentstream_connections import GmailConnection\n"
        "connections = (GmailConnection(key='support_inbox'),)\n"
    )
    monkeypatch.chdir(tmp_path)
    assert load_connections() == (connection,)
    assert connections_manifest((connection,))["connections"] == [
        {
            "type": "managed",
            "key": "support_inbox",
            "name": "Gmail",
            "provider": "gmail",
            "application": "own",
            "scopes": CATALOG["gmail"]["availableScopes"],
        }
    ]
    readonly = segmentstream_connections.GmailConnection(
        key="inbox", scopes=("https://www.googleapis.com/auth/gmail.readonly",)
    )
    assert connections_manifest((readonly,))["connections"][0]["scopes"] == [
        "https://www.googleapis.com/auth/gmail.readonly"
    ]
    with pytest.raises(ValidationError, match="only through your own OAuth application"):
        segmentstream_connections.GmailConnection(key="inbox", application="segmentstream")
    for scopes in (
        ("https://mail.google.com/",),
        ("https://www.googleapis.com/auth/gmail.metadata",),
    ):
        with pytest.raises(ValidationError):
            segmentstream_connections.GmailConnection(key="inbox", scopes=scopes)


def test_linkedin_community_requests_exactly_the_declared_scopes():
    from pydantic import ValidationError

    from segmentstream_connections import LinkedInAdsConnection, LinkedInCommunityConnection
    from segmentstream_connections._inspection import connections_manifest

    connection = LinkedInCommunityConnection(
        key="linkedin", scopes=("r_basicprofile", "r_member_postAnalytics")
    )

    assert connections_manifest((connection,))["connections"][0]["scopes"] == [
        "r_basicprofile",
        "r_member_postAnalytics",
    ]
    for scopes in ((), ("r_basicprofile", "r_basicprofile"), ("w_member_social",)):
        with pytest.raises(ValidationError):
            LinkedInCommunityConnection(key="linkedin", scopes=scopes)
    assert LinkedInAdsConnection(key="ads", scopes=("r_ads",)).scopes == ("r_ads",)
