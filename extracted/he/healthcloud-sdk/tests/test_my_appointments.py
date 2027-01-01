from __future__ import annotations

import httpx

from healthcloud.clients.provider import ProviderClient


def _client(cls, handler):
    client = cls("dev", tenant_id="healthcheck", access_token="synthetic-token")
    client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    return client


def _capture(body, status=200):
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(status, json=body)

    return seen, handler


def test_provider_lists_my_appointments():
    body = {
        "appointments": [
            {
                "appointment_id": "a1",
                "patient_id": "pat-1",
                "status": "scheduled",
                "modality": "telehealth",
                "telehealth_link": "https://dev-healthcheck-provider.health.cloud/telehealth/chan1",
                "encounter_id": "enc-1",
            }
        ],
        "total": 1,
    }
    seen, handler = _capture(body)
    result = _client(ProviderClient, handler).list_my_appointments(
        start_date="2026-11-09", end_date="2026-11-30", limit=50
    )
    assert seen[0].method == "GET" and seen[0].url.path == "/appointments/mine"
    assert dict(seen[0].url.params) == {"start_date": "2026-11-09", "end_date": "2026-11-30", "limit": "50"}
    assert result.total == 1 and result.appointments[0].modality == "telehealth"

    seen, handler = _capture(body)
    _client(ProviderClient, handler).list_my_appointments()
    assert seen[0].url.query == b""
