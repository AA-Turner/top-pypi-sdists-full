"""Offline coverage for practitioner locations, NPI verification, onboarding, and portal roles."""

from __future__ import annotations

import json

import httpx

from healthcloud.clients.provider import ProviderClient

PID = "sub-1"
TOKEN = "synthetic-practitioner-token"


def _client(handler) -> ProviderClient:
    client = ProviderClient("dev", tenant_id="healthcheck", access_token=TOKEN)
    client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    return client


def _capture(response_body):
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=response_body)

    return seen, handler


def test_location_crud_uses_the_practitioner_scoped_paths():
    seen, handler = _capture({"id": "loc-1"})
    client = _client(handler)

    client.create_practitioner_location(PID, {"name": "Main", "tin": "00-0000000"})
    client.get_practitioner_location(PID, "loc-1")
    client.update_practitioner_location(PID, "loc-1", {"telephone": "+14155550199"})
    client.delete_practitioner_location(PID, "loc-1")

    assert [(r.method, r.url.path) for r in seen] == [
        ("POST", f"/practitioners/{PID}/locations"),
        ("GET", f"/practitioners/{PID}/locations/loc-1"),
        ("PATCH", f"/practitioners/{PID}/locations/loc-1"),
        ("DELETE", f"/practitioners/{PID}/locations/loc-1"),
    ]
    assert json.loads(seen[0].content) == {"name": "Main", "tin": "00-0000000"}


def test_npi_verify_and_onboarding_complete_are_bodyless_posts():
    seen, handler = _capture({"practitioner_id": PID})
    client = _client(handler)

    client.verify_practitioner_npi(PID)
    client.complete_practitioner_onboarding(PID)

    assert [(r.method, r.url.path) for r in seen] == [
        ("POST", f"/practitioners/{PID}/npi/verify"),
        ("POST", f"/practitioners/{PID}/onboarding/complete"),
    ]


def test_portal_roles_are_sent_as_a_put_body():
    seen, handler = _capture({"practitioner_id": PID, "portal_roles": ["practice_owner"]})

    _client(handler).set_practitioner_portal_roles(PID, ["practice_owner"])

    assert seen[0].method == "PUT"
    assert seen[0].url.path == f"/practitioners/{PID}/portal-roles"
    assert json.loads(seen[0].content) == {"portal_roles": ["practice_owner"]}
