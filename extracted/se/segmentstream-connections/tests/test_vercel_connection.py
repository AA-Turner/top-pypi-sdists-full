import pytest
from pydantic import ValidationError

from segmentstream_connections import VercelConnection
from segmentstream_connections._inspection import connections_manifest


def test_vercel_connection_needs_only_a_key() -> None:
    connection = VercelConnection(key="vercel")

    assert connections_manifest((connection,))["connections"] == [
        {
            "type": "managed",
            "key": "vercel",
            "name": "Vercel",
            "provider": "vercel",
            "application": "segmentstream",
            "scopes": ["openid", "offline_access"],
        }
    ]


def test_vercel_connection_may_authorize_through_the_workspaces_own_app() -> None:
    connection = VercelConnection(key="vercel", application="own")

    assert connections_manifest((connection,))["connections"][0]["application"] == "own"


@pytest.mark.parametrize("field", ["apis", "headers", "token_url"])
def test_vercel_connection_fixes_its_endpoints(field: str) -> None:
    with pytest.raises(ValidationError):
        VercelConnection.model_validate({"key": "vercel", field: "https://example.com/"})


def test_vercel_connection_may_refuse_every_write() -> None:
    connection = VercelConnection(key="vercel", read_only=True)

    assert connections_manifest((connection,))["connections"][0]["readOnly"] is True
