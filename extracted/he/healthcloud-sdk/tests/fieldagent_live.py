"""Explicit retained-write FieldAgent onboarding scenario."""

import json
import os
from pathlib import Path

import pytest

from healthcloud.clients.fieldagent import FieldAgentClient
from healthcloud.models.generated.fieldagent import ListAgentPatientsQuery, OnboardPatientRequest
from healthcloud.oidc import token_claims, token_organizations


def require(value, message):
    if not value:
        pytest.fail(message, pytrace=False)


def configuration(request):
    require(request.config.getoption("--fieldagent-live"), "Select --fieldagent-live explicitly")
    environment = os.environ.get("HC_FIELDAGENT_ENVIRONMENT")
    require(environment in {"dev", "uat"}, "Select an allowed FieldAgent environment")
    try:
        fixture = json.loads(os.environ.get("HC_FIELDAGENT_FIXTURE", ""))
    except ValueError:
        pytest.fail("HC_FIELDAGENT_FIXTURE must be valid JSON", pytrace=False)
    for key in ("tenant_id", "fieldagent_id", "registration_domain", "run_tag", "questionnaire_id"):
        require(fixture.get(key), f"FieldAgent fixture requires {key}")
    require(fixture.get("owned") is True and fixture.get("test_mode") is True, "Owned test-mode fixture is required")
    require(fixture.get("retained_writes_acknowledged") is True, "Retained writes must be acknowledged")
    require(os.environ.get("HC_FIELDAGENT_ACCESS_TOKEN", "").strip(), "HC_FIELDAGENT_ACCESS_TOKEN is required")
    return environment, fixture


def patient_request(fixture, index):
    domain = fixture["registration_domain"].lstrip("@")
    tag = fixture["run_tag"]
    return OnboardPatientRequest(
        patient={
            "first_name": "Synthetic",
            "last_name": f"Onboarding{index}",
            "email": f"sdk-{tag}-py{index}@{domain}",
            "date_of_birth": "1990-01-01",
            "flags": {"AUTO_VERIFY_EMAIL": True},
        },
        encounter={"encounter_class": "AMB"},
        vitals={"heart_rate": 72 + index},
        questionnaire={"questionnaire_id": fixture["questionnaire_id"]},
    )


def assert_complete(result):
    require(result.overall_status == "completed", "Onboarding did not complete")
    for name in ("patient", "encounter", "vitals", "questionnaire_response"):
        require(getattr(result, name).status == "success", f"Required onboarding step {name} did not succeed")
    require(result.patient.fhir_patient_id, "Onboarding omitted FHIR patient ID")
    require(result.patient.email_verified is True, "Test-mode auto-verification was not confirmed")


def journal(fixture, ids, outcome):
    target = Path(os.environ.get("HC_INTEGRATION_REPORT_DIR", ".")) / "fieldagent-retained.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps({"fieldagent_id": fixture["fieldagent_id"], "patient_ids": ids, "outcome": outcome}))


def test_fieldagent_onboarding_roundtrip(request):
    environment, fixture = configuration(request)
    client = FieldAgentClient(environment, fixture["tenant_id"])
    ids = []
    try:
        # OIDC token passthrough (there is no password login). Before any
        # write, the token must belong to the fixture agent: its email claim
        # has to match the fixture's fieldagent_email, otherwise stop.
        access_token = os.environ["HC_FIELDAGENT_ACCESS_TOKEN"].strip()
        expected_email = fixture.get("fieldagent_email")
        require(isinstance(expected_email, str) and expected_email, "Fixture fieldagent_email is required")
        claimed = token_claims(access_token).get("email")
        require(
            isinstance(claimed, str) and claimed.casefold() == expected_email.casefold(),
            "Access token does not belong to the fixture field agent",
        )
        require(
            token_organizations(access_token) == [fixture["tenant_id"]],
            "Access token is not for the fixture tenant alone",
        )
        client.set_access_token(access_token)
        for index in (1, 2):
            result = client.onboard_patient(patient_request(fixture, index))
            if result.patient.fhir_patient_id:
                ids.append(result.patient.fhir_patient_id)
                journal(fixture, ids, "retained")
            assert_complete(result)
        require(len(set(ids)) == 2, "Expected two unique created patient IDs")
        listed = set()
        token = None
        while True:
            page = client.list_patients(ListAgentPatientsQuery(created_by=fixture["fieldagent_id"], page_token=token))
            listed.update(item.fhir_id for item in page.patients)
            token = page.next_page_token
            if not token:
                break
        require(set(ids) <= listed, "Created patients were omitted from paginated listing")
        journal(fixture, ids, "verified-retained")
    finally:
        client.close()
