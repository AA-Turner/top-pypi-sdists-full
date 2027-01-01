"""Real SDK transport serialization, with synthetic data and mocked HTTP."""

import json

import httpx
import pytest

from healthcloud.clients.patient import PatientClient
from healthcloud.models.generated.patient import ReplaceInsuranceRequest, RetireInsuranceRequest


@pytest.mark.parametrize("status", [200, 202])
def test_replacement_serializes_all_fields_and_keeps_pending_distinct(status):
    client = PatientClient("dev", tenant_id="synthetic", access_token="synthetic-token")
    calls = []
    result = {
        "status": "completed" if status == 200 else "pending",
        "code": "replacement_completed" if status == 200 else "replacement_pending",
        "coverage_id": "new-coverage" if status == 200 else None,
        "previous_coverage_id": "coverage-1",
    }

    def respond(request):
        calls.append(request)
        return httpx.Response(status, json=result)

    client._client = httpx.Client(transport=httpx.MockTransport(respond))
    request = ReplaceInsuranceRequest(
        request_id="00000000-0000-4000-8000-000000000001",
        payer_id="synthetic-payer",
        payer_name="Synthetic payer",
        member_id="synthetic-member",
        state="CA",
        image="iVBORw0KGgo=",
    )
    response = client.replace_insurance("coverage-1", request)
    assert response.model_dump(mode="json") == result
    assert len(calls) == 1 and calls[0].method == "PUT"
    assert calls[0].url.path == "/patients/insurance/coverage-1"
    assert json.loads(calls[0].content) == {
        "request_id": "00000000-0000-4000-8000-000000000001",
        "payer_id": "synthetic-payer",
        "payer_name": "Synthetic payer",
        "member_id": "synthetic-member",
        "state": "CA",
        "image": "iVBORw0KGgo=",
    }
    client.close()


@pytest.mark.parametrize("status", [200, 202])
def test_retirement_uses_separate_authenticated_operation_and_only_request_id(status):
    client = PatientClient("dev", tenant_id="synthetic", access_token="synthetic-token")
    calls = []
    result = {
        "status": "completed" if status == 200 else "pending",
        "code": "retirement_completed" if status == 200 else "retirement_pending",
        "previous_coverage_id": "coverage-1",
    }

    def respond(request):
        calls.append(request)
        return httpx.Response(status, json=result)

    client._client = httpx.Client(transport=httpx.MockTransport(respond))
    request_id = "00000000-0000-4000-8000-000000000001"
    response = client.retire_insurance("coverage-1", RetireInsuranceRequest(request_id=request_id))
    assert response.model_dump(mode="json") == result
    assert len(calls) == 1 and calls[0].method == "POST"
    assert calls[0].url.path == "/patients/insurance/coverage-1/retire"
    assert json.loads(calls[0].content) == {"request_id": request_id}
    assert calls[0].headers["authorization"] == "Bearer synthetic-token"
    client.close()
