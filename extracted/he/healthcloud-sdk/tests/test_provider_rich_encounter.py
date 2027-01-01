"""Offline coverage for the provider profile, insurance, encounter medications, lab catalog and telehealth request methods."""

from __future__ import annotations

import json

import httpx

from healthcloud.clients.provider import ProviderClient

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


def test_profile_and_insurance_are_read_by_patient_id():
    seen, handler = _capture(
        {
            "patient_id": "p1",
            "profile": {
                "patient_id": "p1",
                "name": {"first_name": "Ada", "last_name": "Lovelace"},
                "date_of_birth": "1980-01-02",
                "gender": "female",
            },
            "communication_consent": {},
            "dependents": [],
        }
    )
    profile = _client(handler).get_patient_profile("p1")
    assert seen[0].method == "GET" and seen[0].url.path == "/patients/p1/profile"
    assert profile.profile.name.first_name == "Ada"

    seen, handler = _capture({"patient_id": "p1", "insurances": [], "total": 0})
    insurance = _client(handler).get_patient_insurance("p1")
    assert seen[0].url.path == "/patients/p1/insurance"
    assert insurance.total == 0


def test_medications_are_listed_and_replaced():
    seen, handler = _capture({"encounter_id": "e1", "medications": [], "total": 0})
    _client(handler).list_encounter_medications("e1")
    assert seen[0].method == "GET" and seen[0].url.path == "/encounters/e1/medications"

    medications = [
        {"name": "Metformin", "dose_value": 500, "dose_unit": "mg", "frequency": "twice_daily"},
        {"name": "Albuterol", "dose_value": 2, "dose_unit": "puffs", "frequency": "as_needed", "route": "inhaled"},
    ]
    seen, handler = _capture({"encounter_id": "e1", "medications": [], "total": 2})
    result = _client(handler).update_encounter_medications("e1", medications)
    assert seen[0].method == "PUT" and seen[0].url.path == "/encounters/e1/medications"
    assert json.loads(seen[0].content) == {"medications": medications}
    assert result.total == 2


def test_lab_catalog_and_encounter_filtered_orders():
    seen, handler = _capture({"items": [], "total": 0})
    _client(handler).list_lab_catalog(kind="panel", q="lipid")
    assert seen[0].url.path == "/lab-orders/catalog"
    assert dict(seen[0].url.params) == {"kind": "panel", "q": "lipid"}

    seen, handler = _capture({"orders": [], "total": 0})
    _client(handler).list_lab_orders("p1", encounter_id="e1")
    assert dict(seen[0].url.params) == {"encounter_id": "e1"}


def test_telehealth_request_sends_the_window_only_when_given():
    body = {
        "request": {
            "request_id": "a1",
            "status": "proposed",
            "encounter_id": "e1",
            "patient_id": "p1",
        },
        "created": True,
        "patient_notified": True,
    }
    seen, handler = _capture(body)
    result = _client(handler).request_telehealth_visit("e1", preferred_window="Thursday afternoon")
    assert seen[0].method == "POST" and seen[0].url.path == "/encounters/e1/telehealth-request"
    assert json.loads(seen[0].content) == {"preferred_window": "Thursday afternoon"}
    assert result.created is True

    seen, handler = _capture(body)
    _client(handler).request_telehealth_visit("e1")
    assert json.loads(seen[0].content) == {}
