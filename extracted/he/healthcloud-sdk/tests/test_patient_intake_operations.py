"""Synthetic transport checks: exact raw terms, unresolved outcomes, no retries."""

import json
from copy import deepcopy

import httpx
import pytest

from healthcloud import IntakeOperationResponse, SubmitIntakeOperationRequest
from healthcloud.clients.patient import PatientClient
from healthcloud.errors import HealthCloudHTTPError, HealthCloudNetworkError

KEY = "940be5cc-c1fd-4b38-ae7d-13516f9ac098"
SUMMARY = {"allergies": [{"name": " Synthetic ", "active": True, "count": 1, "detail": None}]}
TERMS = {"idempotency_key": KEY, "section": "allergies", "summary": SUMMARY}
RECORDED = {
    "idempotency_key": KEY,
    "patient_id": "synthetic-patient",
    "request_hash": "a" * 64,
    "status": "recorded",
    "response_code": 502,
    "response_body": {"error_messages": ["Synthetic partial outcome"]},
}


@pytest.fixture
def client():
    client = PatientClient("dev", access_token="synthetic-token")
    client._client.close()
    yield client
    client._client.close()


def test_submit_and_lookup_authenticate_exact_terms_and_preserve_recorded_error(client):
    calls = []

    def handle(wire):
        calls.append(wire)
        return httpx.Response(200, json=RECORDED)

    client._client = httpx.Client(transport=httpx.MockTransport(handle))
    result = client.submit_patient_intake_operation(SubmitIntakeOperationRequest.from_dict(TERMS))
    assert isinstance(result, IntakeOperationResponse) and result.response_code == 502
    assert result.response_body.error_messages == ["Synthetic partial outcome"]
    assert result == client.get_patient_intake_operation(KEY)
    assert [(x.method, x.url.path) for x in calls] == [
        ("POST", "/patients/intake/operations"),
        ("GET", f"/patients/intake/operations/{KEY}"),
    ]
    assert json.loads(calls[0].content) == TERMS
    assert not calls[1].content and not calls[1].url.query
    assert all(x.headers["Authorization"] == "Bearer synthetic-token" for x in calls)


@pytest.mark.parametrize("summary", [SUMMARY, "  Synthetic raw text.\n", {"allergies": [False, 1, 1.0, None, ""]}])
def test_snapshot_preserves_raw_terms_during_transport(client, summary):
    terms = {**TERMS, "summary": deepcopy(summary)}
    request = SubmitIntakeOperationRequest.from_dict(deepcopy(terms))

    def handle(wire):
        request.summary.actual_instance = "Changed after submission"
        assert json.loads(wire.content) == terms
        if isinstance(summary, dict) and summary["allergies"] == [False, 1, 1.0, None, ""]:
            assert b"1.0" in wire.content
        return httpx.Response(200, json=RECORDED)

    client._client = httpx.Client(transport=httpx.MockTransport(handle))
    client.submit_patient_intake_operation(request)


@pytest.mark.parametrize("status", ["reserved", "dispatching", "unknown"])
@pytest.mark.parametrize("explicit_nulls", [False, True])
def test_202_pending_is_returned_unresolved(client, status, explicit_nulls):
    pending = {k: v for k, v in RECORDED.items() if k not in {"response_code", "response_body"}}
    pending["status"] = status
    if explicit_nulls:
        pending.update(response_code=None, response_body=None)
    client._client = httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(202, json=pending)))
    result = client.get_patient_intake_operation(KEY)
    assert result.status == status and result.response_code is None and result.response_body is None


@pytest.mark.parametrize(
    "change",
    [
        {"idempotency_key": "00000000-0000-0000-0000-000000000000"},
        {"patient_id": "../other"},
        {"patient_id": "patient\n"},
        {"request_hash": "a" * 64 + "\n"},
        {"request_hash": "not-a-hash"},
        {"status": "applied"},
        {"response_code": True},
        {"response_code": 200.0},
        {"response_code": 600},
        {"response_code": None},
        {"response_body": None},
        {"extra": True},
        {"response_body": {"error_messages": [], "applied": True}},
        {"response_body": {"error_messages": [1]}},
        {"response_body": {"error_messages": ["x" * 4001]}},
        {"response_body": {"error_messages": [""] * 101}},
        {"status": "unknown"},
    ],
)
def test_invalid_evidence_is_rejected_before_generated_conversion(client, change):
    client._client = httpx.Client(
        transport=httpx.MockTransport(lambda _: httpx.Response(200, json={**RECORDED, **change}))
    )
    with pytest.raises(ValueError, match="operation response"):
        client.get_patient_intake_operation(KEY)


@pytest.mark.parametrize("body", [None, [], {}, {k: v for k, v in RECORDED.items() if k != "status"}])
def test_missing_response_is_rejected(client, body):
    client._client = httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(200, json=body)))
    with pytest.raises(ValueError, match="operation response"):
        client.get_patient_intake_operation(KEY)


@pytest.mark.parametrize("status", [401, 404, 409, 503])
def test_http_status_is_preserved_without_retry(client, status):
    calls = []
    body = {"error": "Synthetic unresolved outcome", "outcome": {"idempotency_key": KEY, "status": "unknown"}}

    def handle(wire):
        calls.append(wire)
        return httpx.Response(status, json=body)

    client._client = httpx.Client(transport=httpx.MockTransport(handle))
    with pytest.raises(HealthCloudHTTPError) as caught:
        client.submit_patient_intake_operation(SubmitIntakeOperationRequest.from_dict(TERMS))
    assert caught.value.status_code == status and caught.value.parsed_body == {"status": status} and len(calls) == 1


def test_lost_acknowledgement_never_retries_or_falls_back(client):
    calls = []

    def handle(wire):
        calls.append(wire)
        raise httpx.ReadTimeout("Synthetic lost reply", request=wire)

    client._client = httpx.Client(transport=httpx.MockTransport(handle))
    with pytest.raises(HealthCloudNetworkError):
        client.submit_patient_intake_operation(SubmitIntakeOperationRequest.from_dict(TERMS))
    assert len(calls) == 1


@pytest.mark.parametrize("key", ["../other", KEY.upper(), KEY + "\n", 42])
def test_invalid_key_never_sends(client, key):
    with pytest.raises(ValueError):
        client.get_patient_intake_operation(key)


@pytest.mark.parametrize(
    "summary",
    [
        " ",
        {"problems": []},
        {"allergies": [], "problems": []},
        {"allergies": [float("nan")]},
        {"allergies": [float("inf")]},
        {"allergies": [object()]},
        "x" * 65537,
    ],
)
def test_invalid_raw_summary_never_sends(client, summary):
    request = SubmitIntakeOperationRequest.from_dict(TERMS)
    request.summary.actual_instance = summary
    with pytest.raises(ValueError):
        client.submit_patient_intake_operation(request)
