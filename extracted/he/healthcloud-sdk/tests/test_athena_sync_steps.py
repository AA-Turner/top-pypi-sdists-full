from pathlib import Path

import pytest

from healthcloud import HCSDK
from healthcloud.models.generated.auth import RegisterPatientRequest


@pytest.fixture
def steps(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[3] / "integration-tests" / "python"))
    import athena_sync_steps

    return athena_sync_steps


@pytest.fixture
def report(steps):
    from helpers import Report

    result = Report.__new__(Report)
    result._records = []
    result._append = lambda text: None
    return result


def statuses(report):
    return {row.method: row.status for row in report._records}


def test_dl_scans_submits_and_reads_back_while_removed_password_registration_fails_closed(steps, report, monkeypatch):
    """There is no SDK /auth/register: the DL registration step must fail
    without a network call and the secondary readback is reported blocked."""
    sdk = HCSDK(environment="dev", tenant_id="test")
    secondary = HCSDK(environment="dev", tenant_id="test")
    sdk.set_access_token("main-token")
    monkeypatch.setattr(steps, "HCSDK", lambda **kwargs: secondary)
    calls = []
    license_fields = {"number": "K12345678", "state": "MA", "expiration_date": "2023-01-11"}

    def scan(path, **kwargs):
        assert path == "/patients/identity-document"
        calls.append("scan")
        return {
            "first_name": "Test",
            "last_name": "Patient",
            "date_of_birth": "1990-01-01",
            "document_number": "K12345678",
            "document_type": "DRIVERS_LICENSE",
            "verified": False,
        }

    def put(path, **kwargs):
        assert path == "/patients/drivers-license"
        assert kwargs["json"] == {**license_fields, "image": "aW1hZ2U="}
        calls.append("submit")
        return {"athena_drivers_license_status": "linked"}

    def profile(client, identifier):
        assert client.access_token == "main-token"
        calls.append(identifier)
        return {
            "fhir_id": identifier,
            "mrn": "test",
            "date_of_birth": "1990-01-01",
            "gender": "female",
            "name": {"first_name": "Test", "last_name": "Patient"},
            "photo_binary_id": None,
            "telehealth_id": None,
            "drivers_license": license_fields,
            "athena_patient_id": f"athena-{identifier}",
        }

    monkeypatch.setattr(sdk.patient, "post", scan)
    monkeypatch.setattr(sdk.patient, "put", put)
    monkeypatch.setattr(sdk.patient, "get", lambda path: profile(sdk.patient, "main"))
    monkeypatch.setattr(secondary.patient, "get", lambda path: calls.append("secondary-get"))
    request = RegisterPatientRequest(
        first_name="Test",
        last_name="Patient",
        email="main@test.example",
        password="test-password",
        date_of_birth="1990-01-01",
    )
    artifact = steps.run_license_steps(report, sdk, request, "main", "aW1hZ2U=", "dev", "test", "suffix")
    assert calls == ["scan", "submit", "main"]
    assert sdk.patient.access_token == "main-token"
    assert artifact["drivers_license_patient_id"] == ""
    assert artifact["drivers_license_vendor_patient_id"] == ""
    assert statuses(report)["identity_document"] == "PASS"
    assert statuses(report)["get_patient_drivers_license"] == "PASS"
    assert statuses(report)["register_with_drivers_license"] == "FAIL"
    assert statuses(report)["get_registered_drivers_license_patient"] == "BLOCKED"
