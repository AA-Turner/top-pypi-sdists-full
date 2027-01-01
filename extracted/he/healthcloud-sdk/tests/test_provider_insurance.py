"""Offline coverage for the provider insurance checks and billing-claim methods."""

from __future__ import annotations

import json

import httpx
import pytest
from pydantic import ValidationError

from healthcloud.clients.provider import ProviderClient
from healthcloud.errors import HealthCloudHTTPError

TOKEN = "synthetic-practitioner-token"
REQUEST_ID = "11111111-1111-4111-8111-111111111111"


def _client(handler) -> ProviderClient:
    client = ProviderClient("dev", tenant_id="healthcheck", access_token=TOKEN)
    client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    return client


def _capture(response_body, status: int = 200):
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(status, json=response_body)

    return seen, handler


def _eligibility(patient_id: str = "p1") -> dict:
    return {
        "patient_id": patient_id,
        "status": "eligible",
        "reason": "active_coverage",
        "source": "stedi",
        "endpoint_version": "2026-06-01",
        "service_type_code": "30",
        "checked_at": "2026-11-19T16:30:00Z",
    }


def test_eligibility_posts_an_empty_body_and_decodes_the_answer():
    seen, handler = _capture(_eligibility("p 1"))
    result = _client(handler).check_patient_insurance_eligibility("p 1")
    assert seen[0].method == "POST" and seen[0].url.raw_path == b"/patients/p%201/insurance/eligibility"
    assert json.loads(seen[0].content) == {}
    assert result.patient_id == "p 1" and result.status == "eligible"


def test_eligibility_rejects_a_body_that_names_anything():
    _, handler = _capture(_eligibility())
    with pytest.raises(ValidationError):
        _client(handler).check_patient_insurance_eligibility("p1", {"provider_npi": "1999999984"})


def test_stored_eligibility_is_a_get_with_an_optional_coverage():
    seen, handler = _capture({"patient_id": "p1", "found": False})
    result = _client(handler).get_patient_insurance_eligibility("p1")
    assert result.found is False
    assert seen[0].method == "GET" and seen[0].url.path == "/patients/p1/insurance/eligibility"
    assert not seen[0].url.query
    _client(handler).get_patient_insurance_eligibility("p1", coverage_id="c1")
    assert seen[1].url.params["coverage_id"] == "c1"


def test_benefits_sends_the_request_and_accepts_a_pending_202():
    seen, handler = _capture(
        {
            "patient_id": "p1",
            "check_id": REQUEST_ID,
            "status": "pending",
            "reason": "check_pending",
            "service_type_code": "30",
            "checked_at": "2026-11-19T16:30:00Z",
        },
        status=202,
    )
    result = _client(handler).check_patient_insurance_benefits(
        "p1", {"request_id": REQUEST_ID, "service_type_code": "30"}
    )
    assert seen[0].method == "POST" and seen[0].url.path == "/patients/p1/insurance/benefits"
    assert json.loads(seen[0].content) == {"request_id": REQUEST_ID, "service_type_code": "30"}
    assert result.status == "pending"


def test_claims_are_listed_with_paging_and_no_body():
    seen, handler = _capture({"patient_id": "p1", "items": []})
    result = _client(handler).list_patient_insurance_claims("p1", page_size=5, page_token="next")
    assert seen[0].method == "GET" and seen[0].url.path == "/patients/p1/insurance/claims"
    assert dict(seen[0].url.params) == {"page_size": "5", "page_token": "next"}
    assert not seen[0].content
    assert result.items == []


def test_claim_status_sends_the_payer_request():
    request = {
        "payer_id": "00007",
        "provider": {"organization_name": "Example Clinic", "npi": "1999999984"},
        "subscriber": {
            "member_id": "M-1",
            "first_name": "Synthetic",
            "last_name": "Patient",
            "date_of_birth": "19710101",
        },
        "encounter": {
            "beginning_date_of_service": "20260928",
            "end_date_of_service": "20260928",
            "submitted_amount": "180.00",
        },
    }
    seen, handler = _capture({"patient_id": "p1", "claims": []})
    result = _client(handler).check_patient_claim_status("p1", request)
    assert seen[0].method == "POST" and seen[0].url.path == "/patients/p1/insurance/claims/status"
    assert json.loads(seen[0].content) == request
    assert result.claims == []


def test_claim_status_rejects_a_malformed_request_before_any_call():
    seen, handler = _capture({"patient_id": "p1", "claims": []})
    with pytest.raises(ValidationError):
        _client(handler).check_patient_claim_status("p1", {"payer_id": "00007"})
    assert seen == []


def test_network_check_has_no_provider_npi_field():
    seen, handler = _capture(
        {
            "patient_id": "p1",
            "check_id": REQUEST_ID,
            "checked_at": "2026-11-19T16:30:00Z",
            "status": "completed",
            "network_status": "in_network",
            "reason": "directory_membership",
        }
    )
    result = _client(handler).check_patient_insurance_network(
        "p1", {"request_id": REQUEST_ID, "plan_graph_id": "CA:2026:plan"}
    )
    assert seen[0].method == "POST" and seen[0].url.path == "/patients/p1/insurance/network"
    assert sorted(json.loads(seen[0].content)) == ["plan_graph_id", "request_id"]
    assert result.network_status == "in_network"
    # The SDK request model has no provider_npi field, so a stray one is dropped, never sent.
    _client(handler).check_patient_insurance_network("p1", {"request_id": REQUEST_ID, "provider_npi": "0000000000"})
    assert json.loads(seen[1].content) == {"request_id": REQUEST_ID}


def test_billing_claim_preview_and_submit_use_the_encounter_path():
    seen, handler = _capture({"encounter_id": "e 1"})
    client = _client(handler)
    for call in (client.preview_encounter_billing_claim, client.submit_encounter_billing_claim):
        try:
            call("e 1", {"service_lines": []})
        except ValidationError, HealthCloudHTTPError:
            pass
    assert [(r.method, r.url.raw_path) for r in seen] == [
        ("POST", b"/encounters/e%201/billing-claim/preview"),
        ("POST", b"/encounters/e%201/billing-claim"),
    ]
    assert all(json.loads(r.content) == {"service_lines": []} for r in seen)


@pytest.mark.parametrize("status", [401, 404])
def test_a_scope_or_auth_failure_is_an_error_not_an_answer(status):
    _, handler = _capture({"error": "no"}, status=status)
    with pytest.raises(HealthCloudHTTPError):
        _client(handler).check_patient_insurance_eligibility("p1")


def test_an_unavailable_payer_on_claim_submission_is_an_error():
    _, handler = _capture({"error": "unavailable"}, status=503)
    with pytest.raises(HealthCloudHTTPError):
        _client(handler).submit_encounter_billing_claim("e1")
