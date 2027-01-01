import importlib.util
from pathlib import Path

import httpx
import pytest


@pytest.fixture
def check(monkeypatch):
    directory = Path(__file__).resolve().parents[3] / "integration-tests" / "python"
    monkeypatch.syspath_prepend(str(directory))
    spec = importlib.util.spec_from_file_location(
        "athena_check_under_test", directory / "athena_check_e2e_integration.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "_practice_id", lambda: "practice")
    monkeypatch.setattr(module, "_authenticate", lambda: "test-token")
    return module


def artifact():
    return {
        "vendor_patient_id": "patient",
        "preserved_appointment_id": "40",
        "lifecycle_target_slot_id": "43",
        "lifecycle_cancelled_appointment_id": "42",
        "lifecycle_appointment_id": "42",
        "lifecycle_rescheduled_appointment_id": "42",
        "lifecycle_reschedule_status": "scheduled",
        "lifecycle_cancel_status": "cancelled",
        "lifecycle_original_start": "2026-10-01T10:00:00",
        "lifecycle_target_start": "2026-10-02T11:00:00",
        "lifecycle_rescheduled_start": "2026-10-02T11:00:00",
    }


@pytest.mark.parametrize("returned_id", ["42", "43"])
def test_absent_record_uses_exact_id_and_does_not_claim_vendor_reschedule(check, monkeypatch, returned_id):
    urls = []

    def get(url, **kwargs):
        urls.append(url)
        return httpx.Response(404, request=httpx.Request("GET", url))

    monkeypatch.setattr(check.httpx, "get", get)
    data = artifact()
    data["lifecycle_rescheduled_appointment_id"] = returned_id
    data["lifecycle_cancelled_appointment_id"] = returned_id
    result = check._fetch_lifecycle_appointment(data)
    assert len(urls) == 1 and urls[0].endswith(f"/appointments/{returned_id}")
    assert result["cancellation"] == "absent"
    assert result["reschedule_evidence"].startswith("SDK artifact only")


def test_unrelated_id_rejected_before_network(check, monkeypatch):
    data = artifact()
    data["lifecycle_rescheduled_appointment_id"] = "target-slot"
    monkeypatch.setattr(check.httpx, "get", lambda *a, **k: pytest.fail("must not call network"))
    with pytest.raises(AssertionError, match="identity"):
        check._fetch_lifecycle_appointment(data)


@pytest.mark.parametrize(
    "field,value",
    [
        ("lifecycle_cancelled_appointment_id", "43"),
        ("lifecycle_target_slot_id", "42"),
        ("preserved_appointment_id", "43"),
    ],
)
def test_mismatched_lifecycle_provenance_rejected_before_network(check, monkeypatch, field, value):
    data = artifact()
    data[field] = value
    monkeypatch.setattr(check.httpx, "get", lambda *a, **k: pytest.fail("must not call network"))
    with pytest.raises(AssertionError):
        check._fetch_lifecycle_appointment(data)


@pytest.mark.parametrize(
    "status,patient,date,passes",
    [
        ("x", "patient", "10/02/2026", True),
        ("f", "patient", "10/02/2026", False),
        ("x", "other", "10/02/2026", False),
        ("x", "patient", "10/01/2026", False),
    ],
)
def test_vendor_cancellation_and_reschedule_readback(check, monkeypatch, status, patient, date, passes):
    row = {"appointmentid": "42", "patientid": patient, "appointmentstatus": status, "date": date, "starttime": "11:00"}
    monkeypatch.setattr(
        check.httpx, "get", lambda url, **kw: httpx.Response(200, json=[row], request=httpx.Request("GET", url))
    )
    if passes:
        assert check._fetch_lifecycle_appointment(artifact())["cancellation"] == "cancelled"
    else:
        with pytest.raises(AssertionError):
            check._fetch_lifecycle_appointment(artifact())


def test_license_requires_correct_patient_and_all_fields(check):
    row = {
        "patientid": "patient",
        "driverslicensenumber": "K123",
        "driverslicensestateid": "MA",
        "driverslicenseexpirationdate": "01/11/2023",
    }
    check._assert_license_fields([row], "patient", {"number": "K123", "expiration_date": "2023-01-11"})
    with pytest.raises(AssertionError):
        check._assert_license_fields([row], "other", {})
    del row["driverslicensenumber"]
    with pytest.raises(AssertionError, match="driverslicensenumber"):
        check._assert_license_fields([row], "patient", {})
