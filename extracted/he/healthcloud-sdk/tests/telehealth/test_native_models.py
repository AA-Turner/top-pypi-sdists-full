"""Offline canonical models plus real public transport; no Agora/live calls."""

import json
from datetime import UTC, datetime
from typing import get_type_hints

import httpx
import pytest

from healthcloud.clients.telehealth import TelehealthClient
from healthcloud.models.generated.telehealth import CreateTelehealthTokenRequest
from healthcloud.models.openapi_generated.telehealth.models.connect_response import ConnectResponse
from healthcloud.models.openapi_generated.telehealth.models.create_patient_token_request import (
    CreatePatientTokenRequest,
)
from healthcloud.models.openapi_generated.telehealth.models.pool_type import PoolType
from healthcloud.models.openapi_generated.telehealth.models.telehealth_token import TelehealthToken


@pytest.mark.parametrize("uid", [123, "synthetic-user"])
def test_canonical_shared_role_request_union_round_trip(uid):
    payload = {"channel_id": "synthetic-channel", "uid": uid}
    result = CreatePatientTokenRequest.from_dict(payload)
    assert result.to_dict() == payload
    assert json.loads(result.to_json()) == payload
    assert CreatePatientTokenRequest.from_json(result.to_json()) == result
    assert get_type_hints(CreateTelehealthTokenRequest)["uid"] == int | str


@pytest.mark.parametrize(
    "invalid",
    [
        {"channel_id": "synthetic-channel"},
        {"uid": 123},
        {"channel_id": "synthetic-channel", "uid": None},
        {"channel_id": None, "uid": 123},
        {"channel_id": "synthetic-channel", "uid": True},
        {"channel_id": "synthetic-channel", "uid": 1.5},
    ],
)
def test_canonical_required_fields_and_strict_uid_reject_invalid(invalid):
    with pytest.raises(ValueError):
        CreatePatientTokenRequest.from_dict(invalid)


def test_canonical_token_datetime_connectivity_and_retained_enum():
    payload = {
        "app_id": "synthetic-app",
        "channel_id": "synthetic-channel",
        "uid": 123,
        "rtc_token": "synthetic-offline",
        "role": "patient",
        "ttl_seconds": 60,
        "expires_at": "2099-01-01T00:00:00Z",
    }
    model = TelehealthToken.from_dict(payload)
    assert model.expires_at == datetime(2099, 1, 1, tzinfo=UTC)
    assert TelehealthToken.from_json(model.to_json()) == model
    assert [item.value for item in PoolType] == ["patient", "provider", "person", "tenantadmin"]
    assert ConnectResponse.from_dict({"service": "telehealth-api", "status": "connected"}).to_dict() == {
        "service": "telehealth-api",
        "status": "connected",
    }
    for invalid in ({"service": "telehealth-api"}, {"service": 123, "status": "connected"}):
        with pytest.raises(ValueError):
            ConnectResponse.from_dict(invalid)


@pytest.mark.parametrize("role", ["patient", "provider"])
@pytest.mark.parametrize("uid", [123, "synthetic-user"])
def test_public_client_preserves_uid_wire_primitive(role, uid):
    calls = []

    def responder(request):
        calls.append(request)
        return httpx.Response(
            200,
            json={
                "app_id": "synthetic-app",
                "channel_id": "synthetic-channel",
                "uid": 123,
                "rtc_token": "synthetic-offline",
                "role": role,
                "ttl_seconds": 60,
                "expires_at": "2099-01-01T00:00:00Z",
            },
        )

    client = TelehealthClient("dev", access_token="synthetic-offline")
    client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(responder))
    try:
        result = getattr(client, f"create_{role}_token")(CreateTelehealthTokenRequest("synthetic-channel", uid))
        assert result.uid == 123
        assert result.expires_at == "2099-01-01T00:00:00Z"
        assert calls[0].method == "POST"
        assert calls[0].url.path == f"/telehealth/tokens/{role}"
        assert json.loads(calls[0].content) == {"channel_id": "synthetic-channel", "uid": uid}
    finally:
        client.close()
    assert client._client.is_closed
