"""The pipeline SDK re-exports the connections SDK's declarations.

@legacy connections.pipeline-sdk-declarations: a workspace whose connections.py imports them from
`segmentstream` or `segmentstream.connections` keeps deploying until it moves to
`segmentstream_connections`.
"""

from pathlib import Path

import pytest
import segmentstream_connections
from segmentstream_connections._loader import load_connections

import segmentstream
import segmentstream.connections

# Declarations added after the move are imported from segmentstream_connections only.
NOT_REEXPORTED = {
    "AirwallexConnection",
    "AppLovinConnection",
    "AppsFlyerConnection",
    "AwinConnection",
    "BinancePayConnection",
    "BtcPayConnection",
    "CampaignManager360Connection",
    "ClaudeCodeRoutineConnection",
    "DisplayVideo360Connection",
    "CriteoConnection",
    "FixerConnection",
    "ImpactConnection",
    "OpenAIAdsConnection",
    "PipedriveConnection",
    "StackAdaptConnection",
    "TelegramAccountConnection",
    "CloudflareConnection",
    "CoinbaseBusinessConnection",
    "CoinGateConnection",
    "CRMChatConnection",
    "FolkConnection",
    "GitHubConnection",
    "GoogleAnalyticsConnection",
    "JurnalConnection",
    "MailchimpConnection",
    "MicrosoftTeamsBotConnection",
    "MicrosoftTeamsConnection",
    "NowPaymentsConnection",
    "McpApi",
    "McpTool",
    "PinterestAdsConnection",
    "RedditAdsConnection",
    "SnapchatAdsConnection",
    "Scheme",
    "ShopifyConnection",
    "TurnstileConnection",
    "TwilioConnection",
    "Uses",
    "VercelConnection",
    "WhatsAppLinkedDeviceConnection",
    "uses",
}


@pytest.mark.parametrize("name", sorted(set(segmentstream_connections.__all__) - NOT_REEXPORTED))
def test_each_declaration_is_the_connections_sdk_class(name: str) -> None:
    declaration = getattr(segmentstream_connections, name)

    assert getattr(segmentstream, name) is declaration
    assert getattr(segmentstream.connections, name) is declaration


def test_connections_sdk_loads_declarations_imported_from_the_pipeline_sdk(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / "connections.py").write_text(
        "import segmentstream as s\n"
        "from segmentstream.connections import GoogleAdsConnection\n"
        "connections = (GoogleAdsConnection(key='ads'), s.BigQueryConnection(key='ga4'))\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    assert load_connections() == (
        segmentstream_connections.GoogleAdsConnection(key="ads"),
        segmentstream_connections.BigQueryConnection(key="ga4"),
    )
