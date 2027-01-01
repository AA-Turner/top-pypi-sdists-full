"""Canonical Diagnostics models, not the looser retained compatibility DTOs."""

from datetime import date

import pytest
from pydantic import ValidationError

from healthcloud.models.openapi_generated.diagnostics.models.create_rapid_test_request import CreateRapidTestRequest
from healthcloud.models.openapi_generated.diagnostics.models.get_scan_upload_url_request import GetScanUploadUrlRequest
from healthcloud.models.openapi_generated.diagnostics.models.get_test_result_response import GetTestResultResponse


def test_canonical_result_preserves_required_nested_pending_envelope():
    payload = {
        "code": 0,
        "message": "Success",
        "success": True,
        "data": {"status": "pending", "nested": {"vendor": "opaque"}},
    }
    assert GetTestResultResponse.from_dict(payload).to_dict() == payload


@pytest.mark.parametrize(
    "payload",
    [
        {"success": True},
        {"code": True, "message": "Success", "success": True, "data": {}},
        {"code": 0, "message": "Success", "success": "true", "data": {}},
        {"code": 0, "message": "Success", "success": True, "data": None},
    ],
)
def test_canonical_result_rejects_missing_or_wrong_envelope_fields(payload):
    with pytest.raises(ValidationError):
        GetTestResultResponse.from_dict(payload)


@pytest.mark.parametrize(
    "payload",
    [
        {"gtin": "00860002060439"},
        {"test_id": "00000000-0000-0000-0000-000000000001"},
        {"test_id": "not-a-uuid", "gtin": "00860002060439"},
    ],
)
def test_canonical_scan_requires_gtin_and_uuid(payload):
    with pytest.raises(ValidationError):
        GetScanUploadUrlRequest.from_dict(payload)


def test_canonical_nullable_and_date_json_roundtrip():
    scan = GetScanUploadUrlRequest.from_dict(
        {"gtin": "00860002060439", "test_id": "00000000-0000-0000-0000-000000000001", "encounter_id": None}
    )
    assert scan.to_dict()["encounter_id"] is None
    rapid = CreateRapidTestRequest.from_dict({"type": "hiv", "result": "negative", "performed_date": "2099-01-01"})
    assert rapid.performed_date == date(2099, 1, 1)
    assert CreateRapidTestRequest.from_json(rapid.to_json()) == rapid


@pytest.mark.parametrize(
    "payload",
    [{"type": "not-a-test"}, {"result": "not-a-result"}, {"performed_date": "bad"}, {"quantitative_value": True}],
)
def test_canonical_rapid_rejects_invalid_enum_date_and_boolean_numeric(payload):
    with pytest.raises(ValidationError):
        CreateRapidTestRequest.from_dict(payload)
