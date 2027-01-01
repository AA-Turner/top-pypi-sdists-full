import json
from datetime import date
from pathlib import Path
from uuid import uuid4

import httpx
import pytest

from healthcloud import AddPatientIntakeResponse, PatientIntakeRequest, PatientIntakeResponse
from healthcloud.clients.patient import PatientClient
from healthcloud.errors import HealthCloudHTTPError


def response(submission_id=None):
    return {
        "submission_id": submission_id or str(uuid4()),
        "created_at": "2026-09-08T10:00:00Z",
        "storage_status": "saved",
        "vendors": {},
    }


def helper_module(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[3] / "integration-tests" / "python"))
    import patient_intake_roundtrip

    return patient_intake_roundtrip


def test_add_to_intake_sends_one_structured_section_and_returns_errors():
    calls = []

    def handle(request):
        calls.append(request)
        return httpx.Response(200, json={"error_messages": ["allergies entry 0 needs more information: ingredient"]})

    client = PatientClient("dev", access_token="patient-token")
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handle))
    try:
        result = client.add_to_intake("patient-1", "allergies", {"allergies": [{"allergen": "Bee"}]})
        assert isinstance(result, AddPatientIntakeResponse)
        assert json.loads(calls[0].content) == {
            "patient_id": "patient-1",
            "section": "allergies",
            "summary": {"allergies": [{"allergen": "Bee"}]},
        }
        assert calls[0].url.path == "/healthrecords/intake/add"
        assert calls[0].headers["Authorization"] == "Bearer patient-token"
        assert result.error_messages == ["allergies entry 0 needs more information: ingredient"]
    finally:
        client._client.close()


@pytest.mark.parametrize(
    ("section", "summary"),
    [
        ("allergies", "Peanuts"),
        ("allergies", {"allergies": [{"allergen": "Peanut", "category": "food"}]}),
    ],
)
def test_add_to_intake_accepts_documented_native_summary_values(section, summary):
    """The client, not a generated union wrapper, owns caller ergonomics."""
    calls = []

    def handle(request):
        calls.append(request)
        return httpx.Response(200, json={"error_messages": []})

    client = PatientClient("dev", access_token="patient-token")
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handle))
    try:
        result = client.add_to_intake("patient-1", section, summary)
        assert result.error_messages == []
        assert json.loads(calls[0].content) == {
            "patient_id": "patient-1",
            "section": section,
            "summary": summary,
        }
    finally:
        client._client.close()


def test_all_populated_vendor_sync_sections_survive_sdk_transport(monkeypatch):
    helper = helper_module(monkeypatch)
    fixture = helper.load_patient_intake_fixture()
    wire = {**fixture}
    expected_response = response()
    calls = []

    def handle(request):
        calls.append(request)
        return httpx.Response(200, json=expected_response)

    client = PatientClient("dev", access_token="patient-token")
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handle))
    try:
        saved = client.submit_patient_intake(PatientIntakeRequest.from_dict(wire))
        status = client.get_patient_intake(str(saved.submission_id))
        sent = json.loads(calls[0].content)
        assert [call.method for call in calls] == ["POST", "GET"]
        for section in helper.SECTIONS:

            def assert_preserved(actual, expected):
                if isinstance(expected, dict):
                    for key, value in expected.items():
                        assert_preserved(actual[key], value)
                elif isinstance(expected, list):
                    assert len(actual) == len(expected)
                    for actual_item, expected_item in zip(actual, expected):
                        assert_preserved(actual_item, expected_item)
                else:
                    assert actual == expected

            assert_preserved(sent[section], fixture[section])
            assert None not in helper.primitive_values(sent[section])
            assert all("item_id" not in entry for entry in sent[section])
        assert not ({"submission_id", "schema_version", "patient_id", "tenant_id", "encounter_id"} & sent.keys())
        assert status.submission_id == saved.submission_id
        assert status.created_at == saved.created_at
        assert not hasattr(status, "answers")
    finally:
        client._client.close()


def test_real_httpx_serialization_auth_and_typed_readback():
    request = PatientIntakeRequest(problems=[{"description": "Patient report", "onset_date": date(2020, 1, 2)}])
    calls = []
    expected = request.model_dump(mode="json", by_alias=True, exclude_none=True)
    expected["problems"][0].pop("additional_properties", None)
    saved_response = response()

    def handle(http_request):
        calls.append(http_request)
        return httpx.Response(200, json=saved_response)

    client = PatientClient("dev", tenant_id="tenant", access_token="patient-token")
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handle))
    try:
        result = client.submit_patient_intake(request)
        assert isinstance(result, PatientIntakeResponse)
        status = client.get_patient_intake(str(result.submission_id))
        assert status.storage_status == "saved"
        assert json.loads(calls[0].content) == expected
        assert expected["problems"][0]["onset_date"] == "2020-01-02"
        assert "allergies" not in expected
        assert calls[0].headers["Authorization"] == "Bearer patient-token"
        assert calls[0].url.path == "/patients/health-record/intake"
        assert calls[1].url.path.endswith(saved_response["submission_id"])
    finally:
        client._client.close()


def test_submit_patient_intake_flattens_forward_compatible_fields():
    calls = []

    def handle(request):
        calls.append(request)
        return httpx.Response(200, json=response())

    client = PatientClient("dev", access_token="patient-token")
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handle))
    try:
        request = PatientIntakeRequest.from_dict(
            {"problems": [{"description": "Patient report", "agent_context": "patient-supplied"}]}
        )
        client.submit_patient_intake(request)
        assert json.loads(calls[0].content) == {
            "problems": [{"description": "Patient report", "agent_context": "patient-supplied"}]
        }
    finally:
        client._client.close()


def test_backend_validation_failure_is_not_hidden():
    client = PatientClient("dev", access_token="patient-token")
    client._client.close()
    client._client = httpx.Client(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(422, json={"error": "Invalid clinical intake values"})
        )
    )
    try:
        with pytest.raises(HealthCloudHTTPError) as caught:
            client.submit_patient_intake(PatientIntakeRequest(problems=[{"description": "Patient report"}]))
        assert caught.value.status_code == 422
    finally:
        client._client.close()


@pytest.mark.parametrize("fault", [None, "missing", "wrong_patient", "source_only", "wrong_values", "wrong_submission"])
def test_readback_requires_clinical_records_and_exact_values(monkeypatch, fault):
    helper = helper_module(monkeypatch)
    payload = {"gyn_history": [{"menarche_age": 13}]}
    details = {"section": "gyn_history", "index": 0, "submission_id": "s", "values": payload["gyn_history"][0]}
    row = {
        "resourceType": "Observation",
        "id": "g",
        "subject": {"reference": "Patient/p"},
        "component": [{"code": {"text": "menarche_age"}, "valueQuantity": {"value": 13}}],
    }
    if fault == "wrong_patient":
        row["subject"]["reference"] = "Patient/other"
    if fault == "source_only":
        row.pop("component")
    if fault == "wrong_values":
        details["values"] = {"menarche_age": 14}
    if fault == "wrong_submission":
        details["submission_id"] = "other"
    row["extension"] = [{"url": helper.SOURCE_DETAILS, "valueString": json.dumps(details)}]
    health = {"gyn_history": [] if fault == "missing" else [row]}
    if fault:
        with pytest.raises(AssertionError):
            helper.assert_clinical_records(health, payload, "s", "p")
    else:
        helper.assert_clinical_records(health, payload, "s", "p")


def test_report_preserves_actual_submit_response_and_submits_only_once(monkeypatch):
    from types import SimpleNamespace

    helper = helper_module(monkeypatch)
    saved = response()
    saved["vendors"] = {
        "athena": {
            "status": "synced",
            "section_results": {s: {"status": "synced", "mode": "structured"} for s in helper.SECTIONS},
        }
    }
    calls, reported = [], []

    def submit(request):
        calls.append(request.model_dump(mode="json", by_alias=True, exclude_none=True))
        return PatientIntakeResponse.from_dict(saved)

    sdk = SimpleNamespace(
        patient=SimpleNamespace(
            submit_patient_intake=submit, get_patient_intake=lambda sid: PatientIntakeResponse.from_dict(saved)
        ),
        ehr=SimpleNamespace(get_health_record=lambda pid: {"resources": {}}),
    )

    def call(*args, **kwargs):
        result = args[-1]()
        if args[1] != "intakeHealthRecord":
            kwargs.get("assert_fn", lambda _: None)(result)
        reported.append((args[1], result))
        return result

    helper.run_patient_intake_sync(SimpleNamespace(call=call), sdk, "athena", "p")
    assert len(calls) == 1
    assert isinstance(calls[0]["gyn_history"], list)
    assert set(reported[0][1]) == set(saved)
    assert "verified_sections" not in reported[0][1]
    assert [name for name, _ in reported] == [
        "submitPatientIntake",
        "intakeVendorSummary",
        *["intakeVendor_" + s for s in helper.SECTIONS],
        "getPatientIntake",
        "intakeHealthRecord",
    ]


@pytest.mark.parametrize("mode", ["summary_only", "questionnaire", "unsupported"])
def test_vendor_success_requires_clinical_write(monkeypatch, mode):
    helper = helper_module(monkeypatch)
    with pytest.raises(AssertionError):
        helper.assert_structured_delivery({"status": "synced", "mode": mode}, "allergies")


def test_vendor_report_separates_unsupported_from_success_and_failure(monkeypatch):
    from types import SimpleNamespace

    helper = helper_module(monkeypatch)
    results = {
        s: {"status": "unsupported", "mode": "unsupported", "reason": "No supported chart write"}
        for s in helper.SECTIONS
    }
    results["allergies"] = {"status": "synced", "mode": "structured"}
    results["medications"] = {"status": "failed", "mode": "structured", "reason": "Vendor rejected write"}
    results["social_history"] = {"status": "synced", "mode": "summary_only"}
    reported = {}

    def blocked(_service, method, *_args):
        reported[method] = "BLOCKED"

    def call(*args, **kwargs):
        value = args[-1]()
        try:
            kwargs["assert_fn"](value)
            reported[args[1]] = "PASS"
        except AssertionError:
            reported[args[1]] = "FAIL"
        return value

    helper.report_vendor_delivery(
        SimpleNamespace(call=call, blocked=blocked),
        "athenaPatientIntake",
        {"vendors": {"athena": {"status": "blocked", "section_results": results}}},
        "athena",
    )
    assert reported["intakeVendor_allergies"] == "PASS"
    assert reported["intakeVendor_medications"] == "FAIL"
    assert reported["intakeVendor_social_history"] == "FAIL"
    assert reported["intakeVendor_gyn_history"] == "BLOCKED"
    assert list(reported.values()).count("BLOCKED") == 7


def test_not_configured_vendor_stays_status_only_in_response_and_is_not_success(monkeypatch):
    from types import SimpleNamespace

    helper = helper_module(monkeypatch)
    saved = response()
    saved["vendors"] = {"athena": {"status": "not_configured"}}
    client = PatientClient("dev", access_token="patient-token")
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=saved)))
    try:
        submitted = client.submit_patient_intake(PatientIntakeRequest(problems=[{"description": "Patient report"}]))
        readback = client.get_patient_intake(str(submitted.submission_id))
        for model in (submitted, readback):
            assert model.model_dump(mode="json", exclude_unset=True)["vendors"]["athena"] == {
                "status": "not_configured"
            }
        reported = {}

        def call(*args, **kwargs):
            value = args[-1]()
            try:
                kwargs["assert_fn"](value)
                reported[args[1]] = "PASS"
            except AssertionError:
                reported[args[1]] = "FAIL"
            return value

        helper.report_vendor_delivery(
            SimpleNamespace(call=call),
            "athenaPatientIntake",
            readback.model_dump(mode="json", exclude_unset=True),
            "athena",
        )
        assert reported["intakeVendorSummary"] == "FAIL"
        assert set(reported.values()) == {"FAIL"}
    finally:
        client._client.close()
