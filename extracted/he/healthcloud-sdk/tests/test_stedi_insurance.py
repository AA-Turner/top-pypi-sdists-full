from healthcloud.clients.patient import PatientClient
from healthcloud.models.openapi_generated.patient.models.check_eligibility_request import CheckEligibilityRequest
from healthcloud.models.openapi_generated.patient.models.stedi_raw_x12_eligibility_request import (
    StediRawX12EligibilityRequest,
)


def test_patient_stedi_insurance_methods_use_documented_routes(monkeypatch):
    client = PatientClient("dev", tenant_id="tenant", access_token="patient-token")
    calls = []

    def fake_post(path, **kwargs):
        calls.append(("POST", path, kwargs["json"]))
        return {
            "status": "unavailable",
            "reason": "missing_coverage",
            "source": "stedi",
            "endpoint_version": "2026-06-01",
            "service_type_code": "30",
            "checked_at": "2026-01-01T00:00:00Z",
        }

    def fake_get(path, **kwargs):
        calls.append(("GET", path, kwargs.get("params")))
        return {"items": [{"claim_id": "claim-1"}], "nextPageToken": "next-page"}

    monkeypatch.setattr(client, "post", fake_post)
    monkeypatch.setattr(client, "get", fake_get)

    normalized = client.check_insurance_eligibility({})
    assert normalized.status == "unavailable"
    assert normalized.reason == "missing_coverage"
    client.submit_raw_x12_insurance_eligibility(StediRawX12EligibilityRequest(x12="ISA*00*"))
    claims = client.list_insurance_claims(page_size=25, page_token="prior-page")

    assert calls == [
        ("POST", "/insurance/eligibility", {}),
        ("POST", "/insurance/eligibility/x12", {"x12": "ISA*00*"}),
        ("GET", "/insurance/claims", {"page_size": 25, "page_token": "prior-page"}),
    ]
    assert claims.next_page_token == "next-page"


def test_patient_claim_list_accepts_an_empty_collection(monkeypatch):
    client = PatientClient("dev", tenant_id="tenant", access_token="patient-token")
    monkeypatch.setattr(client, "get", lambda path, **kwargs: {"items": []})

    claims = client.list_insurance_claims(page_size=20)

    assert claims.items == []


def test_empty_eligibility_model_rejects_identity_and_nonobject_inputs():
    import pytest
    from pydantic import ValidationError

    assert CheckEligibilityRequest().to_dict() == {}
    assert CheckEligibilityRequest.from_dict({}).model_dump() == {}
    for invalid in (None, [], {"patient_id": "other"}, {"subscriber": {}}):
        with pytest.raises(ValidationError):
            CheckEligibilityRequest.model_validate(invalid)


def test_patient_benefits_model_dates_fraction_and_exact_replay(monkeypatch):
    from datetime import date, datetime

    from healthcloud.models.openapi_generated.patient.models.check_insurance_benefits_request import (
        CheckInsuranceBenefitsRequest,
    )

    client = PatientClient("dev", tenant_id="tenant", access_token="patient-token")
    calls = []
    payload = {
        "request_id": "1d02fa74-b138-40f2-8dba-b3b19dfca254",
        "service_type_code": "98",
        "service_date": "2026-11-06",
    }

    def post(path, **kwargs):
        calls.append((path, kwargs["json"]))
        return {
            "check_id": "bcbcd09b-c437-586a-b43a-f9002d631be2",
            "status": "completed",
            "reason": "benefits_returned",
            "service_type_code": "98",
            "checked_at": "2026-11-06T00:00:00Z",
            "benefits": [
                {
                    "benefit_type": "coinsurance",
                    "plan_index": 0,
                    "service_type_code": "98",
                    "coinsurance_fraction": "0.20",
                    "amount": None,
                }
            ],
        }

    monkeypatch.setattr(client, "post", post)
    assert CheckInsuranceBenefitsRequest.model_validate(payload).service_date == date(2026, 11, 6)
    first = client.check_insurance_benefits(CheckInsuranceBenefitsRequest.model_validate(payload))
    assert client.check_insurance_benefits(payload) == first
    assert calls == [("/insurance/benefits/check", payload)] * 2
    assert isinstance(first.checked_at, datetime)
    assert first.benefits[0].coinsurance_fraction == "0.20" and first.benefits[0].amount is None


def test_patient_benefits_pending_response_is_typed_and_does_not_retry(monkeypatch):
    client = PatientClient("dev", tenant_id="tenant", access_token="patient-token")
    calls = []

    def post(path, **kwargs):
        calls.append(kwargs["json"])
        return {
            "check_id": "bcbcd09b-c437-586a-b43a-f9002d631be2",
            "status": "pending",
            "reason": "check_pending",
            "service_type_code": "98",
            "checked_at": "2026-11-06T00:00:00Z",
            "benefits": [],
        }

    monkeypatch.setattr(client, "post", post)
    result = client.check_insurance_benefits(
        {"request_id": "1d02fa74-b138-40f2-8dba-b3b19dfca254", "service_type_code": "98"}
    )
    assert result.status == "pending" and result.benefits == []
    assert len(calls) == 1 and "service_date" not in calls[0]


def test_benefits_actual_sdk_http_202_keeps_auth_body_and_one_request():
    import json

    import httpx

    client = PatientClient("dev", tenant_id="synthetic", access_token="synthetic-token")
    calls = []

    def respond(request):
        calls.append(request)
        return httpx.Response(
            202,
            json={
                "check_id": "bcbcd09b-c437-586a-b43a-f9002d631be2",
                "status": "pending",
                "reason": "check_pending",
                "service_type_code": "98",
                "checked_at": "2026-11-06T00:00:00Z",
                "benefits": [],
            },
        )

    client._client = httpx.Client(transport=httpx.MockTransport(respond))
    payload = {"request_id": "1d02fa74-b138-40f2-8dba-b3b19dfca254", "service_type_code": "98"}
    assert client.check_insurance_benefits(payload).status == "pending"
    assert len(calls) == 1 and calls[0].method == "POST"
    assert calls[0].url.path == "/insurance/benefits/check"
    assert calls[0].headers["authorization"] == "Bearer synthetic-token"
    assert json.loads(calls[0].content) == payload
    client.close()


def test_sdk_preserves_recorded_deployed_benefits_without_inventing_a_copay(monkeypatch):
    import json
    from pathlib import Path

    source = (
        Path(__file__).resolve().parents[3] / "docs/examples/patient-insurance-benefits/live-stc30-cigna-1.excerpt.json"
    )
    recorded = json.loads(source.read_text())["response_excerpt"]
    client = PatientClient("dev", tenant_id="synthetic", access_token="synthetic-token")
    monkeypatch.setattr(
        client,
        "post",
        lambda *a, **kw: {
            "check_id": "bcbcd09b-c437-586a-b43a-f9002d631be2",
            "checked_at": "2026-11-06T00:00:00Z",
            **recorded,
        },
    )
    result = client.check_insurance_benefits(
        {
            "request_id": "1d02fa74-b138-40f2-8dba-b3b19dfca254",
            "service_type_code": "30",
        }
    )
    assert [entry.model_dump(mode="json", exclude_none=True) for entry in result.benefits] == recorded["benefits"]
    assert [
        (entry.coinsurance_fraction, entry.network) for entry in result.benefits if entry.benefit_type == "coinsurance"
    ] == [("0.1", "IN_NETWORK"), ("0.5", "OUT_OF_NETWORK")]
    assert not any(entry.benefit_type == "copay" for entry in result.benefits)
    assert result.network_determination == "unknown"


def test_general_benefits_keep_actual_service_codes_for_copay_and_coinsurance(monkeypatch):
    benefits = [
        {
            "benefit_type": "copay",
            "plan_index": 0,
            "service_type_code": "89",
            "amount": "25.00",
            "network": "IN_NETWORK",
        },
        {
            "benefit_type": "copay",
            "plan_index": 0,
            "service_type_code": "91",
            "amount": "40.00",
            "network": "OUT_OF_NETWORK",
        },
        {"benefit_type": "coinsurance", "plan_index": 0, "service_type_code": "30", "coinsurance_fraction": "0.10"},
    ]
    client = PatientClient("dev", tenant_id="synthetic", access_token="synthetic-token")
    monkeypatch.setattr(
        client,
        "post",
        lambda *a, **kw: {
            "check_id": "bcbcd09b-c437-586a-b43a-f9002d631be2",
            "checked_at": "2026-11-06T00:00:00Z",
            "status": "completed",
            "reason": "benefits_returned",
            "service_type_code": "30",
            "benefits": benefits,
        },
    )
    result = client.check_insurance_benefits(
        {"request_id": "1d02fa74-b138-40f2-8dba-b3b19dfca254", "service_type_code": "30"}
    )
    assert result.service_type_code == "30"
    assert [entry.service_type_code for entry in result.benefits] == ["89", "91", "30"]
    assert [entry.amount for entry in result.benefits[:2]] == ["25.00", "40.00"]
    assert result.benefits[2].coinsurance_fraction == "0.10"
