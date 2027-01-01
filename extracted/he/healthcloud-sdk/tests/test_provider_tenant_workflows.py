"""Offline coverage for provider tenant workflows and telehealth link readback."""

from __future__ import annotations

import json
from contextlib import closing

import httpx

from healthcloud.clients.appointments import AppointmentsClient
from healthcloud.clients.provider import ProviderClient
from healthcloud.models.generated.provider import (
    UpdateEncounterClinicalNoteRequest,
    UpdateEncounterStatusRequest,
)


def _provider_client(handler) -> ProviderClient:
    client = ProviderClient("dev", tenant_id="synthetic-tenant", access_token="synthetic-token")
    client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    return client


def _appointments_client(handler) -> AppointmentsClient:
    client = AppointmentsClient("dev", access_token="synthetic-token")
    client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    return client


def test_provider_tenant_workflows_and_appointments_get_telehealth_link():
    provider_calls = []

    def provider_handler(request):
        provider_calls.append(request)
        if request.url.path == "/encounters":
            return httpx.Response(200, json={"encounters": [], "total": 0})
        if request.url.path == "/appointments":
            return httpx.Response(200, json={"appointments": [], "total": 0})
        return httpx.Response(
            200,
            json={
                "encounter": {"fhir_id": "encounter-1", "patient_id": "patient-1", "status": "arrived"},
                "fhir_status": "updated",
                "ehr_status": "deferred",
            },
        )

    provider = _provider_client(provider_handler)
    try:
        assert provider.list_encounters(status="arrived").total == 0
        assert (
            provider.update_encounter_clinical_note(
                "encounter 1",
                UpdateEncounterClinicalNoteRequest(notes="follow-up"),
            ).fhir_status
            == "updated"
        )
        assert (
            provider.update_encounter_status(
                "encounter 1",
                UpdateEncounterStatusRequest(status="finished"),
            ).ehr_status
            == "deferred"
        )
        assert (
            provider.list_appointments(
                patient_id="patient-1",
                status="scheduled",
                visit_type="telehealth",
            ).total
            == 0
        )
    finally:
        provider.close()

    assert [(call.method, call.url.path, call.url.query.decode()) for call in provider_calls] == [
        ("GET", "/encounters", "status=arrived"),
        ("PATCH", "/encounters/encounter 1/clinical-note", ""),
        ("PATCH", "/encounters/encounter 1/status", ""),
        ("GET", "/appointments", "patient_id=patient-1&status=scheduled&visit_type=telehealth"),
    ]
    assert json.loads(provider_calls[1].content) == {"notes": "follow-up"}
    assert json.loads(provider_calls[2].content) == {"status": "finished"}

    appointment_calls = []

    def appointment_handler(request):
        appointment_calls.append(request)
        return httpx.Response(200, json={"telehealth_link": "https://video.example/join"})

    appointments = _appointments_client(appointment_handler)
    try:
        assert appointments.get_telehealth_link("appointment 1").telehealth_link == "https://video.example/join"
    finally:
        appointments.close()

    assert [(call.method, call.url.path) for call in appointment_calls] == [
        ("GET", "/appointments/appointment 1/telehealth-link"),
    ]


def test_provider_get_encounter_returns_patient_summary():
    def handler(request):
        assert request.url.path == "/encounters/encounter-1"
        return httpx.Response(
            200,
            json={
                "encounter": {
                    "fhir_id": "encounter-1",
                    "patient_id": "patient-1",
                    "status": "arrived",
                    "patient": {
                        "patient_id": "patient-1",
                        "first_name": "Jane",
                        "last_name": "Doe",
                        "gender": "female",
                        "date_of_birth": "1990-01-01",
                        "address": {
                            "street1": "123 Main St",
                            "street2": None,
                            "city": "Springfield",
                            "state": "IL",
                            "zip_code": "62704",
                            "country": "US",
                        },
                        "phone": {"type": "mobile", "number": "+12125551234", "extension": None},
                    },
                },
            },
        )

    provider = _provider_client(handler)
    try:
        response = provider.get_encounter("encounter-1")
        assert response.encounter.fhir_id == "encounter-1"
        patient = response.encounter.patient
        assert patient.first_name == "Jane"
        assert patient.last_name == "Doe"
        assert patient.gender == "female"
        assert patient.date_of_birth == "1990-01-01"
        assert patient.address.city == "Springfield"
        assert patient.phone.number == "+12125551234"
    finally:
        provider.close()


def test_provider_get_appointment_returns_patient_summary():
    def handler(request):
        assert request.url.path == "/appointments/appointment-1"
        return httpx.Response(
            200,
            json={
                "appointment": {
                    "appointment_id": "appointment-1",
                    "patient_id": "patient-1",
                    "start": "2026-09-30T09:00:00",
                    "end": None,
                    "status": "scheduled",
                    "provider_id": "26",
                    "telehealth_link": None,
                    "patient": {
                        "patient_id": "patient-1",
                        "first_name": "Jane",
                        "last_name": "Doe",
                        "gender": "female",
                        "date_of_birth": "1990-01-01",
                        "address": None,
                        "phone": None,
                    },
                },
            },
        )

    provider = _provider_client(handler)
    try:
        response = provider.get_appointment("appointment-1")
        appointment = response.appointment
        assert appointment.appointment_id == "appointment-1"
        assert appointment.status == "scheduled"
        assert appointment.patient.first_name == "Jane"
        assert appointment.patient.last_name == "Doe"
    finally:
        provider.close()


def test_provider_list_appointments_sends_window_and_limit_parameters():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json={"appointments": [], "total": 0})

    provider = _provider_client(handler)
    try:
        provider.list_appointments(
            date=None,
            start_date="2026-10-05",
            end_date="2026-11-05",
            limit=50,
        )
    finally:
        provider.close()

    assert len(calls) == 1
    query = calls[0].url.query.decode()
    assert "start_date=2026-10-05" in query
    assert "end_date=2026-11-05" in query
    assert "limit=50" in query


def test_provider_get_patient_record_returns_sections_and_totals():
    def handler(request):
        assert request.url.path == "/patients/patient-1/record"
        return httpx.Response(
            200,
            json={
                "patient_id": "patient-1",
                "totals": {"allergies": 1, "encounters": 2, "medications": 0},
                "resources": {
                    "allergies": [
                        {
                            "allergy_id": "00000000-0000-4000-8000-00000000000a",
                            "allergen": "Penicillin",
                            "category": "medication",
                        }
                    ],
                    "encounters": [
                        {"fhir_id": "enc-1", "patient_id": "patient-1"},
                        {"fhir_id": "enc-2", "patient_id": "patient-1"},
                    ],
                    "medications": [],
                },
            },
        )

    provider = _provider_client(handler)
    try:
        response = provider.get_patient_record("patient-1")
        assert response.patient_id == "patient-1"
        assert response.totals["allergies"] == 1
        assert response.totals["encounters"] == 2
        assert len(response.resources.encounters) == 2
        assert response.resources.medications == []
    finally:
        provider.close()


def test_marketplace_and_platform_reads_preserve_provider_core_routes():
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(200, json={"ok": True})

    with closing(
        ProviderClient(
            "dev",
            tenant_id="platform",
            access_token="synthetic-token",
            base_url_override="https://dev-core-api.health.cloud/provider",
        )
    ) as provider:
        provider._client.close()
        provider._client = httpx.Client(transport=httpx.MockTransport(handler))

        assert provider.get_marketplace_queue(limit=3) == {"ok": True}
        assert provider.get_marketplace_encounters(open=False) == {"ok": True}
        assert provider.platform_list_providers(tab="pending", sort="age") == {"ok": True}
        assert provider.platform_provider_counts() == {"ok": True}
        assert provider.platform_provider_tenants() == {"ok": True}
        assert provider.platform_get_provider("healthcheck", "p1") == {"ok": True}

    assert [(call.method, call.url.path, call.url.query.decode()) for call in calls] == [
        ("GET", "/provider/marketplace/queue", "limit=3"),
        ("GET", "/provider/marketplace/encounters", "open=false"),
        ("GET", "/provider/platform/providers", "tab=pending&sort=age"),
        ("GET", "/provider/platform/providers/counts", ""),
        ("GET", "/provider/platform/providers/tenants", ""),
        ("GET", "/provider/platform/providers/healthcheck/p1", ""),
    ]
    assert all(call.headers["Authorization"] == "Bearer synthetic-token" for call in calls)


def test_provider_worklist_permissions_use_the_core_provider_path():
    calls: list[httpx.Request] = []
    permissions = {
        "enabled": True,
        "states": ["CA"],
        "taxonomies": [],
        "service_types": ["prep"],
        "max_urgency": 1,
    }

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if request.method == "GET":
            return httpx.Response(200, json={"version_id": "1", "permissions": None})
        return httpx.Response(200, json={"version_id": "2", "permissions": permissions})

    with closing(
        ProviderClient(
            "dev",
            access_token="synthetic-token",
            base_url_override="https://dev-core-api.health.cloud/provider",
        )
    ) as provider:
        provider._client.close()
        provider._client = httpx.Client(transport=httpx.MockTransport(handler))
        current = provider.platform_get_worklist_permissions("acme", "p1")
        assert current == {"version_id": "1", "permissions": None}
        updated = provider.platform_set_worklist_permissions(
            "acme", "p1", version_id=current["version_id"], permissions=permissions
        )
        assert updated == {"version_id": "2", "permissions": permissions}

    path = "/provider/platform/providers/acme/p1/worklist-permissions"
    assert [(call.method, call.url.path) for call in calls] == [("GET", path), ("PUT", path)]
    assert json.loads(calls[1].content) == {"version_id": "1", "permissions": permissions}
