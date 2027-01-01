"""Synthetic exact-note transport and journal evidence, including partial effects."""

import json
from copy import deepcopy

import httpx
import pytest

from healthcloud import EncounterOperationResponse, SubmitEncounterOperationRequest
from healthcloud.clients.patient import PatientClient
from healthcloud.errors import HealthCloudHTTPError, HealthCloudNetworkError

KEY = "940be5cc-c1fd-4b38-ae7d-13516f9ac098"
TERMS = {"idempotency_key": KEY, "notes": "  Synthetic café note.\n"}
RECORDED = {
    "idempotency_key": KEY,
    "patient_id": "synthetic-patient",
    "request_hash": "a" * 64,
    "status": "recorded",
    "response_code": 200,
    "response_body": {
        "clinical_outcome": "unknown",
        "error_present": True,
        "encounter_id": "synthetic-encounter",
        "created": True,
        "athena_encounter": {"status": "linked", "error_present": False},
        "notes_fhir": {"status": "failed", "error_present": True},
        "notes_athena_sections": {
            "overall": {"status": "partial", "error_present": False},
            "hpi": {"status": "failed", "error_present": True},
        },
    },
}


@pytest.fixture
def client():
    client = PatientClient("dev", access_token="synthetic-token")
    client._client.close()
    yield client
    client._client.close()


@pytest.mark.parametrize("code", [200, 409, 502])
def test_exact_authenticated_submit_lookup_and_partial_outcomes(client, code):
    observed = {**RECORDED, "response_code": code}
    calls = []

    def handle(wire):
        calls.append(wire)
        return httpx.Response(200, json=observed)

    client._client = httpx.Client(transport=httpx.MockTransport(handle))
    result = client.submit_patient_encounter_operation(SubmitEncounterOperationRequest.from_dict(TERMS))
    assert isinstance(result, EncounterOperationResponse) and result.response_code == code
    assert result.response_body.clinical_outcome == "unknown"
    assert result.response_body.notes_fhir.status == "failed"
    assert result.response_body.notes_athena_sections.hpi.error_present is True
    assert result == client.get_patient_encounter_operation(KEY)
    assert [(wire.method, wire.url.path) for wire in calls] == [
        ("POST", "/patients/encounter/operations"),
        ("GET", f"/patients/encounter/operations/{KEY}"),
    ]
    assert json.loads(calls[0].content) == TERMS
    assert not calls[1].content and not calls[1].url.query
    assert all(wire.headers["Authorization"] == "Bearer synthetic-token" for wire in calls)


@pytest.mark.parametrize("notes", [TERMS["notes"], "cafe\u0301", "é" * 32768, '"' * 65536, "😀" * 16384])
def test_raw_utf8_bound_and_snapshot_preserve_exact_terms(client, notes):
    request = SubmitEncounterOperationRequest(idempotency_key=KEY, notes=notes)

    def handle(wire):
        request.notes = "Changed during transport"
        assert json.loads(wire.content) == {"idempotency_key": KEY, "notes": notes}
        return httpx.Response(200, json=RECORDED)

    client._client = httpx.Client(transport=httpx.MockTransport(handle))
    client.submit_patient_encounter_operation(request)


@pytest.mark.parametrize("notes", [None, {}, [], True, 1, "", " \n", "x" * 65537, "é" * 32769, "\ud800"])
def test_invalid_notes_never_send_or_leak(client, notes):
    request = SubmitEncounterOperationRequest.from_dict(TERMS)
    object.__setattr__(request, "notes", notes)
    client._client = httpx.Client(transport=httpx.MockTransport(lambda _: pytest.fail("Invalid terms sent")))
    with pytest.raises(ValueError, match="encounter notes"):
        client.submit_patient_encounter_operation(request)


@pytest.mark.parametrize("status", ["reserved", "dispatching", "unknown"])
@pytest.mark.parametrize("nulls", [False, True])
def test_pending_states_remain_unresolved(client, status, nulls):
    body = {name: value for name, value in RECORDED.items() if name not in {"response_code", "response_body"}}
    body["status"] = status
    if nulls:
        body.update(response_code=None, response_body=None)
    client._client = httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(202, json=body)))
    result = client.get_patient_encounter_operation(KEY)
    assert result.status == status and result.response_code is None and result.response_body is None


@pytest.mark.parametrize(
    "path,value",
    [
        ("idempotency_key", "00000000-0000-0000-0000-000000000000"),
        ("patient_id", "../foreign"),
        ("patient_id", "patient\n"),
        ("request_hash", "a" * 64 + "\n"),
        ("status", ["unknown"]),
        ("response_code", True),
        ("response_code", 200.0),
        ("response_code", 600),
        ("response_code", None),
        ("response_body", None),
        ("extra", True),
        ("status", "unknown"),
        ("response_body.clinical_outcome", "applied"),
        ("response_body.error_present", 1),
        ("response_body.notes", "synthetic-private"),
        ("response_body.encounter_id", "../foreign"),
        ("response_body.created", "yes"),
        ("response_body.notes_fhir.status", "synthetic-private"),
        ("response_body.notes_fhir.error_present", 1),
        ("response_body.notes_fhir.error", "synthetic-private"),
        ("response_body.notes_athena_sections.hpi.text", "synthetic-private"),
        ("response_body.notes_athena_sections.extra", {}),
        ("response_body.notes_athena_sections.overall", None),
    ],
)
def test_malformed_or_extra_evidence_is_rejected_before_conversion(client, path, value):
    body = deepcopy(RECORDED)
    target = body
    names = path.split(".")
    for name in names[:-1]:
        target = target[name]
    target[names[-1]] = value
    client._client = httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(200, json=body)))
    with pytest.raises(ValueError, match="operation response") as caught:
        client.get_patient_encounter_operation(KEY)
    assert "synthetic-private" not in str(caught.value)


@pytest.mark.parametrize("body", [None, [], {}, {k: v for k, v in RECORDED.items() if k != "status"}])
def test_missing_response_is_not_success(client, body):
    client._client = httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(200, json=body)))
    with pytest.raises(ValueError, match="operation response"):
        client.get_patient_encounter_operation(KEY)


@pytest.mark.parametrize("status", [401, 404, 409, 503])
def test_http_errors_preserved_without_retry(client, status):
    calls = []
    body = {"error": "Synthetic unresolved outcome", "outcome": {"idempotency_key": KEY, "status": "unknown"}}

    def handle(wire):
        calls.append(wire)
        return httpx.Response(status, json=body)

    client._client = httpx.Client(transport=httpx.MockTransport(handle))
    with pytest.raises(HealthCloudHTTPError) as caught:
        client.submit_patient_encounter_operation(SubmitEncounterOperationRequest.from_dict(TERMS))
    assert caught.value.status_code == status and caught.value.parsed_body == {"status": status} and len(calls) == 1


def test_lost_reply_never_retries_falls_back_or_polls(client):
    calls = []

    def handle(wire):
        calls.append(wire)
        raise httpx.ReadTimeout("Synthetic lost reply", request=wire)

    client._client = httpx.Client(transport=httpx.MockTransport(handle))
    with pytest.raises(HealthCloudNetworkError):
        client.submit_patient_encounter_operation(SubmitEncounterOperationRequest.from_dict(TERMS))
    assert len(calls) == 1


@pytest.mark.parametrize("key", ["../foreign", KEY.upper(), KEY + "\n", 42])
def test_invalid_lookup_key_never_sends(client, key):
    client._client = httpx.Client(transport=httpx.MockTransport(lambda _: pytest.fail("Invalid key sent")))
    with pytest.raises(ValueError):
        client.get_patient_encounter_operation(key)


CLINICAL = {
    "idempotency_key": KEY,
    "patient_id": "synthetic-patient",
    "request_hash": "a" * 64,
    "journal_status": "recorded",
    "response_code": 200,
    "fhir_encounter": "present",
    "notes_fhir": "matches",
    "encounter_id": "synthetic-encounter",
    "resource_version": "7",
    "ehr": "unknown",
    "insurance": "unknown",
    "ehr_notes": "unknown",
    "clinical_outcome": "unknown",
    "retry_allowed": False,
    "reason": "notes_match",
}


def test_clinical_state_get_is_original_key_only_and_keeps_overall_outcome_unknown(client):
    from healthcloud import EncounterClinicalState

    calls = []

    def handle(wire):
        calls.append(wire)
        return httpx.Response(200, json=CLINICAL)

    client._client = httpx.Client(transport=httpx.MockTransport(handle))
    result = client.get_patient_encounter_clinical_state(KEY)
    assert isinstance(result, EncounterClinicalState)
    assert result.notes_fhir == "matches" and result.clinical_outcome == "unknown" and result.retry_allowed is False
    assert result.resource_version == "7"
    assert len(calls) == 1 and calls[0].method == "GET"
    assert calls[0].url.path == f"/patients/encounter/operations/{KEY}/clinical-state"
    assert calls[0].headers["Authorization"] == "Bearer synthetic-token"
    assert not calls[0].content and not calls[0].url.query


@pytest.mark.parametrize(
    "change",
    [
        {"idempotency_key": "00000000-0000-0000-0000-000000000000"},
        {"patient_id": "patient\n"},
        {"request_hash": "a" * 64 + "\n"},
        {"journal_status": []},
        {"response_code": True},
        {"response_code": 200.0},
        {"clinical_outcome": "complete"},
        {"ehr": "linked"},
        {"insurance": True},
        {"ehr_notes": "linked"},
        {"retry_allowed": True},
        {"retry_allowed": 0},
        {"retry_allowed": None},
        {"notes_fhir": "unknown"},
        {"fhir_encounter": "unknown"},
        {"resource_version": None},
        {"resource_version": "v\n"},
        {"encounter_id": "../foreign"},
        {"notes": "synthetic-private-note"},
        {"error": "synthetic-private-error"},
        {"reason": "synthetic-private-error"},
    ],
)
def test_clinical_state_rejects_forged_extra_or_inconsistent_facts(client, change):
    client._client = httpx.Client(
        transport=httpx.MockTransport(lambda _: httpx.Response(200, json={**CLINICAL, **change}))
    )
    with pytest.raises(ValueError, match="clinical state") as caught:
        client.get_patient_encounter_clinical_state(KEY)
    assert "synthetic-private" not in str(caught.value)


@pytest.mark.parametrize("status", ["reserved", "dispatching", "unknown"])
def test_unresolved_clinical_state_remains_unknown_and_never_becomes_retry_permission(client, status):
    value = {
        **CLINICAL,
        "journal_status": status,
        "fhir_encounter": "unknown",
        "notes_fhir": "unknown",
        "response_code": None,
        "encounter_id": None,
        "resource_version": None,
        "reason": "journal_unresolved",
    }
    client._client = httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(200, json=value)))
    result = client.get_patient_encounter_clinical_state(KEY)
    assert result.fhir_encounter == result.notes_fhir == result.clinical_outcome == "unknown"
    assert result.retry_allowed is False and result.encounter_id is None


@pytest.mark.parametrize("status", [401, 404, 503])
def test_clinical_state_http_errors_preserved_without_retry(client, status):
    calls = []

    def handle(wire):
        calls.append(wire)
        return httpx.Response(status, json={"error": "Synthetic readback unavailable"})

    client._client = httpx.Client(transport=httpx.MockTransport(handle))
    with pytest.raises(HealthCloudHTTPError) as caught:
        client.get_patient_encounter_clinical_state(KEY)
    assert caught.value.status_code == status and len(calls) == 1


def test_clinical_state_timeout_or_bad_key_never_retries_or_submits(client):
    calls = []

    def handle(wire):
        calls.append(wire)
        raise httpx.ReadTimeout("Synthetic lost read reply", request=wire)

    client._client = httpx.Client(transport=httpx.MockTransport(handle))
    with pytest.raises(ValueError):
        client.get_patient_encounter_clinical_state(KEY.upper())
    assert not calls
    with pytest.raises(HealthCloudNetworkError):
        client.get_patient_encounter_clinical_state(KEY)
    assert len(calls) == 1 and calls[0].method == "GET"


@pytest.mark.parametrize("value", [True, None, 0, 1, "false"])
def test_generated_clinical_model_preserves_false_boolean_constraint(value):
    from healthcloud import EncounterClinicalState

    assert EncounterClinicalState.from_dict(CLINICAL).retry_allowed is False
    with pytest.raises(ValueError):
        EncounterClinicalState.model_validate({**CLINICAL, "retry_allowed": value})
