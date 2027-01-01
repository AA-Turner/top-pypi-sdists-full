"""Generated artifacts must be usable, not merely present in a wheel."""

import ast
import importlib.util
from pathlib import Path

import pytest
from pydantic import ValidationError

GENERATED = Path(__file__).parents[1] / "healthcloud/models/openapi_generated"


def test_all_generated_python_models_parse():
    files = list(GENERATED.rglob("*.py"))
    assert files, "Expected committed generated Python models"
    for filename in files:
        ast.parse(filename.read_text(encoding="utf-8"), filename=str(filename))


@pytest.mark.parametrize(
    "filename,classname",
    [
        ("quest_clear_token_cache_response", "QuestClearTokenCacheResponse"),
        ("salesforce_update_response", "SalesforceUpdateResponse"),
        ("whoop_add_test_data_response", "WhoopAddTestDataResponse"),
        ("whoop_revoke_user_oauth_access_response", "WhoopRevokeUserOauthAccessResponse"),
        ("whoop_upload_diagnostic_report_results_response", "WhoopUploadDiagnosticReportResultsResponse"),
    ],
)
def test_generated_null_only_responses_reject_non_null(filename, classname):
    spec = importlib.util.spec_from_file_location(filename, GENERATED / "connectors/models" / f"{filename}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    model = getattr(module, classname)
    assert model.from_json("null").to_dict() is None
    assert model.from_dict(None).to_json() == "null"
    for value in ({}, [], "", 0, False):
        with pytest.raises(ValidationError):
            model.from_dict(value)
