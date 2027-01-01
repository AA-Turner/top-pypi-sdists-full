"""Presets of the reporting APIs SegmentStream's cost reporting has always read."""

import pytest
from pydantic import ValidationError

import segmentstream_connections

KEY_PRESETS = [
    (
        "AwinConnection",
        "awin",
        {"api": "https://api.awin.com/"},
        "header",
        "Authorization",
        "Bearer",
    ),
    (
        "AppsFlyerConnection",
        "appsflyer",
        {"api": "https://hq1.appsflyer.com/api/"},
        "header",
        "Authorization",
        "Bearer",
    ),
    (
        "AppLovinConnection",
        "applovin",
        {"reporting": "https://r.applovin.com/"},
        "query",
        "api_key",
        None,
    ),
    (
        "StackAdaptConnection",
        "stackadapt",
        {"api": "https://api.stackadapt.com/"},
        "header",
        "Authorization",
        "Bearer",
    ),
    (
        "OpenAIAdsConnection",
        "openai-ads",
        {"v1": "https://api.ads.openai.com/v1/"},
        "header",
        "Authorization",
        "Bearer",
    ),
    (
        "PipedriveConnection",
        "pipedrive",
        {"api": "https://api.pipedrive.com/"},
        "query",
        "api_token",
        None,
    ),
    (
        "FixerConnection",
        "fixer",
        {"api": "https://data.fixer.io/api/"},
        "query",
        "access_key",
        None,
    ),
]


@pytest.mark.parametrize(("name", "provider", "apis", "location", "field", "scheme"), KEY_PRESETS)
def test_key_presets_send_one_secret_to_the_provider_api(
    name, provider, apis, location, field, scheme
):
    preset = getattr(segmentstream_connections, name)
    connection = preset(key="reports", read_only=True)
    assert (connection.provider, connection.apis, connection.read_only) == (provider, apis, True)
    (credential,) = connection.credentials
    assert (credential.location, credential.name, credential.scheme) == (location, field, scheme)
    assert credential.sensitive
    with pytest.raises(ValidationError, match="accepts only key and name"):
        preset(key="reports", apis={"api": "https://example.com/"})


def test_impact_signs_requests_with_basic_authentication():
    connection = segmentstream_connections.ImpactConnection(key="impact", read_only=True)
    assert connection.apis == {"api": "https://api.impact.com/"}
    assert [(c.location, c.field) for c in connection.credentials] == [
        ("signing", "account_sid"),
        ("signing", "auth_token"),
    ]
    assert connection.signing.manifest()["headers"] == {
        "Authorization": {
            "op": "concat",
            "parts": [
                "Basic ",
                {
                    "op": "encode",
                    "encoding": "base64",
                    "value": {
                        "op": "concat",
                        "parts": [
                            {"op": "credential", "field": "account_sid"},
                            ":",
                            {"op": "credential", "field": "auth_token"},
                        ],
                    },
                },
            ],
        }
    }


def test_criteo_exchanges_client_credentials_in_the_token_request_body():
    connection = segmentstream_connections.CriteoConnection(key="criteo")
    assert connection.provider == "criteo"
    assert connection.token_url == "https://api.criteo.com/oauth2/token"
    assert connection.client_authentication == "client_secret_post"
    assert connection.apis == {"api": "https://api.criteo.com/"}
    with pytest.raises(ValidationError, match="accepts only key and name"):
        segmentstream_connections.CriteoConnection(key="criteo", scopes=("x",))
