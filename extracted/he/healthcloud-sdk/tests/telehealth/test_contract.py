"""Offline Telehealth channel/token contract; no RTC connection or live credentials."""

from datetime import UTC, datetime

import httpx
import pytest

from healthcloud.clients.telehealth import TelehealthClient
from healthcloud.models.generated.telehealth import CreateTelehealthTokenRequest

CHANNEL = "owned-channel"
TOKEN = "synthetic-rtc-token"


def require(value, message):
    if not value:
        raise AssertionError(message)


def validate(token, role, uid):
    require(
        token.channel_id == CHANNEL and token.role == role and token.uid == uid,
        "Token identity does not match owned channel or role",
    )
    require(bool(token.rtc_token) and token.ttl_seconds > 0, "Token is empty or has invalid TTL")
    require(datetime.fromisoformat(token.expires_at.replace("Z", "+00:00")) > datetime.now(UTC), "Token is expired")


@pytest.fixture
def clients():
    owned = []

    def responder(request):
        path = request.url.path
        if path == "/telehealth/channels":
            return httpx.Response(200, json={"channel_id": CHANNEL, "created_at": "2026-01-01T00:00:00Z"})
        role = "patient" if path.endswith("patient") else "provider"
        body = __import__("json").loads(request.content)
        return httpx.Response(
            200,
            json={
                "app_id": "app",
                "channel_id": body["channel_id"],
                "uid": body["uid"],
                "rtc_token": TOKEN,
                "role": role,
                "ttl_seconds": 60,
                "expires_at": "2099-01-01T00:00:00Z",
            },
        )

    for _ in range(2):
        c = TelehealthClient("dev")
        c.close()
        c._client = httpx.Client(transport=httpx.MockTransport(responder))
        owned.append(c)
    yield owned
    for c in owned:
        c.close()
        assert c._client.is_closed


def test_telehealth_outcome_and_wrong_state(clients):
    patient, provider = clients
    channel = patient.create_channel()
    require(channel.channel_id == CHANNEL, "Channel was not returned")
    pt = patient.create_patient_token(CreateTelehealthTokenRequest(CHANNEL, 1001))
    pr = provider.create_provider_token(CreateTelehealthTokenRequest(CHANNEL, 2002))
    validate(pt, "patient", 1001)
    validate(pr, "provider", 2002)


@pytest.mark.parametrize("role,uid", [("provider", 1001), ("patient", 0)])
def test_telehealth_wrong_state_fails(role, uid):
    token = type(
        "T",
        (),
        {
            "channel_id": CHANNEL,
            "role": role,
            "uid": uid,
            "rtc_token": TOKEN,
            "ttl_seconds": 60,
            "expires_at": "2099-01-01T00:00:00Z",
        },
    )()
    with pytest.raises(AssertionError):
        validate(token, "patient", 1001)


@pytest.mark.parametrize("status", [400, 401, 403])
def test_telehealth_failure_releases_owned_resources(clients, monkeypatch, status):
    for client in clients:
        client.close()
        client._client = httpx.Client(
            transport=httpx.MockTransport(lambda _: httpx.Response(status, json={"rtc_token": TOKEN}))
        )
    with pytest.raises(Exception):
        clients[0].create_channel()
    assert all(client._client.is_closed is False for client in clients)


def test_telehealth_diagnostics_are_redacted():
    with pytest.raises(AssertionError) as error:
        validate(
            type(
                "T",
                (),
                {
                    "channel_id": CHANNEL,
                    "role": "patient",
                    "uid": 1001,
                    "rtc_token": "",
                    "ttl_seconds": 0,
                    "expires_at": "2000-01-01T00:00:00Z",
                },
            )(),
            "patient",
            1001,
        )
    assert TOKEN not in str(error.value)
