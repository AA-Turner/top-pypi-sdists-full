"""Explicit live practitioner profile roundtrip; never collected by ordinary CI."""

import json
import os
from pathlib import Path

import pytest

from healthcloud import HCSDK
from healthcloud.models.generated.provider import UpdatePractitionerRequest


def require(condition, message):
    if not condition:
        pytest.fail(message, pytrace=False)


def load_fixture(request):
    require(request.config.getoption("--practitioner-live"), "Select --practitioner-live explicitly")
    environment = os.environ.get("HC_PRACTITIONER_ENVIRONMENT")
    require(environment in {"dev", "uat"}, "Select an allowed practitioner environment")
    try:
        fixture = json.loads(os.environ.get("HC_PRACTITIONER_FIXTURE", ""))
    except TypeError, ValueError:
        pytest.fail("HC_PRACTITIONER_FIXTURE must contain owned fixture JSON", pytrace=False)
    require(isinstance(fixture, dict) and fixture.get("owned") is True, "Practitioner fixture must be explicitly owned")
    for key in ("practitioner_id", "tenant_id", "run_tag"):
        require(bool(fixture.get(key)), f"Practitioner fixture requires {key}")
    require(
        bool(os.environ.get("HC_PRACTITIONER_ACCESS_TOKEN", "").strip()), "HC_PRACTITIONER_ACCESS_TOKEN is required"
    )
    return environment, fixture


def write_journal(fixture, outcome):
    report_dir = Path(os.environ.get("HC_INTEGRATION_REPORT_DIR", "."))
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / "practitioner-cleanup.json").write_text(
        json.dumps({"practitioner_id": fixture["practitioner_id"], "outcome": outcome})
    )


def test_practitioner_profile_roundtrip(request):
    environment, fixture = load_fixture(request)
    practitioner_id = fixture["practitioner_id"]
    tenant_id = fixture["tenant_id"]
    sdk = HCSDK(environment=environment, tenant_id=tenant_id)
    original_name = None
    mutation_attempted = False
    try:
        # OIDC token passthrough (there is no password login). The old
        # login.fhir_practitioner_id == practitioner_id check is replaced by the
        # read below, which must succeed for the fixture practitioner.
        sdk.set_access_token(os.environ["HC_PRACTITIONER_ACCESS_TOKEN"].strip())
        original = sdk.provider.get(practitioner_id)
        require(
            original.fhir_id == practitioner_id,
            "Readback practitioner identity mismatch (fhir_id is the FHIR id; practitioner_id is internal)",
        )
        require(bool(original.first_name), "Owned practitioner requires a nonempty original first_name")
        original_name = original.first_name
        changed_name = f"SDK-{fixture['run_tag']}"[:64]
        mutation_attempted = True
        updated = sdk.provider.update(practitioner_id, UpdatePractitionerRequest(first_name=changed_name))
        require(
            updated.fhir_id == practitioner_id and updated.first_name == changed_name,
            "PATCH response ignored the requested field",
        )
        readback = sdk.provider.get(practitioner_id)
        require(
            readback.fhir_id == practitioner_id and readback.first_name == changed_name,
            "Changed practitioner state was not persisted",
        )
    finally:
        try:
            if original_name is not None and mutation_attempted:
                sdk.provider.update(practitioner_id, UpdatePractitionerRequest(first_name=original_name))
                restored = sdk.provider.get(practitioner_id)
                require(
                    restored.fhir_id == practitioner_id and restored.first_name == original_name,
                    "Practitioner restoration did not persist",
                )
                write_journal(fixture, "restored")
            elif mutation_attempted:
                write_journal(fixture, "ambiguous-write")
        finally:
            sdk.close()
