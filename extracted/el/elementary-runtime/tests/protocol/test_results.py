import pytest
from pydantic import ValidationError

from elementary_runtime.protocol import (
    ResultSample,
    RunSqlResult,
    SqlExecutionStatus,
    SqlQueryResultPayload,
    SqlTestResult,
    SubmitResultsRequest,
    SubmitResultsResponse,
)

from .factory import Factory


def test_submit_results_round_trip_mixed_batch() -> None:
    model = SubmitResultsRequest.model_validate(
        {
            "results": [
                Factory.sql_test_result(),
                Factory.run_sql_result(),
            ]
        }
    )
    again = SubmitResultsRequest.model_validate_json(model.model_dump_json())
    assert again == model
    assert isinstance(model.results[0], SqlTestResult)
    assert isinstance(model.results[1], RunSqlResult)


def test_connection_error_results_round_trip() -> None:
    payload = {
        "execution_status": "connection_error",
        "row_count": None,
        "sample": None,
        "error": {
            "message": (
                "Query did not run because the warehouse connection failed "
                "(WarehouseAuthenticationError)."
            )
        },
    }
    model = SubmitResultsRequest.model_validate(
        {
            "results": [
                Factory.sql_test_result(payload=payload),
                Factory.run_sql_result(payload=payload),
            ]
        }
    )
    again = SubmitResultsRequest.model_validate_json(model.model_dump_json())
    assert again == model
    assert all(
        result.payload.execution_status is SqlExecutionStatus.CONNECTION_ERROR
        for result in again.results
    )


def test_submit_results_rejects_unknown_fields_and_duplicates() -> None:
    with pytest.raises(ValidationError):
        SubmitResultsRequest.model_validate({"results": [], "extra": True})
    with pytest.raises(ValidationError, match="duplicate task_id"):
        SubmitResultsRequest.model_validate(
            {
                "results": [
                    Factory.sql_test_result(),
                    Factory.run_sql_result(task_id=Factory.TASK_ID),
                ]
            }
        )


def test_submit_results_response_round_trip() -> None:
    model = SubmitResultsResponse.model_validate(
        {
            "results": [
                {"task_id": Factory.TASK_ID, "status": "accepted"},
                {
                    "task_id": Factory.OTHER_TASK_ID,
                    "status": "already_completed",
                },
            ]
        }
    )
    again = SubmitResultsResponse.model_validate_json(model.model_dump_json())
    assert again == model


def test_completed_result_requires_row_count_and_forbids_error() -> None:
    SqlQueryResultPayload.model_validate(Factory.completed_sql_result_payload())
    with pytest.raises(ValidationError):
        SqlQueryResultPayload.model_validate(
            Factory.completed_sql_result_payload(row_count=None)
        )
    with pytest.raises(ValidationError):
        SqlQueryResultPayload.model_validate(
            Factory.completed_sql_result_payload(error={"message": "nope"})
        )


def test_failed_result_requires_error_and_forbids_row_count_and_sample() -> None:
    SqlQueryResultPayload.model_validate(
        {
            "execution_status": "query_timeout",
            "row_count": None,
            "sample": None,
            "error": {"message": "timed out"},
        }
    )
    with pytest.raises(ValidationError):
        SqlQueryResultPayload.model_validate(
            {
                "execution_status": "query_error",
                "row_count": None,
                "sample": None,
                "error": None,
            }
        )
    with pytest.raises(ValidationError):
        SqlQueryResultPayload.model_validate(
            {
                "execution_status": "query_error",
                "row_count": 1,
                "sample": None,
                "error": {"message": "failed"},
            }
        )
    with pytest.raises(ValidationError):
        SqlQueryResultPayload.model_validate(
            {
                "execution_status": "query_error",
                "row_count": None,
                "sample": {
                    "headers": [{"id": "c1", "display_name": "C1", "type": "int"}],
                    "rows": [{"c1": 1}],
                },
                "error": {"message": "failed"},
            }
        )


def test_sample_cannot_exceed_row_count() -> None:
    with pytest.raises(ValidationError, match="sample cannot contain more rows"):
        SqlQueryResultPayload.model_validate(
            Factory.completed_sql_result_payload(row_count=0)
        )


def test_result_sample_rows_must_match_header_ids() -> None:
    ResultSample.model_validate(
        {
            "headers": [{"id": "c1", "display_name": "C1", "type": "int"}],
            "rows": [{"c1": 1}],
        }
    )
    with pytest.raises(ValidationError, match="header"):
        ResultSample.model_validate(
            {
                "headers": [
                    {"id": "c1", "display_name": "C1", "type": "int"},
                    {"id": "c1", "display_name": "C1 dup", "type": "int"},
                ],
                "rows": [],
            }
        )
    with pytest.raises(ValidationError, match="row 0 keys"):
        ResultSample.model_validate(
            {
                "headers": [{"id": "c1", "display_name": "C1", "type": "int"}],
                "rows": [{"c2": 1}],
            }
        )


def test_duration_must_be_finite_and_non_negative() -> None:
    with pytest.raises(ValidationError):
        SqlTestResult.model_validate(Factory.sql_test_result(duration_seconds=-0.1))
    with pytest.raises(ValidationError):
        SqlTestResult.model_validate(
            Factory.sql_test_result(duration_seconds=float("inf"))
        )
