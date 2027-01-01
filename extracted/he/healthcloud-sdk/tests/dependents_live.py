import json
import os

import pytest


def require(condition, message):
    if not condition:
        pytest.fail(message, pytrace=False)


def test_dependents_live_preflight(request):
    require(request.config.getoption("--dependents-live"), "Select --dependents-live explicitly")
    require(os.environ.get("HC_DEPENDENTS_ENVIRONMENT") in {"dev", "uat"}, "Select an allowed dependents environment")
    try:
        fixture = json.loads(os.environ.get("HC_DEPENDENTS_FIXTURE", ""))
    except TypeError, ValueError:
        pytest.fail("HC_DEPENDENTS_FIXTURE must contain owned fixture JSON", pytrace=False)
    require(
        isinstance(fixture, dict)
        and fixture.get("owned") is True
        and bool(fixture.get("patient_id"))
        and bool(fixture.get("run_tag")),
        "Dependents fixture must be owned and identify the patient and run",
    )
    require(bool(os.environ.get("HC_DEPENDENTS_EMAIL")), "HC_DEPENDENTS_EMAIL is required")
    require(bool(os.environ.get("HC_DEPENDENTS_PASSWORD")), "HC_DEPENDENTS_PASSWORD is required")
