"""Offline native oracle for additive patient-intake storage/readback."""

import json
import os
import subprocess
import sys
from pathlib import Path

import httpx
import pytest

from healthcloud import PatientIntakeRequest
from healthcloud.clients.patient import PatientClient
from healthcloud.errors import HealthCloudHTTPError

SUBMISSION = "e2c90760-a49f-4e9e-936a-d774f5401b82"
TOKEN = "synthetic-intake-token"
PAYLOAD = {"problems": [{"description": "synthetic patient report"}]}


def response(submission_id=SUBMISSION, status="saved"):
    return {
        "submission_id": submission_id,
        "created_at": "2026-09-15T00:00:00Z",
        "storage_status": status,
        "vendors": {"athena": {"status": "not_configured"}},
    }


def test_intake_outcome_and_wrong_state():
    calls = []

    def handler(request):
        calls.append(request)
        if request.method == "POST":
            return httpx.Response(200, json=response())
        return httpx.Response(200, json=response())

    client = PatientClient("dev", access_token=TOKEN)
    client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    try:
        saved = client.submit_patient_intake(PatientIntakeRequest.from_dict(PAYLOAD))
        readback = client.get_patient_intake(str(saved.submission_id))
        assert saved.storage_status == "saved"
        assert readback.submission_id == saved.submission_id
        assert [item.method for item in calls] == ["POST", "GET"]
        assert json.loads(calls[0].content) == PAYLOAD
        assert calls[1].url.path.endswith(SUBMISSION)
    finally:
        client.close()
        assert client._client.is_closed


@pytest.mark.parametrize(
    "saved,readback",
    [(response(status="pending"), response()), (response(), response("e2c90760-a49f-4e9e-936a-d774f5401b83"))],
)
def test_intake_wrong_state_is_not_success(saved, readback):
    client = PatientClient("dev", access_token=TOKEN)
    client.close()
    client._client = httpx.Client(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(200, json=saved if request.method == "POST" else readback)
        )
    )
    try:
        result = client.submit_patient_intake(PatientIntakeRequest.from_dict(PAYLOAD))
        value = client.get_patient_intake(str(result.submission_id))
        with pytest.raises(AssertionError):
            assert result.storage_status == "saved" and value.submission_id == result.submission_id
    finally:
        client.close()
        assert client._client.is_closed


def test_intake_failure_releases_owned_resources():
    client = PatientClient("dev", access_token=TOKEN)
    client.close()
    client._client = httpx.Client(
        transport=httpx.MockTransport(lambda _request: httpx.Response(503, json={"error": "synthetic"}))
    )
    try:
        with pytest.raises(HealthCloudHTTPError):
            client.submit_patient_intake(PatientIntakeRequest.from_dict(PAYLOAD))
    finally:
        client.close()
    assert client._client.is_closed


def test_intake_selection_and_native_results(tmp_path):
    root = Path(__file__).resolve().parents[3]
    marker = "synthetic-intake-secret"
    for _ in range(2):
        result = subprocess.run(
            [sys.executable, str(root / "integration-tests/python/intake_integration.py")],
            cwd=root,
            env={
                **os.environ,
                "PYTHONPATH": str(root / "packages/pip"),
                "HC_INTEGRATION_REPORT_DIR": str(tmp_path),
                "HC_INTAKE_PASSWORD": marker,
            },
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.returncode != 0
    reports = list(tmp_path.rglob("junit.xml"))
    assert len(reports) == 2
    assert marker not in "".join(path.read_text() for path in reports)
