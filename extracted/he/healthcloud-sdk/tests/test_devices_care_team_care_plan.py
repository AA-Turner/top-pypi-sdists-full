from __future__ import annotations

import httpx

from healthcloud.clients.patient import PatientClient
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


DEVICE = {
    "device_id": "dev-1",
    "patient_id": "pat-1",
    "fulfillment": "ordered",
    "status": "ordered",
    "name": "BP Cuff",
}


def test_provider_devices():
    seen, handler = _capture({"devices": [DEVICE], "total": 1})
    client = _client(ProviderClient, handler)
    client.list_device_catalog()
    client.list_patient_devices("pat-1")
    assert [(r.method, r.url.path) for r in seen] == [("GET", "/devices/catalog"), ("GET", "/patients/pat-1/devices")]

    seen, handler = _capture(DEVICE, 201)
    client = _client(ProviderClient, handler)
    device = client.order_patient_device("pat-1", {"kind": "order", "catalog_item_id": 77})
    assert seen[0].method == "POST" and seen[0].url.path == "/patients/pat-1/devices"
    assert device.device_id == "dev-1"

    seen, handler = _capture({**DEVICE, "status": "cancelled"})
    cancelled = _client(ProviderClient, handler).cancel_patient_device("pat-1", "dev-1")
    assert seen[0].method == "DELETE" and seen[0].url.path == "/patients/pat-1/devices/dev-1"
    assert cancelled.status == "cancelled"


def test_provider_care_plan():
    seen, handler = _capture({"care_plan": None, "related": None})
    client = _client(ProviderClient, handler)
    result = client.get_encounter_care_plan("enc-1")
    client.get_encounter_care_plan("enc-1", include="related")
    client.update_encounter_care_plan("enc-1", {"status": "active", "problems": [{"description": "x"}]})
    assert result.care_plan is None
    assert seen[0].url.query == b"" and dict(seen[1].url.params) == {"include": "related"}
    assert seen[2].method == "PUT" and seen[2].url.path == "/encounters/enc-1/care-plan"


def test_patient_care_team_devices_and_care_plans():
    seen, handler = _capture({"members": [], "devices": [], "care_plans": [], "total": 0})
    client = _client(PatientClient, handler)
    client.get_care_team()
    client.list_my_devices()
    client.list_my_care_plans()
    assert [r.url.path for r in seen] == ["/patients/care-team", "/patients/devices", "/patients/care-plans"]

    plan = {
        "encounter": {"encounter_id": "enc-1", "status": "in-progress", "providers": [], "diagnoses": []},
        "care_plan": {
            "care_plan_id": "careplan-enc-1",
            "encounter_id": "enc-1",
            "patient_id": "pat-1",
            "status": "active",
            "problems": [],
            "goals": [],
            "activities": [],
        },
    }
    seen, handler = _capture(plan)
    result = _client(PatientClient, handler).get_encounter_care_plan("enc-1")
    assert seen[0].url.path == "/encounters/enc-1/care-plan" and result.care_plan.status == "active"


def test_provider_lists_my_patients_vitals():
    body = {
        "window": {"start": "2026-11-01", "end": "2026-11-10", "timezone": "UTC"},
        "patients": [
            {
                "patient_id": "pat-1",
                "last_reading_at": "2026-11-10T08:00:00Z",
                "series": [
                    {
                        "metric": "heart_rate",
                        "label": "Heart rate",
                        "unit": "bpm",
                        "fields": ["value"],
                        "bucket": "raw",
                        "points": [{"t": "2026-11-10T08:00:00Z", "value": 72}],
                        "summary": {"value": {"min": 72, "max": 72, "avg": 72}},
                        "count": 1,
                    }
                ],
            }
        ],
        "total_patients": 1,
        "truncated": False,
    }
    seen, handler = _capture(body)
    client = _client(ProviderClient, handler)
    result = client.list_my_patients_vitals(
        metrics="heart_rate", source="rpm", bucket="day", patient_id="pat-1", limit=25, page_token="25"
    )
    assert seen[0].method == "GET" and seen[0].url.path == "/vitals/mine"
    assert dict(seen[0].url.params) == {
        "metrics": "heart_rate",
        "source": "rpm",
        "bucket": "day",
        "patient_id": "pat-1",
        "limit": "25",
        "page_token": "25",
    }
    assert result.patients[0].series[0].points[0]["value"] == 72

    seen, handler = _capture(body)
    _client(ProviderClient, handler).list_my_patients_vitals()
    assert seen[0].url.query == b""


EHR_RUN = {
    "run_id": "2f1c1c4e-7d1f-4a43-8d33-0c2d5a8c9e11",
    "encounter_id": "enc-1",
    "status": "running",
    "sections": [
        {"section": "scope", "status": "synced"},
        {"section": "chart", "status": "pending"},
    ],
}


def test_provider_encounter_ehr_sync_start_and_status():
    seen, handler = _capture(EHR_RUN, 202)
    started = _client(ProviderClient, handler).start_encounter_ehr_sync("enc-1")
    assert (seen[0].method, seen[0].url.path, seen[0].content) == ("POST", "/encounters/enc-1/ehr-sync", b"")
    assert started.status == "running" and started.sections[0].section == "scope"

    seen, handler = _capture({**EHR_RUN, "status": "partial", "sections": [{"section": "vitals", "status": "partial"}]})
    latest = _client(ProviderClient, handler).get_encounter_ehr_sync("enc-1")
    assert (seen[0].method, seen[0].url.path) == ("GET", "/encounters/enc-1/ehr-sync")
    assert latest.status == "partial" and latest.sections[0].status == "partial"
