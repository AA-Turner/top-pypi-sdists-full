import pytest
from pydantic import ValidationError

from elementary_runtime.protocol import ErrorDetails, ErrorResponse

from .factory import Factory


def test_error_response_round_trip() -> None:
    model = ErrorResponse.model_validate(
        {
            "error": {
                "code": "invalid_result",
                "message": "result payload did not match the stored task type",
                "request_id": Factory.REQUEST_ID,
                "retryable": False,
                "details": {
                    "field": "task_type",
                    "task_ids": [Factory.TASK_ID],
                },
            }
        }
    )
    again = ErrorResponse.model_validate_json(model.model_dump_json())
    assert again == model
    assert again.error.details is not None
    assert again.error.details.field == "task_type"
    assert again.error.details.task_ids == [Factory.TASK_ID]


def test_error_details_rejects_duplicate_task_ids() -> None:
    with pytest.raises(ValidationError, match="values must be unique"):
        ErrorDetails(task_ids=[Factory.TASK_ID, Factory.TASK_ID])


def test_error_response_allows_null_details_and_rejects_unknown_fields() -> None:
    model = ErrorResponse.model_validate(
        {
            "error": {
                "code": "rate_limited",
                "message": "slow down",
                "request_id": "req-2",
                "retryable": True,
                "details": None,
            }
        }
    )
    assert model.error.details is None
    with pytest.raises(ValidationError):
        ErrorResponse.model_validate(
            {
                "error": {
                    "code": "invalid_request",
                    "message": "bad",
                    "request_id": "req-3",
                    "retryable": False,
                    "details": None,
                    "extra": True,
                }
            }
        )
