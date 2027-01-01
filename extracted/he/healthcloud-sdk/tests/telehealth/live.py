import json
import os

import pytest


def test_telehealth_live_selection_requires_explicit_dual_role_setup(request):
    if not request.config.getoption("--telehealth-live"):
        pytest.fail("Select --telehealth-live explicitly")
    assert os.environ.get("HC_TELEHEALTH_ENVIRONMENT") in {"dev", "uat"}, "Set HC_TELEHEALTH_ENVIRONMENT to dev or uat"
    fixture = json.loads(os.environ.get("HC_TELEHEALTH_FIXTURE", ""))
    assert fixture.get("owned") is True and fixture.get("patient_uid") != fixture.get("provider_uid"), (
        "Require owned fixture and distinct UIDs"
    )
    assert os.environ.get("HC_TELEHEALTH_PATIENT_EMAIL") and os.environ.get("HC_TELEHEALTH_PROVIDER_EMAIL"), (
        "Require separate patient/provider credentials"
    )
