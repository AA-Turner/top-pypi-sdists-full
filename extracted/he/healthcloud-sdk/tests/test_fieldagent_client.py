import pytest

from healthcloud.clients.fieldagent import FieldAgentClient
from healthcloud.models.generated.fieldagent import OnboardPatientRequest, OnboardPatientResponse
from healthcloud.models.generated.patient import (
    GetPhotoResponse,
    PhotoUploadRequest,
    PhotoUploadResponse,
    PhotoUploadUrlResponse,
)


def _client():
    return FieldAgentClient("dev", tenant_id="tenant", access_token="token")


def test_get_patient_photo_upload_url_uses_expected_path(monkeypatch):
    calls = {}

    def fake_get(path, **kwargs):
        calls["path"] = path
        return {"url": "https://wasabi.example/put", "key": "patients/patient-1/photo.png"}

    client = _client()
    monkeypatch.setattr(client, "get", fake_get)

    response = client.get_patient_photo_upload_url("patient-1")

    assert calls["path"] == "/patients/patient-1/photo/upload-url"
    assert isinstance(response, PhotoUploadUrlResponse)
    assert response.key == "patients/patient-1/photo.png"


def test_upload_patient_photo_uses_expected_path_and_body(monkeypatch):
    calls = {}

    def fake_post(path, **kwargs):
        calls["path"] = path
        calls["json"] = kwargs.get("json")
        return {"binary_id": "binary-1"}

    client = _client()
    monkeypatch.setattr(client, "post", fake_post)

    request = PhotoUploadRequest(data="base64data", content_type="image/png")
    response = client.upload_patient_photo("patient-1", request)

    assert calls["path"] == "/patients/patient-1/photo"
    assert calls["json"]["data"] == "base64data"
    assert isinstance(response, PhotoUploadResponse)
    assert response.binary_id == "binary-1"


def test_get_patient_photo_uses_expected_path_and_binary_id(monkeypatch):
    calls = {}

    def fake_get(path, **kwargs):
        calls["path"] = path
        calls["params"] = kwargs.get("params")
        return {"binary_id": "binary-1", "content_type": "image/png", "data": "base64data"}

    client = _client()
    monkeypatch.setattr(client, "get", fake_get)

    response = client.get_patient_photo("patient-1", binary_id="binary-1")

    assert calls["path"] == "/patients/patient-1/photo"
    assert calls["params"] == {"binary_id": "binary-1"}
    assert isinstance(response, GetPhotoResponse)
    assert response.data == "base64data"


def test_onboard_patient_uses_expected_path_and_body(monkeypatch):
    calls = {}

    def fake_post(path, **kwargs):
        calls["path"] = path
        calls["json"] = kwargs.get("json")
        return {
            "overall_status": "completed",
            "patient": {"status": "success", "cognito_sub": "sub-1", "fhir_patient_id": "patient-1"},
            "encounter": {"status": "success", "fhir_id": "encounter-1"},
            "vitals": {"status": "success", "observation_count": 4},
            "questionnaire_response": {"status": "success", "fhir_id": "qr-1"},
        }

    client = _client()
    monkeypatch.setattr(client, "post", fake_post)

    request = OnboardPatientRequest(
        patient={
            "first_name": "Jane",
            "last_name": "Doe",
            "email": "jane@example.com",
            "date_of_birth": "1990-01-01",
        },
        vitals={"heart_rate": 72},
    )

    response = client.onboard_patient(request)

    assert calls["path"] == "/onboardpatients"
    assert calls["json"]["patient"]["email"] == "jane@example.com"
    assert calls["json"]["vitals"] == {"heart_rate": 72}
    assert calls["json"]["tenant_id"] == "tenant"
    assert "encounter" not in calls["json"]
    assert "questionnaire" not in calls["json"]

    assert isinstance(response, OnboardPatientResponse)
    assert response.overall_status == "completed"
    assert response.patient.status == "success"
    # Services before the subject rename still send cognito_sub; it reads into idp_subject.
    assert response.patient.idp_subject == "sub-1"
    assert response.encounter.fhir_id == "encounter-1"
    assert response.vitals.observation_count == 4
    assert response.questionnaire_response.fhir_id == "qr-1"


def test_onboard_patient_failed_registration_skips_downstream_steps(monkeypatch):
    def fake_post(path, **kwargs):
        return {
            "overall_status": "failed",
            "patient": {"status": "failed", "error": "email already registered"},
            "encounter": {"status": "skipped", "error": None},
            "vitals": {"status": "skipped", "error": None},
            "questionnaire_response": {"status": "skipped", "error": None},
        }

    client = _client()
    monkeypatch.setattr(client, "post", fake_post)

    request = OnboardPatientRequest(
        patient={
            "first_name": "Jane",
            "last_name": "Doe",
            "email": "jane@example.com",
            "date_of_birth": "1990-01-01",
        },
    )

    response = client.onboard_patient(request)

    assert response.overall_status == "failed"
    assert response.patient.status == "failed"
    assert response.patient.error == "email already registered"
    assert response.encounter.status == "skipped"
    assert response.vitals.status == "skipped"
    assert response.questionnaire_response.status == "skipped"


@pytest.mark.parametrize("key", ["idp_subject", "cognito_sub"])
def test_subject_reads_from_either_wire_name(key):
    from healthcloud.models.generated.fieldagent import FieldAgent
    from healthcloud.models.generated.person import Person

    agent = {
        "agent_id": "a1",
        "fhir_person_id": "p1",
        key: "sub-1",
        "tenant_id": "t",
        "email": "a@example.test",
        "first_name": "A",
        "last_name": "B",
    }
    assert FieldAgent.from_dict(agent).idp_subject == "sub-1"
    assert Person.from_dict({"person_id": "p1", key: "sub-2"}).idp_subject == "sub-2"


def test_new_subject_name_wins_over_the_legacy_one():
    from healthcloud.models.generated.person import Person

    person = Person.from_dict({"person_id": "p1", "idp_subject": "new", "cognito_sub": "old"})
    assert person.idp_subject == "new"
