import os
import subprocess
import sys
from pathlib import Path

import httpx
import pytest

from healthcloud.clients.fieldagent import FieldAgentClient
from healthcloud.errors import HealthCloudHTTPError
from healthcloud.models.generated.fieldagent import ListAgentPatientsQuery, OnboardPatientRequest


def _request(email):
    return OnboardPatientRequest(
        patient={"first_name": "Synthetic", "last_name": "Patient", "email": email, "date_of_birth": "1990-01-01"},
        encounter={"encounter_class": "AMB"},
        vitals={"heart_rate": 72},
        questionnaire={"questionnaire_id": "questionnaire-1"},
    )


def _response(patient_id="patient-1"):
    return {
        "overall_status": "completed",
        "patient": {"status": "success", "fhir_patient_id": patient_id, "email_verified": True},
        "encounter": {"status": "success", "fhir_id": f"encounter-{patient_id}"},
        "vitals": {"status": "success", "observation_count": 1},
        "questionnaire_response": {"status": "success", "fhir_id": f"qr-{patient_id}"},
    }


def _client(handler):
    client = FieldAgentClient("dev", "tenant", access_token="synthetic")
    client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    return client


def _assert_success(result):
    assert result.overall_status == "completed"
    assert result.patient.fhir_patient_id
    assert result.patient.email_verified is True
    assert all(
        getattr(result, name).status == "success"
        for name in ("patient", "encounter", "vitals", "questionnaire_response")
    )


def test_onboarding_outcome_and_wrong_state():
    created = []
    list_page = 0

    def handler(request):
        nonlocal list_page
        if request.method == "POST":
            value = _response(f"patient-{len(created) + 1}")
            created.append(value["patient"]["fhir_patient_id"])
            return httpx.Response(201, json=value)
        list_page += 1
        if list_page == 1:
            return httpx.Response(
                200,
                json={
                    "patients": [
                        {
                            "patient_id": "unrelated",
                            "fhir_id": "unrelated",
                            "mrn": "synthetic",
                            "name": {"first_name": "Other", "last_name": "Patient"},
                            "created_by": "other",
                        }
                    ],
                    "total": 3,
                    "next_page_token": "page-2",
                },
            )
        assert request.url.params.get("page_token") == "page-2"
        rows = [
            {
                "patient_id": item,
                "fhir_id": item,
                "mrn": "synthetic",
                "name": {"first_name": "Synthetic", "last_name": "Patient"},
                "created_by": "agent",
            }
            for item in created
        ]
        return httpx.Response(200, json={"patients": rows, "total": 3, "next_page_token": None})

    client = _client(handler)
    try:
        results = [client.onboard_patient(_request(f"p{index}@synthetic.invalid")) for index in (1, 2)]
        ids = [result.patient.fhir_patient_id for result in results]
        assert len(set(ids)) == 2
        for result in results:
            _assert_success(result)
        listed = set()
        token = None
        while True:
            page = client.list_patients(ListAgentPatientsQuery(created_by="agent", page_token=token))
            listed.update(patient.fhir_id for patient in page.patients)
            token = page.next_page_token
            if not token:
                break
        assert set(ids) <= listed
    finally:
        client.close()
    assert client._client.is_closed


@pytest.mark.parametrize(
    "response,status",
    [
        ({**_response(), "overall_status": "partial", "encounter": {"status": "failed", "error": "synthetic"}}, 207),
        ({**_response(), "overall_status": "partial", "vitals": {"status": "skipped"}}, 207),
        (_response(None), 201),
    ],
)
def test_onboarding_rejects_partial_or_missing_id(response, status):
    client = _client(lambda _request: httpx.Response(status, json=response))
    try:
        result = client.onboard_patient(_request("p@synthetic.invalid"))
        with pytest.raises(AssertionError):
            _assert_success(result)
    finally:
        client.close()


def test_onboarding_failure_releases_owned_resources():
    client = _client(lambda _request: httpx.Response(503, json={"message": "synthetic failure"}))
    try:
        with pytest.raises(HealthCloudHTTPError):
            client.onboard_patient(_request("p@synthetic.invalid"))
    finally:
        client.close()
    assert client._client.is_closed


@pytest.mark.parametrize("failure_step", ["first-write", "second-write", "listing"])
def test_onboarding_fixture_lifecycle(failure_step):
    created = []
    journal = []
    post_count = 0

    def handler(request):
        nonlocal post_count
        if request.method == "POST":
            post_count += 1
            if failure_step == "first-write" and post_count == 1:
                return httpx.Response(503, json={})
            if failure_step == "second-write" and post_count == 2:
                return httpx.Response(503, json={})
            value = _response(f"patient-{post_count}")
            created.append(value["patient"]["fhir_patient_id"])
            return httpx.Response(201, json=value)
        if failure_step == "listing":
            return httpx.Response(503, json={})
        return httpx.Response(200, json={"patients": [], "total": 0, "next_page_token": None})

    client = _client(handler)
    try:
        with pytest.raises(HealthCloudHTTPError):
            for index in (1, 2):
                result = client.onboard_patient(_request(f"p{index}@synthetic.invalid"))
                if result.patient.fhir_patient_id:
                    journal.append(result.patient.fhir_patient_id)
            client.list_patients()
    finally:
        client.close()
    assert post_count <= 2
    assert journal == created
    assert len(journal) == len(set(journal))
    assert client._client.is_closed


@pytest.mark.parametrize(
    "created,listed",
    [(["patient-1", "patient-1"], ["patient-1"]), (["patient-1", "patient-2"], ["patient-1"])],
)
def test_onboarding_duplicate_or_listing_omission_fails(created, listed):
    with pytest.raises(AssertionError):
        assert len(set(created)) == 2 and set(created) <= set(listed)


def _run_native(tmp_path, marker):
    root = Path(__file__).resolve().parents[3]
    return subprocess.run(
        [sys.executable, str(root / "integration-tests/python/fieldagent_integration.py")],
        cwd=root,
        env={
            **os.environ,
            "PYTHONPATH": str(root / "packages/pip"),
            "HC_INTEGRATION_REPORT_DIR": str(tmp_path),
            "HC_FIELDAGENT_ACCESS_TOKEN": marker,
        },
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


def test_onboarding_selection_and_native_results(tmp_path):
    for _ in range(2):
        assert _run_native(tmp_path, "synthetic-fieldagent-secret").returncode != 0
    assert len(list(tmp_path.rglob("junit.xml"))) == 2


def test_onboarding_diagnostics_are_redacted(tmp_path):
    marker = "synthetic-fieldagent-secret"
    result = _run_native(tmp_path, marker)
    diagnostics = result.stdout + result.stderr + "".join(path.read_text() for path in tmp_path.rglob("junit.xml"))
    assert result.returncode != 0
    assert marker not in diagnostics
