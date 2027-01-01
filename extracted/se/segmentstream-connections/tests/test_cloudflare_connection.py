import pytest
from pydantic import ValidationError

from segmentstream_connections import CloudflareConnection
from segmentstream_connections._inspection import connections_manifest


def test_cloudflare_connection_needs_only_a_key_and_requests_read_only_defaults() -> None:
    connection = CloudflareConnection(key="cloudflare")

    assert connections_manifest((connection,))["connections"] == [
        {
            "type": "managed",
            "key": "cloudflare",
            "name": "Cloudflare",
            "provider": "cloudflare",
            "application": "segmentstream",
            "scopes": ["offline_access", "user-details.read", "account-settings.read", "zone.read"],
        }
    ]


def test_cloudflare_connection_requests_the_permissions_it_names() -> None:
    scopes = ("offline_access", "dns.read", "workers-scripts.write")
    connection = CloudflareConnection(key="cloudflare", scopes=scopes)

    assert connections_manifest((connection,))["connections"][0]["scopes"] == list(scopes)


def test_cloudflare_connection_refuses_unknown_permissions_and_more_than_one_grant_takes() -> None:
    for scopes in (("billing.read",), ("account:read",), CloudflareConnection.available_scopes):
        with pytest.raises(ValidationError):
            CloudflareConnection(key="cloudflare", scopes=scopes)


def test_cloudflare_connection_may_authorize_through_the_workspaces_own_client() -> None:
    connection = CloudflareConnection(key="cloudflare", application="own")

    assert connections_manifest((connection,))["connections"][0]["application"] == "own"
    assert connection.scopes == CloudflareConnection.default_scopes_selection


@pytest.mark.parametrize("field", ["apis", "headers", "token_url"])
def test_cloudflare_connection_fixes_its_endpoints(field: str) -> None:
    with pytest.raises(ValidationError):
        CloudflareConnection.model_validate({"key": "cloudflare", field: "https://example.com/"})


def test_cloudflare_connection_may_refuse_every_write() -> None:
    connection = CloudflareConnection(key="cloudflare", read_only=True)

    assert connections_manifest((connection,))["connections"][0]["readOnly"] is True
