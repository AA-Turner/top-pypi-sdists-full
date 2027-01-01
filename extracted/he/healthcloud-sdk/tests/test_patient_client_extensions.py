import base64
import inspect

import pytest

from healthcloud import AddNotificationRequest
from healthcloud.clients.patient import PatientClient
from healthcloud.models.generated.patient import NearestLocationsQuery

SELF_SERVICE_METHODS = [
    "get_patient",
    "dashboard",
    "get_default_provider",
    "set_phone",
    "verify_sms",
    "update_address",
    "update_race",
    "get_attributes",
    "update_attributes",
    "update_demographics",
    "add_insurance",
    "list_patient_insurances",
    "photo_upload_url",
    "upload_photo",
    "get_photo",
    "face_match",
    "identity_document",
    "list_encounters",
    "create_medication",
    "list_medications",
    "get_medication",
    "update_medication",
    "import_health_record",
    "init_health_record_import",
    "get_patient_alerts",
    "import_ccda",
    "import_vitals",
    "import_activity",
    "list_activity",
    "delete_activity",
    "get_preferred_pharmacy",
    "set_preferred_pharmacy",
    "list_dependents",
    "save_dependent",
    "delete_dependent",
    "list_notifications",
    "mark_notifications_read",
    "save_notification",
    "delete_notification",
]


@pytest.mark.parametrize("method_name", SELF_SERVICE_METHODS)
def test_self_service_method_does_not_accept_patient_id(method_name):
    parameters = inspect.signature(getattr(PatientClient, method_name)).parameters

    assert "patient_id" not in parameters
    assert "fhir_patient_id" not in parameters


def test_import_ccda_uses_binary_payload(monkeypatch):
    client = PatientClient("dev", tenant_id="tenant", access_token="token")
    calls = {}

    def fake_post(path, **kwargs):
        calls["path"] = path
        calls["json"] = kwargs["json"]
        return {"imported": 1}

    monkeypatch.setattr(client, "post", fake_post)

    payload = client.import_ccda("<ClinicalDocument />")

    assert payload == {"imported": 1}
    assert calls["path"] == "/patients/health-record/import"
    assert calls["json"] == {
        "resourceType": "Binary",
        "contentType": "text/xml",
        "data": base64.b64encode(b"<ClinicalDocument />").decode("ascii"),
    }


def test_init_health_record_import_posts_empty_payload(monkeypatch):
    client = PatientClient("dev", tenant_id="tenant", access_token="token")
    calls = {}

    def fake_post(path, **kwargs):
        calls["path"] = path
        calls["json"] = kwargs["json"]
        return {"imported": False}

    monkeypatch.setattr(client, "post", fake_post)

    result = client.init_health_record_import()

    assert result.imported is False
    assert calls == {"path": "/patients/health-record/initimport", "json": {}}


def test_get_patient_alerts_uses_expected_path(monkeypatch):
    client = PatientClient("dev", tenant_id="tenant", access_token="token")
    monkeypatch.setattr(client, "get", lambda path, **kwargs: [] if path == "/patients/alerts" else None)

    assert client.get_patient_alerts() == []


def test_get_default_provider_uses_expected_path(monkeypatch):
    client = PatientClient("dev", tenant_id="tenant", access_token="token")
    monkeypatch.setattr(
        client,
        "get",
        lambda path, **kwargs: (
            {"name": "Murdoc Khaleghi", "npi": "1942427778"} if path == "/patients/defaultprovider" else None
        ),
    )

    result = client.get_default_provider()

    assert result.name == "Murdoc Khaleghi"
    assert result.npi == "1942427778"


def test_nearest_locations_accepts_text_location(monkeypatch):
    client = PatientClient("dev", tenant_id="tenant", access_token="token")
    calls = {}

    def fake_get(path, **kwargs):
        calls["path"] = path
        calls["params"] = kwargs["params"]
        return {
            "locations": [],
            "total": 0,
            "radius_km": 10,
            "location": "Los Angeles, CA",
            "source": "hardcoded",
        }

    monkeypatch.setattr(client, "get", fake_get)

    result = client.nearest_locations(NearestLocationsQuery(location="Los Angeles, CA", radius_km=10, type="pharmacy"))

    assert result.location == "Los Angeles, CA"
    assert calls["path"] == "/locations/nearest"
    assert calls["params"] == {
        "radius_km": 10,
        "type": "pharmacy",
        "location": "Los Angeles, CA",
    }


def test_list_encounters_sends_only_supported_filters(monkeypatch):
    client = PatientClient("dev", tenant_id="tenant", access_token="token")
    calls = {}

    def fake_get(path, **kwargs):
        calls["path"] = path
        calls["params"] = kwargs.get("params")
        return {"encounters": [], "total": 0}

    monkeypatch.setattr(client, "get", fake_get)

    result = client.list_encounters(status="in-progress", date_start="2026-01-01")

    assert result.total == 0
    assert calls["path"] == "/encounters"
    assert calls["params"] == {"status": "in-progress", "date_start": "2026-01-01"}


def test_import_activity_uses_expected_patient_route(monkeypatch):
    client = PatientClient("dev", tenant_id="tenant", access_token="token")
    calls = {}

    def fake_post(path, **kwargs):
        calls["path"] = path
        calls["json"] = kwargs["json"]
        return {"imported": 1}

    monkeypatch.setattr(client, "post", fake_post)

    payload = client.import_activity("apple_health", {"records": []})

    assert payload == {"imported": 1}
    assert calls["path"] == "/patients/activity/import"
    assert calls["json"] == {"source": "apple_health", "payload": {"records": []}}


def test_save_dependent_uses_put_when_id_present(monkeypatch):
    client = PatientClient("dev", tenant_id="tenant", access_token="token")
    calls = {}

    def fake_put(path, **kwargs):
        calls["path"] = path
        calls["json"] = kwargs["json"]
        return {"ok": True}

    monkeypatch.setattr(client, "put", fake_put)

    payload = client.save_dependent({"name": []}, "dependent-123")

    assert payload == {"ok": True}
    assert calls["path"] == "/patients/dependents/dependent-123"
    assert calls["json"] == {"name": []}


def test_new_patient_routes_use_expected_paths(monkeypatch):
    client = PatientClient("dev", tenant_id="tenant", access_token="token")
    calls = {}

    def fake_get(path, **kwargs):
        calls["path"] = path
        return {"ok": True}

    def fake_post(path, **kwargs):
        calls["path"] = path
        calls["json"] = kwargs["json"]
        return {"ok": True}

    monkeypatch.setattr(client, "get", fake_get)
    monkeypatch.setattr(client, "post", fake_post)

    assert client.get_agent_configuration() == {"ok": True}
    assert calls["path"] == "/agentconfiguration"

    assert client.get_agent() == {"ok": True}
    assert calls["path"] == "/agent"

    assert client.get_checkin() == {"ok": True}
    assert calls["path"] == "/checkin"

    assert client.get_care_sessions_current() == {"ok": True}
    assert calls["path"] == "/care-sessions/current"

    assert client.get_patient_sidebar() == {"ok": True}
    assert calls["path"] == "/patient/sidebar"

    assert client.create_screening_current_symptoms({"symptoms": ["cough"]}) == {"ok": True}
    assert calls["path"] == "/screenings/current/symptoms"
    assert calls["json"] == {"symptoms": ["cough"]}


def test_get_flags_uses_expected_path(monkeypatch):
    """Self-service: no patient id parameter — resolved server-side from the Bearer token."""
    client = PatientClient("dev", tenant_id="tenant", access_token="token")
    calls = {}

    def fake_get(path, **kwargs):
        calls["path"] = path
        return {"imported_vitals": True}

    monkeypatch.setattr(client, "get", fake_get)

    assert client.get_flags() == {"imported_vitals": True}
    assert calls["path"] == "/patients/flags"


def test_update_flags_sends_merge_body_via_patch(monkeypatch):
    """Self-service: no patient id parameter — resolved server-side from the Bearer token."""
    client = PatientClient("dev", tenant_id="tenant", access_token="token")
    calls = {}

    def fake_patch(path, **kwargs):
        calls["path"] = path
        calls["json"] = kwargs["json"]
        return {"imported_vitals": True, "onboarding_completed": True}

    monkeypatch.setattr(client, "patch", fake_patch)

    result = client.update_flags({"onboarding_completed": True})

    assert calls["path"] == "/patients/flags"
    assert calls["json"] == {"onboarding_completed": True}
    assert result == {"imported_vitals": True, "onboarding_completed": True}


def test_patient_attributes_use_expected_paths_and_preserve_json_values(monkeypatch):
    client = PatientClient("dev", tenant_id="tenant", access_token="token")
    calls = {}
    attributes = {
        "source": "sdk",
        "verified": True,
        "score": 4.5,
        "nullable": None,
        "tags": ["a", "b"],
        "nested": {"enabled": False},
    }

    def fake_get(path, **kwargs):
        calls["get"] = path
        return attributes

    def fake_patch(path, **kwargs):
        calls["patch"] = path
        calls["json"] = kwargs["json"]
        return attributes

    monkeypatch.setattr(client, "get", fake_get)
    monkeypatch.setattr(client, "patch", fake_patch)

    assert client.get_attributes() == attributes
    assert client.update_attributes(attributes) == attributes
    assert calls == {
        "get": "/patients/attributes",
        "patch": "/patients/attributes",
        "json": attributes,
    }


def test_list_notifications_sends_only_the_filters_given(monkeypatch):
    client = PatientClient("dev", tenant_id="tenant", access_token="token")
    calls = []

    def fake_get(path, **kwargs):
        calls.append((path, kwargs.get("params")))
        return {"patient_id": "p", "notifications": [], "total": 0, "unread_count": 0, "truncated": False}

    monkeypatch.setattr(client, "get", fake_get)

    client.list_notifications()
    client.list_notifications(limit=50, unread_only=True)
    client.list_notifications(unread_only=False)

    assert calls[0] == ("/patients/notifications", None) or calls[0] == ("/patients/notifications", {})
    assert calls[1] == ("/patients/notifications", {"limit": 50, "unread_only": "true"})
    assert calls[2] == ("/patients/notifications", {"unread_only": "false"})


def test_mark_notifications_read_posts_the_chosen_selector(monkeypatch):
    client = PatientClient("dev", tenant_id="tenant", access_token="token")
    calls = []

    def fake_post(path, **kwargs):
        calls.append((path, kwargs.get("json")))
        return {"marked": 2, "already_read": 0, "not_found": [], "unread_count": 1}

    monkeypatch.setattr(client, "post", fake_post)

    by_ids = client.mark_notifications_read(notification_ids=["a", "b"])
    everything = client.mark_notifications_read(all_unread=True)

    assert calls[0] == ("/patients/notifications/read", {"notification_ids": ["a", "b"]})
    assert calls[1] == ("/patients/notifications/read", {"all_unread": True})
    assert by_ids.marked == 2 and by_ids.unread_count == 1
    assert everything.not_found == []


@pytest.mark.parametrize("status", ["queued", "unavailable"])
def test_add_notification_sends_push_options_and_parses_request_status(monkeypatch, status):
    client = PatientClient("dev", tenant_id="tenant", access_token="token")
    request = AddNotificationRequest(title="Synthetic", push=True, actionType="3", actionId="appointment")
    payload = {}

    def fake_post(path, *, json, headers):
        assert path == "/patients/notifications"
        assert headers == {"Idempotency-Key": "notice-01"}
        payload.update(json)
        return {"id": "notice", "push": {"status": status}}

    monkeypatch.setattr(client, "post", fake_post)
    result = client.add_notification(request, idempotency_key="notice-01")
    assert {key: payload[key] for key in ("push", "actionType", "actionId")} == {
        "push": True,
        "actionType": "3",
        "actionId": "appointment",
    }
    assert result.id == "notice"
    assert result.push.status == status
