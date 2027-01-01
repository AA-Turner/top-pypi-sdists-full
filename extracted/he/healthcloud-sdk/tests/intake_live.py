import json
import os

import pytest


def require(condition, message):
    if not condition:
        pytest.fail(message, pytrace=False)


def test_intake_live_preflight(request):
    require(request.config.getoption("--intake-live"), "Select --intake-live explicitly")
    require(os.environ.get("HC_INTAKE_ENVIRONMENT") in {"dev", "uat"}, "Select an allowed intake environment")
    try:
        fixture = json.loads(os.environ.get("HC_INTAKE_FIXTURE", ""))
    except TypeError, ValueError:
        pytest.fail("HC_INTAKE_FIXTURE must contain owned fixture JSON", pytrace=False)
    require(
        isinstance(fixture, dict)
        and fixture.get("owned") is True
        and bool(fixture.get("patient_id"))
        and bool(fixture.get("run_tag")),
        "Intake fixture must be owned and identify the patient and run",
    )
    require(bool(os.environ.get("HC_INTAKE_EMAIL")), "HC_INTAKE_EMAIL is required")
    require(bool(os.environ.get("HC_INTAKE_PASSWORD")), "HC_INTAKE_PASSWORD is required")
